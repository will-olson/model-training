# Dataset Card: vespera_tools (Gold-Standard World->Solve->Render v3.0)

- **Rule Spec:** `generators/rule_specs/private_tool_catalog_v2.yaml` (SHA-256 `d03e5436aa2f3c49...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 1600, "selection": 200, "challenge": 300, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.0008, challenge-vs-anchor=0.0)

- Migrated to Gold-Standard World->Solve->Render (fixes BLOCKER-004: account_id clarify field, 4 enumerated tools in spec, negated reads, natural-language horizons, disguised mutations).
- **Role:** eval-only structured-extraction family. Remains HOLD.
