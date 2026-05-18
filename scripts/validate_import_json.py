#!/usr/bin/env python3
"""Validate Studio prompt-template import JSON."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

QUALITY_VALUES = {"auto", "low", "medium", "high"}
OUTPUT_FORMAT_VALUES = {"png", "jpeg", "webp"}
BACKGROUND_VALUES = {"auto", "opaque"}
ASPECT_RE = re.compile(r"^[1-9][0-9]*:[1-9][0-9]*$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_RE = re.compile(r"[A-Za-z]")
CATEGORY_PREFIX_RE = re.compile(r"^[\u4e00-\u9fffA-Za-z0-9_ /]{1,12}\s*[-:：]\s*[A-Za-z]")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Studio prompt-template import JSON.")
    parser.add_argument("path", help="Path to a JSON import payload.")
    parser.add_argument("--pretty", action="store_true", help="Print normalized pretty JSON on success.")
    args = parser.parse_args()

    path = Path(args.path)
    try:
      payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
      print(f"ERROR: failed to read JSON: {exc}", file=sys.stderr)
      return 1

    errors: list[str] = []
    normalized = normalize_payload(payload, errors)
    validate_payload(normalized, errors)

    if errors:
      for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
      return 1

    if args.pretty:
      print(json.dumps(normalized, ensure_ascii=False, indent=2))
    else:
      print(f"OK: {len(normalized['items'])} item(s) valid")
    return 0


def normalize_payload(payload: Any, errors: list[str]) -> dict[str, Any]:
    if isinstance(payload, list):
        return {"source": "manual-import", "items": payload}
    if not isinstance(payload, dict):
        errors.append("payload must be an object or array")
        return {"source": "", "items": []}

    out = dict(payload)
    if "items" not in out:
        candidate_keys = ["templates", "prompts", "data"]
        for key in candidate_keys:
            if isinstance(out.get(key), list):
                out["items"] = out[key]
                break
    if "items" not in out:
        out["items"] = []

    normalized_items = []
    for raw in out.get("items", []):
        if not isinstance(raw, dict):
            normalized_items.append(raw)
            continue
        item = dict(raw)
        rename(item, "description", "summary")
        for old in ("original_prompt", "executable_prompt", "text"):
            rename(item, old, "prompt")
        if isinstance(item.get("params"), dict):
            params = dict(item["params"])
            rename(params, "aspectRatio", "aspect_ratio")
            rename(params, "outputFormat", "output_format")
            item["params"] = params
        normalized_items.append(item)
    out["items"] = normalized_items
    return out


def rename(obj: dict[str, Any], old: str, new: str) -> None:
    if new not in obj and old in obj:
        obj[new] = obj.pop(old)


def validate_payload(payload: dict[str, Any], errors: list[str]) -> None:
    source = payload.get("source")
    if not isinstance(source, str) or not source.strip():
        errors.append("top-level source is required")

    items = payload.get("items")
    if not isinstance(items, list):
        errors.append("items must be an array")
        return
    if not items:
        errors.append("items must contain at least one template")
        return

    seen_keys: set[str] = set()
    for index, item in enumerate(items):
        prefix = f"items[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        validate_required_string(item, "source_key", prefix, errors)
        validate_required_string(item, "title", prefix, errors)
        validate_required_string(item, "summary", prefix, errors)
        validate_required_string(item, "prompt", prefix, errors)
        validate_chinese_metadata(item, prefix, errors)

        source_key = item.get("source_key")
        if isinstance(source_key, str):
            if source_key in seen_keys:
                errors.append(f"{prefix}.source_key duplicates {source_key!r}")
            seen_keys.add(source_key)

        validate_chinese_category_tags(item, prefix, errors)

        params = item.get("params")
        if params is not None:
            validate_params(params, prefix, errors)


def validate_required_string(item: dict[str, Any], key: str, prefix: str, errors: list[str]) -> None:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{prefix}.{key} is required")


def validate_chinese_metadata(item: dict[str, Any], prefix: str, errors: list[str]) -> None:
    for key in ("title", "summary"):
        value = item.get(key)
        if not isinstance(value, str) or not value.strip():
            continue
        text = value.strip()
        if not CJK_RE.search(text):
            errors.append(f"{prefix}.{key} must be Simplified Chinese display text")
        if LATIN_RE.search(text):
            errors.append(f"{prefix}.{key} should not contain untranslated English/Latin text: {text!r}")
    title = item.get("title")
    if isinstance(title, str) and CATEGORY_PREFIX_RE.search(title.strip()):
        errors.append(f"{prefix}.title must not use a category prefix plus English source title")


def validate_chinese_category_tags(item: dict[str, Any], prefix: str, errors: list[str]) -> None:
    category = item.get("category")
    if category is not None:
        if not isinstance(category, str) or not category.strip():
            errors.append(f"{prefix}.category must be a non-empty Simplified Chinese string when present")
        elif not CJK_RE.search(category.strip()) or LATIN_RE.search(category.strip()):
            errors.append(f"{prefix}.category must be Simplified Chinese display text: {category!r}")

    tags = item.get("tags")
    if tags is None:
        return
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        errors.append(f"{prefix}.tags must be an array of strings")
        return
    for tag_index, tag in enumerate(tags):
        text = tag.strip()
        if not text:
            errors.append(f"{prefix}.tags[{tag_index}] must be non-empty")
            continue
        if not CJK_RE.search(text) or LATIN_RE.search(text):
            errors.append(f"{prefix}.tags[{tag_index}] must be Simplified Chinese display text: {tag!r}")


def validate_params(params: Any, prefix: str, errors: list[str]) -> None:
    if not isinstance(params, dict):
        errors.append(f"{prefix}.params must be an object")
        return

    for dim in ("width", "height"):
        if dim in params:
            value = params[dim]
            if not isinstance(value, int) or value <= 0:
                errors.append(f"{prefix}.params.{dim} must be a positive integer")

    aspect = params.get("aspect_ratio")
    if aspect is not None and (not isinstance(aspect, str) or not ASPECT_RE.match(aspect.strip())):
        errors.append(f"{prefix}.params.aspect_ratio must look like W:H")

    validate_enum(params, "quality", QUALITY_VALUES, prefix, errors)
    validate_enum(params, "output_format", OUTPUT_FORMAT_VALUES, prefix, errors)
    validate_enum(params, "background", BACKGROUND_VALUES, prefix, errors)


def validate_enum(params: dict[str, Any], key: str, allowed: set[str], prefix: str, errors: list[str]) -> None:
    value = params.get(key)
    if value is not None and value not in allowed:
        errors.append(f"{prefix}.params.{key} must be one of {', '.join(sorted(allowed))}")


if __name__ == "__main__":
    raise SystemExit(main())
