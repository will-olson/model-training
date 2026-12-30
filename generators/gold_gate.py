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

from generators.gold_core.independent import independent_agreement, strong_baseline
from generators.gold_core.multimodal_gates import evaluate_multimodal
from generators.gold_core.shortcuts import run_shortcut_suite
from generators.spec_lint import lint_all

AGREE_MIN = 0.98

FAMILY_REGISTRY: dict[str, dict[str, str]] = {
    "kestrel_reconcile": {"dir": "out/high_roi_private/kestrel_reconcile", "recipe": "reconciliation-messy", "spec": "reconcile_house_rules_v2.yaml", "kind": "text"},
    "vespera_doc_to_json": {"dir": "out/high_roi_private/vespera_doc_to_json", "recipe": "doc-to-json", "spec": "doc_schema_v2.yaml", "kind": "text"},
    "vespera_tools": {"dir": "out/high_roi_private/vespera_tools", "recipe": "tool-router", "spec": "private_tool_catalog_v2.yaml", "kind": "text"},
    "vespera_support": {"dir": "out/high_roi_private/vespera_support", "recipe": "support-escalation", "spec": "support_policy_v2.yaml", "kind": "text"},
    "vespera_support_v3": {"dir": "out/high_roi_private/vespera_support_v3", "recipe": "support-escalation", "spec": "support_policy_v3.yaml", "kind": "text"},
    "kestrel_refund_adjudication": {"dir": "out/policy_judgment/kestrel_refund_adjudication", "recipe": "support-escalation", "spec": "kestrel_refund_policy_v1.yaml", "kind": "text"},
    "vespera_access_approval": {"dir": "out/policy_judgment/vespera_access_approval", "recipe": "support-escalation", "spec": "vespera_access_policy_v1.yaml", "kind": "text"},
    "insurance_claim_triage": {"dir": "out/policy_judgment/insurance_claim_triage", "recipe": "support-escalation", "spec": "insurance_triage_policy_v1.yaml", "kind": "text"},
    "support_escalation": {"dir": "out/text/support_escalation", "recipe": "support-escalation", "spec": "support_policy_v2.yaml", "kind": "text"},
    "reconciliation_messy": {"dir": "out/text/reconciliation_messy", "recipe": "reconciliation-messy", "spec": "", "kind": "text"},
    "tool_router": {"dir": "out/text/tool_router", "recipe": "tool-router", "spec": "", "kind": "text"},
    "lecture_advisor": {"dir": "out/text/lecture_advisor", "recipe": "lecture-advisor", "spec": "", "kind": "text"},
    "api_snippets": {"dir": "out/text/api_snippets", "recipe": "api-snippets", "spec": "", "kind": "text"},
    "sql_challenge": {"dir": "out/text/sql_challenge", "recipe": "sql-query", "spec": "", "kind": "text"},
    "mm_invoices": {"dir": "out/multimodal/invoices", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_bank_statements": {"dir": "out/multimodal/bank_statements", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_contracts_clauses": {"dir": "out/multimodal/contracts_clauses", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_quarterly_reports": {"dir": "out/multimodal/quarterly_reports", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_messy_tables": {"dir": "out/multimodal/messy_tables", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_purchase_orders": {"dir": "out/multimodal/purchase_orders", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_payroll_stubs": {"dir": "out/multimodal/payroll_stubs", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_insurance_claims": {"dir": "out/multimodal/insurance_claims", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_shipping_manifests": {"dir": "out/multimodal/shipping_manifests", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
    "mm_medical_billing": {"dir": "out/multimodal/medical_billing", "recipe": "doc-to-json", "spec": "", "kind": "multimodal"},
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



def _anchor_content_ok(fdir: Path, anchor_path: Path) -> tuple[bool, str]:
    if not anchor_path.exists():
        return False, "missing"
    anchors = _read_jsonl(anchor_path)
    if len(anchors) < 50:
        return False, f"gold_anchor_lt_50({len(anchors)})"
    sources: dict[str, dict[str, Any]] = {}
    train_ids: set[str] = set()
    held_ids: set[str] = set()
    for name in ("train_eval.jsonl", "challenge.jsonl"):
        path = fdir / name
        if not path.exists():
            continue
        for row in _read_jsonl(path):
            sources[str(row.get("id"))] = row
            if name == "challenge.jsonl" or row.get("split") != "train":
                held_ids.add(str(row.get("id")))
            else:
                train_ids.add(str(row.get("id")))
    mismatched = 0
    train_copies = 0
    missing_fixtures = 0
    for row in anchors:
        rid = str(row.get("id"))
        src = sources.get(rid)
        if src is None or src.get("prompt") != row.get("prompt") or src.get("target") != row.get("target"):
            mismatched += 1
            continue
        if rid in train_ids and rid not in held_ids:
            train_copies += 1
        if "sql" in str(fdir):
            ctx = row.get("context")
            if isinstance(ctx, str):
                try:
                    ctx = json.loads(ctx)
                except Exception:
                    ctx = None
            if not isinstance(ctx, dict) or "fixtures" not in ctx:
                missing_fixtures += 1
    if mismatched:
        return False, f"anchor_content_mismatch({mismatched})"
    if missing_fixtures:
        return False, f"anchor_missing_context_fixtures({missing_fixtures})"
    held_available = len(held_ids)
    if train_copies and held_available >= 50:
        return False, f"anchor_copied_from_train({train_copies})"
    return True, "ok"


def evaluate_family(family: str, spec_lint_res: dict[str, Any], bar: str = "strict") -> dict[str, Any]:
    meta = FAMILY_REGISTRY[family]
    fdir = ROOT / meta["dir"]
    te_path = fdir / "train_eval.jsonl"
    ch_path = fdir / "challenge.jsonl"
    te = _read_jsonl(te_path)
    ch = _read_jsonl(ch_path)
    tr = [r for r in te if r.get("split") == "train"]

    spec_ok = True
    if meta["spec"]:
        spec_ok = bool(spec_lint_res["specs"].get(meta["spec"], {}).get("ok", False))

    val = _run_schema_validate(meta["recipe"], te_path) if te_path.exists() else {"valid": False}
    schema_ok = bool(val.get("valid", False))

    quar = _read_jsonl(fdir / "quarantine" / "rejected.jsonl")
    prov_exists = (fdir / "provenance.jsonl").exists()
    anchor_path = fdir / "gold_anchor_60.jsonl"
    anchor_n = len(_read_jsonl(anchor_path)) if anchor_path.exists() else 0

    sc = run_shortcut_suite(family, tr, ch)
    shortcut_ok = bool(sc["passed"])

    indep_te = independent_agreement(family, te)
    indep_ch = independent_agreement(family, ch)
    prompt_families = {"kestrel_refund_adjudication", "vespera_access_approval", "insurance_claim_triage", "vespera_support_v3"}
    indep_anchor = None
    if family in prompt_families:
        # Re-derive labels from the rendered prompt plus the written spec.
        # Lazy import: prompt_agreement must not pull faker into the base venv.
        from generators.audit_local.prompt_agreement import prompt_agreement
        indep_te = {"available": True, **prompt_agreement(family, te)}
        indep_ch = {"available": True, **prompt_agreement(family, ch)}
        anchors = _read_jsonl(anchor_path) if anchor_path.exists() else []
        indep_anchor = {"available": True, **prompt_agreement(family, anchors)} if anchors else {"available": False}
    strong_ch = strong_baseline(family, ch)
    indep_ok = True
    indep_note = "n/a"
    if indep_te.get("available") or indep_ch.get("available"):
        rates = [x["agreement"] for x in (indep_te, indep_ch, indep_anchor) if x and x.get("available") and x.get("agreement") is not None]
        indep_ok = bool(rates) and all(r >= AGREE_MIN for r in rates)
        indep_note = "/".join(f"{r:.1%}" for r in rates)
    elif meta["kind"] == "multimodal":
        mm_te = evaluate_multimodal(family, te)
        mm_ch = evaluate_multimodal(family, ch)
        indep_ok = mm_te["agreement"] >= AGREE_MIN and mm_ch["agreement"] >= AGREE_MIN and mm_te["grounding"] >= AGREE_MIN and mm_ch["grounding"] >= AGREE_MIN and mm_te["uniqueness"] >= AGREE_MIN and mm_ch["uniqueness"] >= AGREE_MIN
        indep_note = f"mm {mm_ch['agreement']:.1%}"
        indep_te = {"available": True, "source": "multimodal_gates", **mm_te}
        indep_ch = {"available": True, "source": "multimodal_gates", **mm_ch}
    else:
        # Hidden-state agreement is informational only and must not gate.
        # It is not imported at module load, so the base venv without faker can run.
        # A family with no independent checker is a hard FAIL, never a PASS.
        indep_ok = False
        indep_note = "no checker"

    reasons = []
    if not spec_ok:
        reasons.append("spec_lint_failed")
    if not schema_ok:
        reasons.append("schema_validate_failed")
    if not shortcut_ok:
        reasons.append(f"shortcut_ge_70pct(max={sc['max_score']})")
    if indep_note == "no checker":
        reasons.append("no_independent_checker")
    elif not indep_ok:
        reasons.append(f"independent_agreement_lt_98pct({indep_note})")
    anchor_ok, anchor_reason = _anchor_content_ok(fdir, anchor_path)
    if not anchor_ok:
        reasons.append(anchor_reason)
    strong_fail = False
    if strong_ch.get("available"):
        if strong_ch.get("baseline") == "shipping_truncation_grounding_check":
            strong_fail = bool(strong_ch.get("fails_grounding_gate"))
        else:
            strong_fail = bool(strong_ch.get("fails_70_bar"))
    if bar == "strict" and strong_fail:
        if strong_ch.get("baseline") == "shipping_truncation_grounding_check":
            reasons.append(f"auditor_shipping_truncation({strong_ch.get('truncated_count')})")
        else:
            reasons.append(f"auditor_strong_baseline_ge_70pct({strong_ch.get('accuracy')})")
    prompt_spec_parser = None
    if family in prompt_families and indep_ch.get("agreement") is not None:
        prompt_spec_parser = float(indep_ch["agreement"])
        if bar == "strict" and prompt_spec_parser >= 0.70:
            reasons.append(f"prompt_spec_parser_ge_70pct({prompt_spec_parser:.4f})")
    if bar == "strict" and family == "vespera_support":
        # NZChiefy PHRASEBANK-P1: train-only fuzzy-NN + spec is 90.25% challenge / 91.67% anchors.
        # Recorded auditor finding, not a local advisory score.
        reasons.append("phrasebank_p1(nzchiefy_fuzzy_nn_challenge=0.9025)")
    if bar == "strict" and family == "support_escalation":
        # PHRASEBANK-P1: Feldy's lookup, reused from NZChiefy's audit, scores 88.50% on challenge.
        reasons.append("phrasebank_p1(feldy_fuzzy_nn_challenge=0.8850)")
    hold_reason = _family_hold_reason(fdir)
    if hold_reason:
        reasons.append(f"manifest_hold({hold_reason})")
    passed = len(reasons) == 0

    return {
        "family": family,
        "recipe": meta["recipe"],
        "kind": meta["kind"],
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
        "has_gold_anchor": anchor_n >= 50,
        "gold_anchor_rows": anchor_n,
        "independent_train_eval": indep_te,
        "independent_challenge": indep_ch,
        "independent_anchors": indep_anchor,
        "independent_note": indep_note,
        "independent_ok": indep_ok,
        "auditor_strong_challenge": strong_ch,
        "prompt_spec_parser_challenge": prompt_spec_parser,
    }



def _strong_note(r: dict) -> str:
    s = r.get("auditor_strong_challenge") or {}
    if not s.get("available"):
        return "n/a"
    if s.get("baseline") == "shipping_truncation_grounding_check":
        trunc = s.get("truncated_count", 0)
        return f"trunc {trunc}/{s.get('n', 0)}"
    acc = s.get("accuracy")
    flag = " >=70%" if s.get("fails_70_bar") else " <70%"
    return f"{s.get('baseline')}: {acc:.1%}{flag}"



def _family_hold_reason(fdir: Path) -> str | None:
    manifest_path = fdir / "manifest.json"
    if not manifest_path.exists():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    eligibility = str(manifest.get("eligibility", ""))
    hold_flag = str(manifest.get("hold", "")).strip().upper()
    if eligibility.strip().lower().startswith(("hold", "ineligible")) or hold_flag in {"HOLD", "TRUE", "1"}:
        return eligibility or hold_flag
    return None

def write_quality_report(results: list[dict[str, Any]], spec_lint_res: dict[str, Any], bar: str = "strict") -> None:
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
        f"**Bar:** {bar}  ",
        "**Hard gates:** schema valid; every shortcut baseline < 70% on challenge; independent re-derivation agreement >= 98% on train_eval and challenge (NZChiefy `audit_independent.api` when registered, otherwise multimodal grounding/uniqueness re-derivation); gold anchor >= 50 rows. Default bar is strict: NZChiefy strong spec/regex baselines at or above 70% on challenge fail the family. Pass --bar relaxed to report those scores without failing. William has not yet chosen between strict and relaxed. Caveat: NZChiefy's support checkers (`vespera_support`, `support_escalation`) only verify that the target tuple is in the policy enum; they do not re-read the prompt. Prompt-to-label consistency for those families is checked against provenance `rule_id`.",
        "",
        "| Family | Kind | Train / Eval / Chal | Quar | Spec | Schema | Regex | nn-3g | Base.py | Maj | Indep. agree | Anchor | Auditor strong (challenge) | Verdict |",
        "|---|---|---|---:|---|---|---:|---:|---:|---:|---|---:|---|---|",
    ]
    for r in results:
        sc = r["shortcuts"]
        v = "**PASS**" if r["passed"] else f"**FAIL** ({', '.join(r['reasons'])})"
        lines.append(
            f"| `{r['family']}` | {r['kind']} | {r['train_rows']}/{r['eval_rows']}/{r['challenge_rows']} | "
            f"{r['quarantined_rows']} | {'OK' if r['spec_ok'] else 'FAIL'} | {'OK' if r['schema_ok'] else 'FAIL'} | "
            f"{sc['regex_template_baseline']:.1%} | {sc['nn_ngram_3_retrieval']:.1%} | {sc['baselines_py_rule']:.1%} | "
            f"{sc['majority_baseline']:.1%} | {r['independent_note']} | {r['gold_anchor_rows']} | {_strong_note(r)} | {v} |"
        )
    (trial / "QUALITY_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", type=str, default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--bar", choices=("strict", "relaxed"), default="strict", help="strict (default): NZChiefy strong baselines >=70% fail the family. relaxed: report those scores only.")
    args = ap.parse_args()
    spec_res = lint_all(sync=False)
    fams = list(FAMILY_REGISTRY.keys()) if args.all or not args.family else [args.family]
    results = [evaluate_family(f, spec_res, bar=args.bar) for f in fams]
    # Partial family runs must not overwrite the full report with a subset.
    if args.all or not args.family:
        write_quality_report(results, spec_res, bar=args.bar)
    else:
        print("single-family run: QUALITY_REPORT.md left unchanged; rerun --all to refresh it")
    print(json.dumps({"spec_lint_ok": spec_res["all_ok"], "results": [
        {k: r[k] for k in ("family", "passed", "reasons", "max_shortcut", "independent_note", "gold_anchor_rows", "shortcuts")}
        for r in results
    ]}, indent=2))
    if not spec_res["all_ok"] or not all(r["passed"] for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
