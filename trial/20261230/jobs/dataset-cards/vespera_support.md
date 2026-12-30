# Dataset card: vespera_support (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera private support policy: prompts say "Apply Vespera Support Policy v2.0" but do not include the rules. Event codes (EVT_*) and account prefixes carry the signal.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_support/ |
| Master seed | 20261230 |
| Generator git SHA | 30aab534eaa65012c667737c3972302a1be0e9ea |
| Contract source | v1.3.1-support-escalation |
| Rule spec | generators/rule_specs/support_policy_v2.yaml (sha256 fdc6d899d874e9a3b200953a9d78f02a083d90162567868bcb9f3153c66673d2) |
| manifest.json sha256 | d2b383f1325994b93df177c3f148e6112f79f9c6cead60faf51a175c2aeffac9 |
| train_eval.jsonl | 2200 rows, splits {"train": 2000, "eval": 200}, distinct targets 13, sha256 3330d897741a5d47e2d752fb050545d167e01a99e46e509d7b03dfb8c963600d |
| challenge.jsonl | 300 rows, splits {"eval": 300}, distinct targets 13, sha256 22980a4362f49409fed3f29dbca86f2ee117969a75a0ce6da51a3258a770cb6e |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 13, sha256 4d4e603cc0f0ac055f09a51ebc0827bfa10e0792a8c37a8b9cf93deb4e47f405 |
| quick_matched validation | uv run train data validate --recipe support-escalation: valid (64 train, 32 eval) |
| Rule baseline (manifest) | {"accuracy": 0.28, "baseline": "priority_rules", "correct": 84, "n": 300} |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.
