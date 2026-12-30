# Dataset card: payroll_stubs (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded payroll_stubs PDFs + pdftotext extraction JSONL + Parquet/CSV index. Synthetic payroll earnings statements.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/payroll_stubs/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | 76948b0d8d2f484735cf762b3687b399e262511669dda4e6831a6619a568edbb |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 791664903d985b08129c65fac1173fddb72e2ad38b059b7d85d16fb9c44538a4 |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 b9f67ae2f78981b5edcfd7a62cb4c44d03b5a2767479956ca28eaad604b35f62 |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | department, doc_type, employee_id, gross_cents, net_cents, pay_date, stub_id, total_deductions_cents |
| Prompt | Extract the structured JSON record from this payroll_stubs document. Return valid JSON only. |
| Prompt length | mean 445 chars, max 449 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/payroll_stubs/train_eval.jsonl: valid after the data run removed the extra meta column (c67af47) |
| gold_anchor_60.jsonl | 60 rows, sha256 eb0f13a8ed7b8b26754acd898ec6e5af38851710aecaf0c8d3efbdfced53f043 |

## Use

Generic document extraction from PDF text. Candidates C6 and G2 already cover invoice and private-schema doc-to-json; this family is an additional evaluation source for document variety. No separate paid job is proposed.

## Limitations

No private rules are withheld: the values are printed in the document, so a prompted base model is likely competitive. Challenge has 60 rows. No size-matched 64/32 subset exists for this family. Long prompts may be truncated by the worker; check sequence length before training.

Leakage check (Feldy): prompt overlap 0, id overlap 0, source PDF overlap 0 between train/selection and challenge rows.

## Latest independent audit

NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30: FAIL, NEW-B: regex extraction solves 60/60 challenge rows. The 70% spec-parser bar is pending William's decision and remains in force until then.
