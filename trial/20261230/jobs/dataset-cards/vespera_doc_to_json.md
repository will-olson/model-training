# Dataset card: vespera_doc_to_json (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera ERP schema: Feb-1 fiscal calendar, region cost-center codes, regional withholding; schema not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/ |
| Master seed | 20261230 |
| Generator git SHA | 30aab534eaa65012c667737c3972302a1be0e9ea |
| Contract source | v1.3.1-doc-to-json |
| Rule spec | generators/rule_specs/doc_schema_v2.yaml (sha256 b96d9bfc1538b5e45fdc6af87367a3a507991f975c5cd4697ed21dfdc3334042) |
| manifest.json sha256 | 50fe889f5ef88f1c02d2ed1938fe186e1e2dc6094aa597a5d4760a0f368c1522 |
| train_eval.jsonl | 1650 rows, splits {"train": 1500, "eval": 150}, distinct targets 1650, sha256 890bf9ecc83cb8cd503fd7b1ca029c3744032edee75b589d35115a1b7b39efc9 |
| challenge.jsonl | 200 rows, splits {"eval": 200}, distinct targets 200, sha256 fb81f3ffb60f1f1aed88c365d9042bc53f5fb5b1c42f56eb3f9e0ac4fdb63f94 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 209113fda7dade2e3b923816943c46c38bfaf6499f38edb527994cfc68af9b18 |
| quick_matched validation | uv run train data validate --recipe doc-to-json: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.
