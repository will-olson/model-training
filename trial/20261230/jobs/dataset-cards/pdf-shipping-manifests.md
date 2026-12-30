# Dataset card: shipping_manifests (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded shipping_manifests PDFs + pdftotext extraction JSONL + Parquet/CSV index. Multi-page bills of lading with container tables spanning 2 pages.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/shipping_manifests/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | dbe5250d26f0c1c7a04b8dc0132c4d3499fc83944b179fcc11c2889e1c70d022 |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 b4886eee46bf1ed000c0de444a5368cea18bd31d2b8df21f0dece3be952d17c4 |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 2fb1d1f7e2d077818a45c4a5330e1142868a95e5df84c70eff69600a1865f9b7 |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | bol_id, container_count, doc_type, hazmat_count, total_customs_cents, total_weight_kg, vessel |
| Prompt | Extract the structured JSON record from this shipping_manifests document. Return valid JSON only. |
| Prompt length | mean 3278 chars, max 3299 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/shipping_manifests/train_eval.jsonl: valid after the data run removed the extra meta column (c67af47) |

## Use

Generic document extraction from PDF text. Candidates C6 and G2 already cover invoice and private-schema doc-to-json; this family is an additional evaluation source for document variety. No separate paid job is proposed.

## Limitations

No private rules are withheld: the values are printed in the document, so a prompted base model is likely competitive. Challenge has 60 rows. No size-matched 64/32 subset exists for this family. Long prompts may be truncated by the worker; check sequence length before training.

Leakage check (Feldy): prompt overlap 0, id overlap 0, source PDF overlap 0 between train/selection and challenge rows.

## Latest independent audit

NZChiefy PR #2 d3ae32a, AUDIT_REPORT.md 05:30 PT: FAIL, NEW-C: 45/60 challenge prompts are truncated and omit container rows needed for the labels. HOLD this dataset.
