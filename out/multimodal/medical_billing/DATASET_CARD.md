# Multimodal medical_billing (600 PDFs)

- 100% synthetic seeded medical_billing PDFs + pdftotext extraction JSONL + Parquet/CSV index.
- 100% synthetic fake EOB billing forms (no real PHI).
- **Rule Spec:** `generators/rule_specs/multimodal_document_totals_v1.yaml` (SHA-256 `aa695b914f777ced...`)
- **Precedence:** the printed $1.00 summary is superseded when it disagrees with the line items or component fields. Totals come from those components. This rule is declared in the versioned spec, not only in the prompt.
- **Role:** eval-only structured-extraction family. Remains HOLD.
