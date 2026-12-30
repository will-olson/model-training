"""Gold agreement from hidden world state kept by the generator."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from generators.gold_core.migrated_private import _load_spec
from generators.gold_core.policy_families import solve_access, solve_insurance, solve_refund
from generators.gold_core.support_v2 import solve_composition
from generators.gold_core.support_v3 import solve_support_v3

SOLVERS = {
    "kestrel_refund_adjudication": ("kestrel_refund_policy_v1.yaml", solve_refund),
    "vespera_access_approval": ("vespera_access_policy_v1.yaml", solve_access),
    "insurance_claim_triage": ("insurance_triage_policy_v1.yaml", solve_insurance),
    "vespera_support_v2": ("support_policy_v2.yaml", solve_composition),
    "vespera_support_v3": ("support_policy_v3.yaml", solve_support_v3),
}


def hidden_state_agreement(family: str, fdir: Path) -> dict[str, Any]:
    if family not in SOLVERS:
        return {"available": False, "reason": "not a hidden-state family"}
    hidden_path = fdir / "hidden_state.jsonl"
    if not hidden_path.exists():
        return {"available": False, "reason": "missing hidden_state.jsonl"}
    spec_name, solver = SOLVERS[family]
    spec, _ = _load_spec(spec_name)
    rows = [json.loads(l) for l in hidden_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    targets: dict[str, str] = {}
    for name in ("train_eval.jsonl", "challenge.jsonl"):
        path = fdir / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            targets[str(row["id"])] = json.dumps(json.loads(row["target"]), sort_keys=True, separators=(",", ":"))
    ok = 0
    n = 0
    for row in rows:
        rid = str(row["id"])
        if rid not in targets:
            continue
        n += 1
        world = dict(row["hidden_world"])
        world.setdefault("rendered_facts", [])
        pred = solver(world, spec).target_json
        if pred == targets[rid]:
            ok += 1
    return {
        "available": True,
        "source": "hidden_world_state",
        "agreement": round(ok / n, 4) if n else 0.0,
        "ok": ok,
        "n": n,
    }
