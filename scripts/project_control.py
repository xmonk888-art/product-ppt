#!/usr/bin/env python3
"""Create and maintain controlled Product PPT projects."""

from __future__ import print_function

import argparse
import copy
import hashlib
import json
import mimetypes
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from image_qa import fingerprint_image, pillow_available, sha256_file, validate_page_images
from pptx_qa import FULL_BLEED_SCENE, run_pptx_checks


LOCK_FILES = (
    "demand-lock.json",
    "asset-manifest.json",
    "visual-lock.json",
    "background-manifest.json",
)
FRAMEWORK_FILE = "deck-framework.json"
CONTROL_FILE = "project-control.json"
HASHED_CONTROL_FILES = LOCK_FILES + (FRAMEWORK_FILE,)
VALID_STATES = {
    "received",
    "locked",
    "inventoried",
    "frameworking",
    "awaiting-framework-approval",
    "planned",
    "previewing",
    "awaiting-approval",
    "producing",
    "qa",
    "delivered",
    "blocked",
}
WORKFLOW_ORDER = (
    "received",
    "locked",
    "inventoried",
    "frameworking",
    "awaiting-framework-approval",
    "planned",
    "previewing",
    "awaiting-approval",
    "producing",
    "qa",
    "delivered",
)
VALID_PROFILES = {"fast", "balanced", "premium"}
VALID_BACKGROUND_MODES = {
    "none",
    "fused-environment",
    "independent-product-layer",
    "corporate-background",
}
VALID_BACKGROUND_UNIQUENESS = {
    "reuse-allowed",
    "section-limited",
    "unique_each_page",
}
VALID_PREVIEW_STATUSES = {
    "not-required",
    "not-started",
    "building",
    "awaiting-approval",
    "approved",
    "rejected",
    "invalidated",
}
VALID_FRAMEWORK_STATUSES = {
    "draft",
    "awaiting-approval",
    "approved",
    "rejected",
    "invalidated",
    "legacy-exempt",
}
VALID_DOMAIN_PACKS = {
    "generic",
    "uav",
    "smartphone",
    "medical-device",
    "vehicle",
    "industrial-equipment",
    "software-saas",
}


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ValueError("file not found: %s" % path)
    except ValueError as exc:
        raise ValueError("invalid JSON in %s: %s" % (path, exc))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def canonical_hash(data):
    normalized = copy.deepcopy(data)
    if isinstance(normalized, dict):
        normalized.pop("updated_at", None)
        normalized.pop("generated_at", None)
    payload = json.dumps(
        normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def project_path(project_dir, name):
    return Path(project_dir) / name


def portable_path(project_dir, file_path):
    project_dir = Path(project_dir).resolve()
    file_path = Path(file_path).resolve()
    try:
        return file_path.relative_to(project_dir).as_posix()
    except ValueError:
        return str(file_path)


def resolve_path(project_dir, value):
    path = Path(value)
    if not path.is_absolute():
        path = Path(project_dir) / path
    return path.resolve()


def parse_csv(value):
    if value is None:
        return None
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_pages(value):
    rows = parse_csv(value)
    if rows is None:
        return None
    pages = sorted(set(int(item) for item in rows))
    if any(page < 1 for page in pages):
        raise ValueError("page numbers must be positive")
    return pages


def parse_key_values(values):
    result = {}
    for item in values or []:
        if "=" not in item:
            raise ValueError("identity values must use key=value: %s" % item)
        key, value = item.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError("identity key cannot be empty")
        result[key] = value.strip()
    return result


def framework_required(_demand):
    """The framework gate is mandatory for every newly controlled deck."""
    return True


def initial_framework(demand, timestamp=None, legacy=False):
    timestamp = timestamp or now_iso()
    required = framework_required(demand)
    return {
        "schema_version": 1 if legacy else 2,
        "required": required,
        "status": "legacy-exempt" if legacy else "draft",
        "communication_job": "",
        "narrative_arc": "",
        "pages": [],
        "pending_page_reviews": [],
        "approved_at": "",
        "approval_note": "",
        "approval_fingerprints": {},
        "page_approvals": [],
        "invalidation_reasons": (
            ["project-created-before-framework-gate"] if legacy else []
        ),
        "updated_at": timestamp,
    }


def framework_content_payload(framework):
    return {
        "communication_job": framework.get("communication_job", ""),
        "narrative_arc": framework.get("narrative_arc", ""),
        "pages": framework.get("pages") or [],
    }


def framework_content_hash(framework):
    return canonical_hash(framework_content_payload(framework))


def framework_structural_payload(framework):
    rows = []
    for row in framework.get("pages") or []:
        rows.append(
            {
                "page": row.get("page"),
                "title": row.get("title", ""),
                "page_task": row.get("page_task", ""),
                "visual_direction": row.get("visual_direction", ""),
                **({"use_scene_background": row["use_scene_background"]} if "use_scene_background" in row else {}),
            }
        )
    return {"pages": rows}


def framework_structural_hash(framework):
    return canonical_hash(framework_structural_payload(framework))


def framework_demand_hash(demand):
    project = demand.get("project") or {}
    return canonical_hash(
        {
            "product_name": project.get("product_name", ""),
            "product_category": project.get("product_category", ""),
            "deliverable": demand.get("deliverable", ""),
            "audience": demand.get("audience", ""),
            "language": demand.get("language", ""),
            "page_count": demand.get("page_count", 0),
            "canvas": demand.get("canvas", ""),
            "production_profile": demand.get("production_profile", ""),
            "background": demand.get("background") or {},
        }
    )


def framework_ready(data):
    framework = data.get(FRAMEWORK_FILE) or {}
    if not framework.get("required", True):
        return True
    return (
        framework.get("status") in {"approved", "legacy-exempt"}
        and not (framework.get("pending_page_reviews") or [])
    )


def framework_approval_errors(data):
    framework = data[FRAMEWORK_FILE]
    if framework.get("status") != "approved":
        return []
    product = active_product(data["visual-lock.json"])
    expected = {
        "framework_content_sha256": ("content", framework_content_hash(framework)),
        "framework_structural_sha256": ("structural", framework_structural_hash(framework)),
        "framework_demand_sha256": ("demand", framework_demand_hash(data["demand-lock.json"])),
        "product_fingerprint": ("product", product["product_fingerprint"]),
    }
    fingerprints = framework.get("approval_fingerprints") or {}
    errors = [
        "approved framework %s fingerprint is stale" % label
        for key, (label, value) in expected.items() if fingerprints.get(key) != value
    ]
    if framework.get("pending_page_reviews"):
        errors.append("approved framework still has pending page reviews")
    return errors


def validate_framework_rows(framework, expected_page_count=0, background=None):
    errors = []
    pages = framework.get("pages")
    if not isinstance(pages, list) or not pages:
        return ["framework must contain at least one page"]
    if expected_page_count and len(pages) != expected_page_count:
        errors.append(
            "framework page count %d does not match demand page_count %d"
            % (len(pages), expected_page_count)
        )
    expected_pages = list(range(1, len(pages) + 1))
    actual_pages = [row.get("page") if isinstance(row, dict) else None for row in pages]
    if actual_pages != expected_pages:
        errors.append("framework pages must be sequential from 1 to %d" % len(pages))
    required_text = ("title", "page_task", "narration", "visual_direction")
    for index, row in enumerate(pages, 1):
        if not isinstance(row, dict):
            errors.append("framework page %d must be an object" % index)
            continue
        scene = row.get("use_scene_background")
        if (background or {}).get("layout") == FULL_BLEED_SCENE and scene is not True:
            errors.append("framework page %d must use a full-bleed use scene" % index)
        if framework.get("schema_version", 1) >= 2 or "use_scene_background" in row:
            if type(scene) is not bool:
                errors.append("framework page %d must declare boolean use_scene_background" % index)
            elif scene and background is not None and background.get("mode") != "fused-environment":
                errors.append("framework page %d requires fused-environment background mode" % index)
        for field in required_text:
            if not isinstance(row.get(field), str) or not row.get(field, "").strip():
                errors.append("framework page %d missing %s" % (index, field))
        if "subtitle" in row and not isinstance(row["subtitle"], str):
            errors.append("framework page %d subtitle must be a string" % index)
        core = row.get("core_content")
        if not isinstance(core, list) or not core or not all(
            isinstance(item, str) and item.strip() for item in core
        ):
            errors.append("framework page %d core_content must be a non-empty string list" % index)
    return errors


def changed_framework_pages(old_framework, new_framework, fields):
    old_rows = {row.get("page"): row for row in old_framework.get("pages") or []}
    new_rows = {row.get("page"): row for row in new_framework.get("pages") or []}
    changed = []
    for page in sorted(set(old_rows) | set(new_rows)):
        old = old_rows.get(page) or {}
        new = new_rows.get(page) or {}
        if any(old.get(field) != new.get(field) for field in fields):
            changed.append(page)
    return changed


def load_project(project_dir):
    project_dir = Path(project_dir).resolve()
    data = {}
    for name in LOCK_FILES + (CONTROL_FILE,):
        data[name] = read_json(project_path(project_dir, name))
    framework_path = project_path(project_dir, FRAMEWORK_FILE)
    if framework_path.exists():
        data[FRAMEWORK_FILE] = read_json(framework_path)
    else:
        data[FRAMEWORK_FILE] = initial_framework(
            data["demand-lock.json"], legacy=True
        )
    return project_dir, data


def save_project(project_dir, data):
    for name in LOCK_FILES + (FRAMEWORK_FILE, CONTROL_FILE):
        if name in data:
            data[name]["updated_at"] = now_iso()
            write_json(project_path(project_dir, name), data[name])


def set_workflow_state(data, state, reason="", allow_regression=False):
    """Advance or deliberately reset the workflow state with an audit trail."""
    if state not in VALID_STATES:
        raise ValueError("invalid workflow state: %s" % state)
    control = data[CONTROL_FILE]
    workflow = control.setdefault("workflow", {})
    previous = workflow.get("state", "received")
    if previous == state:
        return False
    if not allow_regression and previous in WORKFLOW_ORDER and state in WORKFLOW_ORDER:
        if WORKFLOW_ORDER.index(state) < WORKFLOW_ORDER.index(previous):
            return False
    workflow["state"] = state
    workflow["state_updated_at"] = now_iso()
    control.setdefault("state_history", []).append(
        {
            "time": workflow["state_updated_at"],
            "from": previous,
            "to": state,
            "reason": reason or "automatic-command-progression",
        }
    )
    return True


def current_lock_hashes(data):
    return {name: canonical_hash(data[name]) for name in HASHED_CONTROL_FILES}


def active_product(visual):
    product = visual.get("product") or {}
    return {
        "product_id": product.get("product_id", ""),
        "product_version": product.get("product_version", ""),
        "product_fingerprint": product.get("product_fingerprint", ""),
    }


def invalidate_preview(control, reason):
    preview = control.setdefault("preview_gate", {})
    if preview.get("status") in {"approved", "awaiting-approval", "building"}:
        preview["status"] = "invalidated"
        preview["approved_at"] = ""
        reasons = preview.setdefault("invalidation_reasons", [])
        if reason not in reasons:
            reasons.append(reason)
        workflow = control.setdefault("workflow", {})
        previous = workflow.get("state", "received")
        workflow["state"] = "planned"
        workflow["state_updated_at"] = now_iso()
        control.setdefault("state_history", []).append(
            {
                "time": workflow["state_updated_at"],
                "from": previous,
                "to": "planned",
                "reason": "preview-invalidated: %s" % reason,
            }
        )


def invalidate_framework(data, reason, pages=None):
    framework = data[FRAMEWORK_FILE]
    if framework.get("status") == "legacy-exempt":
        framework["status"] = "invalidated"
    elif framework.get("status") not in {"draft", "invalidated"}:
        framework["status"] = "invalidated"
    framework["approved_at"] = ""
    framework["approval_fingerprints"] = {}
    reasons = framework.setdefault("invalidation_reasons", [])
    if reason not in reasons:
        reasons.append(reason)
    page_numbers = pages or [
        row.get("page") for row in framework.get("pages") or [] if row.get("page")
    ]
    framework["pending_page_reviews"] = sorted(set(page_numbers))
    invalidate_preview(data[CONTROL_FILE], "framework-invalidated: %s" % reason)
    set_workflow_state(
        data,
        "frameworking",
        "framework-invalidated: %s" % reason,
        allow_regression=True,
    )


def invalidate_backgrounds(data, predicate, reason):
    count = 0
    backgrounds = data["background-manifest.json"].setdefault("backgrounds", [])
    for row in backgrounds:
        if row.get("status", "active") != "active":
            continue
        if predicate(row):
            row["status"] = "invalid"
            row["invalidated_at"] = now_iso()
            reasons = row.setdefault("invalidation_reasons", [])
            if reason not in reasons:
                reasons.append(reason)
            count += 1
    return count


def refresh_control_hashes(data):
    data[CONTROL_FILE]["lock_hashes"] = current_lock_hashes(data)


def preview_required(data):
    demand = data["demand-lock.json"]
    preview = data[CONTROL_FILE].get("preview_gate") or {}
    return bool(
        (demand.get("page_count") or 0) > 3
        or demand.get("production_profile") == "premium"
        or demand.get("preview_required")
        or preview.get("required")
    )


def update_preview_requirement(data, force=False):
    demand = data["demand-lock.json"]
    preview = data[CONTROL_FILE].setdefault("preview_gate", {})
    if force:
        demand["preview_requested"] = True
    required = bool(
        (demand.get("page_count") or 0) > 3
        or demand.get("production_profile") == "premium"
        or demand.get("preview_requested")
    )
    demand["preview_required"] = required
    preview["required"] = required
    if required and preview.get("status") == "not-required":
        preview["status"] = "not-started"


def initial_files(args):
    page_count = args.page_count or 0
    requires_preview = page_count > 3 or args.profile == "premium" or args.require_preview
    timestamp = now_iso()
    demand = {
        "schema_version": 1,
        "project": {
            "name": args.name or Path(args.project_dir).name,
            "product_name": args.product_name or "",
            "product_category": args.category,
        },
        "deliverable": args.deliverable or "",
        "audience": args.audience or "",
        "language": args.language,
        "page_count": page_count,
        "canvas": args.canvas,
        "production_profile": args.profile,
        "execution_boundary": args.execution_boundary,
        "background": {
            "mode": args.background_mode,
            "scope": args.background_scope,
            "uniqueness": args.background_uniqueness,
        },
        "preview_required": requires_preview,
        "preview_requested": args.require_preview,
        "page_numbers": "unspecified",
        "prohibited_colors": [],
        "prohibited_text": [],
        "prohibited_labels": [],
        "source_truth": [],
        "updated_at": timestamp,
    }
    assets = {
        "schema_version": 1,
        "assets": [],
        "updated_at": timestamp,
    }
    visual = {
        "schema_version": 1,
        "domain_pack": args.category,
        "product": {
            "product_id": "",
            "product_version": "",
            "product_reference_asset_ids": [],
            "product_fingerprint": "",
            "identity_constraints": {},
            "identity_status": "pending",
        },
        "brand": {"colors": {}, "fonts": {}},
        "layout": {"page_system": "", "information_density": ""},
        "image_treatment": {
            "background_mode": args.background_mode,
            "text_safe_area": "",
            "overlay_gradient": {
                "mode": "none",
                "direction": "left-to-right",
                "pages": [],
                "terminal_opacity": 0,
                "full_slide_edge_hold": True,
                "segmented_masks_forbidden": True,
            },
        },
        "page_numbers": "unspecified",
        "prohibited_colors": [],
        "prohibited_labels": [],
        "updated_at": timestamp,
    }
    backgrounds = {
        "schema_version": 1,
        "background_uniqueness": args.background_uniqueness,
        "backgrounds": [],
        "updated_at": timestamp,
    }
    framework = initial_framework(demand, timestamp=timestamp)
    control = {
        "schema_version": 1,
        "project": {
            "name": args.name or Path(args.project_dir).name,
            "latest_deck": "",
            "output_dir": str(Path(args.project_dir).resolve()),
        },
        "workflow": {
            "state": "received",
            "primary_mode": "Demand Control",
            "production_profile": args.profile,
            "state_updated_at": timestamp,
        },
        "state_history": [],
        "preview_gate": {
            "required": requires_preview,
            "status": "not-started" if requires_preview else "not-required",
            "preview_pages": [],
            "preview_deck": "",
            "preview_images": [],
            "approved_at": "",
            "approval_note": "",
            "approval_fingerprints": {},
            "invalidation_reasons": [],
        },
        "pages": {"completed": [], "changed": []},
        "lock_hashes": {},
        "invalidation_history": [],
        "qa": {"status": "not-run", "last_run": "", "report": "", "limitations": []},
        "updated_at": timestamp,
    }
    data = {
        "demand-lock.json": demand,
        "asset-manifest.json": assets,
        "visual-lock.json": visual,
        "background-manifest.json": backgrounds,
        FRAMEWORK_FILE: framework,
        CONTROL_FILE: control,
    }
    refresh_control_hashes(data)
    return data


def command_init(args):
    project_dir = Path(args.project_dir).resolve()
    if project_path(project_dir, CONTROL_FILE).exists() and not args.force:
        print("ERROR: controlled project already exists: %s" % project_dir, file=sys.stderr)
        return 2
    project_dir.mkdir(parents=True, exist_ok=True)
    for name in ("source-staging", "background-production", "pilot", "reports"):
        (project_dir / name).mkdir(exist_ok=True)
    data = initial_files(args)
    save_project(project_dir, data)
    print(project_dir)
    for name in LOCK_FILES + (FRAMEWORK_FILE, CONTROL_FILE):
        print("CREATED: %s" % (project_dir / name))
    return 0


def register_asset_internal(project_dir, data, file_path, role, authoritative=False,
                            product_id="", product_version="", stage=False, asset_id=None):
    source = Path(file_path).resolve()
    if not source.exists() or not source.is_file():
        raise ValueError("asset file not found: %s" % source)
    if stage:
        target_dir = Path(project_dir) / "source-staging"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / source.name
        if target.exists() and sha256_file(target) != sha256_file(source):
            digest = sha256_file(source)
            target = target_dir / (source.stem + "-" + digest[:8] + source.suffix)
            if target.exists() and sha256_file(target) != digest:
                raise ValueError("staged asset has conflicting bytes: %s" % target)
        if not target.exists():
            shutil.copy2(str(source), str(target))
        source = target.resolve()
    digest = sha256_file(source)
    assets = data["asset-manifest.json"].setdefault("assets", [])
    for row in assets:
        if row.get("sha256") == digest and row.get("role") == role:
            if role == "product-reference" and row.get("product_id") != product_id:
                continue
            if authoritative:
                row["authoritative"] = True
            if role == "product-reference":
                row.update({
                    "path": portable_path(project_dir, source),
                    "status": "active",
                    "invalidated_at": "",
                    "invalidation_reason": "",
                })
            return row
    asset_id = asset_id or "%s-%s" % (role.replace("_", "-")[:24], digest[:12])
    existing_ids = {row.get("asset_id") for row in assets}
    if asset_id in existing_ids:
        base_id = "%s-%s" % (asset_id, digest[12:20])
        asset_id = base_id
        suffix = 2
        while asset_id in existing_ids:
            asset_id = "%s-%d" % (base_id, suffix)
            suffix += 1
    row = {
        "asset_id": asset_id,
        "path": portable_path(project_dir, source),
        "role": role,
        "product_id": product_id,
        "product_version": product_version,
        "authoritative": bool(authoritative),
        "status": "active",
        "mime_type": mimetypes.guess_type(str(source))[0] or "application/octet-stream",
        "size": source.stat().st_size,
        "sha256": digest,
        "registered_at": now_iso(),
        "invalidated_at": "",
        "invalidation_reason": "",
    }
    assets.append(row)
    return row


def command_register_asset(args):
    try:
        project_dir, data = load_project(args.project_dir)
        row = register_asset_internal(
            project_dir,
            data,
            args.file,
            args.role,
            args.authoritative,
            args.product_id or "",
            args.product_version or "",
            args.stage,
            args.asset_id,
        )
        set_workflow_state(data, "inventoried", "asset-registered")
        refresh_control_hashes(data)
        save_project(project_dir, data)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(row, ensure_ascii=False, indent=2))
    return 0


