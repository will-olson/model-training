# Dataset Card: Vespera Private Tool Catalog v2.0 (SYNTHETIC — High-ROI Private Knowledge)

- **Rule Spec:** generators/rule_specs/private_tool_catalog_v2.yaml
- **Provenance:** 100% SYNTHETIC / SAMPLE data.
- **Counts:** {"train": 1998, "selection": 200, "challenge": 299}

## Why Fine-Tune (Strategic & Economic Case)
Base models do not know Vespera's internal tool names (vsp_us_acct_read vs vsp_eu_acct_read GDPR split, vsp_hot_audit_get <=30d vs vsp_cold_audit_scan >30d) without pasting a large tool catalog on every call. Fine-tuning Nemotron Nano 4B or Llama 3.2 3B embeds the catalog for sub-50ms routing.

## Rule Baseline Result
Zero-shot base model without tool catalog = ~0% exact tool-name accuracy (names are private/fictional).
