"""Schema validation for .env files."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List


def load_schema(schema_path: Path) -> Dict[str, Any]:
    """Load a validation schema from JSON."""
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate_env(env_path: Path, schema_path: Path) -> List[Dict[str, str]]:
    """Validate an env file against a JSON schema.

    Schema format:
    {
      "DATABASE_URL": {"required": true, "type": "url", "pattern": "postgres://.*"},
      "PORT": {"required": true, "type": "integer", "min": 1, "max": 65535},
      "DEBUG": {"required": false, "type": "boolean"},
      "API_KEY": {"required": true, "type": "string", "min_length": 20}
    }
    """
    from .core import parse_env_file

    schema = load_schema(schema_path)
    entries = parse_env_file(env_path)
    env_dict = {e.key: e.value for e in entries if e.key and not e.is_comment}

    errors = []

    for key, rules in schema.items():
        value = env_dict.get(key)
        is_required = rules.get("required", False)

        if value is None:
            if is_required:
                errors.append({"key": key, "error": "Required key is missing"})
            continue

        # Type checks
        expected_type = rules.get("type")
        if expected_type == "integer":
            if not value.isdigit():
                errors.append({"key": key, "error": f"Expected integer, got '{value}'"})
            else:
                iv = int(value)
                if "min" in rules and iv < rules["min"]:
                    errors.append({"key": key, "error": f"Value {iv} is below minimum {rules['min']}"})
                if "max" in rules and iv > rules["max"]:
                    errors.append({"key": key, "error": f"Value {iv} is above maximum {rules['max']}"})

        elif expected_type == "boolean":
            if value.lower() not in ("true", "false", "1", "0", "yes", "no"):
                errors.append({"key": key, "error": f"Expected boolean, got '{value}'"})

        elif expected_type == "url":
            if not re.match(r"https?://.", value):
                errors.append({"key": key, "error": f"Expected URL, got '{value}'"})

        elif expected_type == "email":
            if not re.match(r"[^@]+@[^@]+\.[^@]+", value):
                errors.append({"key": key, "error": f"Expected email, got '{value}'"})

        # Pattern
        if "pattern" in rules:
            if not re.search(rules["pattern"], value):
                errors.append({"key": key, "error": f"Value does not match pattern '{rules['pattern']}'"})

        # Length
        if "min_length" in rules and len(value) < rules["min_length"]:
            errors.append({"key": key, "error": f"Value too short (min {rules['min_length']} chars)"})
        if "max_length" in rules and len(value) > rules["max_length"]:
            errors.append({"key": key, "error": f"Value too long (max {rules['max_length']} chars)"})

        # Enum
        if "enum" in rules:
            if value not in rules["enum"]:
                errors.append({"key": key, "error": f"Value must be one of {rules['enum']}"})

    # Check for unknown keys
    schema_keys = set(schema.keys())
    env_keys = set(env_dict.keys())
    for unknown in env_keys - schema_keys:
        errors.append({"key": unknown, "error": "Unknown key not in schema"})

    return errors
