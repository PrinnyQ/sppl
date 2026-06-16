"""Immutable request and acceptance-contract validation."""

from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path
from typing import Any

from _yaml_io import change_dir_for_state, dotted_get, read_yaml

ALLOWED_REQUIRED_IN = {"proposal", "design_doc", "tasks", "specs"}
SCOPE_ARTIFACTS = ("proposal", "design", "design_doc", "tasks", "prepare", "specs")
IMPLICIT_ALLOWED_PATHS = (".sppl/",)
_REPO_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])"
    r"(?P<path>(?:\./)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.*?{}\[\]@+-]+)+)"
)
_BACKTICK_PATH_RE = re.compile(
    r"`(?P<path>(?:\./)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.*?{}\[\]@+-]+)*)`"
)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _resolve(value: Any, root: Path) -> Path | None:
    if value in (None, "", "null"):
        return None
    path = Path(str(value))
    return path if path.is_absolute() else root / path


def _contains_requirement_id(text: str, requirement_id: str) -> bool:
    pattern = re.compile(
        rf"(?<![A-Za-z0-9_.-])(?:\[{re.escape(requirement_id)}\]|{re.escape(requirement_id)})(?![A-Za-z0-9_.-])"
    )
    return bool(pattern.search(text))


def _contains_required_term(text: str, term: str) -> bool:
    prefix = r"(?<![A-Za-z0-9_])" if term[0].isalnum() or term[0] == "_" else ""
    suffix = r"(?![A-Za-z0-9_])" if term[-1].isalnum() or term[-1] == "_" else ""
    return bool(re.search(prefix + re.escape(term) + suffix, text))


def _artifact_text(
    state_path: Path,
    state: dict[str, Any],
    root: Path,
    artifact: str,
) -> tuple[str | None, str]:
    if artifact == "specs":
        specs_dir = change_dir_for_state(state_path) / "specs"
        paths = sorted(path for path in specs_dir.rglob("*.md") if path.is_file())
        if not paths:
            return None, "specs/**/*.md"
        return "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in paths), "specs/**/*.md"

    path = _resolve(dotted_get(state, f"artifacts.{artifact}"), root)
    if not path or not path.is_file():
        return None, f"artifacts.{artifact}"
    return path.read_text(encoding="utf-8", errors="replace"), path.as_posix()


def _normalize_scope_path(value: Any) -> tuple[str | None, str | None]:
    raw = str(value or "").strip()
    if not raw:
        return None, "must be a non-empty repository-relative path"
    if "\\" in raw:
        return None, "must use '/' separators"
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        return None, "must be repository-relative"
    parts = [part for part in raw.rstrip("/").split("/") if part]
    if not parts or any(part in {".", ".."} for part in parts):
        return None, "must not contain '.' or '..' path segments"
    return "/".join(parts), None


def _allowed_scope_paths(contract: dict[str, Any]) -> tuple[list[str], list[str]]:
    raw_paths = contract.get("allowed_paths")
    if raw_paths is None:
        return [], []
    if not isinstance(raw_paths, list) or not raw_paths:
        return [], ["request.contract allowed_paths must be a non-empty list"]

    paths: list[str] = []
    errors: list[str] = []
    for index, value in enumerate(raw_paths):
        normalized, error = _normalize_scope_path(value)
        if error:
            errors.append(f"request.contract allowed_paths[{index}] {error}")
            continue
        assert normalized is not None
        if normalized in paths:
            errors.append(
                f"request.contract allowed_paths[{index}] duplicates {normalized!r}"
            )
            continue
        paths.append(normalized)
    return paths, errors


def request_contract_force_allowed(
    state_path: Path,
    state: dict[str, Any],
) -> bool:
    """Return whether the immutable request contract permits gate forcing."""
    from _hardening import project_root_for_state

    request = state.get("request")
    if not isinstance(request, dict) or not request.get("contract"):
        return True
    root = project_root_for_state(state_path)
    contract_path = _resolve(request.get("contract"), root)
    recorded_sha = str(request.get("contract_sha256") or "")
    if not contract_path or not contract_path.is_file() or not recorded_sha:
        return False
    if file_sha256(contract_path) != recorded_sha:
        return False
    try:
        contract = read_yaml(contract_path)
    except SystemExit:
        return False
    return contract.get("force_allowed", True) is not False


def _path_is_allowed(path: str, allowed_paths: list[str]) -> bool:
    normalized = path.replace("\\", "/").removeprefix("./").rstrip("/")
    prefixes = [*allowed_paths, *(item.rstrip("/") for item in IMPLICIT_ALLOWED_PATHS)]
    return any(
        normalized == prefix or normalized.startswith(prefix + "/")
        for prefix in prefixes
    )


def _artifact_scope_references(root: Path, text: str) -> set[str]:
    try:
        top_level = {path.name for path in root.iterdir()}
    except OSError:
        top_level = set()
    references: set[str] = set()
    matches = [*_REPO_PATH_RE.finditer(text), *_BACKTICK_PATH_RE.finditer(text)]
    for match in matches:
        raw = match.group("path")
        normalized, error = _normalize_scope_path(raw.removeprefix("./"))
        if error or normalized is None:
            continue
        first = normalized.split("/", 1)[0]
        if first not in top_level and not (root / normalized).exists():
            continue
        references.add(normalized)
    return references


