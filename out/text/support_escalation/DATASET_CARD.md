# Dataset Card: support_escalation (Gold-Standard World->Solve->Render v3.0)

- **Rule Spec:** `generators/rule_specs/support_policy_v2.yaml` (SHA-256 `c7470e9c9f522c03...`)
- **Generator:** `gold-core-3.0.0`, seed=20261247
- **Counts:** {"train": 2000, "selection": 250, "challenge": 400, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.0765, challenge-vs-anchor=0.075)

- Migrated support_escalation to Gold-Standard World->Solve->Render (13-rule single-source-of-truth YAML, split-disjoint symptoms + compositional surface-form holdouts).
