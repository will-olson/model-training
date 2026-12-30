# Recipe Proposal: `doc-to-json-pdf` (PDF Text Extraction to Strict JSON)

**Status:** Proposal only (does NOT modify `recipes/`)  
**Matched `/workspace/mt-run` data families (read-only):**
- `/workspace/mt-run/out/multimodal/invoices` — 300 PDFs + `pdftotext` extracts (`train: 220`, `selection: 40`, `challenge: 40`, 12 disjoint template families; contract `v1.3.1-doc-to-json`)
- `/workspace/mt-run/out/multimodal/bank_statements` — 250 PDFs + `pdftotext` extracts (250 supervised rows; contract `v1.3.1-doc-to-json`)
- `/workspace/mt-run/out/multimodal/messy_tables` — 300 CSV/XLSX/Parquet tables (1,200 supervised rows; contract `v1.3.1-doc-to-json`)
- `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json` — 1,850 private-schema ERP voucher rows (`Vespera ERP Schema v2.0`: `doc_id, cost_center, fiscal_quarter, net_after_withholding_minor, currency`; contract `v1.3.1-doc-to-json`)

## Why Fine-Tuning Is Clearly Needed / Economical
- **Private schema & deterministic accounting rules:** Vespera ERP vouchers require private withholding-tax and cost-center normalization rules plus integer minor-unit (`*_minor`) formatting that base models miss without long in-context specs.
- **Noisy `pdftotext` layouts:** Whitespace-aligned columns and multi-line vendor headers break brittle regex parsers and inflate prompt tokens on frontier APIs.
- **Volume economics:** A 4B (`qwen3-4b`) or 8B QLoRA (`qwen3-8b`) adapter runs on a single 24 GB GPU (`l4x1`) at $1.05 Quick / $6.30 Pilot offline training cost, eliminating 1,500–3,000-token system-prompt overhead per document at scale.

## Proposed Recipe Spec (for future `recipes/doc-to-json-pdf/recipe.yaml`)
```yaml
key: doc-to-json-pdf
name: PDF document extraction to strict JSON
domain: Documents
task: Extract invoice, bank-statement, or private ERP voucher fields from pdftotext output into strict minor-unit JSON.
default_model: qwen3-4b
logo: task.svg
metric: json
goal: Exact JSON key and integer minor-unit match on held-out template families.
generation_limit: 192
presets:
  - id: qwen3-4b-doc-to-json-pdf-quick
    model_id: qwen3-4b
    tier: quick
    template: chat
    method: lora
    flavor: l4x1
    minutes: 30
    epochs: 2
    budget_usd: 5.0
  - id: qwen3-4b-doc-to-json-pdf-pilot
    model_id: qwen3-4b
    tier: pilot
    template: chat
    method: lora
    flavor: l4x1
    minutes: 180
    epochs: 2
    budget_usd: 15.0
  - id: qwen3-8b-doc-to-json-pdf-pilot-qlora
    model_id: qwen3-8b
    tier: pilot
    template: chat
    method: qlora
    flavor: l4x1
    minutes: 180
    epochs: 2
    budget_usd: 15.0
```

## Step-0 Base-Model Eval (Go / No-Go FIRST)
- Evaluate base `Qwen/Qwen3-4B` and `Qwen/Qwen3-8B` (0-shot chat prompt, temperature 0) on `vespera_doc_to_json/challenge.jsonl` and `mm_invoices/challenge.jsonl` using the `json` grader.
- **GO to fine-tune:** Base exact-JSON accuracy < 0.80 OR schema-valid rate < 0.95 (expected on private Vespera rules).
- **NO-GO:** Base already >= 0.92 exact JSON on both held-out challenge sets.
- **Fine-tune pass line:** >= +15 pp exact-JSON gain over base, >= 0.95 schema-valid rate, and >= 0.85 exact match on held-out families.

## Offline `uv run train jobs plan` Estimate (Verified)
```bash
uv run train jobs plan --recipe doc-to-json --dataset recipes/doc-to-json/data.jsonl --model qwen3-4b --method lora --flavor l4x1 --minutes 30 --budget 5.0 --json
```
- Verified offline quote: **$1.05 max** (`l4x1` @ $0.035/min × 30m, `plan_id: d343a7d7c483...`). Pilot (180m `l4x1`): **$6.30 max** (ESTIMATE from `FALLBACK_PER_MINUTE_USD`).