def background_layout_errors(background, image_only_pages):
    layout = background.get("layout", "standard")
    if layout not in {"standard", FULL_BLEED_SCENE}:
        return ["invalid background.layout"]
    if layout != FULL_BLEED_SCENE:
        return []
    errors = []
    if background.get("mode") != "fused-environment" or background.get("scope") != "all-pages":
        errors.append("full-bleed-scene requires fused-environment and all-pages")
    if image_only_pages:
        errors.append("full-bleed-scene requires editable text on every page")
    return errors


def command_set_demand(args):
    try:
        project_dir, data = load_project(args.project_dir)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    demand = data["demand-lock.json"]
    project = demand.setdefault("project", {})
    changed = []
    direct = {
        "deliverable": args.deliverable,
        "audience": args.audience,
        "language": args.language,
        "page_count": args.page_count,
        "canvas": args.canvas,
        "production_profile": args.profile,
        "execution_boundary": args.execution_boundary,
        "page_numbers": args.page_numbers,
    }
    if args.product_name is not None:
        if project.get("product_name") != args.product_name:
            changed.append("product_name")
        project["product_name"] = args.product_name
    if args.category is not None:
        if args.category not in VALID_DOMAIN_PACKS:
            print("ERROR: invalid category", file=sys.stderr)
            return 2
        if project.get("product_category") != args.category:
            changed.append("product_category")
        project["product_category"] = args.category
        data["visual-lock.json"]["domain_pack"] = args.category
    for key, value in direct.items():
        if value is not None and demand.get(key) != value:
            demand[key] = value
            changed.append(key)
    background = demand.setdefault("background", {})
    background_values = {
        "mode": args.background_mode,
        "scope": args.background_scope,
        "uniqueness": args.background_uniqueness,
        "layout": args.background_layout,
    }
    if args.background_layout == FULL_BLEED_SCENE:
        if args.background_mode is None:
            background_values["mode"] = "fused-environment"
        if args.background_scope is None:
            background_values["scope"] = "all-pages"
    for key, value in background_values.items():
        if value is not None and background.get(key) != value:
            old_value = background.get(key)
            background[key] = value
            changed.append("background.%s" % key)
            if key == "mode":
                data["visual-lock.json"].setdefault("image_treatment", {})["background_mode"] = value
                if old_value and old_value != value:
                    invalidate_backgrounds(data, lambda row: True, "background-mode-changed")
            if key == "uniqueness":
                data["background-manifest.json"]["background_uniqueness"] = value
    if args.prohibited_color is not None:
        demand["prohibited_colors"] = args.prohibited_color
        changed.append("prohibited_colors")
    if args.prohibited_text is not None:
        demand["prohibited_text"] = args.prohibited_text
        changed.append("prohibited_text")
    if args.prohibited_label is not None:
        demand["prohibited_labels"] = args.prohibited_label
        changed.append("prohibited_labels")
    if args.image_only_page is not None:
        image_only_pages = sorted(set(args.image_only_page))
        if any(not 1 <= page <= (demand.get("page_count") or 0) for page in image_only_pages):
            print("ERROR: image-only pages must be in the project page range", file=sys.stderr)
            return 2
        if image_only_pages != (demand.get("image_only_pages") or []):
            demand["image_only_pages"] = image_only_pages
            changed.append("image_only_pages")
    errors = background_layout_errors(background, demand.get("image_only_pages") or [])
    if errors:
        for error in errors:
            print("ERROR: %s" % error, file=sys.stderr)
        return 2
    if args.require_preview and not demand.get("preview_requested"):
        changed.append("preview_requested")
    update_preview_requirement(data, force=args.require_preview)
    if changed:
        framework_fields = {
            "product_name",
            "product_category",
            "deliverable",
            "audience",
            "language",
            "page_count",
            "canvas",
            "production_profile",
            "background.mode",
            "background.scope",
            "background.uniqueness",
            "background.layout",
        }
        framework_changes = [item for item in changed if item in framework_fields]
        if framework_changes:
            invalidate_framework(
                data, "demand-lock-changed: " + ", ".join(framework_changes)
            )
        else:
            invalidate_preview(
                data[CONTROL_FILE], "demand-lock-changed: " + ", ".join(changed)
            )
        current_state = data[CONTROL_FILE].get("workflow", {}).get("state", "received")
        target_state = (
            "locked"
            if current_state == "received"
            else ("frameworking" if framework_changes else "planned")
        )
        set_workflow_state(data, target_state, "demand-lock-updated", allow_regression=True)
    refresh_control_hashes(data)
    save_project(project_dir, data)
    print("UPDATED: %s" % ", ".join(changed or ["no changes"]))
    return 0


