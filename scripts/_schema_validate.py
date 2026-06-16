"""JSON Schema validation with jsonschema or shape fallback."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def _type_names(schema_type: Any) -> list[str]:
    if schema_type is None:
        return []
    if isinstance(schema_type, list):
        return [str(item) for item in schema_type]
    return [str(schema_type)]


def _matches_type(value: Any, type_name: str) -> bool:
    if type_name == "null":
        return value is None
    if type_name == "object":
        return isinstance(value, dict)
    if type_name == "array":
        return isinstance(value, list)
    if type_name == "string":
        return isinstance(value, str)
    if type_name == "boolean":
        return isinstance(value, bool)
    if type_name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return True


def shape_validate(doc: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    errors: list[str] = []
    type_names = _type_names(schema.get("type"))
    if type_names and not any(_matches_type(doc, type_name) for type_name in type_names):
        errors.append(f"{path}: expected type {type_names}")
        return errors
    if "const" in schema and doc != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}")
    if "enum" in schema and doc not in schema["enum"]:
        errors.append(f"{path}: not in {schema['enum']}")
    if "pattern" in schema and isinstance(doc, str) and not re.fullmatch(str(schema["pattern"]), doc):
        errors.append(f"{path}: does not match {schema['pattern']}")
    if isinstance(doc, str):
        min_length = schema.get("minLength")
        if isinstance(min_length, int) and len(doc) < min_length:
            errors.append(f"{path}: expected length at least {min_length}")
        max_length = schema.get("maxLength")
        if isinstance(max_length, int) and len(doc) > max_length:
            errors.append(f"{path}: expected length at most {max_length}")

    if isinstance(doc, dict):
        for key in schema.get("required", []):
            if key not in doc:
                errors.append(f"{path}.{key}: required")
        props = schema.get("properties", {})
        for key, value in doc.items():
            if key not in props:
                if not schema.get("additionalProperties", True):
                    errors.append(f"{path}.{key}: not allowed")
                continue
            errors.extend(shape_validate(value, props[key], f"{path}.{key}"))
    elif isinstance(doc, list):
        min_items = schema.get("minItems")
        if isinstance(min_items, int) and len(doc) < min_items:
            errors.append(f"{path}: expected at least {min_items} items")
        max_items = schema.get("maxItems")
        if isinstance(max_items, int) and len(doc) > max_items:
            errors.append(f"{path}: expected at most {max_items} items")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(doc):
                errors.extend(shape_validate(item, item_schema, f"{path}[{index}]"))
    return errors


def validate_document_against_schema(doc: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return shape_validate(doc, schema)
    try:
        jsonschema.validate(doc, schema)  # type: ignore[attr-defined]
    except jsonschema.ValidationError as exc:  # type: ignore[attr-defined]
        location = "$"
        if exc.absolute_path:
            for item in exc.absolute_path:
                if isinstance(item, int):
                    location += f"[{item}]"
                else:
                    location += f".{item}"
        return [f"schema invalid at {location}: {exc.message}"]
    return []


def validate_document_against_schema_file(doc: dict[str, Any], schema_path: Path) -> list[str]:
    if not schema_path.exists():
        return [f"schema file not found: {schema_path.as_posix()}"]
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    prefix = schema_path.name.replace("-yaml.schema.json", "").replace("-", " ")
    errors = validate_document_against_schema(doc, schema)
    return [f"{prefix}: {error}" for error in errors]
