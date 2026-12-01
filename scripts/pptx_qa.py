#!/usr/bin/env python3
"""PPTX package and page-to-background mapping checks."""

from __future__ import print_function

import posixpath
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from image_qa import (
    flat_edge_bands,
    fingerprint_image,
    fingerprint_image_bytes,
    perceptual_distance,
    pillow_available,
    resolve_file,
    sha256_bytes,
    sha256_file,
)


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
REL_NS = {"rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
FULL_BLEED_SCENE = "full-bleed-scene"


def _integer(node, name):
    if node is None:
        return 0
    try:
        return int(node.attrib.get(name, "0"))
    except (TypeError, ValueError):
        return 0


def _presentation_slides(zf, presentation):
    relationships, external = _relationship_map(zf, "ppt/presentation.xml")
    slide_ids = presentation.findall("./p:sldIdLst/p:sldId", NS)
    names = [relationships.get(node.get("{%s}id" % NS["r"]), "") for node in slide_ids]
    if not names or len(names) != len(set(names)) or any(not name for name in names):
        raise ValueError("presentation slide list has missing or duplicate relationships")
    return names, external


def _text(root):
    return " ".join((node.text or "") for node in root.findall(".//a:t", NS))


def _shape_bounds(shape, slide_width, slide_height):
    transform = shape.find("./p:spPr/a:xfrm", NS)
    if transform is None:
        return None
    offset = transform.find("a:off", NS)
    extent = transform.find("a:ext", NS)
    x_pos = _integer(offset, "x")
    y_pos = _integer(offset, "y")
    width = _integer(extent, "cx")
    height = _integer(extent, "cy")
    if width <= 0 or height <= 0:
        return None
    visible_width = max(0, min(slide_width, x_pos + width) - max(0, x_pos))
    visible_height = max(0, min(slide_height, y_pos + height) - max(0, y_pos))
    slide_area = float(slide_width * slide_height)
    return {
        "x": x_pos,
        "y": y_pos,
        "width": width,
        "height": height,
        "coverage": (visible_width * visible_height / slide_area) if slide_area else 0.0,
        "horizontal_span": visible_width / float(slide_width) if slide_width else 0.0,
        "vertical_span": visible_height / float(slide_height) if slide_height else 0.0,
    }


def _alpha_value(color_node):
    if color_node is None:
        return 100000
    alpha = color_node.find("a:alpha", NS)
    return _integer(alpha, "val") if alpha is not None else 100000


def _dark_srgb(color_node):
    if color_node is None or color_node.tag != "{%s}srgbClr" % NS["a"]:
        return False
    value = color_node.attrib.get("val", "")
    if not re.fullmatch(r"[0-9A-Fa-f]{6}", value):
        return False
    channels = [int(value[index:index + 2], 16) for index in (0, 2, 4)]
    return max(channels) <= 80


def _covers_canvas(bounds):
    return min(bounds["horizontal_span"], bounds["vertical_span"]) >= 0.995


def _overlay_shape_records(root, slide_width, slide_height, layer_order):
    gradients = []
    solid_masks = []
    panels = []
    for shape in root.findall(".//p:sp", NS):
        bounds = _shape_bounds(shape, slide_width, slide_height)
        if bounds is None:
            continue
        properties = shape.find("p:spPr", NS)
        if properties is None:
            continue
        gradient = properties.find("a:gradFill", NS)
        if gradient is not None:
            stops = []
            for stop in gradient.findall("./a:gsLst/a:gs", NS):
                color = next(iter(stop), None)
                # Keep color transforms such as tint, while comparing opacity separately.
                color_key = None if color is None else (
                    color.tag, tuple(sorted(color.attrib.items())),
                    tuple(ET.tostring(child) for child in color if child.tag != "{%s}alpha" % NS["a"]),
                )
                stops.append({"position": _integer(stop, "pos"), "alpha": _alpha_value(color), "color": color_key})
            gradients.append({
                "bounds": bounds, "stops": sorted(stops, key=lambda row: row["position"]),
                "linear": gradient.find("a:lin", NS) is not None,
                "order": layer_order.get(shape, -1),
            })
            continue
        solid = properties.find("a:solidFill", NS)
        if solid is None:
            continue
        color = next(iter(solid), None)
        alpha = _alpha_value(color)
        if _dark_srgb(color) and 0 < alpha < 100000:
            solid_masks.append({"bounds": bounds, "alpha": alpha})
        if alpha > 0 and bounds["coverage"] >= 0.12 and (
            bounds["coverage"] >= 0.25 or max(bounds["horizontal_span"], bounds["vertical_span"]) >= 0.85
        ):
            panels.append(layer_order.get(shape, -1))
    return gradients, solid_masks, panels


def _relationship_map(zf, slide_name):
    rel_name = posixpath.join(
        posixpath.dirname(slide_name),
        "_rels",
        posixpath.basename(slide_name) + ".rels",
    )
    if rel_name not in zf.namelist():
        return {}, []
    root = ET.fromstring(zf.read(rel_name))
    relationships = {}
    external = []
    for node in root.findall(".//rel:Relationship", REL_NS):
        rel_id = node.attrib.get("Id", "")
        target = node.attrib.get("Target", "")
        if (node.attrib.get("TargetMode") or "").casefold() == "external":
            external.append(target)
            continue
        normalized = posixpath.normpath(
            posixpath.join(posixpath.dirname(slide_name), target)
        ).lstrip("/")
        relationships[rel_id] = normalized
    return relationships, external


def _picture_records(root, slide_width, slide_height, relationships, layer_order):
    records = []
    for fill in root.findall("./p:cSld/p:bg/p:bgPr/a:blipFill", NS):
        blip = fill.find("a:blip", NS)
        if blip is None:
            continue
        rel_id = blip.get("{%s}embed" % NS["r"], "")
        records.append({
            "relationship_id": rel_id, "target": relationships.get(rel_id, ""), "coverage": 1.0,
            "full_canvas": fill.find("a:tile", NS) is None, "order": -1,
        })
    for picture in root.findall(".//p:pic", NS):
        blip = picture.find(".//a:blip", NS)
        rel_id = "" if blip is None else blip.get("{%s}embed" % NS["r"], "")
        bounds = _shape_bounds(picture, slide_width, slide_height)
        records.append({
            "relationship_id": rel_id, "target": relationships.get(rel_id, ""),
            "coverage": bounds["coverage"] if bounds else 0.0,
            "full_canvas": bool(bounds and _covers_canvas(bounds)),
            "order": layer_order[picture],
        })
    return records


def inspect_pptx(pptx_path, min_background_coverage=0.60):
    pptx_path = Path(pptx_path)
    with zipfile.ZipFile(str(pptx_path)) as zf:
        names = set(zf.namelist())
        presentation = ET.fromstring(zf.read("ppt/presentation.xml"))
        size = presentation.find(".//p:sldSz", NS)
        slide_width = _integer(size, "cx")
        slide_height = _integer(size, "cy")
        if slide_width <= 0 or slide_height <= 0:
            raise ValueError("presentation has no valid slide size")
        slide_names, external_links = _presentation_slides(zf, presentation)
        slides = []
        all_colors = set()
        slide_number_fields = 0
        media_cache = {}
        for page, slide_name in enumerate(slide_names, 1):
            root = ET.fromstring(zf.read(slide_name))
            if root.tag != "{%s}sld" % NS["p"]:
                raise ValueError("presentation slide relationship points to a non-slide part: %s" % slide_name)
            relationships, external = _relationship_map(zf, slide_name)
            external_links.extend(external)
            layer_order = {node: index for index, node in enumerate(root.iter())}
            pictures = _picture_records(root, slide_width, slide_height, relationships, layer_order)
            overlay_gradients, solid_overlay_masks, solid_panels = _overlay_shape_records(
                root, slide_width, slide_height, layer_order
            )
            text_orders = [
                layer_order[shape] for shape in root.findall(".//p:sp/p:txBody", NS)
                if _text(shape).strip()
            ]
            for record in pictures:
                target = record.get("target")
                if target and target in names and target not in media_cache:
                    data = zf.read(target)
                    media_cache[target] = {"data": data, "sha256": sha256_bytes(data)}
            for color in root.findall(".//a:srgbClr", NS):
                value = (color.attrib.get("val") or "").upper()
                if value:
                    all_colors.add(value)
            for placeholder in root.findall(".//p:ph", NS):
                if (placeholder.attrib.get("type") or "").casefold() == "sldnum":
                    slide_number_fields += 1
            for field in root.findall(".//a:fld", NS):
                if (field.attrib.get("type") or "").casefold() == "slidenum":
                    slide_number_fields += 1
            slides.append(
                {
                    "page": page,
                    "native_text": len(text_orders),
                    "native_text_orders": text_orders,
                    "solid_panels": solid_panels,
                    "native_tables": len(root.findall(".//p:graphicFrame//a:tbl", NS)),
                    "native_charts": sum(
                        graphic.get("uri", "").endswith(("/chart", "/chartex"))
                        for graphic in root.findall(".//p:graphicFrame//a:graphicData", NS)
                    ),
                    "text": _text(root),
                    "pictures": pictures,
                    "overlay_gradients": overlay_gradients,
                    "solid_overlay_masks": solid_overlay_masks,
                    "substantial_media": [
                        record for record in pictures if record.get("coverage", 0.0) >= min_background_coverage
                    ],
                }
            )
        return {
            "slide_width": slide_width,
            "slide_height": slide_height,
            "slides": slides,
            "colors": sorted(all_colors),
            "external_links": external_links,
            "slide_number_fields": slide_number_fields,
            "media": media_cache,
        }


def _run_overlay_gradient_checks(slides, visual):
    errors = []
    details = []
    rule = (visual.get("image_treatment") or {}).get("overlay_gradient") or {}
    if rule.get("mode", "none") == "none":
        return errors, details
    direction = rule.get("direction", "left-to-right")
    horizontal = direction in {"left-to-right", "right-to-left"}
    reverse = direction in {"right-to-left", "bottom-to-top"}
    slide_lookup = {slide["page"]: slide for slide in slides}
    for page in rule.get("pages") or []:
        slide = slide_lookup.get(page)
        if slide is None:
            errors.append("overlay-gradient page %s is missing from PPTX" % page)
            continue
        candidates = []
        for gradient in slide.get("overlay_gradients") or []:
            bounds = gradient["bounds"]
            cross_span = bounds["vertical_span"] if horizontal else bounds["horizontal_span"]
            fade_span = bounds["horizontal_span"] if horizontal else bounds["vertical_span"]
            if cross_span >= 0.90 and fade_span >= 0.95 and bounds["coverage"] >= 0.85:
                candidates.append(gradient)
        if not candidates:
            errors.append(
                "slide %s lacks a native full-slide linear overlay gradient" % page
            )
            masks = []
            for mask in slide.get("solid_overlay_masks") or []:
                bounds = mask["bounds"]
                cross_span = bounds["vertical_span"] if horizontal else bounds["horizontal_span"]
                if cross_span >= 0.90 and bounds["coverage"] >= 0.06:
                    masks.append(mask)
            if rule.get("segmented_masks_forbidden", True) and len(masks) >= 2:
                errors.append(
                    "slide %s uses %d large translucent solid masks instead of one continuous gradient"
                    % (page, len(masks))
                )
            details.append(
                {
                    "page": page,
                    "native_gradient_candidates": 0,
                    "segmented_mask_candidates": len(masks),
                    "passed": False,
                }
            )
            continue
        valid = None
        reasons = []
        for gradient in candidates:
            stops = gradient.get("stops") or []
            if len(stops) < 4:
                reasons.append("fewer than four gradient stops")
                continue
            terminal = stops[0] if reverse else stops[-1]
            start = stops[-1] if reverse else stops[0]
            transparent_positions = [row["position"] for row in stops if row["alpha"] == 0]
            if terminal["alpha"] != 0:
                reasons.append("terminal gradient stop is not fully transparent")
                continue
            if start["alpha"] <= 0:
                reasons.append("text-side gradient stop is already transparent")
                continue
            if not transparent_positions or not any(0 < pos < 100000 for pos in transparent_positions):
                reasons.append("no early transparent-arrival stop before the slide edge")
                continue
            valid = gradient
            break
        if valid is None:
            errors.append(
                "slide %s overlay gradient is invalid: %s"
                % (page, "; ".join(sorted(set(reasons))) or "unknown gradient structure")
            )
        masks = []
        for mask in slide.get("solid_overlay_masks") or []:
            bounds = mask["bounds"]
            cross_span = bounds["vertical_span"] if horizontal else bounds["horizontal_span"]
            if cross_span >= 0.90 and bounds["coverage"] >= 0.06:
                masks.append(mask)
        if rule.get("segmented_masks_forbidden", True) and len(masks) >= 2:
            errors.append(
                "slide %s uses %d large translucent solid masks instead of one continuous gradient"
                % (page, len(masks))
            )
        details.append(
            {
                "page": page,
                "native_gradient_candidates": len(candidates),
                "segmented_mask_candidates": len(masks),
                "passed": valid is not None and len(masks) < 2,
            }
        )
    return errors, details


def _single_color_fade(gradient):
    stops = gradient["stops"]
    if not gradient["linear"] or len(stops) < 4:
        return False
    colors = [stop["color"] for stop in stops]
    if not colors[0] or any(color != colors[0] for color in colors[1:]):
        return False
    if stops[0]["alpha"] == 0:
        stops = list(reversed(stops))
    opacity = [stop["alpha"] for stop in stops]
    positions = sorted(stop["position"] for stop in stops)
    return (
        positions[0] == 0 and positions[-1] == 100000
        and len(set(positions)) == len(positions)
        and 0 < opacity[0] <= 100000 and opacity[-2:] == [0, 0]
        and all(left >= right for left, right in zip(opacity, opacity[1:]))
    )


def _full_bleed_scene_checks(slides, media):
    errors = []
    findings = []
    bands_by_target = {}
    for slide in slides:
        page = slide["page"]
        issues = []
        pictures = [picture for picture in slide["pictures"] if picture["full_canvas"]]
        gradients = [
            gradient for gradient in slide["overlay_gradients"] if gradient["bounds"]["coverage"] >= 0.12
        ]
        if len(pictures) != 1 or pictures[0]["target"] not in media:
            issues.append("requires one embedded scene that covers all four edges")
        else:
            picture = pictures[0]
            target = picture["target"]
            if target not in bands_by_target:
                try:
                    bands_by_target[target] = flat_edge_bands(media[target]["data"])
                except (OSError, ValueError) as exc:
                    issues.append("unable to inspect scene pixels: %s" % exc)
            if bands_by_target.get(target):
                issues.append("scene raster contains a broad flat edge band: %s" % ", ".join(bands_by_target[target]))
            if any(order > picture["order"] for order in slide["solid_panels"]):
                issues.append("large hard-edged solid panel covers the scene")
        if len(gradients) != 1 or not (
            _covers_canvas(gradients[0]["bounds"]) and _single_color_fade(gradients[0])
        ):
            issues.append("requires one full-slide native single-color linear fade to transparent")
        elif len(pictures) == 1:
            order = gradients[0]["order"]
            if order <= pictures[0]["order"] or not slide["native_text_orders"] or min(slide["native_text_orders"]) <= order:
                issues.append("requires editable text above the gradient and gradient above the scene")
        findings.append({"page": page, "passed": not issues, "issues": issues})
        errors.extend("slide %d full-bleed scene: %s" % (page, issue) for issue in issues)
    return errors, findings


def _ratio_matches(width, height, expected):
    if not width or not height:
        return False
    actual = width / float(height)
    target = 16.0 / 9.0 if expected == "16:9" else 4.0 / 3.0
    return abs(actual - target) <= 0.01


def _media_matches(expected_path, media_record, threshold):
    expected_sha = sha256_file(expected_path)
    if expected_sha == media_record.get("sha256"):
        return True, "sha256", 0
    if not pillow_available():
        return False, "none", None
    expected = fingerprint_image(expected_path)
    embedded = media_record.get("fingerprint")
    if embedded is None:
        embedded = fingerprint_image_bytes(media_record["data"])
        media_record["fingerprint"] = embedded
    distance = perceptual_distance(expected, embedded)
    if distance is not None and distance <= threshold:
        return True, "perceptual", distance
    return False, "perceptual", distance


def run_pptx_checks(project_dir, pptx_path, demand, background_manifest,
                    visual=None,
                    map_backgrounds=True, similarity_threshold=8, page_order=None,
                    check_editability=False, framework=None):
    errors = []
    warnings = []
    details = {}
    pptx_path = Path(pptx_path)
    if pptx_path.suffix.lower() != ".pptx" or not pptx_path.is_file():
        return ["expected an existing .pptx file: %s" % pptx_path], warnings, details
    try:
        info = inspect_pptx(pptx_path)
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError, ValueError) as exc:
        return ["invalid PPTX package: %s" % exc], warnings, details

    slides = info["slides"]
    details["slides"] = len(slides)
    details["slide_size_emu"] = [info["slide_width"], info["slide_height"]]
    expected_count = len(page_order) if page_order is not None else demand.get("page_count") or 0
    if expected_count and len(slides) != expected_count:
        errors.append("expected %d slides, found %d" % (expected_count, len(slides)))
    if page_order is not None:
        if errors:
            return errors, warnings, details
        for logical_page, slide in zip(page_order, slides):
            slide["page"] = logical_page

    if check_editability:
        image_only = set(demand.get("image_only_pages") or [])
        editable = []
        for slide in slides:
            page = slide["page"]
            row = {
                "page": page,
                "native_text": slide["native_text"],
                "native_tables": slide["native_tables"],
                "native_charts": slide["native_charts"],
                "image_only_exception": page in image_only,
            }
            editable.append(row)
            if page not in image_only and not (
                row["native_text"] or row["native_tables"] or row["native_charts"]
            ):
                errors.append("slide %d has no native text, table, or chart" % page)
        details["editability"] = editable
    expected_canvas = demand.get("canvas")
    if expected_canvas in {"16:9", "4:3"} and not _ratio_matches(
        info["slide_width"], info["slide_height"], expected_canvas
    ):
        errors.append("slide ratio does not match %s" % expected_canvas)

    package_text = "\n".join(slide.get("text", "") for slide in slides)
    for value in demand.get("prohibited_text") or []:
        if value and value in package_text:
            errors.append("forbidden text found: %s" % value)
    prohibited_colors = {
        str(value).strip().lstrip("#").upper()
        for value in (demand.get("prohibited_colors") or [])
        if str(value).strip()
    }
    for value in sorted(prohibited_colors.intersection(info["colors"])):
        errors.append("forbidden color found: #%s" % value)
    if demand.get("page_numbers") == "forbidden" and info["slide_number_fields"]:
        errors.append("slide-number fields found: %d" % info["slide_number_fields"])
    if info["external_links"]:
        errors.append("external relationship targets found: %d" % len(info["external_links"]))

    background = demand.get("background") or {}
    full_bleed = background.get("layout") == FULL_BLEED_SCENE
    if full_bleed:
        scene_errors, scene_details = _full_bleed_scene_checks(slides, info["media"])
        errors.extend(scene_errors)
        details["full_bleed_scene"] = scene_details
    else:
        if page_order is not None:
            overlay = ((visual or {}).get("image_treatment") or {}).get("overlay_gradient") or {}
            sample_pages = [page for page in overlay.get("pages") or [] if page in page_order]
            sample_overlay = {**overlay, "pages": sample_pages} if sample_pages else {}
            visual = {"image_treatment": {"overlay_gradient": sample_overlay}}
        overlay_errors, overlay_details = _run_overlay_gradient_checks(slides, visual or {})
        errors.extend(overlay_errors)
        if overlay_details:
            details["overlay_gradients"] = overlay_details

    if map_backgrounds:
        slide_lookup = {slide["page"]: slide for slide in slides}
        rows = background_manifest.get("backgrounds") or []
        active_rows = [row for row in rows if row.get("status", "active") == "active"]
        required = set(slide_lookup) if full_bleed else {
            row["page"] for row in (framework or {}).get("pages", [])
            if isinstance(row, dict) and row.get("use_scene_background") is True
        }
        if required and page_order is not None and not required.intersection(page_order):
            errors.append("visual-system preview omits all required use-scene pages")
        checked = required.intersection(slide_lookup)
        if checked and background.get("mode") != "fused-environment":
            errors.append("required use-scene pages need fused-environment mode")
        reviewed = {row.get("page") for row in active_rows
                    if row.get("product_consistency_status") == "passed" and (row.get("scene") or "").strip()}
        for page in sorted(checked - reviewed):
            errors.append("page %d lacks an active, reviewed use-scene background with a scene description" % page)
        if (
            page_order is not None
            and background.get("mode") == "fused-environment"
            and background.get("scope") == "all-pages"
        ):
            registered_pages = {row.get("page") for row in active_rows}
            missing_pages = [page for page in page_order if page not in registered_pages]
            if missing_pages:
                errors.append(
                    "all-pages fused preview is missing active backgrounds for pages: %s"
                    % ", ".join(map(str, missing_pages))
                )
        active_hashes = {row["sha256"] for row in active_rows if row.get("sha256")}
        invalid_hashes = {
            row["sha256"] for row in rows if row.get("status") == "invalid" and row.get("sha256")
        }
        for target, media_record in info["media"].items():
            if media_record.get("sha256") in invalid_hashes:
                errors.append("invalidated background embedded in PPTX media: %s" % target)
        mappings = []
        for row in active_rows:
            page = row.get("page")
            if page_order is not None and page not in page_order:
                continue
            background_id = row.get("background_id", "")
            slide = slide_lookup.get(page)
            if slide is None:
                errors.append("background %s maps to missing slide %s" % (background_id, page))
                continue
            expected_path = resolve_file(project_dir, row.get("file", ""))
            if not expected_path.is_file():
                errors.append("background mapping file missing: %s" % expected_path)
                continue
            matched = False
            match_detail = ""
            for picture in slide.get("substantial_media") or []:
                if full_bleed and not picture["full_canvas"]:
                    continue
                target = picture.get("target")
                media_record = info["media"].get(target)
                if not media_record:
                    continue
                embedded_sha = media_record["sha256"]
                if row.get("sha256") and embedded_sha in active_hashes and embedded_sha != row["sha256"]:
                    # An exact match for another registered background outranks perceptual similarity.
                    continue
                try:
                    is_match, method, distance = _media_matches(
                        expected_path, media_record, similarity_threshold
                    )
                except Exception as exc:
                    warnings.append("slide %s perceptual mapping skipped: %s" % (page, exc))
                    is_match, method, distance = False, "error", None
                if is_match:
                    matched = True
                    match_detail = method if distance is None else "%s:%s" % (method, distance)
                    break
            mappings.append(
                {"page": page, "background_id": background_id, "matched": matched, "method": match_detail}
            )
            if not matched:
                errors.append(
                    "slide %s does not contain mapped background %s as a substantial image"
                    % (page, background_id)
                )
        details["background_mappings"] = mappings

    return errors, warnings, details
