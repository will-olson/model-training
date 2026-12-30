# Dataset Card: kestrel_refund_adjudication (Gold-Standard World->Solve->Render v1.0)

- **Rule Spec:** `generators/rule_specs/kestrel_refund_policy_v1.yaml` (SHA-256 `d806247b2a06bb65...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 1600, "selection": 200, "challenge": 300, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.3256, challenge-vs-anchor=0.3333)

- Policy-judgment family. Label is solved from hidden world state through the versioned spec. The prompt renders the situation without naming the decision.
