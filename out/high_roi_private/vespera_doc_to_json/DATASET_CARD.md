# Dataset Card: Vespera ERP Proprietary Doc-to-JSON v2.0 (SYNTHETIC — High-ROI Private Knowledge)

- **Rule Spec:** generators/rule_specs/doc_schema_v2.yaml
- **Provenance:** 100% SYNTHETIC / SAMPLE data.
- **Counts:** {"train": 1500, "selection": 150, "challenge": 200}

## Why Fine-Tune (Strategic & Economic Case)
Base models cannot guess Vespera's Feb-1 fiscal calendar, proprietary cost-center codes (CC-NA-01..CC-LA-04), or regional withholding-tax deductions (0/5/10/15%). Ideal small-model target: Qwen3-0.6B or Llama 3.2 3B fine-tuned once for high-volume ERP ingestion.

## Rule Baseline Result
Zero-shot base model fails on fiscal_quarter (~75% wrong) and cost_center/withholding (~100% wrong without schema prompt).
