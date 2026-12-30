# Dataset Card: vespera_support_v2 (Gold-Standard World->Solve->Render v3.0)

- **Rule Spec:** `generators/rule_specs/support_policy_v2.yaml` (SHA-256 `c7470e9c9f522c03...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 2000, "selection": 250, "challenge": 400, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.0765, challenge-vs-anchor=0.6667)

- v2 sits beside the pinned P1 vespera_support files and does not replace them.
- Challenge rows are held-out compositional cases: a higher-priority clause and a lower-priority earlier note.
- Labels are solved from hidden world state through support_policy_v2.yaml.
