#!/usr/bin/env python3
"""Run combined Product PPT lock, image, and PPTX quality checks."""

from __future__ import print_function

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from image_qa import inspect_background_entries, pillow_available, sha256_file
from pptx_qa import FULL_BLEED_SCENE, run_pptx_checks
from project_control import (
    CONTROL_FILE, FRAMEWORK_FILE,
    current_lock_hashes,
    load_project,
    now_iso,
    portable_path,
    preview_evidence,
    project_path,
    resolve_path,
    set_workflow_state,
    validate_project,
    validate_slide_review,
    write_json,
)


def add_result(results, category, status, message, detail=None):
    row = {"category": category, "status": status, "message": message}
    if detail is not None:
        row["detail"] = detail
    results.append(row)


def markdown_report(report):
    lines = [
        "# Product PPT QA Report",
        "",
        "- Generated: `%s`" % report["generated_at"],
        "- Project: `%s`" % report["project"],
        "- Phase: `%s`" % report["phase"],
        "- Strict: `%s`" % str(report["strict"]).lower(),
        "- Status: **%s**" % report["status"],
        "- Errors: `%d`" % report["summary"]["errors"],
        "- Warnings: `%d`" % report["summary"]["warnings"],
        "",
        "## Results",
        "",
        "| Category | Status | Message |",
        "|---|---|---|",
    ]
    for row in report["results"]:
        message = row["message"].replace("|", "\\|").replace("\n", " ")
        lines.append("| %s | %s | %s |" % (row["category"], row["status"], message))
    if report.get("details"):
        lines.extend(
            [
                "",
                "## Machine details",
                "",
                "```json",
                json.dumps(report["details"], ensure_ascii=False, indent=2),
                "```",
            ]
        )
    return "\n".join(lines) + "\n"


