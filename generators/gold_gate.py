"""One-command Gold Gate CLI: python -m generators.gold_gate --family <f>|--all."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from generators.gold_core.shortcuts import run_shortcut_suite
from generators.spec_lint import lint_all

FAMILY_REGISTRY: dict[str, dict[str, str]] = {
    "kestrel_reconcile": {"dir": "out/high_roi_private/kestrel_reconcile", "recipe": "reconciliation-messy", "spec": "reconcile_house_rules_v2.yaml"},
    "vespera_doc_to_json": {"dir": "out/high_roi_private/vespera_doc_to_json", "recipe": "doc-to-json", "spec": "doc_schema_v2.yaml"},
    "vespera_tools": {"dir": "out/high_roi_private/vespera_tools", "recipe": "tool-router", "spec": "private_tool_catalog_v2.yaml"},
    "vespera_support": {"dir": "out/high_roi_private/vespera_support", "recipe": "support-escalation", "spec": "support_policy_v2.yaml"},
    "support_escalation": {"dir": "out/text/support_escalation", "recipe": "support-escalation", "spec": ""},
    "reconciliation_messy": {"dir": "out/text/reconciliation_messy", "recipe": "reconciliation-messy", "spec": ""},
    "tool_router": {"dir": "out/text/tool_router", "recipe": "tool-router", "spec": ""},
    "lecture_advisor": {"dir": "out/text/lecture_advisor", "recipe": "lecture-advisor", "spec": ""},
    "api_snippets": {"dir": "out/text/api_snippets", "recipe": "api-snippets", "spec": ""},
    "sql_challenge": {"dir": "out/text/sql_challenge", "recipe": "sql-query", "spec": ""},
    "mm_purchase_orders": {"dir": "out/multimodal/purchase_orders", "recipe": "doc-to-json", "spec": ""},
    "mm_payroll_stubs": {"dir": "out/multimodal/payroll_stubs", "recipe": "doc-to-json", "spec": ""},
    "mm_insurance_claims": {"dir": "out/multimodal/insurance_claims", "recipe": "doc-to-json", "spec": ""},
    "mm_shipping_manifests": {"dir": "out/multimodal/shipping_manifests", "recipe": "doc-to-json", "spec": ""},
    "mm_medical_billing": {"dir": "out/multimodal/medical_billing", "recipe": "doc-to-json", "spec": ""},
}


def _read_jsonl(p: Path) -> list[dict[str, Any]]:
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def _run_schema_validate(recipe: str, dataset_path: Path) -> dict[str, Any]:
    cmd = ["uv", "run", "train", "data", "validate", "--recipe", recipe, "--dataset", str(dataset_path), "--method", "lora", "--json"]
    res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
    try:
        return json.loads(res.stdout)
    except Exception:
        return {"valid": False, "errors": [res.stderr[:300] or res.stdout[:300]]}


def evaluate_family(family: str, spec_lint_res: dict[str, Any]) -> dict[str, Any]:
    meta = FAMILY_REGISTRY[family]
    fdir = ROOT / meta["dir"]
    te_path = fdir / "train_eval.jsonl"
    ch_path = fdir / "challenge.jsonl"
    te = _read_jsonl(te_path)
    ch = _read_jsonl(ch_path)
    tr = [r for r in te if r.get("split") == "train"]

    # Gate 1: Spec lint (if private spec exists)
    spec_ok = True
    if meta["spec"]:
        spec_ok = bool(spec_lint_res["specs"].get(meta["spec"], {}).get("ok", False))

    # Gate 2: Schema validation via train data validate
    val = _run_schema_validate(meta["recipe"], te_path) if te_path.exists() else {"valid": False}
    schema_ok = bool(val.get("valid", False))

    # Gate 3: Quarantine + Provenance + Gold Anchor check (for migrated families)
    quar = _read_jsonl(fdir / "quarantine" / "rejected.jsonl")
    prov_exists = (fdir / "provenance.jsonl").exists()
    anchor_exists = (fdir / "gold_anchor_60.jsonl").exists()

    # Gate 4: 5-metric Shortcut Suite (< 0.70 hard gate!)
    sc = run_shortcut_suite(family, tr, ch)
    shortcut_ok = bool(sc["passed"])

    # Overall verdict
    reasons = []
    if not spec_ok:
        reasons.append("spec_lint_failed")
    if not schema_ok:
        reasons.append("schema_validate_failed")
    if not shortcut_ok:
        reasons.append(f"shortcut_ge_70pct(max={sc['max_score']})")
    passed = len(reasons) == 0

    return {
        "family": family,
        "recipe": meta["recipe"],
        "passed": passed,
        "reasons": reasons,
        "train_rows": len(tr),
        "eval_rows": len(te) - len(tr),
        "challenge_rows": len(ch),
        "quarantined_rows": len(quar),
        "spec_ok": spec_ok,
        "schema_ok": schema_ok,
        "shortcut_ok": shortcut_ok,
        "shortcuts": sc["scores"],
        "max_shortcut": sc["max_score"],
        "has_provenance": prov_exists,
        "has_gold_anchor": anchor_exists,
    }


def write_quality_report(results: list[dict[str, Any]], spec_lint_res: dict[str, Any]) -> None:
    trial = ROOT / "trial" / "20261230"
    trial.mkdir(parents=True, exist_ok=True)
    now_pt = datetime.now().strftime("%Y-%m-%d %H:%M PT")
    (trial / "quality_report.json").write_text(
        json.dumps({"generated_at_pt": now_pt, "spec_lint": spec_lint_res, "families": results}, indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        "# Gold-Standard Quality Report (`python -m generators.gold_gate`)",
        "",
        f"**Updated:** {now_pt}  ",
        f"**Spec Lint:** {'PASS' if spec_lint_res['all_ok'] else 'FAIL'} ({len(spec_lint_res['specs'])} specs checked)  ",
        "**Hard Shortcut Threshold:** ALL 5 baselines (`regex`, `nn_ngram_3`, `baselines.py`, `majority`, `empty`) MUST be **< 70%** on `challenge.jsonl`.",
        "",
        "| Family | Recipe | Train / Eval / Chal | Quar | Spec | Schema | Regex | nn-3g | Base.py | Maj | Gold Anchor | Verdict |",
        "|---|---|---|---:|---|---|---:|---:|---:|---:|---|---|",
    ]
    for r in results:
        sc = r["shortcuts"]
        v = "**PASS**" if r["passed"] else f"**FAIL** ({', '.join(r['reasons'])})"
        lines.append(
            f"| `{r['family']}` | `{r['recipe']}` | {r['train_rows']}/{r['eval_rows']}/{r['challenge_rows']} | "
            f"{r['quarantined_rows']} | {'OK' if r['spec_ok'] else 'FAIL'} | {'OK' if r['schema_ok'] else 'FAIL'} | "
            f"{sc['regex_template_baseline']:.1%} | {sc['nn_ngram_3_retrieval']:.1%} | {sc['baselines_py_rule']:.1%} | "
            f"{sc['majority_baseline']:.1%} | {'60r' if r['has_gold_anchor'] else 'pending'} | {v} |"
        )
    (trial / "QUALITY_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", type=str, default=None)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    spec_res = lint_all(sync=False)
    fams = list(FAMILY_REGISTRY.keys()) if args.all else ([args.family] if args.family else list(FAMILY_REGISTRY.keys()))
    results = [evaluate_family(f, spec_res) for f in fams]
    write_quality_report(results, spec_res)
    print(json.dumps({"spec_lint_ok": spec_res["all_ok"], "results": results}, indent=2))
    if not spec_res["all_ok"] or not all(r["passed"] for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
