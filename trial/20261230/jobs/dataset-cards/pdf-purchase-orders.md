# Dataset card: purchase_orders (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded purchase_orders PDFs + pdftotext extraction JSONL + Parquet/CSV index. Multi-line synthetic purchase orders with integer-cent totals.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/purchase_orders/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | a9a08d73aedacd109a709a2d8af4bcb845631ed78c01d131de47327b88fef103 |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 1c23e43f730e3390b4e4f1cc05e2a0abe9506d319460e44b0996cef1a7bf2abf |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 cd1ce057597350384fd801a338f2d51e3267689b1b3071b8726e2021124ee2e2 |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | doc_type, freight_cents, incoterm, line_count, order_date, payment_terms, po_number, subtotal_cents, tax_cents, total_cents, vendor |
| Prompt | Extract the structured JSON record from this purchase_orders document. Return valid JSON only. |
| Prompt length | mean 599 chars, max 678 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/purchase_orders/train_eval.jsonl: failed: Error: Check columns at row 1 (required: id, split, prompt, target) |

## Use

Generic document extraction from PDF text. Candidates C6 and G2 already cover invoice and private-schema doc-to-json; this family is an additional evaluation source for document variety. No separate paid job is proposed.

## Limitations

Not currently trainable: the rows include a `meta` column, which the repo validator rejects. Remove `meta` or move it to a sidecar before training.

No private rules are withheld: the values are printed in the document, so a prompted base model is likely competitive. Challenge has 60 rows. No size-matched 64/32 subset exists for this family. Long prompts may be truncated by the worker; check sequence length before training.

Leakage check (Feldy): prompt overlap 0, id overlap 0, source PDF overlap 0 between train/selection and challenge rows.
