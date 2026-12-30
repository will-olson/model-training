# Multimodal purchase_orders (600 PDFs)

- 100% synthetic seeded purchase_orders PDFs + pdftotext extraction JSONL + Parquet/CSV index.
- Multi-line synthetic purchase orders with integer-cent totals.
- **Rule Spec:** `generators/rule_specs/multimodal_document_totals_v1.yaml` (SHA-256 `aa695b914f777ced...`)
- **Precedence:** the printed $1.00 summary is superseded when it disagrees with the line items or component fields. Totals come from those components. This rule is declared in the versioned spec, not only in the prompt.
- **Role:** eval-only structured-extraction family. Remains HOLD.