def command_set_visual(args):
    try:
        project_dir, data = load_project(args.project_dir)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    visual = data["visual-lock.json"]
    before = canonical_hash(visual)
    brand = visual.setdefault("brand", {"colors": {}, "fonts": {}})
    colors = brand.setdefault("colors", {})
    fonts = brand.setdefault("fonts", {})
    if args.primary_color is not None:
        colors["primary"] = args.primary_color
    if args.accent_color is not None:
        colors["accent"] = args.accent_color
    if args.font_family is not None:
        fonts["primary"] = args.font_family
    if args.page_numbers is not None:
        visual["page_numbers"] = args.page_numbers
    if args.page_system is not None:
        visual.setdefault("layout", {})["page_system"] = args.page_system
    if args.information_density is not None:
        visual.setdefault("layout", {})["information_density"] = args.information_density
    if args.text_safe_area is not None:
        visual.setdefault("image_treatment", {})["text_safe_area"] = args.text_safe_area
    if any(
        value is not None
        for value in (
            args.overlay_gradient_mode,
            args.overlay_gradient_direction,
            args.overlay_gradient_page,
        )
    ):
        overlay = visual.setdefault("image_treatment", {}).setdefault("overlay_gradient", {})
        overlay.setdefault("mode", "none")
        overlay.setdefault("direction", "left-to-right")
        overlay.setdefault("pages", [])
        overlay.setdefault("terminal_opacity", 0)
        overlay.setdefault("full_slide_edge_hold", True)
        overlay.setdefault("segmented_masks_forbidden", True)
        if args.overlay_gradient_mode is not None:
            overlay["mode"] = args.overlay_gradient_mode
        if args.overlay_gradient_direction is not None:
            overlay["direction"] = args.overlay_gradient_direction
        if args.overlay_gradient_page is not None:
            overlay["pages"] = sorted(set(args.overlay_gradient_page))
    if args.prohibited_color is not None:
        visual["prohibited_colors"] = args.prohibited_color
    if args.prohibited_label is not None:
        visual["prohibited_labels"] = args.prohibited_label
    after = canonical_hash(visual)
    invalidated = 0
    if before != after:
        invalidate_preview(data[CONTROL_FILE], "visual-lock-changed")
        demand_mode = data["demand-lock.json"].get("background", {}).get("mode")
        if demand_mode == "fused-environment":
            invalidated = invalidate_backgrounds(data, lambda row: True, "visual-lock-changed")
        set_workflow_state(
            data,
            "planned" if framework_ready(data) else "frameworking",
            "visual-lock-updated",
            allow_regression=True,
        )
    refresh_control_hashes(data)
    save_project(project_dir, data)
    print("VISUAL_LOCK_UPDATED")
    print("backgrounds_invalidated: %d" % invalidated)
    return 0


