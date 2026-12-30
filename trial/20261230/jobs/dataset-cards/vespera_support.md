# Dataset card: vespera_support (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera private support policy: prompts ask the model to classify a ticket under Vespera policy v2.0 and do not include the rules. The first version used literal event codes, which made retrieval easy. The pack regenerated at 04:52 PT (data-run commit ee960d8) uses split-disjoint phrasings and no EventCode fields.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_support/ |
| Master seed | 20261230 |
| Generator git SHA | c67af475f8660c55b68680e02e8661310beac188 |
| Contract source | v1.3.1-support-escalation |
| Rule spec | generators/rule_specs/support_policy_v2.yaml (sha256 c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1) |
| manifest.json sha256 | 655262d61dd2c4af2c78311b1a1aaf484d4b74bcb1d06cdb8b5c548afaedde6b |
| train_eval.jsonl | 4400 rows, splits {"train": 4000, "eval": 400}, distinct targets 13, sha256 b60ad52cb162254ba01d8a0256489983c360775b5677d96842067e26c29cae4b |
| challenge.jsonl | 500 rows, splits {"eval": 500}, distinct targets 13, sha256 ddf724264846bfafd53396e8b7937515721c6712a0e1d4ef00f36ba16f7d905c |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 13, sha256 5d2ff63bc621a4c271850b8f60397d06c0a61283e6b0ddecfe387cc11c092c48 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 13, sha256 48d764c475a6c84bc4be8e28603c2322af8bbe220d390335041764a88c8908b9 |
| quick_matched validation | uv run train data validate --recipe support-escalation: valid (64 train, 32 eval) |
| Rule baseline (manifest) | {"accuracy": 0.186, "baseline": "priority_rules", "correct": 93, "n": 500} |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## NZChiefy BLOCKER-001
- Original pack: 3-gram retrieval 290/300 = 96.67% (blocking).
- Regenerated pack: Feldy reran NZChiefy's retrieval_baseline.py and got 22/300 = 7.33% at 04:52 PT, and 39/500 = 7.8% after the 04:54 PT expansion.
- Independent re-audit: NZChiefy marked BLOCKER-001 resolved at 04:56 PT on ee960d8 (23/300 = 7.67%).
