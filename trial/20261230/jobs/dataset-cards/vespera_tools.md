# Dataset card: vespera_tools (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera private tool catalog: fictional internal tool names (vsp_us_acct_read, vsp_eu_acct_read, vsp_hot_audit_get, vsp_cold_audit_scan); catalog not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_tools/ |
| Master seed | 20261230 |
| Generator git SHA | 30aab534eaa65012c667737c3972302a1be0e9ea |
| Contract source | v1.3.1-tool-router |
| Rule spec | generators/rule_specs/private_tool_catalog_v2.yaml (sha256 dc4d3d00745e116a8dd9b49e06ccc3c00ee61e9d471eb663802175dc3e7d449c) |
| manifest.json sha256 | 3a02c55c0adb1875888d09174a7ff2fb034d7276e3f39de97a99c97276363821 |
| train_eval.jsonl | 2198 rows, splits {"train": 1998, "eval": 200}, distinct targets 1453, sha256 a8135bb5e90a676f1144df66911c0d46737e8d4b65e171101c79f8654619e6ef |
| challenge.jsonl | 299 rows, splits {"eval": 299}, distinct targets 201, sha256 16daf1a3e344a743cc6b4276977ca1ca842f97ad941dcb8ebead6d3b136deada |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 68, sha256 c44a54007307203a26157c2ed73a6c70927a41702c1a9a50df18ed6ce53fee60 |
| quick_matched validation | uv run train data validate --recipe tool-router: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.