def command_set_product(args):
    try:
        project_dir, data = load_project(args.project_dir)
        identities = parse_key_values(args.identity)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    reference_rows = []
    for reference in args.reference:
        try:
            row = register_asset_internal(
                project_dir,
                data,
                reference,
                "product-reference",
                True,
                args.product_id,
                args.version,
                args.stage,
                None,
            )
        except ValueError as exc:
            print("ERROR: %s" % exc, file=sys.stderr)
            return 2
        row["product_id"] = args.product_id
        row["product_version"] = args.version
        row["authoritative"] = True
        reference_rows.append(row)
    if not reference_rows:
        print("ERROR: at least one --reference is required", file=sys.stderr)
        return 2
    fingerprint_payload = {
        "product_id": args.product_id,
        "product_version": args.version,
        "reference_hashes": sorted(row["sha256"] for row in reference_rows),
        "identity_constraints": identities,
    }
    new_fingerprint = canonical_hash(fingerprint_payload)
    visual = data["visual-lock.json"]
    product = visual.setdefault("product", {})
    old = {
        "product_id": product.get("product_id", ""),
        "product_version": product.get("product_version", ""),
        "product_fingerprint": product.get("product_fingerprint", ""),
    }
    changed = bool(old["product_fingerprint"] and old["product_fingerprint"] != new_fingerprint)
    active_reference_ids = {row["asset_id"] for row in reference_rows}
    for row in data["asset-manifest.json"].get("assets") or []:
        if (
            row.get("role") == "product-reference"
            and row.get("product_id") == args.product_id
            and row.get("asset_id") not in active_reference_ids
            and row.get("status", "active") == "active"
        ):
            row["authoritative"] = False
            row["status"] = "superseded"
            row["invalidation_reason"] = "replaced-by-product-fingerprint"
            row["invalidated_at"] = now_iso()
    product.update(
        {
            "product_id": args.product_id,
            "product_version": args.version,
            "product_reference_asset_ids": [row["asset_id"] for row in reference_rows],
            "product_fingerprint": new_fingerprint,
            "identity_constraints": identities,
            "identity_status": args.identity_status,
        }
    )
    invalidated = 0
    if changed:
        invalidated = invalidate_backgrounds(
            data,
            lambda row: row.get("product_id") == old["product_id"] or not row.get("product_id"),
            "product-reference-fingerprint-changed",
        )
        update_preview_requirement(data, force=True)
        invalidate_framework(data, "product-reference-fingerprint-changed")
        data[CONTROL_FILE].setdefault("invalidation_history", []).append(
            {
                "time": now_iso(),
                "type": "product-change",
                "old": old,
                "new": active_product(visual),
                "backgrounds_invalidated": invalidated,
            }
        )
    if framework_ready(data):
        set_workflow_state(data, "inventoried", "product-reference-locked")
    else:
        set_workflow_state(data, "frameworking", "product-reference-locked")
    refresh_control_hashes(data)
    save_project(project_dir, data)
    print("product_fingerprint: %s" % new_fingerprint)
    print("product_changed: %s" % str(changed).lower())
    print("backgrounds_invalidated: %d" % invalidated)
    return 0


def command_set_framework(args):
    try:
        project_dir, data = load_project(args.project_dir)
        source = read_json(args.file)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    if not isinstance(source, dict):
        print("ERROR: framework source must be a JSON object", file=sys.stderr)
        return 2
    demand = data["demand-lock.json"]
    expected_page_count = demand.get("page_count") or 0
    if expected_page_count < 1:
        print("ERROR: lock demand page_count before importing the framework", file=sys.stderr)
        return 2
    candidate = initial_framework(demand)
    for key in ("communication_job", "narrative_arc", "pages"):
        candidate[key] = copy.deepcopy(source.get(key, candidate[key]))
    old = data[FRAMEWORK_FILE]
    if old.get("schema_version", 1) == 1 and isinstance(candidate["pages"], list) and not any(
        isinstance(row, dict) and "use_scene_background" in row for row in (candidate["pages"] or [])
    ):
        candidate["schema_version"] = 1
    errors = validate_framework_rows(candidate, expected_page_count, demand.get("background") or {})
    if errors:
        for item in errors:
            print("ERROR: %s" % item, file=sys.stderr)
        return 2

    old_status = old.get("status")
    candidate["page_approvals"] = copy.deepcopy(old.get("page_approvals") or [])
    structural_pages = changed_framework_pages(
        old, candidate, ("title", "page_task", "visual_direction", "use_scene_background")
    )
    content_pages = changed_framework_pages(
        old, candidate, ("subtitle", "narration", "core_content")
    )
    structural_changed = framework_structural_hash(old) != framework_structural_hash(candidate)
    content_changed = framework_content_hash(old) != framework_content_hash(candidate)
    invalidated_backgrounds = 0
    if old_status in {"approved", "legacy-exempt"} and structural_changed:
        invalidate_preview(data[CONTROL_FILE], "deck-framework-structure-changed")
        affected = set(structural_pages)
        invalidated_backgrounds = invalidate_backgrounds(
            data,
            lambda row: row.get("page") in affected,
            "deck-framework-structure-changed",
        )

    candidate["required"] = True
    candidate["status"] = "awaiting-approval"
    candidate["approved_at"] = ""
    candidate["approval_note"] = ""
    candidate["approval_fingerprints"] = {}
    if old_status == "approved" and not structural_changed and content_changed:
        candidate["pending_page_reviews"] = content_pages
        candidate["invalidation_reasons"] = ["framework-content-updated"]
    else:
        candidate["pending_page_reviews"] = [
            row["page"] for row in candidate.get("pages") or []
        ]
        candidate["invalidation_reasons"] = (
            ["framework-structure-updated"] if structural_changed else []
        )
    data[FRAMEWORK_FILE] = candidate
    set_workflow_state(
        data,
        "awaiting-framework-approval",
        "deck-framework-imported",
        allow_regression=True,
    )
    refresh_control_hashes(data)
    save_project(project_dir, data)
    print("framework_status: awaiting-approval")
    print("structural_changed: %s" % str(structural_changed).lower())
    print("content_changed: %s" % str(content_changed).lower())
    print("pending_pages: %s" % ",".join(str(p) for p in candidate["pending_page_reviews"]))
    print("backgrounds_invalidated: %d" % invalidated_backgrounds)
    return 0


