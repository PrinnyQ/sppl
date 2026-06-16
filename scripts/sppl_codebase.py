#!/usr/bin/env python3
"""Inspect the reusable SPPL codebase map."""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _schema_validate import validate_document_against_schema_file  # noqa: E402
from _yaml_io import read_yaml  # noqa: E402

SCHEMA = Path(__file__).resolve().parent.parent / "schemas" / "codebase-manifest-yaml.schema.json"
REQUIRED_DOCUMENTS = (
    "STACK.md",
    "INTEGRATIONS.md",
    "ARCHITECTURE.md",
    "STRUCTURE.md",
    "CONVENTIONS.md",
    "TESTING.md",
    "CONCERNS.md",
)
TRACKED_INPUT_GROUPS = (
    "dependency_manifests",
    "module_descriptors",
    "build_configs",
    "entrypoints",
    "test_configs",
    "integration_configs",
)
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*['\"]?"
        r"(?!<|\[|\{|\$|\*{3,}|redacted\b)[A-Za-z0-9_./+=:@-]{8,}"
    ),
    re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"),
)


def _git(root: Path, args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f"git {' '.join(args)} failed")
    return result


def _repo_root(value: str | None) -> Path:
    start = Path(value or ".").resolve()
    result = _git(start, ["rev-parse", "--show-toplevel"])
    return Path(result.stdout.strip()).resolve()


def _safe_relative_path(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        return None
    if re.match(r"^[A-Za-z]:", normalized):
        return None
    return path.as_posix()


def _manifest_paths(manifest: dict[str, Any]) -> tuple[set[str], list[str]]:
    errors: list[str] = []
    tracked: set[str] = set()
    groups = manifest.get("tracked_inputs")
    if not isinstance(groups, dict):
        return tracked, ["tracked_inputs must be a mapping"]
    for group in TRACKED_INPUT_GROUPS:
        values = groups.get(group)
        if not isinstance(values, list):
            errors.append(f"tracked_inputs.{group} must be a list")
            continue
        for value in values:
            normalized = _safe_relative_path(value)
            if normalized is None:
                errors.append(f"tracked_inputs.{group} has unsafe path: {value!r}")
            else:
                tracked.add(normalized)
    patterns = manifest.get("discovery_patterns")
    if isinstance(patterns, list):
        for value in patterns:
            if _safe_relative_path(value) is None:
                errors.append(f"discovery_patterns has unsafe pattern: {value!r}")
    return tracked, errors


def _changed_paths(root: Path, mapped_commit: str) -> set[str]:
    commands = (
        ["diff", "--name-only", f"{mapped_commit}..HEAD", "--"],
        ["diff", "--cached", "--name-only", "--"],
        ["diff", "--name-only", "--"],
        ["ls-files", "--others", "--exclude-standard"],
    )
    changed: set[str] = set()
    for command in commands:
        result = _git(root, command)
        for line in result.stdout.splitlines():
            normalized = _safe_relative_path(line.strip())
            if normalized:
                changed.add(normalized)
    return changed


def _matches_discovery(path: str, patterns: list[Any]) -> bool:
    for raw in patterns:
        if not isinstance(raw, str):
            continue
        pattern = raw.replace("\\", "/")
        if fnmatch.fnmatchcase(path, pattern):
            return True
        if pattern.startswith("**/") and fnmatch.fnmatchcase(path, pattern[3:]):
            return True
    return False


def _sensitive_findings(map_dir: Path) -> list[str]:
    findings: list[str] = []
    for name in REQUIRED_DOCUMENTS:
        path = map_dir / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for line_number, line in enumerate(text.splitlines(), 1):
            if any(pattern.search(line) for pattern in SECRET_PATTERNS):
                findings.append(f"{name}:{line_number}")
    return findings


def inspect_status(root: Path, map_dir: Path) -> tuple[str, list[str], list[str]]:
    manifest_path = map_dir / "MANIFEST.yaml"
    missing = [name for name in REQUIRED_DOCUMENTS if not (map_dir / name).is_file()]
    if not manifest_path.is_file() or missing:
        reasons = []
        if not manifest_path.is_file():
            reasons.append("MANIFEST.yaml is missing")
        if missing:
            reasons.append("missing documents: " + ", ".join(missing))
        return "missing", reasons, []

    try:
        manifest = read_yaml(manifest_path)
    except SystemExit as exc:
        return "error", [str(exc)], []

    errors = validate_document_against_schema_file(manifest, SCHEMA)
    tracked, path_errors = _manifest_paths(manifest)
    errors.extend(path_errors)
    sensitive = _sensitive_findings(map_dir)
    if sensitive:
        errors.append("sensitive values detected in: " + ", ".join(sensitive))
    if errors:
        return "error", errors, []

    mapped_commit = str(manifest["mapped_commit"])
    commit = _git(root, ["cat-file", "-e", f"{mapped_commit}^{{commit}}"], check=False)
    if commit.returncode != 0:
        return "stale", [f"mapped_commit is unreachable: {mapped_commit}"], []
    ancestor = _git(root, ["merge-base", "--is-ancestor", mapped_commit, "HEAD"], check=False)
    if ancestor.returncode == 1:
        return "stale", [f"mapped_commit is not an ancestor of HEAD: {mapped_commit}"], []
    if ancestor.returncode != 0:
        return "error", [ancestor.stderr.strip() or "git merge-base failed"], []

    changed = _changed_paths(root, mapped_commit)
    map_prefix = map_dir.resolve().relative_to(root).as_posix().rstrip("/") + "/"
    changed = {path for path in changed if not path.startswith(map_prefix)}
    discovery = manifest.get("discovery_patterns")
    patterns = discovery if isinstance(discovery, list) else []
    structural = sorted(path for path in changed if path in tracked or _matches_discovery(path, patterns))
    if structural:
        return "stale", ["structural inputs changed"], structural
    if changed:
        return "reuse-with-code-drift", ["implementation changed without structural drift"], sorted(changed)
    return "reuse", ["map is current"], []


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect SPPL codebase map freshness")
    subparsers = parser.add_subparsers(dest="command", required=True)
    status = subparsers.add_parser("status")
    status.add_argument("--root", default=".")
    status.add_argument("--map-dir", default=".sppl/codebase")
    status.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        root = _repo_root(args.root)
        map_dir = Path(args.map_dir)
        if not map_dir.is_absolute():
            map_dir = root / map_dir
        map_dir = map_dir.resolve()
        try:
            map_dir.relative_to(root)
        except ValueError:
            raise RuntimeError("map directory must stay inside the repository")
        state, reasons, files = inspect_status(root, map_dir)
    except (OSError, RuntimeError) as exc:
        state, reasons, files = "error", [str(exc)], []

    payload = {"status": state, "reasons": reasons, "files": files}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        print(f"status: {state}")
        for reason in reasons:
            print(f"reason: {reason}")
        for path in files:
            print(f"file: {path}")
    if state in {"reuse", "reuse-with-code-drift"}:
        return 0
    if state in {"missing", "stale"}:
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
