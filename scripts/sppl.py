#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""SPPL launcher.

This wrapper is intentionally written with syntax that runs on Python 2.7
and any Python 3.x. Its single job is to locate a Python 3.10+ interpreter
and re-exec the real SPPL script under that interpreter.

Why this exists: the real scripts (sppl_state.py, sppl_guard.py,
sppl_doctor.py, sppl_handoff.py, sppl_score.py, sppl_archive.py) start with
``from __future__ import annotations`` and use modern type hints. On
Python <3.7 they fail at *parse time*, before any runtime version check
can help. Agents must call this launcher instead of the real scripts so
that an old default ``python3`` cannot derail an SPPL run.

Usage:
    python skills/sppl/scripts/sppl.py state init --change-dir ... --change-name ... --workflow full
    python skills/sppl/scripts/sppl.py guard --state ...
    python skills/sppl/scripts/sppl.py doctor --state ... --snapshot --out ... --update-state
    python skills/sppl/scripts/sppl.py handoff --state ... --update-state
    python skills/sppl/scripts/sppl.py summary --state ... --out ... --update-state
    python skills/sppl/scripts/sppl.py score --state ... --out ... --update-state
    python skills/sppl/scripts/sppl.py archive --state ...
    python skills/sppl/scripts/sppl.py openspec validate --state ...
    python skills/sppl/scripts/sppl.py codebase status --root .
    python skills/sppl/scripts/sppl.py status --root .

The first positional argument selects which real script to run. Everything
after it is forwarded unchanged to that script.

The launcher tries, in order:
  1. The current interpreter (sys.executable) if it is already 3.10+.
  2. ``PY``, ``py -3.12``, ``py -3.11``, ``py -3.10``
     (Windows Python launcher).
  3. ``python3.12`` ... ``python3.10``, ``python3``, ``python``
     (POSIX shells).
The first candidate that reports ``sys.version_info >= (3, 10)`` wins.

If no candidate is found, the launcher prints a clear error and exits 2.
It does *not* fall back to manually authoring ``.sppl.yaml`` or
``trace.jsonl``. Those files MUST be written by the real scripts.
"""

import os
import subprocess
import sys


REAL_SCRIPTS = {
    "state": "sppl_state.py",
    "guard": "sppl_guard.py",
    "build-exit": "sppl_build_exit.py",
    "verify-exit": "sppl_verify_exit.py",
    "review": "sppl_review.py",
    "evidence": "sppl_evidence.py",
    "doctor": "sppl_doctor.py",
    "handoff": "sppl_handoff.py",
    "summary": "sppl_summary.py",
    "score": "sppl_score.py",
    "artifact": "sppl_artifact.py",
    "archive": "sppl_archive.py",
    "audit": "sppl_audit.py",
    "openspec": "sppl_openspec.py",
    "codebase": "sppl_codebase.py",
    "status": "sppl_status.py",
}

REQUIRED = (3, 10)

WIN_LAUNCHER_ARGS = [
    ["py", "-3.12"],
    ["py", "-3.11"],
    ["py", "-3.10"],
    ["py", "-3"],
]

POSIX_NAMES = [
    "python3.12",
    "python3.11",
    "python3.10",
    "python3",
    "python",
]


def _probe_version(cmd):
    """Return the (major, minor) tuple reported by ``cmd`` or None."""
    try:
        out = subprocess.check_output(
            list(cmd) + ["-c", "import sys;print('%d.%d' % sys.version_info[:2])"],
            stderr=subprocess.STDOUT,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    text = out.decode("utf-8", "replace").strip().splitlines()
    if not text:
        return None
    parts = text[-1].split(".")
    if len(parts) < 2:
        return None
    try:
        return (int(parts[0]), int(parts[1]))
    except ValueError:
        return None


def _is_compatible(version):
    return version is not None and version >= REQUIRED


def _candidates():
    yield [sys.executable]
    env_py = os.environ.get("SPPL_PYTHON")
    if env_py:
        yield [env_py]
    if os.name == "nt":
        for cmd in WIN_LAUNCHER_ARGS:
            yield list(cmd)
    for name in POSIX_NAMES:
        yield [name]


def _select_interpreter():
    seen = set()
    last_seen_version = None
    for cmd in _candidates():
        key = tuple(cmd)
        if key in seen:
            continue
        seen.add(key)
        version = _probe_version(cmd)
        if version is not None:
            last_seen_version = version
        if _is_compatible(version):
            return cmd, version
    return None, last_seen_version


def _real_script_path(name):
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, name)


def _print_runtime_error(found_version):
    msg = [
        "SPPL launcher: no Python >= %d.%d interpreter available." % REQUIRED,
    ]
    if found_version is not None:
        msg.append(
            "Highest version probed was %d.%d." % found_version
        )
    msg.extend([
        "",
        "Install Python 3.10+ and either:",
        "  - put it on PATH as one of: " + ", ".join(POSIX_NAMES) + ",",
        "  - on Windows ensure 'py -3' resolves to 3.10+,",
        "  - or set SPPL_PYTHON to an absolute interpreter path.",
        "",
        "Do not hand-edit .sppl/state.yaml or .sppl/trace.jsonl as a workaround.",
        "Stop and ask the user to fix the runtime instead.",
    ])
    sys.stderr.write("\n".join(msg) + "\n")


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        sys.stderr.write(__doc__)
        return 0 if (len(argv) >= 2 and argv[1] in ("-h", "--help")) else 2

    sub = argv[1]
    if sub not in REAL_SCRIPTS:
        sys.stderr.write(
            "SPPL launcher: unknown subcommand %r. Allowed: %s\n"
            % (sub, ", ".join(sorted(REAL_SCRIPTS)))
        )
        return 2

    real_path = _real_script_path(REAL_SCRIPTS[sub])
    if not os.path.isfile(real_path):
        sys.stderr.write("SPPL launcher: missing target script %s\n" % real_path)
        return 2

    interp, version = _select_interpreter()
    if interp is None:
        _print_runtime_error(version)
        return 2

    cmd = list(interp) + [real_path] + list(argv[2:])
    # Use subprocess.call so this works on Python 2.7 and 3.x identically.
    try:
        return subprocess.call(cmd)
    except OSError as exc:
        sys.stderr.write("SPPL launcher: failed to invoke %s: %s\n" % (cmd, exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
