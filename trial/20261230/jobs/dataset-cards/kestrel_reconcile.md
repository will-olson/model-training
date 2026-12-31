# Dataset card: kestrel_reconcile (private-knowledge v2, SYNTHETIC / SAMPLE)

Kestrel house reconciliation rules: currency tolerance bands, VIP zero tolerance, SWIFT fee carve-outs; rules not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/kestrel_reconcile/ |
| Master seed | 20261230 |
| Generator git SHA | 3ce58674801c9efd31e41a9bad5ff63a2c0ab320 |
| Contract source | v1.3.1-reconciliation-messy |
| Rule spec | generators/rule_specs/reconcile_house_rules_v2.yaml (sha256 bd1005333f0a91faa6983cc8abc1bc54e85ca38695dba28b3a3880a45c1e8543) |
| manifest.json sha256 | 50929b9248ca19497e58bcc17563037450189d9e62b17351fb0ce87c1f168631 |
| train_eval.jsonl | 1800 rows, splits {"train": 1600, "eval": 200}, distinct targets 1796, sha256 568f1213441c544894ee7824360a6e54f01e951dfa6fe425beef57309d941b15 |
| challenge.jsonl | 300 rows, splits {"eval": 300}, distinct targets 298, sha256 a95ed644b3c51f8f5b94718fed0c9803ee3d2c13edb870401716237d847a44fd |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 80dc6c6e97b46db99afd3545551f6d047dbb23f9563259467c229f9b8f4376d0 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 1358, sha256 1ccff8e31542c7faab2e366282f5d07b07cf5528fa7d4c13b0dbe73e8a7c0df7 |
| quick_matched validation | uv run train data validate --recipe reconciliation-messy: valid (64 train, 32 eval) |
| gold_anchor_60.jsonl | 60 rows, sha256 e48e49b42121ed8c975de10006e325ac1ef48fb696cb81aeaf2fe3ed57e3b094 |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Current status at snapshot

Decisions: P3: HOLD (BLOCKER-002). Data: PR #1 f1e2ac2. Current rules: v3.0. Train/eval/challenge: 1600/200/300. Exact prompt overlap between train/eval and challenge: 0. Sections below the latest audit describe earlier versions.


## Latest independent audit

NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30: NZChiefy BLOCKER-002 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 0/500 = 0.0000; not blocking.
