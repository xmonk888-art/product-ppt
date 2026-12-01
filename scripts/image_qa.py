#!/usr/bin/env python3
"""Image hashing and perceptual-similarity helpers for Product PPT QA."""

from __future__ import print_function

import hashlib
import io
import math
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover - exercised through dependency status
    Image = None
    ImageOps = None


IMAGE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pillow_available():
    return Image is not None


def validate_page_images(paths, slide_width, slide_height, require_distinct_content=False):
    if not pillow_available():
        raise ValueError("Pillow is required to verify rendered page images")
    if len(set(paths)) != len(paths):
        raise ValueError("rendered pages must use distinct image paths")
    hashes = []
    for path in paths:
        try:
            data = path.read_bytes()
            with Image.open(io.BytesIO(data)) as img:
                if img.format not in {"PNG", "JPEG"} or getattr(img, "n_frames", 1) != 1:
                    raise ValueError("expected a single PNG or JPEG")
                width, height = img.size
                if abs(width / height - slide_width / slide_height) > 0.02:
                    raise ValueError("image aspect ratio differs from the PPTX canvas")
                img.load()
            hashes.append(sha256_bytes(data))
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise ValueError("invalid rendered page image %s: %s" % (path, exc)) from exc
    if require_distinct_content and len(set(hashes)) != len(hashes):
        raise ValueError("sample page renders must have distinct image content")
    return hashes


def _resample_filter():
    holder = getattr(Image, "Resampling", Image)
    return holder.LANCZOS


def flat_edge_bands(data):
    """Find wide, nearly uniform bands baked into a raster scene."""
    if not pillow_available():
        raise ValueError("Pillow is required to check full-bleed scene pixels")
    with Image.open(io.BytesIO(data)) as image:
        sample = image.convert("RGBA").resize((160, 90), _resample_filter())
    boxes = {
        "left": (1, 5, 29, 85),
        "right": (131, 5, 159, 85),
        "top": (8, 1, 152, 17),
        "bottom": (8, 73, 152, 89),
    }
    bands = []
    for edge, box in boxes.items():
        red, green, blue, alpha = sample.crop(box).getextrema()
        if alpha[1] <= 3 or max(high - low for low, high in (red, green, blue)) <= 3:
            bands.append(edge)
    return bands


def _normalize_image(image):
    if ImageOps is not None:
        image = ImageOps.exif_transpose(image)
    return image.convert("RGB")


