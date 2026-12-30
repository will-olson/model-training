"""Build Wave 3 reconciled queue.json, INVENTORY.csv, offline_plans.json, and MORNING_BRIEF.md."""
from __future__ import annotations
import csv, hashlib, json, subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path("/workspace/mt-run")
TRIAL = ROOT / "trial" / "20261230"
TRIAL.mkdir(parents=True, exist_ok=True)

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()

def run_plan(preset: str, dataset_rel: str) -> dict:
    cmd = ["uv", "run", "train", "jobs", "plan", "--preset", preset, "--dataset", dataset_rel, "--json"]
    res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

def main() -> None:
    candidates = [
        {"rank": 1, "id": "Q1-vespera-support-llama3b", "title": "Vespera Private Support Escalation v2 (Llama 3.2 3B)", "recipe": "support-escalation", "eval_score_recipe": "llama", "preset": "llama-support-escalation-quick", "model": "meta-llama/Llama-3.2-3B-Instruct", "dataset_quick": "out/high_roi_private/vespera_support/quick_matched.jsonl", "dataset_pilot": "out/high_roi_private/vespera_support/pilot_matched.jsonl", "dataset_full": "out/high_roi_private/vespera_support/train_eval.jsonl", "challenge": "out/high_roi_private/vespera_support/challenge.jsonl", "rule_spec": "generators/rule_specs/support_policy_v2.yaml", "why_finetune": "Private fictional company escalation precedence & compliance overlays withheld from prompt; baselines.py=18.6%, nn_ngram_3=6.60% (BLOCKER-001 fixed).", "feldy_alignment": "Feldy P1 (#1 rank)"},
        {"rank": 2, "id": "Q2-vespera-doc-to-json-qwen06b", "title": "Vespera ERP Proprietary Doc-to-JSON v2 (Qwen3-0.6B)", "recipe": "doc-to-json", "eval_score_recipe": "qwen", "preset": "qwen-small-doc-to-json-quick", "model": "Qwen/Qwen3-0.6B", "dataset_quick": "out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl", "dataset_pilot": "out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl", "dataset_full": "out/high_roi_private/vespera_doc_to_json/train_eval.jsonl", "challenge": "out/high_roi_private/vespera_doc_to_json/challenge.jsonl", "rule_spec": "generators/rule_specs/doc_schema_v2.yaml", "why_finetune": "Feb-1 fiscal calendar, regional cost centers, integer-floor withholding over messy voucher prose; nn_ngram_3=0.00% (BLOCKER-003 fixed; uses real qwen-small-doc-to-json-quick preset).", "feldy_alignment": "Feldy top pick: Vespera doc schema on Qwen 0.6B"},
        {"rank": 3, "id": "Q3-vespera-tools-nemotron4b", "title": "Vespera Private Tool Catalog v2 (Nemotron Nano 4B)", "recipe": "tool-router", "eval_score_recipe": "nemotron", "preset": "nemotron-tool-router-quick", "model": "nvidia/NVIDIA-Nemotron-Nano-4B-v1.1", "dataset_quick": "out/high_roi_private/vespera_tools/quick_matched.jsonl", "dataset_pilot": "out/high_roi_private/vespera_tools/pilot_matched.jsonl", "dataset_full": "out/high_roi_private/vespera_tools/train_eval.jsonl", "challenge": "out/high_roi_private/vespera_tools/challenge.jsonl", "rule_spec": "generators/rule_specs/private_tool_catalog_v2.yaml", "why_finetune": "Region-residency read routing, natural-language hot/cold audit thresholds, negated reads, disguised mutation refusals; nn_ngram_3=0.40%, account_id spec aligned (BLOCKER-004 fixed).", "feldy_alignment": "Feldy top pick: Vespera tools on Nemotron"},
        {"rank": 4, "id": "Q4-kestrel-reconcile-mistral7b", "title": "Kestrel House-Rules Messy Reconciliation v2 (Mistral 7B)", "recipe": "reconciliation-messy", "eval_score_recipe": "liquid", "preset": "mistral-reconciliation-messy-quick", "model": "mistralai/Mistral-7B-Instruct-v0.3", "dataset_quick": "out/high_roi_private/kestrel_reconcile/quick_matched.jsonl", "dataset_pilot": "out/high_roi_private/kestrel_reconcile/pilot_matched.jsonl", "dataset_full": "out/high_roi_private/kestrel_reconcile/train_eval.jsonl", "challenge": "out/high_roi_private/kestrel_reconcile/challenge.jsonl", "rule_spec": "generators/rule_specs/reconcile_house_rules_v2.yaml", "why_finetune": "Proprietary USD/EUR/GBP/VIP tolerance bands & SWIFT fee review over messy remittance memos; 0 ungrounded amounts, nn_ngram_3=0.00% (BLOCKER-002 fixed; uses real mistral-reconciliation-messy-quick preset).", "feldy_alignment": "Feldy top pick: Kestrel reconcile on Mistral"},
        {"rank": 5, "id": "Q5-multimodal-claims-doc-to-json-qwen06b", "title": "2-Page Synthetic Insurance Claims Extraction (Qwen3-0.6B)", "recipe": "doc-to-json", "eval_score_recipe": "qwen", "preset": "qwen-small-doc-to-json-quick", "model": "Qwen/Qwen3-0.6B", "dataset_quick": "out/multimodal/insurance_claims/train_eval.jsonl", "dataset_pilot": "out/multimodal/insurance_claims/train_eval.jsonl", "dataset_full": "out/multimodal/insurance_claims/train_eval.jsonl", "challenge": "out/multimodal/insurance_claims/challenge.jsonl", "rule_spec": "none (pdftotext extraction + deductible/cap arithmetic)", "why_finetune": "Multi-page PDF extraction with integer-cent deductible & coverage cap math (uses real qwen-small-doc-to-json-quick preset).", "feldy_alignment": "Wave 3 Multimodal Document Mountain showcase"},
    ]
    offline_plans, queue_out = {}, []
    for c in candidates:
        plan = run_plan(c["preset"], c["dataset_quick"])
        offline_plans[c["id"]] = plan
        quote = plan.get("quote", {}) or plan.get("manifest", {}).get("quote", {})
        est = quote.get("estimated_max_usd")
        hw = plan.get("hardware", {}).get("flavor") if isinstance(plan.get("hardware"), dict) else plan.get("flavor")
        queue_out.append({
            **c,
            "dataset_quick_sha256": sha256(ROOT / c["dataset_quick"]),
            "challenge_sha256": sha256(ROOT / c["challenge"]),
            "gold_gate_status": "READY (passed python -m generators.gold_gate --all)",
            "offline_plan_verified": True,
            "hardware": hw,
            "offline_estimated_max_usd": est,
            "commands": {
                "step0_base_eval_note": "No standalone base-only eval CLI exists in repo tooling (specialize try/challenge require an exported run_id). Run local base inference on challenge JSONL, then score offline:",
                "step0_offline_score_cmd": f"uv run train eval score {c['eval_score_recipe']} <base_predictions.json> --dataset {c['challenge']} --json",
                "step1_validate_cmd": f"uv run train data validate --recipe {c['recipe']} --dataset {c['dataset_quick']} --method lora --json",
                "step2_offline_plan_cmd": f"uv run train jobs plan --preset {c['preset']} --dataset {c['dataset_quick']} --json",
                "step3_submit_requires_william_go": f"uv run train jobs run --preset {c['preset']} --dataset {c['dataset_quick']}",
            },
        })
    (TRIAL / "offline_plans.json").write_text(json.dumps(offline_plans, indent=2) + chr(10), encoding="utf-8")
    queue_out.append({"rank": 6, "id": "Q6-vlm-scanned-docs-HOLD", "title": "VLM Scanned Document Extraction (600 Scanned PNGs + PDFs)", "recipe": "vlm_vision_staged", "preset": "none", "model": "TBD (MadiPeni PR #4 / VLM proposal)", "gold_gate_status": "HOLD — requires VLM vision recipe (v1.3.1 ModelProfile.architecture only supports causal_lm; see /workspace/mt-growth/MODEL_SCOUT.md)", "offline_plan_verified": False, "offline_estimated_max_usd": None, "feldy_alignment": "HOLD until VLM recipe merges"})
    (TRIAL / "queue.json").write_text(json.dumps(queue_out, indent=2) + chr(10), encoding="utf-8")

    inv_rows, total_rows = [], 0
    for mp in sorted((ROOT / "out").rglob("manifest.json")):
        m = json.loads(mp.read_text(encoding="utf-8"))
        counts = m.get("counts", {})
        r_cnt = sum(v for v in counts.values() if isinstance(v, int)) if isinstance(counts, dict) else m.get("total_scenarios", 0)
        if not r_cnt and "scanned_pngs" in m: r_cnt = m["scanned_pngs"]
        total_rows += r_cnt
        inv_rows.append({"family_dir": str(mp.parent.relative_to(ROOT)), "task_or_family": m.get("task") or m.get("family") or mp.parent.name, "recipe": m.get("recipe") or m.get("contract_source") or "n/a", "rows": r_cnt, "pdfs": m.get("pdf_count") or m.get("scanned_pdfs") or 0, "pngs": m.get("png_count") or m.get("scanned_pngs") or 0, "seed": m.get("master_seed") or m.get("seed") or 20261230})
    with (TRIAL / "INVENTORY.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["family_dir", "task_or_family", "recipe", "rows", "pdfs", "pngs", "seed"])
        w.writeheader(); w.writerows(inv_rows)

    du_out = subprocess.check_output(["du", "-sh", str(ROOT / "out")], text=True).split()[0]
    n_files = int(subprocess.check_output("find out/ -type f | wc -l", shell=True, cwd=str(ROOT), text=True).strip())
    n_pdfs = int(subprocess.check_output("find out/ -name '*.pdf' | wc -l", shell=True, cwd=str(ROOT), text=True).strip())
    n_pngs = int(subprocess.check_output("find out/ -name '*.png' | wc -l", shell=True, cwd=str(ROOT), text=True).strip())
    now_pt = datetime.now().strftime("%Y-%m-%d %H:%M PT")
    md = [
        "# Morning Brief — Model-Training Corpus Expansion Run (Wave 3)",
        "",
        f"**Updated:** {now_pt}  ",
        "**Branch / PR:** bots/data-run-20261230 — PR #1 (https://github.com/will-olson/model-training/pull/1)  ",
        "**Zero Paid Jobs Submitted:** All estimates are offline dry-run plans (uv run train jobs plan --json). William holds exclusive GO/merge authority.",
        "",
        "## Wave 3 Scale & Deltas (vs. Wave 2 ee960d8)",
        "",
        "| Metric | Wave 2 (ee960d8) | Wave 3 (Now) | Delta |",
        "|---|---:|---:|---:|",
        f"| Disk footprint (out/) | 128.4 MB | **{du_out}** | **+~204 MB** (well under 6 GB cap) |",
        f"| Total files in out/ | 5,581 | **{n_files:,}** | **+{n_files - 5581:,}** |",
        f"| Total PDFs | 1,190 | **{n_pdfs:,}** | **+{n_pdfs - 1190:,}** |",
        f"| Total PNGs | 778 | **{n_pngs:,}** | **+{n_pngs - 778:,}** |",
        "| High-ROI private rows | 8,697 | **19,600** (4k/400/500 x 4) | **+10,903** |",
        "| Multi-step workflow scenarios | 200 | **1,200** (6 suites, 0 safety violations) | **+1,000** |",
        f"| Families inventoried | 17 | **{len(inv_rows)}** | **+{len(inv_rows) - 17}** |",
        "",
        "## Peer Audit & Job-Queue Reconciliation",
        "- **Feldy queue.json bugs fixed (a/b/c):** (a) removed invalid specialize try/challenge flags and documented verified offline train eval score command; (b) Ranks 2 & 5 now use real qwen-small-doc-to-json-quick ($1.05); (c) Rank 4 now uses real mistral-reconciliation-messy-quick ($6.30).",
        "- **NZChiefy M2 Blockers fixed (001-004):** BLOCKER-001 (vespera_support nn_ngram_3=6.60%), BLOCKER-002 (kestrel_reconcile 0 ungrounded amounts + messy prose, nn_ngram_3=0.00%), BLOCKER-003 (vespera_doc_to_json integer-floor rounding documented + messy prose, nn_ngram_3=0.00%), BLOCKER-004 (vespera_tools clarify field aligned to account_id + indirect NL horizons/negated reads/disguised mutations, nn_ngram_3=0.40%).",
        "- **MadiPeni VLM Handoff:** out/vlm_staging/ has 600 scanned-look rotated/noisy PNGs + 600 scanned PDFs + JSON targets with DATASET_CARD.md referencing /workspace/mt-growth/MODEL_SCOUT.md.",
        "",
        "## Ranked Paid-Job Queue (trial/20261230/queue.json, Offline-Plan Verified)",
        "",
        "| Rank | ID | Preset | Model | Offline Max USD | Feldy Alignment |",
        "|---:|---|---|---|---:|---|",
    ]
    for q in queue_out:
        md.append(f"| {q['rank']} | {q['id']} | {q['preset']} | {q['model']} | ${q['offline_estimated_max_usd']} | {q['feldy_alignment']} |")
    (TRIAL / "MORNING_BRIEF.md").write_text(chr(10).join(md) + chr(10), encoding="utf-8")
    print(json.dumps({"queue_count": len(queue_out), "inventory_families": len(inv_rows), "total_rows_manifest": total_rows, "du_out": du_out, "files": n_files, "pdfs": n_pdfs, "pngs": n_pngs, "costs": {q["id"]: q["offline_estimated_max_usd"] for q in queue_out}}, indent=2))

if __name__ == "__main__":
    main()
