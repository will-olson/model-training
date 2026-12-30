#!/usr/bin/env python3
"""Batch independent audit sweep across all /workspace/mt-run/out/ families:
- schema check
- exact + near-dup + locked-lecture leakage
- group/family leakage
- diversity metrics
- shortcut probes (majority, empty, always not_covered)
- n-gram retrieval baseline (c)
- repo baselines.py + safety.py product gates (where applicable)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/mt-audit/audit_tools")
from common import diversity_metrics, iter_jsonl
from group_leakage_checker import check_sidecar
from leakage_checker import LockedLeakageAuditor
from retrieval_baseline import run_nn_retrieval
from schema_check import check_schema
from shortcut_probes import probe_file

OUT_ROOT = Path("/workspace/mt-run/out")
auditor = LockedLeakageAuditor(ngram_n=5, near_dup_threshold=0.70, warn_threshold=0.60)

FAMILIES = [
    ("lecture_advisor", "text/lecture_advisor", "lecture-advisor", True),
    ("support_escalation", "text/support_escalation", "support-escalation", False),
    ("reconciliation_messy", "text/reconciliation_messy", "reconciliation-messy", False),
    ("api_snippets", "text/api_snippets", "api-snippets", False),
    ("tool_router", "text/tool_router", "tool-router", False),
    ("sql_challenge", "text/sql_challenge", "sql-query", False),
    ("kestrel_reconcile", "high_roi_private/kestrel_reconcile", "reconciliation-messy", False),
    ("vespera_doc_to_json", "high_roi_private/vespera_doc_to_json", "doc-to-json", False),
    ("vespera_support", "high_roi_private/vespera_support", "support-escalation", False),
    ("vespera_tools", "high_roi_private/vespera_tools", "tool-router", False),
    ("mm_bank_statements", "multimodal/bank_statements", "doc-to-json", False),
    ("mm_business_docs", "multimodal/business_docs", "", False),
    ("mm_charts_vlm", "multimodal/charts_vlm", "", False),
    ("mm_contracts_clauses", "multimodal/contracts_clauses", "clause-extract", False),
    ("mm_invoices", "multimodal/invoices", "doc-to-json", False),
    ("mm_messy_tables", "multimodal/messy_tables", "doc-to-json", False),
    ("workflows", "workflows", "", False),
]

results = {}
for fam, rel, recipe, is_lec in FAMILIES:
    fdir = OUT_ROOT / rel
    if not fdir.exists():
        results[fam] = {"missing": True}
        continue
    jsonls = sorted(fdir.glob("*.jsonl"))
    jsons = sorted(fdir.glob("*.json"))
    fam_res = {
        "dir": str(fdir),
        "jsonl_files": [p.name for p in jsonls],
        "json_files": [p.name for p in jsons],
        "files": {},
        "group_leakage": [],
        "retrieval_baseline": None,
    }

    # Find primary train_eval and challenge files
    train_file = None
    challenge_file = None
    for p in jsonls:
        if p.name in ("train_eval.jsonl", "train_aug.jsonl", "data.jsonl"):
            train_file = p
        if "challenge" in p.name:
            challenge_file = p

    for p in jsonls:
        # Skip tiny sample_20/quick_matched/pilot_matched for heavy near-dup if train_eval already covers them,
        # actually check ALL non-sample files for leakage!
        if p.name == "sample_20.jsonl":
            continue
        rows = list(iter_jsonl(p))
        has_std_schema = bool(rows and "prompt" in rows[0] and "target" in rows[0])
        entry = {"rows": len(rows), "has_std_schema": has_std_schema}
        if has_std_schema:
            entry["schema"] = check_schema(p)
            entry["diversity"] = diversity_metrics(rows)
            entry["leakage"] = auditor.check_file(p, is_lecture=is_lec)
            if "challenge" in p.name or p == train_file or len(jsonls) <= 3:
                entry["shortcuts"] = probe_file(p, task=fam)
        fam_res["files"][p.name] = entry

    # Check sidecar/group files for group leakage
    for p in jsons:
        if "group" in p.name or "metadata" in p.name:
            fam_res["group_leakage"].append(check_sidecar(p, recipe=recipe))

    # Retrieval baseline (c): train -> challenge (or train -> eval inside train_eval)
    if train_file and challenge_file:
        fam_res["retrieval_baseline"] = run_nn_retrieval(train_file, challenge_file)
    elif train_file:
        fam_res["retrieval_baseline"] = run_nn_retrieval(train_file, train_file)

    results[fam] = fam_res

out_path = Path("/workspace/mt-audit/audit_tools/sweep_results.json")
out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

# Print compact summary table
print("=== SWEEP SUMMARY ===")
for fam, r in results.items():
    if r.get("missing"):
        print(f"{fam}: MISSING")
        continue
    # Pick primary file for summary
    files = r["files"]
    primary = files.get("train_eval.jsonl") or files.get("challenge.jsonl") or (next(iter(files.values())) if files else None)
    chall = next((v for k, v in files.items() if "challenge" in k), None)
    leaks = sum(
        v.get("leakage", {}).get("exact_prompt_leaks", 0)
        + v.get("leakage", {}).get("exact_pair_leaks", 0)
        + v.get("leakage", {}).get("near_dup_leaks", 0)
        + v.get("leakage", {}).get("locked_lecture_leaks", 0)
        + v.get("leakage", {}).get("locked_excerpt_leaks", 0)
        for v in files.values()
    )
    warns = sum(v.get("leakage", {}).get("near_dup_warnings_060_070", 0) for v in files.values())
    gleaks = sum(g.get("locked_group_or_family_leaks", 0) for g in r["group_leakage"])
    div = primary.get("diversity", {}) if primary else {}
    sc = (chall or primary or {}).get("shortcuts", {})
    ret = r.get("retrieval_baseline") or {}
    sch = primary.get("schema", {}) if primary else {}
    sch_err = (
        sch.get("missing_required", 0)
        + len(sch.get("extra_columns", {}))
        + sch.get("dup_ids", 0)
        + sch.get("dup_normalized_prompts", 0)
        + sch.get("oversize_gt_32kb", 0)
        + sch.get("secret_pattern_hits", 0)
    )
    print(
        f"{fam:22s} | leaks={leaks}(w={warns}) gleaks={gleaks} schErr={sch_err} "
        f"| skel/r={div.get('skeletons_per_row','-')} top={div.get('top_skeleton_share','-')} distTgt={div.get('distinct_targets','-')} "
        f"| maj={sc.get('majority_target_rate','-')} emp={sc.get('empty_output_rate','-')} nc={sc.get('always_not_covered_semantic_rate','-')} "
        f"| nnRet={ret.get('accuracy','-')}"
    )
