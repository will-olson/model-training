# Dataset Card: insurance_claim_triage (Gold-Standard World->Solve->Render v1.0)

- **Rule Spec:** `generators/rule_specs/insurance_triage_policy_v1.yaml` (SHA-256 `4b7f7097c1eb7765...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 1600, "selection": 200, "challenge": 300, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.1873, challenge-vs-anchor=0.19)

- Policy-judgment family. Label is solved from hidden world state through the versioned spec. The prompt renders the situation without naming the decision.
