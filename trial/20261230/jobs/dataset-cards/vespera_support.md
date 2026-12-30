# Dataset card: vespera_support (private-knowledge v3, SYNTHETIC / SAMPLE)

Vespera private support policy: prompts ask the model to classify a ticket under Vespera policy v2.0 and do not include the rules. The first version used literal event codes, which made retrieval easy. The pack regenerated at 04:52 PT (data-run commit ee960d8) uses split-disjoint phrasings and no EventCode fields.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_support/ |
| Master seed | 20261230 |
| Generator git SHA | 52de96ccbd3c812cba552c5db5e2e883ed2ec0fc |
| Contract source | v1.3.1-support-escalation |
| Rule spec | generators/rule_specs/support_policy_v2.yaml (sha256 c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1) |
| manifest.json sha256 | df55778960027d5098fc9e0824c80931672e2c22f11d163faf52f00394a49a00 |
| train_eval.jsonl | 2250 rows, splits {"train": 2000, "eval": 250}, distinct targets 11, sha256 bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163 |
| challenge.jsonl | 400 rows, splits {"eval": 400}, distinct targets 11, sha256 397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 11, sha256 4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 11, sha256 05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2 |
| quick_matched validation | uv run train data validate --recipe support-escalation: valid (64 train, 32 eval) |
| Rule baseline (Feldy, 3ce5867) | 3-gram retrieval 25.0%; majority 15.5%; data-run baselines.py 0.0% |
| gold_anchor_60.jsonl | 60 rows, sha256 e271482008d2f64bd1246bab971e5de94147d44f7ef03aa8faa8463f454adde7 |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Current status at snapshot

Decisions: P1: HOLD (PHRASEBANK-P1); G6: HOLD (PHRASEBANK-P1); G1: HOLD (PHRASEBANK-P1). The run is rebuilding disjoint phrase banks. Candidates get re-carded only when NZChiefy clears a family. Data: PR #1 f1e2ac2. Current rules: v3.0. Train/eval/challenge: 2000/250/400. Exact prompt overlap between train/eval and challenge: 0. Sections below the latest audit describe earlier versions.


## Latest independent audit

NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30: Passes PR #1 f1e2ac2 quality report and NZChiefy's 452cb30 re-audit; NEW-A resolved on challenge. Feldy rerun: spec-keyword 64/400 (16%).

## Current training caveat

Keyword baselines solve about 98% of the combined train/eval data (2216/2250 = 98.5%) and 99.8% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set.

## NZChiefy BLOCKER-001
- Original pack: 3-gram retrieval 290/300 = 96.67% (blocking).
- Regenerated pack: Feldy reran NZChiefy's retrieval_baseline.py and got 22/300 = 7.33% at 04:52 PT, and 39/500 = 7.8% after the 04:54 PT expansion.
- Independent re-audit: NZChiefy marked BLOCKER-001 resolved at 04:56 PT on ee960d8 (23/300 = 7.67%).

## Recheck at PR #1 07caf56 (N6 | KR2.1, KR2.2)

All eight files in /workspace/mt-jobs/pinned-07caf56/out/high_roi_private/vespera_support/ match the committed manifest. Counts: 2,000 train, 250 eval, 400 challenge. Spec-keyword: 64/400. No leaks found. Later commit fa7bfa0 changed training data in /workspace/mt-run; P1 uses the preserved snapshot. See [../review-cards/P1.md](../review-cards/P1.md).

## Recheck at PR #1 fa7bfa0 (N6 | KR2.1, KR2.2)

P1's primary pin is now /workspace/mt-jobs/pinned-fa7bfa0/ (fa7bfa05154ad6d0cf1f222a155cf958a904784e). All eight files match manifest 98ca34e1d093f21ae04fa036e20b36b80977b27b9417feda1e72e428ea8d2818. train_eval.jsonl: 2,000 train / 250 eval, 705012c2e69dba20cfe49ea938ba30391e5e5325401b56c50b93a675d565951f; quick_matched.jsonl: 64 train / 32 eval, be4649ca97e13402d895e947e7cd813ccac5a77d895d464ed0c923766b107686; challenge.jsonl: 400 rows, 397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1. Spec-keyword: 64/400; full-corpus exact retrieval: 244/400; no leaks found. The earlier 07caf56 snapshot remains the fallback. William can override the pin. Blocked until QUEUE-002 (the base-inference command) is fixed AND William approves the paid run. See [../review-cards/P1.md](../review-cards/P1.md). The historical table above describes the earlier snapshot.
