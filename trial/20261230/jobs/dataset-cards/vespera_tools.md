# Dataset card: vespera_tools (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera private tool catalog: fictional internal tool names (vsp_us_acct_read, vsp_eu_acct_read, vsp_hot_audit_get, vsp_cold_audit_scan); catalog not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_tools/ |
| Master seed | 20261230 |
| Generator git SHA | c67af475f8660c55b68680e02e8661310beac188 |
| Contract source | v1.3.1-tool-router |
| Rule spec | generators/rule_specs/private_tool_catalog_v2.yaml (sha256 d03e5436aa2f3c49de921b7d9af24279f8cd7e37e0e13e14b4af26a8c6b9ef0b) |
| manifest.json sha256 | 17c6496b47651fb17ff01ccb33a1dd1b230d3a993f47d4505923165c4d33e1e4 |
| train_eval.jsonl | 1800 rows, splits {"train": 1600, "eval": 200}, distinct targets 1196, sha256 bce9275876415d00f89ac57c5706eb2c021c27ee84707cea8383e02d3c2d866d |
| challenge.jsonl | 300 rows, splits {"eval": 300}, distinct targets 202, sha256 35d1fc51ee425688b1f182bcd463d31d6ab2fc643b39d7b34802e5ecffd6c3c7 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 68, sha256 fb43618ebeec40eeeb2a0044e40f84ca2e59a5d6452e484b35da90946763584f |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 902, sha256 6b7ecde251c87ea8fea6bd26f6a9341bf5538335f457b1b4acdbe5a555c484d8 |
| quick_matched validation | uv run train data validate --recipe tool-router: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Current status at snapshot

Decisions: P4: HOLD (BLOCKER-004, FELDY-ANCHOR-COUNT); G4: HOLD (BLOCKER-004, FELDY-ANCHOR-COUNT). Data: current local regeneration 05:24 PT, uncommitted after PR #1 3ce5867. Current rules: v3.0. Train/eval/challenge: 1600/200/300. Exact prompt overlap between train/eval and challenge: 0. Sections below this one describe earlier versions.


## Latest independent audit

NZChiefy PR #2 d3ae32a, AUDIT_REPORT.md 05:30 PT: NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 169/498 = 0.3394; not blocking.
