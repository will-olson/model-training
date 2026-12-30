# Dataset card: vespera_tools (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera private tool catalog: fictional internal tool names (vsp_us_acct_read, vsp_eu_acct_read, vsp_hot_audit_get, vsp_cold_audit_scan); catalog not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_tools/ |
| Master seed | 20261230 |
| Generator git SHA | ee960d87e9799ec490d5edbf4abeba24ee315509 |
| Contract source | v1.3.1-tool-router |
| Rule spec | generators/rule_specs/private_tool_catalog_v2.yaml (sha256 dc4d3d00745e116a8dd9b49e06ccc3c00ee61e9d471eb663802175dc3e7d449c) |
| manifest.json sha256 | b1d7e10dbec3f0c0ee04de1209ffc35a9d9c7a1bc7eee32db276ffe361ebcad3 |
| train_eval.jsonl | 4394 rows, splits {"train": 3994, "eval": 400}, distinct targets 2862, sha256 1720f46b2604f21d6a1c13061633ce8e0b1d600c43a2a76b10089daa92d6cb79 |
| challenge.jsonl | 498 rows, splits {"eval": 498}, distinct targets 334, sha256 7bf224e33b9942014884e6d942ca9a200e248b7695241de2a05f24dd7fb9ca78 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 68, sha256 c44a54007307203a26157c2ed73a6c70927a41702c1a9a50df18ed6ce53fee60 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 904, sha256 f13585cd0c2ddad928970cf571834857023eafdd9e8e78ad29fb3876e9d531e9 |
| quick_matched validation | uv run train data validate --recipe tool-router: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 169/498 = 0.3394; not blocking.

## Open audit blocker
- BLOCKER-004 (NZChiefy, open): vespera_tools is solved by regex with the catalog (NZChiefy reports 100%, 498/498). The spec says missing fields return clarify field account_id, while 83/498 challenge rows use id. Do not fund (b) until the data and spec are fixed.
