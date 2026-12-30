"""Hold-aware wrapper around offline `train jobs plan`.

Refuses to plan a dataset whose family manifest or queue entry is HOLD.
Does not submit jobs and does not spend money.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "trial" / "20261230" / "queue.json"


def _is_hold(value: object) -> bool:
    text = str(value or "").strip().lower()
    return text.startswith("hold") or text.startswith("ineligible") or text in {"true", "1"}


def hold_reason(dataset: Path) -> str | None:
    family_dir = dataset if dataset.is_dir() else dataset.parent
    manifest = family_dir / "manifest.json"
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except Exception:
            data = {}
        if _is_hold(data.get("eligibility")) or _is_hold(data.get("hold")):
            return f"manifest HOLD for {family_dir.name}"
    if QUEUE.exists():
        queue = json.loads(QUEUE.read_text(encoding="utf-8"))
        resolved = dataset.resolve()
        for entry in queue:
            if not _is_hold(entry.get("queue_status")):
                continue
            for key in ("dataset_full", "dataset_quick", "dataset_pilot", "challenge"):
                raw = entry.get(key)
                if not raw:
                    continue
                candidate = (ROOT / raw).resolve() if not Path(raw).is_absolute() else Path(raw).resolve()
                if candidate == resolved or candidate.parent == resolved.parent:
                    return f"queue HOLD for {entry.get('id')}"
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m generators.jobs_plan", description="Plan a training job offline, refusing HOLD families.")
    ap.add_argument("--dataset", "-d", type=Path, required=True)
    args, rest = ap.parse_known_args(argv)
    reason = hold_reason(args.dataset)
    if reason:
        print(json.dumps({"planned": False, "hold": True, "error": reason, "dataset": str(args.dataset)}))
        return 2
    cmd = ["uv", "run", "train", "jobs", "plan", "--dataset", str(args.dataset), *rest]
    proc = subprocess.run(cmd, cwd=ROOT)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