def command_framework(args):
    try:
        project_dir, data = load_project(args.project_dir)
        pages = parse_pages(args.pages)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    framework = data[FRAMEWORK_FILE]
    if args.note is not None:
        framework["approval_note"] = args.note
    if args.status == "approved":
        expected_page_count = data["demand-lock.json"].get("page_count") or 0
        errors = validate_framework_rows(framework, expected_page_count, data["demand-lock.json"].get("background") or {})
        if errors:
            for item in errors:
                print("ERROR: %s" % item, file=sys.stderr)
            return 2
        product = active_product(data["visual-lock.json"])
        if not product.get("product_fingerprint"):
            print("ERROR: approve the product identity before the framework", file=sys.stderr)
            return 2
        if (data["visual-lock.json"].get("product") or {}).get("identity_status") != "approved":
            print("ERROR: product identity_status must be approved before the framework", file=sys.stderr)
            return 2
        all_pages = [row["page"] for row in framework.get("pages") or []]
        if pages is not None and any(page not in all_pages for page in pages):
            print("ERROR: approval pages must exist in the framework", file=sys.stderr)
            return 2
        pending = set(framework.get("pending_page_reviews") or all_pages)
        approved_now = set(all_pages if pages is None else pages)
        pending -= approved_now
        framework.setdefault("page_approvals", []).append(
            {
                "time": now_iso(),
                "pages": sorted(approved_now),
                "note": args.note or "",
            }
        )
        framework["pending_page_reviews"] = sorted(pending)
        if pending:
            framework["status"] = "awaiting-approval"
            framework["approved_at"] = ""
            framework["approval_fingerprints"] = {}
            set_workflow_state(
                data,
                "awaiting-framework-approval",
                "framework-pages-partially-approved",
                allow_regression=True,
            )
        else:
            framework["status"] = "approved"
            framework["approved_at"] = now_iso()
            framework["invalidation_reasons"] = []
            framework["approval_fingerprints"] = {
                "framework_content_sha256": framework_content_hash(framework),
                "framework_structural_sha256": framework_structural_hash(framework),
                "framework_demand_sha256": framework_demand_hash(
                    data["demand-lock.json"]
                ),
                "product_fingerprint": product["product_fingerprint"],
            }
            set_workflow_state(data, "planned", "framework-approved")
    elif args.status == "awaiting-approval":
        framework["status"] = "awaiting-approval"
        framework["approved_at"] = ""
        if not framework.get("pending_page_reviews"):
            framework["pending_page_reviews"] = [
                row.get("page") for row in framework.get("pages") or [] if row.get("page")
            ]
        set_workflow_state(
            data,
            "awaiting-framework-approval",
            "framework-awaiting-user-approval",
            allow_regression=True,
        )
    elif args.status == "rejected":
        framework["status"] = "rejected"
        framework["approved_at"] = ""
        framework["approval_fingerprints"] = {}
        set_workflow_state(
            data, "frameworking", "framework-rejected", allow_regression=True
        )
    elif args.status == "invalidated":
        invalidate_framework(data, args.note or "manual-framework-invalidation")
    refresh_control_hashes(data)
    save_project(project_dir, data)
    print("framework_status: %s" % framework.get("status"))
    print(
        "pending_pages: %s"
        % ",".join(str(page) for page in framework.get("pending_page_reviews") or [])
    )
    return 0


def command_register_background(args):
    try:
        project_dir, data = load_project(args.project_dir)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    if not framework_ready(data):
        framework = data[FRAMEWORK_FILE]
        print(
            "ERROR: background registration is blocked until the deck framework is approved "
            "(status=%s, pending_pages=%s)"
            % (
                framework.get("status", "missing"),
                ",".join(
                    str(page) for page in framework.get("pending_page_reviews") or []
                ),
            ),
            file=sys.stderr,
        )
        return 2
    file_path = Path(args.file).resolve()
    if not file_path.exists() or not file_path.is_file():
        print("ERROR: background file not found: %s" % file_path, file=sys.stderr)
        return 2
    visual = data["visual-lock.json"]
    product = active_product(visual)
    background_mode = (data["demand-lock.json"].get("background") or {}).get("mode")
    if background_mode == "fused-environment" and not product.get("product_fingerprint"):
        print(
            "ERROR: fused-environment background registration requires an active product fingerprint",
            file=sys.stderr,
        )
        return 2
    if args.product_id:
        product["product_id"] = args.product_id
    if args.product_version:
        product["product_version"] = args.product_version
    backgrounds = data["background-manifest.json"].setdefault("backgrounds", [])
    preview = data[CONTROL_FILE].get("preview_gate") or {}
    active_before = [row for row in backgrounds if row.get("status", "active") == "active"]
    preview_limit = min(3, data["demand-lock.json"].get("page_count") or 0)
    if preview_required(data) and preview.get("status") != "approved" and len(active_before) >= preview_limit:
        print(
            "ERROR: bulk background registration is blocked until the three-slide preview is approved",
            file=sys.stderr,
        )
        return 2
    background_id = args.background_id or "bg-p%03d-%s" % (args.page, sha256_file(file_path)[:10])
    if any(row.get("background_id") == background_id for row in backgrounds):
        print("ERROR: background_id already exists: %s" % background_id, file=sys.stderr)
        return 2
    if any(row.get("page") == args.page and row.get("status", "active") == "active" for row in backgrounds):
        print("ERROR: page %d already has an active background" % args.page, file=sys.stderr)
        return 2
    image_fingerprint = {}
    if pillow_available():
        try:
            image_fingerprint = fingerprint_image(file_path)
        except Exception:
            image_fingerprint = {}
    row = {
        "background_id": background_id,
        "page": args.page,
        "page_purpose": args.purpose or "",
        "file": portable_path(project_dir, file_path),
        "scene": args.scene or "",
        "task_stage": args.task_stage or "",
        "composition": args.composition or "",
        "text_safe_area": args.safe_area or "",
        "product_id": product["product_id"],
        "product_version": product["product_version"],
        "product_fingerprint": product["product_fingerprint"],
        "visual_lock_sha256": canonical_hash(visual),
        "sha256": sha256_file(file_path),
        "image_fingerprint": image_fingerprint,
        "status": "active",
        "product_consistency_status": args.product_consistency_status,
        "uniqueness_status": args.uniqueness_status,
        "registered_at": now_iso(),
        "invalidated_at": "",
        "invalidation_reasons": [],
    }
    backgrounds.append(row)
    if preview_required(data) and preview.get("status") != "approved":
        set_workflow_state(data, "previewing", "preview-background-registered")
    else:
        set_workflow_state(data, "producing", "production-background-registered")
    refresh_control_hashes(data)
    save_project(project_dir, data)
    print(json.dumps(row, ensure_ascii=False, indent=2))
    return 0


def preview_evidence(project_dir, data, preview, check_backgrounds=True):
    demand = data["demand-lock.json"]
    page_count = demand.get("page_count") or 0
    expected = min(3, page_count)
    pages = preview.get("preview_pages") or []
    images = preview.get("preview_images") or []
    if not expected or len(pages) != expected or len(set(pages)) != expected:
        raise ValueError("preview requires %d distinct project pages" % expected)
    if any(type(page) is not int or not 1 <= page <= page_count for page in pages):
        raise ValueError("preview page is outside the approved framework")
    if len(images) != expected or not preview.get("preview_deck"):
        raise ValueError("preview requires a PPTX and one rendered image per sample page")
    deck = resolve_path(project_dir, preview["preview_deck"])
    if deck.suffix.lower() != ".pptx" or not deck.is_file():
        raise ValueError("preview deck must be an existing PPTX: %s" % deck)
    deck_hash = sha256_file(deck)
    errors, _, details = run_pptx_checks(
        project_dir, deck, demand, data["background-manifest.json"],
        visual=data["visual-lock.json"], page_order=pages, check_editability=True,
        map_backgrounds=check_backgrounds, framework=data[FRAMEWORK_FILE],
    )
    if errors:
        raise ValueError("invalid preview PPTX: " + "; ".join(errors))
    images = [resolve_path(project_dir, path) for path in images]
    image_hashes = validate_page_images(images, *details["slide_size_emu"], require_distinct_content=True)
    if (demand.get("background") or {}).get("layout") == FULL_BLEED_SCENE:
        validate_slide_review(
            project_dir, project_dir / "reports" / "preview-slide-review.json",
            deck_hash, expected, details["slide_size_emu"], [],
            full_bleed=True, page_order=pages, expected_images=images,
        )
    if deck_hash != sha256_file(deck):
        raise ValueError("preview PPTX changed during verification")
    return deck_hash, image_hashes


