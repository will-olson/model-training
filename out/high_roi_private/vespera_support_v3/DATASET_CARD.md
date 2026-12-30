# Dataset Card: vespera_support_v3 (Gold-Standard World->Solve->Render v1.0)

- **Rule Spec:** `generators/rule_specs/support_policy_v3.yaml` (SHA-256 `3d2cebffd3ac77f6...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 2000, "selection": 250, "challenge": 400, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.2588, challenge-vs-anchor=0.2708)

- Multi-factor policy-judgment support family with zero v1/P1 bank imports.
- Labels are solved from five interacting hidden factors through support_policy_v3.yaml.
- Train, selection, and challenge use disjoint compositional surface banks and distractors.
- Sits beside pinned P1 vespera_support files without modifying them.
