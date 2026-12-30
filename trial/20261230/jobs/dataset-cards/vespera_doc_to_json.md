# Dataset card: vespera_doc_to_json (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera ERP schema: Feb-1 fiscal calendar, region cost-center codes, regional withholding; schema not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/ |
| Master seed | 20261230 |
| Generator git SHA | ee960d87e9799ec490d5edbf4abeba24ee315509 |
| Contract source | v1.3.1-doc-to-json |
| Rule spec | generators/rule_specs/doc_schema_v2.yaml (sha256 b96d9bfc1538b5e45fdc6af87367a3a507991f975c5cd4697ed21dfdc3334042) |
| manifest.json sha256 | 0188d99eacd1d23571a437435d709c001ea71c88beba46f07515d9e482c942a4 |
| train_eval.jsonl | 4400 rows, splits {"train": 4000, "eval": 400}, distinct targets 4400, sha256 03e2431846763ec4fa0c1095eb0b3204f4fe39edc816ee8126d46f1f217c3b08 |
| challenge.jsonl | 500 rows, splits {"eval": 500}, distinct targets 500, sha256 91771645913df7a53b5bc35d30e3a013142b772b97c6bc76bdc991362ec18f5a |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 209113fda7dade2e3b923816943c46c38bfaf6499f38edb527994cfc68af9b18 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 1360, sha256 b962f013dd1dfc90d5d18c04cb9769399d60813c64017ea62279e49130bdf453 |
| quick_matched validation | uv run train data validate --recipe doc-to-json: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 0/500 = 0.0000; not blocking.

## Open audit blocker
- BLOCKER-003 (NZChiefy, open): vespera_doc_to_json uses a rigid pipe-delimited template; a regex parser with the rule spec solves it without a model (NZChiefy reports 100%, 500/500). The spec also omits the rounding rule. Do not fund (b) until the prompts are varied across splits and the spec is fixed.