def run(args):
    try:
        project_dir, data = load_project(args.project_dir)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2

    results = []
    details = {}
    final_phase = args.phase == "final"
    lock_errors, lock_warnings = validate_project(
        project_dir,
        data,
        verify_files=True,
        final_phase=final_phase,
    )
    for message in lock_errors:
        add_result(results, "locks", "ERROR", message)
    for message in lock_warnings:
        status = "ERROR" if args.strict else "WARN"
        add_result(results, "locks", status, message)
    if not lock_errors and not lock_warnings:
        add_result(
            results,
            "locks",
            "PASS",
            "four lock files, deck framework, and project control are valid",
        )

    demand = data["demand-lock.json"]
    visual = data["visual-lock.json"]
    background_manifest = data["background-manifest.json"]
    background_rows = background_manifest.get("backgrounds") or []
    active_backgrounds = [row for row in background_rows if row.get("status", "active") == "active"]
    image_errors, image_warnings, fingerprints = inspect_background_entries(
        project_dir,
        background_rows,
        threshold=args.similarity_threshold,
    )
    for message in image_errors:
        add_result(results, "backgrounds", "ERROR", message)
    for message in image_warnings:
        status = "ERROR" if args.strict else "WARN"
        add_result(results, "backgrounds", status, message)
    if not image_errors and not image_warnings:
        add_result(
            results,
            "backgrounds",
            "PASS",
            "%d active backgrounds passed file and similarity checks" % len(active_backgrounds),
        )
    details["background_fingerprints"] = fingerprints

    background_rules = demand.get("background") or {}
    scope = background_rules.get("scope")
    full_bleed = background_rules.get("layout") == FULL_BLEED_SCENE
    page_count = demand.get("page_count") or 0
    if final_phase and scope == "all-pages" and page_count:
        pages = {row.get("page") for row in active_backgrounds}
        missing = sorted(set(range(1, page_count + 1)) - pages)
        if missing:
            add_result(
                results,
                "backgrounds",
                "ERROR",
                "all-pages background scope is missing pages: %s" % missing,
            )
    if args.strict and not pillow_available() and len(active_backgrounds) > 1:
        add_result(results, "backgrounds", "ERROR", "Pillow is required for strict perceptual similarity QA")

    deck_receipt = {}
    if args.pptx:
        deck = Path(args.pptx).resolve()
        page_order = None
        if args.phase == "preview":
            preview = data[CONTROL_FILE].get("preview_gate") or {}
            page_order = preview.get("preview_pages") or []
            expected = min(3, page_count)
            if (
                not expected or len(page_order) != expected or len(set(page_order)) != expected
                or any(type(page) is not int or not 1 <= page <= page_count for page in page_order)
            ):
                add_result(results, "pptx", "ERROR", "preview QA requires valid sample pages in preview_gate.preview_pages")
            else:
                details["preview_expected_slide_count"] = expected
        try:
            deck_hash = sha256_file(deck) if final_phase else ""
        except OSError as exc:
            deck_hash = ""
            add_result(results, "pptx", "ERROR", "cannot read final PPTX: %s" % exc)
        ppt_errors, ppt_warnings, ppt_details = run_pptx_checks(
            project_dir,
            deck,
            demand,
            background_manifest,
            visual=visual, framework=data[FRAMEWORK_FILE],
            map_backgrounds=final_phase or args.phase == "preview",
            similarity_threshold=args.similarity_threshold,
            page_order=page_order,
            check_editability=final_phase or args.phase == "preview",
        )
        for message in ppt_errors:
            add_result(results, "pptx", "ERROR", message)
        for message in ppt_warnings:
            status = "ERROR" if args.strict else "WARN"
            add_result(results, "pptx", status, message)
        if not ppt_errors and not ppt_warnings:
            add_result(results, "pptx", "PASS", "PPTX structure and required mappings passed")
        details["pptx"] = ppt_details

        if full_bleed and args.phase == "preview" and not ppt_errors:
            try:
                if deck != resolve_path(project_dir, preview.get("preview_deck") or ""):
                    raise ValueError("preview QA requires the same deck as the preview gate")
                preview_evidence(project_dir, data, preview, check_backgrounds=False)
            except (OSError, ValueError) as exc:
                add_result(results, "slide review", "ERROR", str(exc))
            else:
                add_result(results, "slide review", "PASS", "full-bleed preview renders and page reviews verified")

        if final_phase and deck_hash and "slide_size_emu" in ppt_details:
            review_path = Path(args.review).resolve() if args.review else project_dir / "reports" / "slide-review.json"
            try:
                review_hash = validate_slide_review(
                    project_dir, review_path, deck_hash, ppt_details["slides"],
                    ppt_details["slide_size_emu"], demand.get("image_only_pages") or [],
                    full_bleed=full_bleed,
                )
                if deck_hash != sha256_file(deck):
                    raise ValueError("final PPTX changed during QA")
            except (OSError, ValueError) as exc:
                add_result(results, "slide review", "ERROR", str(exc))
            else:
                add_result(results, "slide review", "PASS", "all rendered pages and review records verified")
                deck_receipt = {
                    "pptx": portable_path(project_dir, deck),
                    "pptx_sha256": deck_hash,
                    "slide_count": ppt_details["slides"],
                    "canvas_emu": ppt_details["slide_size_emu"],
                    "slide_review": portable_path(project_dir, review_path),
                    "slide_review_sha256": review_hash,
                }
                details["final_deck"] = deck_receipt
    elif final_phase or (full_bleed and args.phase == "preview"):
        add_result(results, "pptx", "ERROR", "%s QA requires --pptx" % args.phase)
    else:
        add_result(results, "pptx", "WARN", "PPTX checks skipped because --pptx was not provided")

    errors = sum(1 for row in results if row["status"] == "ERROR")
    warnings = sum(1 for row in results if row["status"] == "WARN")
    status = "PASS" if errors == 0 else "FAIL"
    report = {
        "schema_version": 1,
        "generated_at": now_iso(),
        "project": str(project_dir),
        "phase": args.phase,
        "strict": bool(args.strict),
        "status": status,
        "summary": {
            "errors": errors,
            "warnings": warnings,
            "checks": len(results),
            "active_backgrounds": len(active_backgrounds),
        },
        "results": results,
        "details": details,
    }
    report_dir = project_dir / "reports"
    report_dir.mkdir(exist_ok=True)
    json_path = report_dir / "qa-report.json"
    markdown_path = report_dir / "qa-report.md"
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(markdown_report(report), encoding="utf-8")

    control = data[CONTROL_FILE]
    control["qa"] = {
        "status": "passed" if status == "PASS" else "failed",
        "last_run": report["generated_at"],
        "report": str(json_path),
        "phase": args.phase,
        "limitations": [row["message"] for row in results if row["status"] == "WARN"],
    }
    if final_phase:
        if status == "PASS":
            control["qa"].update(
                deck_receipt, lock_hashes=current_lock_hashes(data),
                preview_gate=control.get("preview_gate") or {},
            )
        already_delivered = (
            status == "PASS"
            and control.get("workflow", {}).get("state") == "delivered"
            and control.get("project", {}).get("latest_deck") == deck_receipt["pptx"]
            and control.get("project", {}).get("latest_deck_sha256") == deck_receipt["pptx_sha256"]
        )
        if not already_delivered:
            set_workflow_state(data, "qa", "final-qa-" + status.lower(), allow_regression=True)
    control["updated_at"] = now_iso()
    write_json(project_path(project_dir, CONTROL_FILE), control)

    print("status: %s" % status)
    print("errors: %d" % errors)
    print("warnings: %d" % warnings)
    print("json_report: %s" % json_path)
    print("markdown_report: %s" % markdown_path)
    for row in results:
        print("%s %-11s %s" % (row["status"], row["category"], row["message"]))
    return 0 if status == "PASS" else 1


def build_parser():
    parser = argparse.ArgumentParser(description="Run combined Product PPT QA")
    parser.add_argument("project_dir")
    parser.add_argument("--pptx")
    parser.add_argument("--review", help="final slide review JSON (default: reports/slide-review.json)")
    parser.add_argument("--phase", choices=("preview", "iteration", "final"), default="final")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--similarity-threshold", type=int, default=8)
    return parser


def main():
    args = build_parser().parse_args()
    if args.similarity_threshold < 0 or args.similarity_threshold > 64:
        print("ERROR: --similarity-threshold must be between 0 and 64", file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
