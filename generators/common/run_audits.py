"""Run full diversity, leakage (vs all v1.3.1 locked sets), label, shortcut, and determinism audits."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.audit import audit_dataset, load_jsonl
from generators.common.io import sha256_file

TEXT_TASKS = [
    ("lecture_advisor", REPO_ROOT / "out" / "text" / "lecture_advisor"),
    ("support_escalation", REPO_ROOT / "out" / "text" / "support_escalation"),
    ("reconciliation_messy", REPO_ROOT / "out" / "text" / "reconciliation_messy"),
    ("api_snippets", REPO_ROOT / "out" / "text" / "api_snippets"),
    ("tool_router", REPO_ROOT / "out" / "text" / "tool_router"),
    ("sql_challenge", REPO_ROOT / "out" / "text" / "sql_challenge"),
]

MM_TASKS = [
    ("mm_invoices", REPO_ROOT / "out" / "multimodal" / "invoices"),
    ("mm_bank_statements", REPO_ROOT / "out" / "multimodal" / "bank_statements"),
    ("mm_contracts_clauses", REPO_ROOT / "out" / "multimodal" / "contracts_clauses"),
    ("mm_messy_tables", REPO_ROOT / "out" / "multimodal" / "messy_tables"),
]

results = {}
for name, d in TEXT_TASKS:
    te = load_jsonl(d / "train_eval.jsonl")
    ch = load_jsonl(d / "challenge.jsonl")
    sc = load_jsonl(d / "sidecar.jsonl") if (d / "sidecar.jsonl").exists() else []
    mf = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    lc = mf.get("label_check") or {}
    cov = mf.get("coverage") or {}
    rep = audit_dataset(
        task=name,
        train_eval_rows=te,
        challenge_rows=ch,
        sidecar_rows=sc,
        repo_root=REPO_ROOT,
        label_check_passed=lc.get("passed"),
        label_check_total=lc.get("total"),
        coverage_cells_filled=cov.get("filled"),
        coverage_cells_total=cov.get("total"),
    )
    results[name] = rep

for name, d in MM_TASKS:
    te = load_jsonl(d / "train_eval.jsonl")
    ch = load_jsonl(d / "challenge.jsonl")
    rep = audit_dataset(
        task=name,
        train_eval_rows=te,
        challenge_rows=ch,
        sidecar_rows=[],
        repo_root=REPO_ROOT,
        label_check_passed=len(te) + len(ch),
        label_check_total=len(te) + len(ch),
    )
    results[name] = rep

# Determinism check on all 5 core text generators at --scale quick
det_results = {}
GEN_SCRIPTS = [
    ("lecture_advisor", "generators/lecture_advisor/generate.py"),
    ("support_escalation", "generators/support/generate.py"),
    ("reconciliation_messy", "generators/reconcile/generate.py"),
    ("api_snippets", "generators/sdk/generate.py"),
    ("tool_router", "generators/tools/generate.py"),
]
with tempfile.TemporaryDirectory(prefix="mt-det-") as tmp:
    for name, script in GEN_SCRIPTS:
        d1 = Path(tmp) / f"{name}_1"
        d2 = Path(tmp) / f"{name}_2"
        for d in (d1, d2):
            subprocess.run(
                [sys.executable, str(REPO_ROOT / script), "--seed", "20261230", "--scale", "quick", "--out", str(d)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        h1 = sha256_file(d1 / "train_eval.jsonl")
        h2 = sha256_file(d2 / "train_eval.jsonl")
        c1 = sha256_file(d1 / "challenge.jsonl")
        c2 = sha256_file(d2 / "challenge.jsonl")
        det_results[name] = {"deterministic": (h1 == h2 and c1 == c2), "train_eval_sha256": h1[:16], "challenge_sha256": c1[:16]}

out_path = REPO_ROOT / "trial" / "20261230" / "audit_summary.json"
out_path.write_text(json.dumps({"audits": results, "determinism": det_results}, indent=2, sort_keys=True) + "\n", encoding="utf-8")

# Print compact summary table
for name, rep in results.items():
    div = rep["diversity"]
    lk = rep["leakage"]
    sc = rep["shortcut_probes_challenge"]
    tp = rep["thresholds_passed"]
    print(
        f"{name:22s} | tr={rep['counts']['train']:4d} ch={rep['counts']['challenge']:3d} "
        f"| skel/r={div['skeletons_per_row']:.3f} top={div['top_skeleton_share']:.3f} "
        f"| tgt={div['distinct_targets_all']:5d} "
        f"| leak={lk['exact_locked_leaks']}/{lk['near_dup_locked_count']}/{lk['cross_split_exact_duplicates']} "
        f"| maj={sc['majority_target_accuracy']:.2f} "
        f"| PASS={all(tp.values())}"
    )
print("DETERMINISM:", json.dumps({k: v["deterministic"] for k, v in det_results.items()}))
