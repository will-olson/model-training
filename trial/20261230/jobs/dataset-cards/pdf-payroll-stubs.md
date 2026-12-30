# Dataset card: payroll_stubs (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded payroll_stubs PDFs + pdftotext extraction JSONL + Parquet/CSV index. Synthetic payroll earnings statements.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/payroll_stubs/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | 97b36c52210268f1facb1694cb012d0987d7d075d130fee6d871e591df867664 |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 7cea73ed971b0e9e7d00952a8db654c548b782b7d880279d32381fac8b403fff |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 8785e5798fa30bf48950774f84910d9f4c18233ea92665a955597591a4ceece2 |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | department, doc_type, employee_id, gross_cents, net_cents, pay_date, stub_id, total_deductions_cents |
| Prompt | Extract the structured JSON record from this payroll_stubs document. Return valid JSON only. |
| Prompt length | mean 445 chars, max 449 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/payroll_stubs/train_eval.jsonl: failed: Error: Check columns at row 1 (required: id, split, prompt, target) |

## Use

Generic document extraction from PDF text. Candidates C6 and G2 already cover invoice and private-schema doc-to-json; this family is an additional evaluation source for document variety. No separate paid job is proposed.

## Limitations

Not currently trainable: the rows include a `meta` column, which the repo validator rejects. Remove `meta` or move it to a sidecar before training.

No private rules are withheld: the values are printed in the document, so a prompted base model is likely competitive. Challenge has 60 rows. No size-matched 64/32 subset exists for this family. Long prompts may be truncated by the worker; check sequence length before training.

Leakage check (Feldy): prompt overlap 0, id overlap 0, source PDF overlap 0 between train/selection and challenge rows.