def command_preview(args):
    try:
        project_dir, data = load_project(args.project_dir)
        raw_pages = parse_csv(args.pages)
        pages = None if raw_pages is None else [int(page) for page in raw_pages]
        images = parse_csv(args.images)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    if args.status in {"building", "awaiting-approval", "approved"} and not framework_ready(data):
        print(
            "ERROR: preview production is blocked until the deck framework is approved",
            file=sys.stderr,
        )
        return 2
    preview = data[CONTROL_FILE].setdefault("preview_gate", {})
    preview["status"] = args.status
    if pages is not None:
        preview["preview_pages"] = pages
    if args.deck is not None:
        preview["preview_deck"] = portable_path(project_dir, args.deck)
    if images is not None:
        preview["preview_images"] = [portable_path(project_dir, item) for item in images]
    if args.note is not None:
        preview["approval_note"] = args.note
    if args.status == "approved":
        if not (args.note or "").strip():
            print("ERROR: record explicit user approval for this preview with --note", file=sys.stderr)
            return 2
        try:
            errors = framework_approval_errors(data)
            if errors:
                raise ValueError("; ".join(errors))
            deck_hash, image_hashes = preview_evidence(project_dir, data, preview)
        except (ValueError, OSError) as exc:
            print("ERROR: %s" % exc, file=sys.stderr)
            return 2
        preview["approved_at"] = now_iso()
        preview["invalidation_reasons"] = []
        hashes = current_lock_hashes(data)
        product = active_product(data["visual-lock.json"])
        preview["approval_fingerprints"] = {
            "demand_lock_sha256": hashes["demand-lock.json"],
            "visual_lock_sha256": hashes["visual-lock.json"],
            "product_fingerprint": product["product_fingerprint"],
            "framework_structural_sha256": framework_structural_hash(
                data[FRAMEWORK_FILE]
            ),
            "preview_pages": preview["preview_pages"].copy(),
            "preview_deck_sha256": deck_hash,
            "preview_image_sha256": image_hashes,
        }
        set_workflow_state(data, "producing", "preview-approved")
    elif args.status == "building":
        set_workflow_state(data, "previewing", "preview-building")
    elif args.status == "awaiting-approval":
        if (data["demand-lock.json"].get("background") or {}).get("layout") == FULL_BLEED_SCENE:
            try:
                preview_evidence(project_dir, data, preview)
            except (ValueError, OSError) as exc:
                print("ERROR: %s" % exc, file=sys.stderr)
                return 2
        set_workflow_state(data, "awaiting-approval", "preview-awaiting-user-approval")
    elif args.status == "rejected":
        set_workflow_state(data, "previewing", "preview-rejected", allow_regression=True)
    elif args.status == "invalidated":
        preview["approved_at"] = ""
        if args.note:
            preview.setdefault("invalidation_reasons", []).append(args.note)
        set_workflow_state(data, "planned", "preview-invalidated", allow_regression=True)
    refresh_control_hashes(data)
    save_project(project_dir, data)
    print("preview_status: %s" % args.status)
    return 0


def validate_project(project_dir, data, verify_files=False, final_phase=False):
    errors = []
    warnings = []
    demand = data["demand-lock.json"]
    assets = data["asset-manifest.json"]
    visual = data["visual-lock.json"]
    background_manifest = data["background-manifest.json"]
    framework = data[FRAMEWORK_FILE]
    control = data[CONTROL_FILE]

    if demand.get("production_profile") not in VALID_PROFILES:
        errors.append("invalid production_profile")
    background = demand.get("background") or {}
    if background.get("mode") not in VALID_BACKGROUND_MODES:
        errors.append("invalid background.mode")
    if background.get("uniqueness") not in VALID_BACKGROUND_UNIQUENESS:
        errors.append("invalid background.uniqueness")
    page_count = demand.get("page_count")
    if page_count and (not isinstance(page_count, int) or page_count < 1):
        errors.append("page_count must be a positive integer or 0")
    image_only_pages = demand.get("image_only_pages", [])
    if not isinstance(image_only_pages, list) or any(
        type(page) is not int or not 1 <= page <= (page_count or 0) for page in image_only_pages
    ):
        errors.append("image_only_pages must contain valid project page numbers")
    errors.extend(background_layout_errors(background, image_only_pages))
    if visual.get("domain_pack") not in VALID_DOMAIN_PACKS:
        errors.append("invalid visual domain_pack")
    overlay = (visual.get("image_treatment") or {}).get("overlay_gradient") or {}
    overlay_mode = overlay.get("mode", "none")
    if overlay_mode not in {"none", "single-native-linear-to-transparent"}:
        errors.append("invalid image_treatment.overlay_gradient.mode")
    if overlay_mode != "none":
        if overlay.get("direction") not in {
            "left-to-right", "right-to-left", "top-to-bottom", "bottom-to-top"
        }:
            errors.append("invalid image_treatment.overlay_gradient.direction")
        overlay_pages = overlay.get("pages") or []
        if not overlay_pages:
            errors.append("overlay_gradient.pages must declare at least one page")
        elif any(not isinstance(page, int) or page < 1 for page in overlay_pages):
            errors.append("overlay_gradient.pages must contain positive integers")
        elif page_count and any(page > page_count for page in overlay_pages):
            errors.append("overlay_gradient.pages contains a page beyond page_count")
        if overlay.get("terminal_opacity", 0) != 0:
            errors.append("overlay_gradient.terminal_opacity must be 0")
        if overlay.get("full_slide_edge_hold") is not True:
            errors.append("overlay_gradient.full_slide_edge_hold must be true")
        if overlay.get("segmented_masks_forbidden") is not True:
            errors.append("overlay_gradient.segmented_masks_forbidden must be true")
    workflow = control.get("workflow") or {}
    if workflow.get("state") not in VALID_STATES:
        errors.append("invalid workflow.state")

    framework_status = framework.get("status")
    if framework_status not in VALID_FRAMEWORK_STATUSES:
        errors.append("invalid framework status")
    framework_errors = validate_framework_rows(framework, page_count or 0, background)
    if framework_status != "legacy-exempt":
        if final_phase or framework_status in {"awaiting-approval", "approved"}:
            errors.extend(framework_errors)
        else:
            warnings.extend(framework_errors)
    if framework.get("required", True) and final_phase and not framework_ready(data):
        errors.append(
            "required deck framework is not fully approved: %s" % framework_status
        )
    errors.extend(framework_approval_errors(data))

    asset_ids = {}
    for row in assets.get("assets") or []:
        asset_id = row.get("asset_id")
        if not asset_id:
            errors.append("asset missing asset_id")
        elif asset_id in asset_ids:
            errors.append("duplicate asset_id: %s" % asset_id)
        asset_ids[asset_id] = row
        if not row.get("sha256"):
            errors.append("asset %s missing SHA-256" % asset_id)
        if verify_files and row.get("status", "active") == "active":
            path = resolve_path(project_dir, row.get("path", ""))
            if not path.is_file():
                errors.append("asset %s missing file: %s" % (asset_id, path))
            elif row.get("sha256") != sha256_file(path):
                errors.append("asset %s SHA-256 changed" % asset_id)

    product = visual.get("product") or {}
    for asset_id in product.get("product_reference_asset_ids") or []:
        row = asset_ids.get(asset_id)
        if row is None:
            errors.append("product reference asset not registered: %s" % asset_id)
        elif (
            row.get("status", "active") != "active"
            or not row.get("authoritative")
            or row.get("role") != "product-reference"
            or row.get("product_id") != product.get("product_id")
            or row.get("product_version") != product.get("product_version")
        ):
            errors.append("product reference is not active and authoritative for this version: %s" % asset_id)
    if final_phase and (not product.get("product_fingerprint") or not product.get("product_reference_asset_ids")):
        errors.append("active product fingerprint or reference set is missing")
    if final_phase and product.get("identity_status") != "approved":
        errors.append("product identity_status must be approved")

    background_ids = set()
    active_pages = set()
    active_product_state = active_product(visual)
    for row in background_manifest.get("backgrounds") or []:
        background_id = row.get("background_id")
        if not background_id:
            errors.append("background missing background_id")
            continue
        if background_id in background_ids:
            errors.append("duplicate background_id: %s" % background_id)
        background_ids.add(background_id)
        if row.get("status", "active") != "active":
            continue
        page = row.get("page")
        if not isinstance(page, int) or page < 1:
            errors.append("background %s has invalid page" % background_id)
        elif page in active_pages:
            errors.append("multiple active backgrounds for page %d" % page)
        active_pages.add(page)
        if background.get("mode") == "fused-environment":
            if row.get("product_fingerprint") != active_product_state["product_fingerprint"]:
                errors.append("background %s uses a stale product fingerprint" % background_id)
            if final_phase and row.get("product_consistency_status") != "passed":
                errors.append("background %s product consistency is not passed" % background_id)
        if final_phase and background.get("uniqueness") == "unique_each_page":
            if row.get("uniqueness_status") != "passed":
                errors.append("background %s uniqueness status is not passed" % background_id)
        if verify_files:
            path = resolve_path(project_dir, row.get("file", ""))
            if not path.is_file():
                errors.append("background %s missing file: %s" % (background_id, path))
            elif row.get("sha256") != sha256_file(path):
                errors.append("background %s SHA-256 changed" % background_id)

    preview = control.get("preview_gate") or {}
    status = preview.get("status")
    if status not in VALID_PREVIEW_STATUSES:
        errors.append("invalid preview status")
    if preview_required(data) and final_phase and status != "approved":
        errors.append("required preview is not approved: %s" % status)
    if status == "approved":
        fingerprints = preview.get("approval_fingerprints") or {}
        current = current_lock_hashes(data)
        if fingerprints.get("demand_lock_sha256") != current["demand-lock.json"]:
            errors.append("approved preview demand fingerprint is stale")
        if fingerprints.get("visual_lock_sha256") != current["visual-lock.json"]:
            errors.append("approved preview visual fingerprint is stale")
        if fingerprints.get("product_fingerprint") != active_product_state["product_fingerprint"]:
            errors.append("approved preview product fingerprint is stale")
        if (
            framework_status != "legacy-exempt"
            and fingerprints.get("framework_structural_sha256")
            != framework_structural_hash(framework)
        ):
            errors.append("approved preview framework structure fingerprint is stale")
        if fingerprints.get("preview_pages", preview.get("preview_pages")) != preview.get("preview_pages"):
            errors.append("approved preview page order changed")
        if verify_files:
            try:
                deck_hash, image_hashes = preview_evidence(project_dir, data, preview, check_backgrounds=False)
            except (ValueError, OSError) as exc:
                errors.append(str(exc))
            else:
                if fingerprints.get("preview_deck_sha256") != deck_hash:
                    errors.append("approved preview deck SHA-256 changed")
                if fingerprints.get("preview_image_sha256") != image_hashes:
                    errors.append("approved preview image SHA-256 changed")

    saved_hashes = control.get("lock_hashes") or {}
    current_hashes = current_lock_hashes(data)
    for name, value in current_hashes.items():
        if (
            name == FRAMEWORK_FILE
            and framework_status == "legacy-exempt"
            and name not in saved_hashes
        ):
            continue
        if saved_hashes.get(name) != value:
            warnings.append("stored lock hash is stale: %s" % name)

    return errors, warnings


