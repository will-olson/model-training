# Recipe Proposal: `page-image-vlm-extraction` (Page & Chart Image Extraction for VLMs)

**Status:** Proposal only — **BLOCKED ON VLM WORKER PATH** (see `proposals/STRETCH_VLM_QLORA_WATCHLIST.md`)  
**Matched `/workspace/mt-run` data families (read-only):**
- `/workspace/mt-run/out/multimodal/charts_vlm` — 300 Matplotlib chart PNGs, 600 supervised VLM QA rows (`{"id", "image": "charts/chart_*.png", "prompt", "split", "target"}`; contract `exploratory-vlm-chart`)
- `/workspace/mt-run/out/multimodal/invoices/pngs` — 60 rendered invoice page PNGs
- `/workspace/mt-run/out/multimodal/bank_statements/pngs` — 50 rendered bank-statement page PNGs
- `/workspace/mt-run/out/multimodal/contracts_clauses/pngs` — 50 rendered contract page PNGs

## Why Fine-Tuning Is Clearly Needed / Economical
- **Visual-only data:** Charts (`charts_vlm`) and scanned/rendered PDFs have no reliable text layer; OCR loses bar heights, legend bindings, and spatial table alignment.
- **Strict JSON output:** Vision-language base models frequently wrap answers in prose or misread chart axis scales; LoRA on the language + projector layers enforces strict JSON schema (`max_category, max_value, min_category, min_value`) at a fraction of frontier VLM API cost.

## Target Models (Once VLM Worker + `transformers>=5.x` Land)
1. **`google/gemma-4-E4B-it`** (Apache 2.0, ungated, 8.00B total / E4B effective, `any-to-any`) — lowest-cost Apache 2.0 VLM (`l4x1` QLoRA / `a100-large` LoRA).
2. **`mistralai/Ministral-3-8B-Instruct-2512-BF16`** (Apache 2.0, ungated, 8.92B, `Mistral3ForConditionalGeneration`) — strong 8B vision-text model.
3. **`meta-models/Muse-Glimmer-1.5-30B`** (Apache 2.0, ungated, 29.78B, `MuseGlimmerForConditionalGeneration`) — high-capacity agentic VLM (`a100-large` QLoRA / `h200` LoRA) once upstream engine support lands.

## Proposed Recipe Spec (Post-VLM Worker Upgrade)
```yaml
key: page-image-vlm-extraction
name: Page and chart image extraction (VLM)
domain: Multimodal
task: Extract structured JSON directly from rendered PDF page PNGs and chart images.
default_model: gemma4-e4b-it   # Requires VLM worker + transformers>=5.x
logo: task.svg
metric: json
goal: Exact JSON key/value match on held-out chart and document page images.
generation_limit: 192
presets:
  - id: gemma4-e4b-page-image-quick-qlora
    model_id: gemma4-e4b-it
    tier: quick
    template: chat
    method: qlora
    flavor: l4x1
    minutes: 45
    epochs: 2
    budget_usd: 5.0
  - id: gemma4-e4b-page-image-pilot-lora
    model_id: gemma4-e4b-it
    tier: pilot
    template: chat
    method: lora
    flavor: a100-large
    minutes: 120
    epochs: 2
    budget_usd: 20.0
```

## Step-0 Base-Model Eval (Go / No-Go FIRST)
- Evaluate base `google/gemma-4-E4B-it` on `charts_vlm/challenge.jsonl` (numeric tolerance ±1% on chart values, exact category match, strict JSON).
- **GO to fine-tune:** Base exact JSON < 0.75 or malformed JSON > 5%.
- **Fine-tune pass line:** >= +15 pp exact-JSON gain over base and >= 0.85 exact match on held-out charts.

## Estimated HF Jobs Cost (ESTIMATE — `train jobs plan` Not Yet Run Because Model Requires VLM Worker)
- Quick (45m `l4x1` @ $0.035/min): **$1.58 max** (ESTIMATE from `hf_jobs.py:FALLBACK_PER_MINUTE_USD`).
- Pilot (120m `a100-large` @ $0.140/min): **$16.80 max** (ESTIMATE from `hf_jobs.py:FALLBACK_PER_MINUTE_USD`).
