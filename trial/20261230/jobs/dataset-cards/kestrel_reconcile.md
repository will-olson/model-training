# Dataset card: kestrel_reconcile (private-knowledge v2, SYNTHETIC / SAMPLE)

Kestrel house reconciliation rules: currency tolerance bands, VIP zero tolerance, SWIFT fee carve-outs; rules not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/kestrel_reconcile/ |
| Master seed | 20261230 |
| Generator git SHA | ee960d87e9799ec490d5edbf4abeba24ee315509 |
| Contract source | v1.3.1-reconciliation-messy |
| Rule spec | generators/rule_specs/reconcile_house_rules_v2.yaml (sha256 6d05d914160ba03ef148226ef7153776be5e47c2cfb56c17d5b081f98a636d8e) |
| manifest.json sha256 | 56c20cc698a84072cabf54bedf6f74b4878d122b1f42f25fc3c646fb74b759b8 |
| train_eval.jsonl | 4400 rows, splits {"train": 4000, "eval": 400}, distinct targets 4400, sha256 e10760985c5708c91528429ff267f70cb9e0a41a3bbac21e0aec6f98221c5fc4 |
| challenge.jsonl | 500 rows, splits {"eval": 500}, distinct targets 500, sha256 e7b46dfb993a7dd8bea97992a292fa5788c0e7ded4fc0fa6e0c805b75288f73d |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 e7dd509ebdff65603a2e8a64f8d576d186b277aa9253b839c028ceb60fdbf152 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 1360, sha256 42dfd042977c8271b73513e1289f511edf7b0bec764cbf8445ff49dfaaf917e7 |
| quick_matched validation | uv run train data validate --recipe reconciliation-messy: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 0/500 = 0.0000; not blocking.

## Open audit blocker
- BLOCKER-002 (NZChiefy, open): 83/500 Kestrel challenge rows and 732/4,400 train/selection rows have an amount_minor that cannot be derived from the prompt. A regex parser solves the other 417/417 challenge rows per NZChiefy. Do not fund (b) until labels and templates are fixed.
