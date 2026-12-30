# Dataset card: support_escalation (SYNTHETIC / SAMPLE)

Second synthetic support pack using the same Vespera private policy v3.0 as vespera_support. The policy is withheld from the prompts. C1 and P1 are on HOLD (PHRASEBANK-P1). The run is rebuilding disjoint phrase banks. Candidates get re-carded only when NZChiefy clears a family.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/text/support_escalation/ |
| Master seed | 20261247 |
| manifest.json sha256 | c8abb279a6d94e7c4d4ca2f15a16ed2fc97b32ac0beb51ffb3450926ae31611a |
| train_eval.jsonl | 2250 rows, splits {"train": 2000, "eval": 250}, sha256 5d2e7a21602143a19eb5e44791983e7121e67b5bfa1da9660aa6f5805e4e9e9a |
| challenge.jsonl | 400 rows, splits {"eval": 400}, sha256 fd93839891ee1ff3c552b990cef2a4fbc89c80e41eea476a510bdb606867797d |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, sha256 25a260d3c016c97b0016ec2b5686d9ddd3cb02321de5877d06a9c41d9e51ced8 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, sha256 ead9c6b3d7560616eead66344f0767252abbc2a9b9bfb8e369362a5c02461152 |
| gold_anchor_60.jsonl | 60 rows, splits {"challenge": 60}, sha256 97bf190221e9cce91f166fc89ad1a760f2c1c1ff18fa39d1c3b1456ef55e1be9 |

Current snapshot: PR #1 f1e2ac2. NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30: NEW-A resolved on challenge.

f1e2ac2, 400 challenge rows: spec-keyword 15.00%, exact 3-gram retrieval 20.00%, independent retrieval 24.50%, majority 15.50%. Base model: not measured.

Keyword baselines solve about 98% of the combined train/eval data (2209/2250 = 98.2%) and 99.4% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set.

The older train_quick_matched.jsonl and train_pilot_matched.jsonl files contain the legacy output schema and are not listed in the current manifest. C1 now uses quick_matched.jsonl; all 96 rows belong to the current train_eval.jsonl.

Normalized prompt and id overlap between train/eval and challenge: 0. Labels match provenance rules on 400/400 challenge rows.
