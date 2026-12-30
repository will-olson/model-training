# Dataset Card: vespera_access_approval (Gold-Standard World->Solve->Render v1.0)

- **Rule Spec:** `generators/rule_specs/vespera_access_policy_v1.yaml` (SHA-256 `d6998a9ec6b328e1...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 1600, "selection": 200, "challenge": 300, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.4192, challenge-vs-anchor=0.4333)

- Policy-judgment family. Label is solved from hidden world state through the versioned spec. The prompt renders the situation without naming the decision.
- Spec version 1.1 declares output_mapping for category, priority, queue, sla_hours, and needs_human. Label agreement is re-derived from the rendered prompt plus this spec.
