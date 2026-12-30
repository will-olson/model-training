# Dataset Card: kestrel_reconcile (Gold-Standard World->Solve->Render v3.1)

- **Rule Spec:** `generators/rule_specs/reconcile_house_rules_v2.yaml` (SHA-256 `db61b67ada9345df...`)
- **Generator:** `gold-core-3.0.0`, seed=20261230
- **Counts:** {"train": 1600, "selection": 200, "challenge": 300, "quarantined": 0}
- **Gold Anchor:** `gold_anchor_60.jsonl` (60 rows; TVD train-vs-anchor=0.0431, challenge-vs-anchor=0.0433)

- Migrated to Gold-Standard World->Solve->Render (fixes BLOCKER-002: 100% grounded amounts + compositional surface-form holdout + distractors/overrides).
- **Precedence:** quoted controlling advice overrides a later Advice: line. This rule is declared in `generators/rule_specs/reconcile_house_rules_v2.yaml` (`controlling_advice_over_later_advice`), not only in the prompt.
- **Role:** eval-only structured-extraction family. Remains HOLD.
- **Spec version:** 3.1
