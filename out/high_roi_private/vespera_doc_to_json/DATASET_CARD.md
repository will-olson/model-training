# Dataset Card: vespera_doc_to_json (Gold-Standard World->Solve->Render v3.0)

- **Rule Spec:** `generators/rule_specs/doc_schema_v2.yaml` (SHA-256 `6ef1270c500fb23e...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 1600, "selection": 200, "challenge": 300, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.0638, challenge-vs-anchor=0.0933)

- Migrated to Gold-Standard World->Solve->Render (fixes BLOCKER-003: integer-floor rounding in spec + compositional surface-form holdout + distractors/overrides).
- **Role:** eval-only structured-extraction family. Remains HOLD.
