#!/usr/bin/env python3
"""Check the local runtime needed by Product PPT scripts."""

from __future__ import print_function

import argparse
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path


def first_existing(candidates):
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate).resolve())
    return ""


def main():
    parser = argparse.ArgumentParser(description="Check Product PPT runtime dependencies")
    parser.add_argument("--project")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    bundled = Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies"
    node = first_existing(
        [
            os.environ.get("PRODUCT_PPT_NODE"),
            shutil.which("node"),
            bundled / "node" / "bin" / "node.exe",
        ]
    )
    python = str(Path(sys.executable).resolve())
    checks = {
        "python": {"status": "PASS", "path": python, "version": sys.version.split()[0]},
        "node": {"status": "PASS" if node else "WARN", "path": node},
        "pillow": {
            "status": "PASS" if importlib.util.find_spec("PIL") else "WARN",
            "required_for": "strict perceptual background QA",
        },
        "scripts": {},
    }
    script_dir = Path(__file__).resolve().parent
    for name in ("project_control.py", "qa_all.py", "pptx_qa.py", "image_qa.py"):
        checks["scripts"][name] = "PASS" if (script_dir / name).is_file() else "FAIL"
    if args.project:
        project = Path(args.project).resolve()
        required = (
            "demand-lock.json",
            "asset-manifest.json",
            "visual-lock.json",
            "background-manifest.json",
            "project-control.json",
        )
        files = {name: "PASS" if (project / name).is_file() else "FAIL" for name in required}
        files["deck-framework.json"] = (
            "PASS" if (project / "deck-framework.json").is_file() else "WARN_LEGACY"
        )
        checks["project"] = {
            "path": str(project),
            "files": files,
        }
    failed = any(value == "FAIL" for value in checks["scripts"].values())
    if args.project:
        failed = failed or any(value == "FAIL" for value in checks["project"]["files"].values())
    result = {"status": "FAIL" if failed else "PASS", "checks": checks}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("status: %s" % result["status"])
        print("python: %s (%s)" % (python, checks["python"]["version"]))
        print("node: %s" % (node or "not found; only required by slide tooling"))
        print("pillow: %s" % checks["pillow"]["status"])
        for name, status in checks["scripts"].items():
            print("script %-20s %s" % (name, status))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
