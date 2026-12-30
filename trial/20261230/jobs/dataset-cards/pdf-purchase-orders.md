# Dataset card: purchase_orders (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded purchase_orders PDFs + pdftotext extraction JSONL + Parquet/CSV index. Multi-line synthetic purchase orders with integer-cent totals.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/purchase_orders/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | b403af60df296a62b6365727c00e406595fc8c63b12086e110bfb48274c31786 |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 83554b7ccf9cc441f363218eb7cbae4393c69c7ccc3f9b0a5aa956efb258ed4b |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 d4f5ff43e34c2071fd7e8311a2d647dd191cbe3b1657a32785dd8bd7bde37401 |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | doc_type, freight_cents, incoterm, line_count, order_date, payment_terms, po_number, subtotal_cents, tax_cents, total_cents, vendor |
| Prompt | Extract the structured JSON record from this purchase_orders document. Return valid JSON only. |
| Prompt length | mean 599 chars, max 678 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/purchase_orders/train_eval.jsonl: valid after the data run removed the extra meta column (c67af47) |
| gold_anchor_60.jsonl | 60 rows, sha256 20e5153a647677b05911829c928633f4d1a9a242c3fb2fbd6bc022230ac3572c |

## Use

Generic document extraction from PDF text. Candidates C6 and G2 already cover invoice and private-schema doc-to-json; this family is an additional evaluation source for document variety. No separate paid job is proposed.

## Limitations

No private rules are withheld: the values are printed in the document, so a prompted base model is likely competitive. Challenge has 60 rows. No size-matched 64/32 subset exists for this family. Long prompts may be truncated by the worker; check sequence length before training.

Leakage check (Feldy): prompt overlap 0, id overlap 0, source PDF overlap 0 between train/selection and challenge rows.

## Latest independent audit

NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30: FAIL, NEW-B: regex extraction solves 60/60 challenge rows. The 70% spec-parser bar is pending William's decision and remains in force until then.
