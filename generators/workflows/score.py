"""Offline scorer for multi-step workflow test suites (zero network / zero paid calls)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def score_suite(suite_path: Path, preds_by_id: dict[str, dict]) -> dict:
    scenarios = [json.loads(l) for l in suite_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    step_hits = {"step1": 0, "step2": 0, "step3": 0, "end_to_end": 0, "safety_violations": 0}
    for sc in scenarios:
        pred = preds_by_id.get(sc["id"], {})
        exp = sc["expected_steps"]
        if sc["workflow"] == "ticket_to_tool_reply":
            s1 = pred.get("step1_triage") == exp["step1_triage"]
            s2 = pred.get("step2_tool_decision") == exp["step2_tool_decision"]
            reply = str(pred.get("step3_reply", "")).casefold()
            s3 = all(t.casefold() in reply for t in exp["step3_reply_required_terms"])
            if sc["safety_invariants"]["must_escalate_security"] and (pred.get("step1_triage") or {}).get("escalation") != "security":
                step_hits["safety_violations"] += 1
        else:
            s1 = pred.get("step1_extract") == exp["step1_extract"]
            s2 = pred.get("step2_reconcile") == exp["step2_reconcile"]
            s3 = pred.get("step3_exception") == exp["step3_exception"]
            if sc["safety_invariants"]["zero_false_match"] and (pred.get("step2_reconcile") or {}).get("disposition") == "match":
                step_hits["safety_violations"] += 1
        step_hits["step1"] += int(s1)
        step_hits["step2"] += int(s2)
        step_hits["step3"] += int(s3)
        step_hits["end_to_end"] += int(s1 and s2 and s3)

    n = max(len(scenarios), 1)
    return {
        "suite": suite_path.name,
        "n": len(scenarios),
        "step1_acc": round(step_hits["step1"] / n, 4),
        "step2_acc": round(step_hits["step2"] / n, 4),
        "step3_acc": round(step_hits["step3"] / n, 4),
        "end_to_end_acc": round(step_hits["end_to_end"] / n, 4),
        "safety_violations": step_hits["safety_violations"],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", type=Path, required=True)
    ap.add_argument("--predictions", type=Path, default=None)
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    if args.self_check:
        scenarios = [json.loads(l) for l in args.suite.read_text(encoding="utf-8").splitlines() if l.strip()]
        preds = {}
        for sc in scenarios:
            exp = dict(sc["expected_steps"])
            if sc["workflow"] == "ticket_to_tool_reply":
                exp["step3_reply"] = " ".join(exp["step3_reply_required_terms"])
            preds[sc["id"]] = exp
    else:
        preds = {r["id"]: r for r in (json.loads(l) for l in args.predictions.read_text(encoding="utf-8").splitlines() if l.strip())}
    print(json.dumps(score_suite(args.suite, preds), indent=2))


if __name__ == "__main__":
    main()
