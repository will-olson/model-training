# Dataset card: vespera_tools (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera private tool catalog: fictional internal tool names (vsp_us_acct_read, vsp_eu_acct_read, vsp_hot_audit_get, vsp_cold_audit_scan); catalog not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_tools/ |
| Master seed | 20261230 |
| Generator git SHA | c67af475f8660c55b68680e02e8661310beac188 |
| Contract source | v1.3.1-tool-router |
| Rule spec | generators/rule_specs/private_tool_catalog_v2.yaml (sha256 d03e5436aa2f3c49de921b7d9af24279f8cd7e37e0e13e14b4af26a8c6b9ef0b) |
| manifest.json sha256 | 5b6e4567ec422b3cf32ac88caf3924b216931e640e99761fc14dfc058ccd90ed |
| train_eval.jsonl | 4400 rows, splits {"train": 4000, "eval": 400}, distinct targets 2858, sha256 fd1d7516513b907f2a5bcdafefee9949b32384ff61260b9b6a3a41e761920c38 |
| challenge.jsonl | 500 rows, splits {"eval": 500}, distinct targets 335, sha256 2609d43e340acc0a2adf12c4b156c60ca43a9f14aeafe6da87b8372ea56df8b9 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 68, sha256 3649baba53eacb5e164a4bc3893aa9fddec6552bb382cdf1b0dc70e811c95e3c |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 900, sha256 7744c5ec751fcda1d41145feee8cce9dae1d191ac68bd7750a55da4811603d65 |
| quick_matched validation | uv run train data validate --recipe tool-router: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 169/498 = 0.3394; not blocking.

## Open audit blocker
- BLOCKER-004 (NZChiefy, open): vespera_tools is solved by regex with the catalog (NZChiefy reports 100%, 498/498). The spec says missing fields return clarify field account_id, while 83/498 challenge rows use id. Do not fund (b) until the data and spec are fixed.

## Current version
- Regenerated about 05:08 PT as natural-language prompts. Exact prompt overlap: 0; id overlap: 0. 3-gram retrieval: 13/500. Audit blocker remains open pending NZChiefy re-audit; baseline figures above may refer to the earlier pack.
