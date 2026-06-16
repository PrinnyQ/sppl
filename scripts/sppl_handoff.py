#!/usr/bin/env python3
"""Generate deterministic SPPL handoff context from OpenSpec and Superpowers artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _handoff import collect_handoff_sources, context_hash, display_path  # noqa: E402
from _yaml_io import append_trace, change_dir_for_state, dotted_set, machine_dir_for_state, read_yaml, trace_path_for, utc_now, write_yaml  # noqa: E402


def _write_markdown(path: Path, payload: dict[str, Any]) -> None:
    lines = [
        f"# SPPL {payload['mode_label']} Handoff",
        "",
        f"Change: `{payload['change']}`",
        f"Generated: `{payload['generated_at']}`",
        f"Context hash: `{payload['context_hash']}`",
        "",
        "## Sources",
        "",
    ]
    for item in payload["sources"]:
        lines.append(f"- `{item['path']}` sha256=`{item['sha256']}` bytes={item['bytes']} lines={item['lines']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_handoff(state_path: Path, update_state: bool, root: Path, mode: str = "design") -> dict[str, Any]:
    state = read_yaml(state_path)
    change = state.get("change", {}) if isinstance(state.get("change"), dict) else {}
    change_name = str(change.get("name") or change_dir_for_state(state_path).name)
    sources = collect_handoff_sources(state, state_path, root, mode)
    if not sources:
        raise SystemExit(f"No {mode} handoff sources found")

    handoff_hash = context_hash(sources)
    out_dir = machine_dir_for_state(state_path) / "handoff"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = "pre-design-context" if mode == "pre-design" else "design-context"
    json_path = out_dir / f"{stem}.json"
    md_path = out_dir / f"{stem}.md"
    mode_label = "Pre-Design" if mode == "pre-design" else "Design"
    payload: dict[str, Any] = {
        "schema_version": 1,
        "kind": f"sppl-{mode}-handoff",
        "mode": mode,
        "mode_label": mode_label,
        "change": change_name,
        "generated_at": utc_now(),
        "context_hash": handoff_hash,
        "sources": sources,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_markdown(md_path, payload)

    if update_state and mode == "design":
        dotted_set(state, "handoff.design_context", display_path(json_path, root))
        dotted_set(state, "handoff.hash", handoff_hash)
        dotted_set(state, "handoff.generated_at", payload["generated_at"])
        write_yaml(state_path, state)

    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase=str(state.get("phase") or "design"),
        type="sppl-pre-design-handoff" if mode == "pre-design" else "sppl-handoff",
        artifact=display_path(json_path, root),
        hash=handoff_hash,
    )

    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SPPL handoff context")
    parser.add_argument("--state", required=True, help="Path to openspec/changes/<name>/.sppl/state.yaml")
    parser.add_argument("--mode", choices=["pre-design", "design"], default="design", help="Handoff source set and output file names")
    parser.add_argument("--update-state", action="store_true", help="Write handoff path/hash back to .sppl.yaml")
    args = parser.parse_args()

    payload = generate_handoff(Path(args.state), args.update_state, Path.cwd(), args.mode)
    filename = "pre-design-context.json" if args.mode == "pre-design" else "design-context.json"
    print(f"{filename} {payload['context_hash']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
