"""Stable digests for SPPL runtime behavior and deterministic evaluations."""

from __future__ import annotations

import hashlib
from pathlib import Path


NON_BEHAVIOR_TOP_LEVEL = {
    "CHANGELOG.md",
    "THIRD_PARTY_NOTICES.md",
    "doc",
    "evals",
    "tmp",
}
IGNORED_PARTS = {"__pycache__", ".flywheel"}


def _digest_files(root: Path, files: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(files):
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def behavior_files(root: Path) -> list[Path]:
    return [
        path
        for path in root.rglob("*")
        if path.is_file()
        and path.relative_to(root).parts[0] not in NON_BEHAVIOR_TOP_LEVEL
        and not any(part in IGNORED_PARTS for part in path.parts)
        and path.suffix != ".pyc"
    ]


def evaluation_files(root: Path) -> list[Path]:
    evals = root / "evals"
    return [
        path
        for path in evals.rglob("*")
        if path.is_file()
        and not any(part in IGNORED_PARTS for part in path.parts)
        and path.suffix != ".pyc"
    ]


def skill_digest(root: Path) -> str:
    return _digest_files(root, behavior_files(root))


def evaluation_digest(root: Path) -> str:
    return _digest_files(root, evaluation_files(root))
