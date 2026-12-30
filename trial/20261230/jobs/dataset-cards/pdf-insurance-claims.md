# Dataset card: insurance_claims (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

100% synthetic seeded insurance_claims PDFs + pdftotext extraction JSONL + Parquet/CSV index. 2-page synthetic insurance claims with deductible/cap math.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/insurance_claims/ |
| Master seed | 20261230 |
| Recipe | doc-to-json |
| manifest.json sha256 | 519bec684cedbbfadd3fe5e4d83402e19c34601ad9b3b3b501c2b96c51a515b6 |
| train_eval.jsonl | 540 rows, splits {"train": 480, "eval": 60}, sha256 00bf825efd0e97c9fd5aeac684d215dc5869e6b201206e808986897f34bc97db |
| challenge.jsonl | 60 rows, splits {"eval": 60}, sha256 adc880fc0aa13cb98a0632c4c225fa85a0ae9ad6e054bc96cc86b33a6399d507 |
| Files | 600 PDFs, 60 PNG renders, index.csv, index.parquet |
| Target keys | claim_id, claimed_cents, covered_cents, deductible_cents, doc_type, loss_type, payable_cents, policy_id |
| Prompt | Extract the structured JSON record from this insurance_claims document. Return valid JSON only. |
| Prompt length | mean 1021 chars, max 1225 chars (chars/4 gives a rough token estimate) |
| Validation | uv run train data validate --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl: valid after the data run removed the extra meta column (c67af47) |
| gold_anchor_60.jsonl | 60 rows, sha256 e665412d6b3c134a3f5c1f14873e02dcc4a9c91dbddcbbf3ea2ccc1bedffce09 |

## Use

Candidate **Q5-multimodal-claims-doc-to-json-qwen06b**: (a) paid base evaluation on 60 challenge rows, estimated ceiling $0.525; (b) Qwen3-0.6B fine-tune on 480 training and 60 eval rows, $1.05; (c) old-data ablation on recipes/doc-to-json/data.jsonl, $1.05. **HOLD: NEW-B**. The 70% spec-parser bar is pending William's decision and remains in force until then.

The task uses extracted PDF text, not images. Data is SYNTHETIC / SAMPLE, from PR #1 at 3ce5867.

## Verification first recorded at 3ce5867; audit reference updated to 17cce3b

- Quality report: PASS. NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30: FAIL, NEW-B; regex extraction solves 60/60 challenge rows.
- Feldy's deterministic regex reproduced all target fields exactly: 60/60 challenge, 540/540 train/eval and 60/60 gold-anchor rows. The final summary in each document prints the totals.
- Recomputed line-item totals and payable amounts matched all 600 training, eval and challenge rows. Extracting 10 challenge PDFs with pdftotext also reproduced their targets.
- Exact prompt overlap: 0 between train/eval and challenge; 0 between the old doc-to-json ablation data and challenge.
- Estimated serving: $0.0313 per 1,000 fine-tuned calls vs $0.1694 for prompted Muse Glimmer 30B. Payback: 1.52 days for training, 1.90 days including base evaluation, at an assumed 10,000 calls/day. Prices: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing.

## Limitations

No private rules are withheld. A prompted base model or deterministic parser is likely competitive. Challenge has only 60 rows. The new arm (480/60) and old arm (64/32) are not size-matched. Long prompts may be truncated by the worker; check sequence length before training. The quick plan reports a limit of 128 in its settings; verify how the worker applies that limit before training on 480 rows.
