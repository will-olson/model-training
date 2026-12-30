# Priced Growth Candidates for Feldy Ranking

**Date:** 2026-12-30 (PT)  
**Author:** MadiPeni (Growth)  
**Handoff:** Written to `/workspace/mt-growth/proposals/FELDY_CANDIDATES.md` (and mirrored in repo `proposals/FELDY_CANDIDATES.md`) for parent relay to Feldy (`49fe4ec0-7473-4042-afc9-abf358e3100b`).

## Pricing Sources & Rules
- **HF Jobs training rates (ESTIMATE, offline fallback):** `src/model_training/backends/hf_jobs.py` (`FALLBACK_PER_MINUTE_USD`): `l4x1` = $0.035/min, `a10g-large` = $0.083/min, `a100-large` = $0.140/min, `h200` = $0.200/min. Live rates require `HF_TOKEN` at admission time; no paid commands were run.
- **Step-0 rule:** Every candidate MUST run a base-model eval FIRST as the go/no-go gate before spending GPU minutes on fine-tuning.
- **No fabricated numbers:** All base/post-FT accuracy numbers below are **go/no-go thresholds and pass lines**, not measured results. Serving break-even math is labeled **ESTIMATE** with explicit assumptions.

---

## Ranked Candidate Table (Ready Today on v1.3.1 — Zero `src/` Changes)

| Rank | Candidate ID | Model (Apache 2.0, Ungated) | Job / Data Family (`/workspace/mt-run`) | Step-0 Base Eval Gate (GO if) | FT Method & Tier | Offline `train jobs plan` Quote | Pass Line |
|---|---|---|---|---|---|---|---|
| 1 | `G1-vespera-support-qwen3-8b` | `qwen3-8b` (`Qwen/Qwen3-8B`) | `private-policy-support` (`out/high_roi_private/vespera_support`, 2,500 rows) | Base exact JSON < 0.70 OR critical-miss > 0.02 | `qlora` on `l4x1` (Quick 30m / Pilot 180m) | **$1.05** Quick (verified `6978a196b35b`) / **$6.30** Pilot (EST) | >= 0.90 exact JSON & 0 critical-miss |
| 2 | `G2-doc-to-json-qwen3-4b` | `qwen3-4b` (`Qwen/Qwen3-4B`) | `doc-to-json-pdf` (`vespera_doc_to_json` 1,850 + `mm_invoices` 300) | Base exact JSON < 0.80 OR schema-valid < 0.95 | `lora` on `l4x1` (Quick 30m / Pilot 180m) | **$1.05** Quick (verified `d343a7d7c483`) / **$6.30** Pilot (EST) | >= +15 pp & >= 0.85 exact JSON |
| 3 | `G3-sdk-code-qwen25-coder-7b` | `qwen25-coder-7b` (`Qwen/Qwen2.5-Coder-7B-Instruct`) | `internal-sdk-code` (`out/text/api_snippets`, 5,900 rows) | Base sandbox pass rate < 0.85 | `qlora` on `l4x1` (Quick 30m / Pilot 180m) | **$1.05** Quick (verified `c07ead00ef7b`) / **$6.30** Pilot (EST) | >= +10 pp & >= 0.90 pass rate |
| 4 | `G4-workflow-qwen3-8b-14b` | `qwen3-8b` / `qwen3-14b` (`Qwen/Qwen3-14B`) | `multi-step-workflow-agent` (`out/workflows` 200 + `vespera_tools` 2,497) | Base trajectory < 0.75 OR safety violations > 0 | `qlora` `l4x1` (8B) or `lora` `a100-large` (14B, 60m) | **$1.05** (8B Quick) / **$8.40** (14B 60m, verified `ee71716a6a7f`) | >= 0.90 step match & 0 safety violations |

## Blocked / Watch-List Candidate (Needs VLM Worker + `transformers>=5.x`)

| Rank | Candidate ID | Model (Apache 2.0, Ungated) | Job / Data Family | Blocker | Estimated Quote (ESTIMATE) |
|---|---|---|---|---|---|
| W1 | `G5-vlm-charts-gemma4-e4b` | `google/gemma-4-E4B-it` (or `meta-models/Muse-Glimmer-1.5-30B`) | `page-image-vlm-extraction` (`out/multimodal/charts_vlm`, 600 rows + 300 PNGs) | `peft_worker.py` is text-only `AutoModelForCausalLM` on `transformers==4.57.3` | $1.58 Quick (45m `l4x1`) / $16.80 Pilot (120m `a100-large`) |

---

## Economics Summary (ESTIMATE — Cited Sources Only)
- **Why QLoRA on `l4x1` dominates Pilot economics:** `bundler.py` already injects `bitsandbytes==0.48.2` when `--method qlora`. Moving an 8B model (`qwen3-8b`, `qwen25-coder-7b`) from BF16 LoRA on `a100-large` ($0.140/min → $25.20 / 180m) to NF4 QLoRA on `l4x1` ($0.035/min → $6.30 / 180m) cuts HF Jobs training cost by **75% (4×)** using the exact fallback rates in `hf_jobs.py`.
- **Break-even vs. large prompted API (ESTIMATE):**
  - Assumption: a private-policy support or ERP extraction prompt requires ~2,000 input tokens of policy/schema spec + ~150 output tokens per call.
  - At an indicative frontier API rate of ~$3/1M input + $15/1M output (order-of-magnitude benchmark; verify current provider pricing before financial sign-off), each call costs ~$0.00825 ($8.25 per 1,000 calls).
  - A tuned 4B–8B adapter removes the ~1,800-token policy spec from the prompt (~10× smaller input) and runs on a single 24 GB GPU ($0.035/min = $2.10/hr on `l4x1` fallback rate). A $6.30 Pilot QLoRA run pays back its entire training compute in **~800–1,000 production calls** (ESTIMATE) whenever a private rulebook would otherwise be stuffed into every frontier prompt.