def _bits_to_hex(bits):
    bits = list(bits)
    value = 0
    for bit in bits:
        value = (value << 1) | int(bool(bit))
    width = max(1, (len(bits) + 3) // 4)
    return ("%%0%dx" % width) % value


def _median(values):
    ordered = sorted(values)
    count = len(ordered)
    if not count:
        return 0.0
    middle = count // 2
    if count % 2:
        return float(ordered[middle])
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _average_hash(image, size=8):
    gray = image.convert("L").resize((size, size), _resample_filter())
    pixels = list(gray.getdata())
    average = sum(pixels) / float(len(pixels))
    return _bits_to_hex(pixel >= average for pixel in pixels)


def _difference_hash(image, width=9, height=8):
    gray = image.convert("L").resize((width, height), _resample_filter())
    pixels = list(gray.getdata())
    bits = []
    for row in range(height):
        offset = row * width
        for column in range(width - 1):
            bits.append(pixels[offset + column] > pixels[offset + column + 1])
    return _bits_to_hex(bits)


def _perceptual_hash(image, sample_size=32, low_size=8):
    gray = image.convert("L").resize((sample_size, sample_size), _resample_filter())
    pixels = list(gray.getdata())
    coefficients = []
    for vertical in range(low_size):
        for horizontal in range(low_size):
            total = 0.0
            for y_pos in range(sample_size):
                row = y_pos * sample_size
                vertical_cos = math.cos(
                    (2 * y_pos + 1) * vertical * math.pi / (2.0 * sample_size)
                )
                for x_pos in range(sample_size):
                    horizontal_cos = math.cos(
                        (2 * x_pos + 1)
                        * horizontal
                        * math.pi
                        / (2.0 * sample_size)
                    )
                    total += pixels[row + x_pos] * vertical_cos * horizontal_cos
            coefficients.append(total)
    comparison = coefficients[1:] or coefficients
    median = _median(comparison)
    return _bits_to_hex(value >= median for value in coefficients)


def _center_crop(image, ratio):
    width, height = image.size
    crop_width = max(1, int(width * ratio))
    crop_height = max(1, int(height * ratio))
    left = max(0, (width - crop_width) // 2)
    top = max(0, (height - crop_height) // 2)
    return image.crop((left, top, left + crop_width, top + crop_height))


def fingerprint_image_object(image):
    if Image is None:
        raise RuntimeError("Pillow is not installed")
    normalized = _normalize_image(image)
    mirrored = ImageOps.mirror(normalized)
    variants = [
        _perceptual_hash(normalized),
        _perceptual_hash(mirrored),
        _perceptual_hash(_center_crop(normalized, 0.90)),
        _perceptual_hash(_center_crop(normalized, 0.80)),
    ]
    return {
        "width": normalized.size[0],
        "height": normalized.size[1],
        "average_hash": _average_hash(normalized),
        "difference_hash": _difference_hash(normalized),
        "perceptual_hashes": variants,
    }


def fingerprint_image(path):
    path = Path(path)
    with Image.open(str(path)) as image:
        result = fingerprint_image_object(image)
    result["sha256"] = sha256_file(path)
    return result


def fingerprint_image_bytes(data):
    with Image.open(io.BytesIO(data)) as image:
        result = fingerprint_image_object(image)
    result["sha256"] = sha256_bytes(data)
    return result


def hamming_distance(first, second):
    if not first or not second:
        return None
    try:
        return bin(int(first, 16) ^ int(second, 16)).count("1")
    except (TypeError, ValueError):
        return None


def perceptual_distance(first, second):
    first_hashes = first.get("perceptual_hashes") or []
    second_hashes = second.get("perceptual_hashes") or []
    distances = []
    for first_hash in first_hashes:
        for second_hash in second_hashes:
            distance = hamming_distance(first_hash, second_hash)
            if distance is not None:
                distances.append(distance)
    if distances:
        return min(distances)
    distance = hamming_distance(first.get("difference_hash"), second.get("difference_hash"))
    return distance


def resolve_file(project_dir, value):
    path = Path(value)
    if not path.is_absolute():
        path = Path(project_dir) / path
    return path.resolve()


def inspect_background_entries(project_dir, entries, threshold=8):
    """Return errors, warnings, and per-background fingerprints."""
    errors = []
    warnings = []
    fingerprints = {}
    active = [row for row in entries if row.get("status", "active") == "active"]

    if not pillow_available():
        warnings.append("Pillow unavailable; perceptual background checks skipped")

    for row in active:
        background_id = row.get("background_id") or "<missing-id>"
        file_value = row.get("file") or row.get("background_file") or ""
        if not file_value:
            errors.append("background %s has no file" % background_id)
            continue
        path = resolve_file(project_dir, file_value)
        if not path.exists():
            errors.append("background %s file missing: %s" % (background_id, path))
            continue
        actual_sha = sha256_file(path)
        expected_sha = row.get("sha256") or ""
        if expected_sha and actual_sha != expected_sha:
            errors.append("background %s SHA-256 changed" % background_id)
        if pillow_available() and path.suffix.lower() in IMAGE_SUFFIXES:
            try:
                fingerprints[background_id] = fingerprint_image(path)
            except Exception as exc:  # Pillow varies by installed codecs
                warnings.append("background %s visual hash skipped: %s" % (background_id, exc))

    ids = sorted(fingerprints)
    for index, first_id in enumerate(ids):
        first = fingerprints[first_id]
        for second_id in ids[index + 1 :]:
            second = fingerprints[second_id]
            if first.get("sha256") == second.get("sha256"):
                errors.append("exact duplicate backgrounds: %s and %s" % (first_id, second_id))
                continue
            distance = perceptual_distance(first, second)
            if distance is not None and distance <= threshold:
                errors.append(
                    "perceptually similar backgrounds: %s and %s (distance %d <= %d)"
                    % (first_id, second_id, distance, threshold)
                )

    return errors, warnings, fingerprints
