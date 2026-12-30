# Dataset card: medical_billing (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded medical_billing PDFs + pdftotext extraction JSONL + Parquet/CSV index. 100% synthetic fake EOB billing forms (no real PHI).

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/medical_billing/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | e1fafc0c676a3fe39772442c1bf76eaa30b439bc6d3c4e49d340685c2890e858 |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 34f68ca897e492107e1e0f73d5489675a54a22530b005ce7a28533762907c7c7 |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 86e8854f5101cf60fe200cb2170aa4efea5e2a678547a2dac7d321eccadfb16a |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | allowed_cents, billed_cents, copay_cents, doc_type, eob_id, insurer_owed_cents, patient_account, provider_id |
| Prompt | Extract the structured JSON record from this medical_billing document. Return valid JSON only. |
| Prompt length | mean 661 chars, max 800 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/medical_billing/train_eval.jsonl: failed: Error: Check columns at row 1 (required: id, split, prompt, target) |

## Use

Generic document extraction from PDF text. Candidates C6 and G2 already cover invoice and private-schema doc-to-json; this family is an additional evaluation source for document variety. No separate paid job is proposed.

## Limitations

Not currently trainable: the rows include a `meta` column, which the repo validator rejects. Remove `meta` or move it to a sidecar before training.

No private rules are withheld: the values are printed in the document, so a prompted base model is likely competitive. Challenge has 60 rows. No size-matched 64/32 subset exists for this family. Long prompts may be truncated by the worker; check sequence length before training.

Leakage check (Feldy): prompt overlap 0, id overlap 0, source PDF overlap 0 between train/selection and challenge rows.
