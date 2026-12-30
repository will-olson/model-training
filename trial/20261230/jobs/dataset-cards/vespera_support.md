# Dataset card: vespera_support (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera private support policy: prompts ask the model to classify a ticket under Vespera policy v2.0 and do not include the rules. The first version used literal event codes, which made retrieval easy. The pack regenerated at 04:52 PT (data-run commit ee960d8) uses split-disjoint phrasings and no EventCode fields.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_support/ |
| Master seed | 20261230 |
| Generator git SHA | c67af475f8660c55b68680e02e8661310beac188 |
| Contract source | v1.3.1-support-escalation |
| Rule spec | generators/rule_specs/support_policy_v2.yaml (sha256 c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1) |
| manifest.json sha256 | 75faa14564fe18aa5e0999ef6c403a9443840fab3381635114b960f1735cf64f |
| train_eval.jsonl | 2250 rows, splits {"train": 2000, "eval": 250}, distinct targets 11, sha256 bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163 |
| challenge.jsonl | 400 rows, splits {"eval": 400}, distinct targets 11, sha256 d1bb58b8087831990c9b1be7188d666eee4aa6b5dc6bede2ad34c4668e9127fc |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 11, sha256 4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 11, sha256 05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2 |
| quick_matched validation | uv run train data validate --recipe support-escalation: valid (64 train, 32 eval) |
| Rule baseline (Feldy, 3ce5867) | 3-gram retrieval 25.0%; majority 15.5%; data-run baselines.py 0.0% |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Current status at snapshot

Decisions: P1: HOLD (NEW-A); G6: HOLD (NEW-A); G1: HOLD (NEW-A). Data: current local regeneration 05:24 PT, uncommitted after PR #1 3ce5867. Current rules: v3.0. Train/eval/challenge: 2000/250/400. Exact prompt overlap between train/eval and challenge: 0. Sections below this one describe earlier versions.


## Latest independent audit

NZChiefy PR #2 d3ae32a, AUDIT_REPORT.md 05:30 PT: pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited.

## NZChiefy BLOCKER-001
- Original pack: 3-gram retrieval 290/300 = 96.67% (blocking).
- Regenerated pack: Feldy reran NZChiefy's retrieval_baseline.py and got 22/300 = 7.33% at 04:52 PT, and 39/500 = 7.8% after the 04:54 PT expansion.
- Independent re-audit: NZChiefy marked BLOCKER-001 resolved at 04:56 PT on ee960d8 (23/300 = 7.67%).
