# Dataset card: kestrel_reconcile (private-knowledge v2, SYNTHETIC / SAMPLE)

Kestrel house reconciliation rules: currency tolerance bands, VIP zero tolerance, SWIFT fee carve-outs; rules not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/kestrel_reconcile/ |
| Master seed | 20261230 |
| Generator git SHA | 30aab534eaa65012c667737c3972302a1be0e9ea |
| Contract source | v1.3.1-reconciliation-messy |
| Rule spec | generators/rule_specs/reconcile_house_rules_v2.yaml (sha256 6d05d914160ba03ef148226ef7153776be5e47c2cfb56c17d5b081f98a636d8e) |
| manifest.json sha256 | ae6318c37ffef4e570dd8783e85de01028c65aa3b2f214b6d178404514013ffb |
| train_eval.jsonl | 1650 rows, splits {"train": 1500, "eval": 150}, distinct targets 1650, sha256 8031f46872754abe7ce3659f7a3ee5239ca2d8512171fb348a63e229e26a0409 |
| challenge.jsonl | 200 rows, splits {"eval": 200}, distinct targets 200, sha256 d4dc8f39bb249de71dce543e6062bc3bcd2d3ba2416315b33c1008a480c9cd30 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 e7dd509ebdff65603a2e8a64f8d576d186b277aa9253b839c028ceb60fdbf152 |
| quick_matched validation | uv run train data validate --recipe reconciliation-messy: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.
