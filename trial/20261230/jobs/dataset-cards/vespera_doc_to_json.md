# Dataset card: vespera_doc_to_json (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera ERP schema: Feb-1 fiscal calendar, region cost-center codes, regional withholding; schema not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/ |
| Master seed | 20261230 |
| Generator git SHA | c67af475f8660c55b68680e02e8661310beac188 |
| Contract source | v1.3.1-doc-to-json |
| Rule spec | generators/rule_specs/doc_schema_v2.yaml (sha256 6ef1270c500fb23e56411ee360f5a56c799faa9712684bde3f5c27e4f5a898af) |
| manifest.json sha256 | 984257c095cef005914c41a99836ac913a953cbeff595f93813a8d64af29606c |
| train_eval.jsonl | 4400 rows, splits {"train": 4000, "eval": 400}, distinct targets 4400, sha256 94c7c4a426323f4caa035fd9c3b14536e95067a70192844403b0057b7e4cbaaa |
| challenge.jsonl | 500 rows, splits {"eval": 500}, distinct targets 500, sha256 cef5d8c89fe44ed642735dd80a1a3bd830e82a1df26863aae3024b5425685c26 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 cd90fc5766a3ffb20fbfc372e34877a3e7b74aac331e8efeaf727c1dbadeb5db |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 1360, sha256 25e39ea200d8c029c2624d833486640845ed5acb498cd03f1b1e7ad2bae82dd1 |
| quick_matched validation | uv run train data validate --recipe doc-to-json: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 0/500 = 0.0000; not blocking.

## Open audit blocker
- BLOCKER-003 (NZChiefy, open): vespera_doc_to_json uses a rigid pipe-delimited template; a regex parser with the rule spec solves it without a model (NZChiefy reports 100%, 500/500). The spec also omits the rounding rule. Do not fund (b) until the prompts are varied across splits and the spec is fixed.

## Current version
- Regenerated about 05:08 PT as natural-language prompts. Exact prompt overlap: 0; id overlap: 0. 3-gram retrieval: 0/500. Audit blocker remains open pending NZChiefy re-audit; baseline figures above may refer to the earlier pack.
