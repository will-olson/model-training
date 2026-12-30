# Dataset card: kestrel_reconcile (private-knowledge v2, SYNTHETIC / SAMPLE)

Kestrel house reconciliation rules: currency tolerance bands, VIP zero tolerance, SWIFT fee carve-outs; rules not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/kestrel_reconcile/ |
| Master seed | 20261230 |
| Generator git SHA | c67af475f8660c55b68680e02e8661310beac188 |
| Contract source | v1.3.1-reconciliation-messy |
| Rule spec | generators/rule_specs/reconcile_house_rules_v2.yaml (sha256 bd1005333f0a91faa6983cc8abc1bc54e85ca38695dba28b3a3880a45c1e8543) |
| manifest.json sha256 | 93867dcb46dd46806786c95c20e573b788ec6e9877dc038d88dc35f11f9df753 |
| train_eval.jsonl | 4400 rows, splits {"train": 4000, "eval": 400}, distinct targets 4400, sha256 cfc5ac46e3393ac88b862720e7a3c39b68b8ef587defe5ac8f7d729926e72be8 |
| challenge.jsonl | 500 rows, splits {"eval": 500}, distinct targets 500, sha256 c227c46303aaab4863e582ec392e0ab7b794ab3b08f5722e01ae42d42414edd9 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 f8b053b26769bdb363c178bd521bfaf2b21ae5bb605b8ed2eefd61c7e35737e3 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 1360, sha256 87124dd082054beade61e567b69561886498c49a8378c80e875d39f439deaf00 |
| quick_matched validation | uv run train data validate --recipe reconciliation-messy: valid (64 train, 32 eval) |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 0/500 = 0.0000; not blocking.

## Open audit blocker
- BLOCKER-002 (NZChiefy, open): 83/500 Kestrel challenge rows and 732/4,400 train/selection rows have an amount_minor that cannot be derived from the prompt. A regex parser solves the other 417/417 challenge rows per NZChiefy. Do not fund (b) until labels and templates are fixed.

## Current version
- Regenerated about 05:08 PT as natural-language prompts. Exact prompt overlap: 0; id overlap: 0. 3-gram retrieval: 0/500. Audit blocker remains open pending NZChiefy re-audit; baseline figures above may refer to the earlier pack.