def validate_slide_review(project_dir, review_path, pptx_sha256, page_count, canvas, image_only_pages,
                          *, full_bleed=False, page_order=None, expected_images=None):
    review_hash = sha256_file(review_path)
    review = read_json(review_path)
    if not isinstance(review, dict) or review.get("pptx_sha256") != pptx_sha256:
        raise ValueError("slide review is not bound to this PPTX SHA-256")
    if not isinstance(review.get("renderer"), str) or not review["renderer"].strip():
        raise ValueError("slide review must identify the renderer")
    pages = review.get("pages")
    if not isinstance(pages, list) or len(pages) != page_count:
        raise ValueError("slide review requires one ordered entry for every PPTX page")
    paths = []
    for page, row in zip(page_order if page_order is not None else range(1, page_count + 1), pages):
        if not isinstance(row, dict) or type(row.get("page")) is not int or row["page"] != page:
            raise ValueError("slide review page entries must match the PPTX order")
        if row.get("visual_status") != "passed":
            raise ValueError("slide %d has no passed visual review" % page)
        expected_status = "image-only-approved" if page in image_only_pages else "passed"
        if row.get("editable_status") != expected_status:
            raise ValueError("slide %d has no required editability review" % page)
        if full_bleed:
            for field in ("full_bleed_scene_status", "gradient_status"):
                if row.get(field) != "passed":
                    raise ValueError("slide %d has no passed %s review" % (page, field))
            observation = row.get("scene_observation")
            if not isinstance(observation, str) or not observation.strip():
                raise ValueError("slide %d is missing its rendered scene observation" % page)
        if not isinstance(row.get("image"), str) or not row["image"].strip():
            raise ValueError("slide %d is missing its rendered image" % page)
        paths.append(resolve_path(project_dir, row["image"]))
    if expected_images is not None and paths != expected_images:
        raise ValueError("slide review renders differ from the proposed preview renders")
    hashes = validate_page_images(paths, *canvas, require_distinct_content=full_bleed)
    if hashes != [row.get("sha256") for row in pages]:
        raise ValueError("one or more reviewed page images changed")
    if review_hash != sha256_file(review_path):
        raise ValueError("slide review changed during verification")
    return review_hash


