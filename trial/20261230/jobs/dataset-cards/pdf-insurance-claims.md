# Dataset card: insurance_claims (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded insurance_claims PDFs + pdftotext extraction JSONL + Parquet/CSV index. 2-page synthetic insurance claims with deductible/cap math.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/insurance_claims/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | 6fe628d5161d23ff15686eefb345fb1d5815883af8720c228ab967d6032f9609 |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 00bf825efd0e97c9fd5aeac684d215dc5869e6b201206e808986897f34bc97db |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 adc880fc0aa13cb98a0632c4c225fa85a0ae9ad6e054bc96cc86b33a6399d507 |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | claim_id, claimed_cents, covered_cents, deductible_cents, doc_type, loss_type, payable_cents, policy_id |
| Prompt | Extract the structured JSON record from this insurance_claims document. Return valid JSON only. |
| Prompt length | mean 1021 chars, max 1225 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl: valid after the data run removed the extra meta column (c67af47) |

## Use

Generic document extraction from PDF text. Candidates C6 and G2 already cover invoice and private-schema doc-to-json; this family is an additional evaluation source for document variety. No separate paid job is proposed.

## Limitations

No private rules are withheld: the values are printed in the document, so a prompted base model is likely competitive. Challenge has 60 rows. No size-matched 64/32 subset exists for this family. Long prompts may be truncated by the worker; check sequence length before training.

Leakage check (Feldy): prompt overlap 0, id overlap 0, source PDF overlap 0 between train/selection and challenge rows.