def _changed_repository_paths(
    root: Path,
    state: dict[str, Any],
) -> tuple[set[str], str | None]:
    inside = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if inside.returncode != 0:
        return set(), None

    base_ref = str(dotted_get(state, "change.base_ref") or "HEAD")
    diff = subprocess.run(
        ["git", "diff", "--name-only", base_ref],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if diff.returncode != 0:
        detail = diff.stderr.strip() or diff.stdout.strip() or "git diff failed"
        return set(), f"request.contract path scope cannot inspect {base_ref!r}: {detail}"

    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if untracked.returncode != 0:
        detail = untracked.stderr.strip() or untracked.stdout.strip() or "git ls-files failed"
        return set(), f"request.contract path scope cannot inspect untracked files: {detail}"

    paths = {
        line.strip().replace("\\", "/")
        for output in (diff.stdout, untracked.stdout)
        for line in output.splitlines()
        if line.strip()
    }
    return paths, None


def _scope_errors(
    state_path: Path,
    state: dict[str, Any],
    root: Path,
    allowed_paths: list[str],
) -> list[str]:
    errors: list[str] = []
    allowed_display = ", ".join(allowed_paths)

    for artifact in SCOPE_ARTIFACTS:
        text, display = _artifact_text(state_path, state, root, artifact)
        if text is None:
            continue
        for reference in sorted(_artifact_scope_references(root, text)):
            if not _path_is_allowed(reference, allowed_paths):
                errors.append(
                    "request.contract allowed_paths scope violation in "
                    f"{display}: {reference}; allowed=[{allowed_display}]"
                )

    changed_paths, git_error = _changed_repository_paths(root, state)
    if git_error:
        errors.append(git_error)
    for path in sorted(changed_paths):
        if not _path_is_allowed(path, allowed_paths):
            errors.append(
                "request.contract allowed_paths changed-file violation: "
                f"{path}; allowed=[{allowed_display}]"
            )
    return errors


def request_contract_errors(
    state_path: Path,
    state: dict[str, Any],
    *,
    check_artifacts: bool = False,
) -> list[str]:
    """Validate the locked request and, when requested, its artifact traceability."""
    from _hardening import project_root_for_state

    request = state.get("request")
    if not isinstance(request, dict):
        return []
    if not any(request.get(key) for key in ("artifact", "sha256", "contract", "contract_sha256")):
        return []

    root = project_root_for_state(state_path)
    artifact = _resolve(request.get("artifact"), root)
    recorded_sha = str(request.get("sha256") or "")
    contract_path = _resolve(request.get("contract"), root)
    recorded_contract_sha = str(request.get("contract_sha256") or "")
    errors: list[str] = []

    if not artifact or not artifact.is_file():
        return ["request.artifact: locked original request is missing"]
    actual_sha = file_sha256(artifact)
    if not recorded_sha:
        errors.append("request.sha256: required when request.artifact is configured")
    elif recorded_sha != actual_sha:
        errors.append(
            f"request artifact drift detected: expected {recorded_sha}, got {actual_sha}"
        )

    if not contract_path:
        return errors
    if not contract_path.is_file():
        errors.append("request.contract: acceptance contract is missing")
        return errors
    actual_contract_sha = file_sha256(contract_path)
    if not recorded_contract_sha:
        errors.append("request.contract_sha256: required when request.contract is configured")
    elif recorded_contract_sha != actual_contract_sha:
        errors.append(
            "request acceptance contract drift detected: "
            f"expected {recorded_contract_sha}, got {actual_contract_sha}"
        )

    try:
        contract = read_yaml(contract_path)
    except SystemExit as exc:
        errors.append(str(exc))
        return errors
    if contract.get("schema_version") != 1:
        errors.append("request.contract schema_version must be 1")
    if str(contract.get("request_sha256") or "") != actual_sha:
        errors.append("request.contract request_sha256 does not match locked request")
    allowed_paths, scope_path_errors = _allowed_scope_paths(contract)
    errors.extend(scope_path_errors)
    requirements = contract.get("requirements")
    if not isinstance(requirements, list) or not requirements:
        errors.append("request.contract requirements must be a non-empty list")
        return errors

    seen_ids: set[str] = set()
    for index, item in enumerate(requirements):
        label = f"request.contract requirements[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        requirement_id = str(item.get("id") or "")
        if not requirement_id:
            errors.append(f"{label}.id is required")
            continue
        if requirement_id in seen_ids:
            errors.append(f"{label}.id is duplicated: {requirement_id}")
        seen_ids.add(requirement_id)
        if not str(item.get("statement") or "").strip():
            errors.append(f"{label}.statement is required")
        terms = item.get("required_terms")
        if not isinstance(terms, list) or not terms or any(not str(term).strip() for term in terms):
            errors.append(f"{label}.required_terms must be a non-empty string list")
            continue
        required_in = item.get("required_in")
        if not isinstance(required_in, list) or not required_in:
            errors.append(f"{label}.required_in must be a non-empty list")
            continue
        unknown = sorted({str(value) for value in required_in} - ALLOWED_REQUIRED_IN)
        if unknown:
            errors.append(f"{label}.required_in has unsupported targets: {', '.join(unknown)}")
            continue
        if not check_artifacts:
            continue
        for target in required_in:
            text, display = _artifact_text(state_path, state, root, str(target))
            if text is None:
                errors.append(f"{requirement_id}: required artifact missing: {display}")
                continue
            if not _contains_requirement_id(text, requirement_id):
                errors.append(f"{requirement_id}: {display} missing stable requirement id [{requirement_id}]")
            for term in terms:
                if not _contains_required_term(text, str(term)):
                    errors.append(
                        f"{requirement_id}: {display} missing required contract term {str(term)!r}"
                    )
    if check_artifacts and allowed_paths and not scope_path_errors:
        errors.extend(_scope_errors(state_path, state, root, allowed_paths))
    return errors