def command_deliver(args):
    try:
        project_dir, data = load_project(args.project_dir)
        deck = Path(args.pptx).resolve()
        control = data[CONTROL_FILE]
        qa = control.get("qa") or {}
        if (
            qa.get("status") != "passed" or qa.get("phase") != "final"
            or qa.get("pptx") != portable_path(project_dir, deck)
            or qa.get("lock_hashes") != current_lock_hashes(data)
            or qa.get("preview_gate") != (control.get("preview_gate") or {})
            or qa.get("pptx_sha256") != sha256_file(deck)
        ):
            raise ValueError("run passing final QA on this exact deck and current project before delivery")
        errors, _ = validate_project(project_dir, data, verify_files=True, final_phase=True)
        if errors:
            raise ValueError("project validation failed: " + "; ".join(errors))
        review_path = resolve_path(project_dir, qa["slide_review"])
        if validate_slide_review(
            project_dir, review_path, qa["pptx_sha256"], qa["slide_count"],
            qa["canvas_emu"], data["demand-lock.json"].get("image_only_pages") or [],
            full_bleed=(data["demand-lock.json"].get("background") or {}).get("layout") == FULL_BLEED_SCENE,
        ) != qa["slide_review_sha256"]:
            raise ValueError("slide review changed after final QA")
        if qa["pptx_sha256"] != sha256_file(deck):
            raise ValueError("PPTX changed during delivery verification")
    except (ValueError, OSError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2

    project = control.setdefault("project", {})
    project["latest_deck"] = qa["pptx"]
    project["latest_deck_sha256"] = qa["pptx_sha256"]
    set_workflow_state(data, "delivered", "delivery-recorded")
    control["updated_at"] = now_iso()
    write_json(project_path(project_dir, CONTROL_FILE), control)
    print("DELIVERED: %s" % deck)
    return 0


def command_validate(args):
    try:
        project_dir, data = load_project(args.project_dir)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    errors, warnings = validate_project(
        project_dir, data, verify_files=args.verify_files, final_phase=args.final
    )
    print("PASS" if not errors else "FAIL")
    for item in errors:
        print("ERROR: %s" % item)
    for item in warnings:
        print("WARN: %s" % item)
    return 1 if errors else 0


def command_status(args):
    try:
        project_dir, data = load_project(args.project_dir)
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    control = data[CONTROL_FILE]
    framework = data[FRAMEWORK_FILE]
    product = active_product(data["visual-lock.json"])
    backgrounds = data["background-manifest.json"].get("backgrounds") or []
    active_backgrounds = [row for row in backgrounds if row.get("status", "active") == "active"]
    invalid_backgrounds = [row for row in backgrounds if row.get("status") == "invalid"]
    print("project: %s" % control.get("project", {}).get("name", ""))
    print("state: %s" % control.get("workflow", {}).get("state", ""))
    print("product_id: %s" % product["product_id"])
    print("product_version: %s" % product["product_version"])
    print("product_fingerprint: %s" % product["product_fingerprint"])
    print("framework_status: %s" % framework.get("status", ""))
    print(
        "framework_pending_pages: %s"
        % ",".join(str(page) for page in framework.get("pending_page_reviews") or [])
    )
    print("preview_status: %s" % control.get("preview_gate", {}).get("status", ""))
    print("active_backgrounds: %d" % len(active_backgrounds))
    print("invalid_backgrounds: %d" % len(invalid_backgrounds))
    print("qa_status: %s" % control.get("qa", {}).get("status", ""))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Control Product PPT projects")
    subparsers = parser.add_subparsers(dest="command")

    init_parser = subparsers.add_parser("init")
    init_parser.add_argument("project_dir")
    init_parser.add_argument("--name")
    init_parser.add_argument("--product-name")
    init_parser.add_argument("--category", choices=sorted(VALID_DOMAIN_PACKS), default="generic")
    init_parser.add_argument("--deliverable")
    init_parser.add_argument("--audience")
    init_parser.add_argument("--language", default="zh-CN")
    init_parser.add_argument("--page-count", type=int, default=0)
    init_parser.add_argument("--canvas", default="16:9")
    init_parser.add_argument("--profile", choices=sorted(VALID_PROFILES), default="balanced")
    init_parser.add_argument("--execution-boundary", default="produce-files")
    init_parser.add_argument("--background-mode", choices=sorted(VALID_BACKGROUND_MODES), default="none")
    init_parser.add_argument("--background-scope", default="key-pages")
    init_parser.add_argument("--background-uniqueness", choices=sorted(VALID_BACKGROUND_UNIQUENESS), default="reuse-allowed")
    init_parser.add_argument("--require-preview", action="store_true")
    init_parser.add_argument("--force", action="store_true")
    init_parser.set_defaults(func=command_init)

    demand_parser = subparsers.add_parser("set-demand")
    demand_parser.add_argument("project_dir")
    demand_parser.add_argument("--product-name")
    demand_parser.add_argument("--category", choices=sorted(VALID_DOMAIN_PACKS))
    demand_parser.add_argument("--deliverable")
    demand_parser.add_argument("--audience")
    demand_parser.add_argument("--language")
    demand_parser.add_argument("--page-count", type=int)
    demand_parser.add_argument("--canvas")
    demand_parser.add_argument("--profile", choices=sorted(VALID_PROFILES))
    demand_parser.add_argument("--execution-boundary")
    demand_parser.add_argument("--background-mode", choices=sorted(VALID_BACKGROUND_MODES))
    demand_parser.add_argument("--background-scope")
    demand_parser.add_argument(
        "--background-layout", choices=("standard", FULL_BLEED_SCENE),
        help="full-bleed-scene locks every page to a use scene, native gradient, and editable text",
    )
    demand_parser.add_argument("--background-uniqueness", choices=sorted(VALID_BACKGROUND_UNIQUENESS))
    demand_parser.add_argument("--page-numbers", choices=("allowed", "forbidden", "unspecified"))
    demand_parser.add_argument("--prohibited-color", action="append")
    demand_parser.add_argument("--prohibited-text", action="append")
    demand_parser.add_argument("--prohibited-label", action="append")
    demand_parser.add_argument("--require-preview", action="store_true")
    image_only_args = demand_parser.add_mutually_exclusive_group()
    image_only_args.add_argument("--image-only-page", type=int, action="append")
    image_only_args.add_argument("--clear-image-only-pages", dest="image_only_page", action="store_const", const=[])
    demand_parser.set_defaults(func=command_set_demand)

    visual_parser = subparsers.add_parser("set-visual")
    visual_parser.add_argument("project_dir")
    visual_parser.add_argument("--primary-color")
    visual_parser.add_argument("--accent-color")
    visual_parser.add_argument("--font-family")
    visual_parser.add_argument("--page-numbers", choices=("allowed", "forbidden", "unspecified"))
    visual_parser.add_argument("--page-system")
    visual_parser.add_argument("--information-density")
    visual_parser.add_argument("--text-safe-area")
    visual_parser.add_argument(
        "--overlay-gradient-mode",
        choices=("none", "single-native-linear-to-transparent"),
    )
    visual_parser.add_argument(
        "--overlay-gradient-direction",
        choices=("left-to-right", "right-to-left", "top-to-bottom", "bottom-to-top"),
    )
    visual_parser.add_argument("--overlay-gradient-page", action="append", type=int)
    visual_parser.add_argument("--prohibited-color", action="append")
    visual_parser.add_argument("--prohibited-label", action="append")
    visual_parser.set_defaults(func=command_set_visual)

    asset_parser = subparsers.add_parser("register-asset")
    asset_parser.add_argument("project_dir")
    asset_parser.add_argument("file")
    asset_parser.add_argument("--role", required=True)
    asset_parser.add_argument("--asset-id")
    asset_parser.add_argument("--product-id")
    asset_parser.add_argument("--product-version")
    asset_parser.add_argument("--authoritative", action="store_true")
    asset_parser.add_argument("--stage", action="store_true")
    asset_parser.set_defaults(func=command_register_asset)

    product_parser = subparsers.add_parser("set-product")
    product_parser.add_argument("project_dir")
    product_parser.add_argument("--product-id", required=True)
    product_parser.add_argument("--version", required=True)
    product_parser.add_argument("--reference", action="append", required=True)
    product_parser.add_argument("--identity", action="append", default=[])
    product_parser.add_argument("--identity-status", choices=("pending", "approved", "rejected"), default="pending")
    product_parser.add_argument("--stage", action="store_true")
    product_parser.set_defaults(func=command_set_product)

    set_framework_parser = subparsers.add_parser("set-framework")
    set_framework_parser.add_argument("project_dir")
    set_framework_parser.add_argument("--file", required=True)
    set_framework_parser.set_defaults(func=command_set_framework)

    framework_parser = subparsers.add_parser("framework")
    framework_parser.add_argument("project_dir")
    framework_parser.add_argument(
        "--status",
        choices=("approved", "awaiting-approval", "rejected", "invalidated"),
        required=True,
    )
    framework_parser.add_argument("--pages")
    framework_parser.add_argument("--note")
    framework_parser.set_defaults(func=command_framework)

    background_parser = subparsers.add_parser("register-background")
    background_parser.add_argument("project_dir")
    background_parser.add_argument("file")
    background_parser.add_argument("--page", type=int, required=True)
    background_parser.add_argument("--background-id")
    background_parser.add_argument("--purpose")
    background_parser.add_argument("--scene")
    background_parser.add_argument("--task-stage")
    background_parser.add_argument("--composition")
    background_parser.add_argument("--safe-area")
    background_parser.add_argument("--product-id")
    background_parser.add_argument("--product-version")
    background_parser.add_argument("--product-consistency-status", choices=("pending", "passed", "failed"), default="pending")
    background_parser.add_argument("--uniqueness-status", choices=("pending", "passed", "failed"), default="pending")
    background_parser.set_defaults(func=command_register_background)

    preview_parser = subparsers.add_parser("preview")
    preview_parser.add_argument("project_dir")
    preview_parser.add_argument("--status", choices=sorted(VALID_PREVIEW_STATUSES), required=True)
    preview_parser.add_argument("--pages")
    preview_parser.add_argument("--deck")
    preview_parser.add_argument("--images")
    preview_parser.add_argument("--note")
    preview_parser.set_defaults(func=command_preview)

    deliver_parser = subparsers.add_parser("deliver")
    deliver_parser.add_argument("project_dir")
    deliver_parser.add_argument("--pptx", required=True)
    deliver_parser.set_defaults(func=command_deliver)

    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("project_dir")
    validate_parser.add_argument("--verify-files", action="store_true")
    validate_parser.add_argument("--final", action="store_true")
    validate_parser.set_defaults(func=command_validate)

    status_parser = subparsers.add_parser("status")
    status_parser.add_argument("project_dir")
    status_parser.set_defaults(func=command_status)
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
