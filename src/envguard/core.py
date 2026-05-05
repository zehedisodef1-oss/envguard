"""Core parsing and analysis logic for .env files."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class EnvEntry:
    key: str
    value: str
    line_number: int
    is_comment: bool = False
    is_empty: bool = False
    raw: str = ""


@dataclass
class CheckResult:
    missing_required: List[str] = field(default_factory=list)
    duplicates: Dict[str, List[int]] = field(default_factory=dict)
    weak_secrets: List[Dict[str, str]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    entries: List[EnvEntry] = field(default_factory=list)


WEAK_SECRET_PATTERNS = [
    (re.compile(r"(password|passwd|pwd)\s*=\s*.{0,8}$", re.IGNORECASE), "Password too short (< 9 chars)"),
    (re.compile(r"(secret|token|key)\s*=\s*(password|123456|admin|test|changeme|secret|token|example)", re.IGNORECASE), "Secret looks like a placeholder/default value"),
    (re.compile(r"(secret|token|key|password)\s*=\s*.{1,5}$", re.IGNORECASE), "Secret value is very short"),
]

SENSITIVE_KEY_PATTERNS = re.compile(
    r"(password|passwd|pwd|secret|token|api.?key|private.?key|auth|credential)",
    re.IGNORECASE,
)


def parse_env_file(path: Path) -> List[EnvEntry]:
    """Parse an env file into a list of EnvEntry objects."""
    entries = []
    if not path.exists():
        return entries

    for i, raw_line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        stripped = raw_line.strip()

        if not stripped:
            entries.append(EnvEntry(key="", value="", line_number=i, is_empty=True, raw=raw_line))
            continue

        if stripped.startswith("#"):
            entries.append(EnvEntry(key="", value="", line_number=i, is_comment=True, raw=raw_line))
            continue

        match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", raw_line)
        if match:
            key, value = match.group(1), match.group(2)
            # Remove surrounding quotes
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            entries.append(EnvEntry(key=key, value=value, line_number=i, raw=raw_line))
        else:
            entries.append(EnvEntry(key="", value="", line_number=i, is_comment=True, raw=raw_line))

    return entries


def check_env(path: Path, required_keys: Optional[List[str]] = None) -> CheckResult:
    """Run all checks on an env file."""
    result = CheckResult()
    result.entries = parse_env_file(path)

    key_lines: Dict[str, List[int]] = {}

    for entry in result.entries:
        if entry.is_comment or entry.is_empty or not entry.key:
            continue

        key_lines.setdefault(entry.key, []).append(entry.line_number)

        # Check for weak secrets
        if SENSITIVE_KEY_PATTERNS.search(entry.key):
            for pattern, reason in WEAK_SECRET_PATTERNS:
                test_str = f"{entry.key}={entry.value}"
                if pattern.search(test_str):
                    result.weak_secrets.append({
                        "key": entry.key,
                        "line": str(entry.line_number),
                        "reason": reason,
                    })
                    break

    # Duplicates
    for key, lines in key_lines.items():
        if len(lines) > 1:
            result.duplicates[key] = lines

    # Missing required
    if required_keys:
        present_keys = set(key_lines.keys())
        result.missing_required = [k for k in required_keys if k not in present_keys]

    return result


def compare_envs(path_a: Path, path_b: Path) -> Dict:
    """Compare two env files and return differences."""
    entries_a = parse_env_file(path_a)
    entries_b = parse_env_file(path_b)

    def to_dict(entries: List[EnvEntry]) -> Dict[str, Tuple[str, int]]:
        return {e.key: (e.value, e.line_number) for e in entries if e.key and not e.is_comment and not e.is_empty}

    dict_a = to_dict(entries_a)
    dict_b = to_dict(entries_b)

    keys_a = set(dict_a.keys())
    keys_b = set(dict_b.keys())

    only_in_a = {k: dict_a[k][0] for k in keys_a - keys_b}
    only_in_b = {k: dict_b[k][0] for k in keys_b - keys_a}
    common = keys_a & keys_b
    different = {k: (dict_a[k][0], dict_b[k][0]) for k in common if dict_a[k][0] != dict_b[k][0]}
    same = {k: dict_a[k][0] for k in common if dict_a[k][0] == dict_b[k][0]}

    return {
        "only_in_a": only_in_a,
        "only_in_b": only_in_b,
        "different": different,
        "same": same,
        "file_a": str(path_a),
        "file_b": str(path_b),
    }


def template_env(path: Path) -> str:
    """Generate a template from an env file, hiding values."""
    entries = parse_env_file(path)
    lines = []
    for entry in entries:
        if entry.is_comment or entry.is_empty:
            lines.append(entry.raw)
        elif entry.key:
            if SENSITIVE_KEY_PATTERNS.search(entry.key):
                lines.append(f"{entry.key}=*****")
            else:
                lines.append(f"{entry.key}=*****")
        else:
            lines.append(entry.raw)
    return "\n".join(lines) + ("\n" if entries else "")
