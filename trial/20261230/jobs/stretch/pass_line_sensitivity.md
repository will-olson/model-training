# Pass-line sensitivity (draft)

No model predictions exist yet, so this table shows how the decision rule changes with the pass line, not results. Challenge sizes set the resolution: one row is 1/n.

| Candidate | Challenge rows | 1 row = pts | line 0.80: correct needed | line 0.85: correct needed | line 0.90: correct needed | line 0.95: correct needed |
|---|---|---|---|---|---|---|
| P1-vespera-support-private-policy-llama3b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| G6-vespera-support-qwen3-4b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| G1-vespera-support-qwen3-8b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| C3-lecture-advisor-llama3b-quick-newdata | 500 | 0.20 | 400 | 425 | 450 | 475 |
| C6-docs-invoices-doc-to-json-qwen06b-quick | 40 | 2.50 | 32 | 34 | 36 | 38 |
| C5-reconcile-messy-mistral-quick-newdata | 500 | 0.20 | 400 | 425 | 450 | 475 |
| C9-clauses-contracts-mistral-quick | 35 | 2.86 | 28 | 30 | 32 | 34 |
| C1-support-llama3b-quick-newdata | 500 | 0.20 | 400 | 425 | 450 | 475 |
| C2-tools-nemotron-nano4b-quick-newdata | 500 | 0.20 | 400 | 425 | 450 | 475 |
| G3-sdk-code-qwen25-coder-7b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| C10-sdk-mistral-newdata | 500 | 0.20 | 400 | 425 | 450 | 475 |
| C8-sql-llama3b-quick-baseline | 400 | 0.25 | 320 | 340 | 360 | 380 |
| C4-lecture-advisor-mistral-warmstart-clauses | n/a | | | | | |
| P2-vespera-doc-private-schema-qwen06b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| G2-doc-to-json-qwen3-4b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| P3-kestrel-reconcile-house-rules-mistral | 500 | 0.20 | 400 | 425 | 450 | 475 |
| P4-vespera-tools-private-catalog-nemotron4b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| G4-workflow-qwen3-8b-14b | 500 | 0.20 | 400 | 425 | 450 | 475 |
| M1-muse-glimmer-workflows-base-eval | 100 | 1.00 | 80 | 85 | 90 | 95 |
| M2-muse-glimmer-page-image-base-eval | 80 | 1.25 | 64 | 68 | 72 | 76 |
| G5-vlm-charts-gemma4-e4b | 80 | 1.25 | 64 | 68 | 72 | 76 |

Reading: a 35-40 row challenge (clauses, invoices) moves 2.5-2.9 points per row, so a 10-point margin there is only 4 rows. Private packs now have 498-500 rows (about 0.2 points per row).

Margin sensitivity for (b) vs (c): the default margin is +10 points. At +5 points more candidates would count as improved; at +15 fewer. Without measured scores, no candidate changes status from this table.

G4 row counts its Vespera tools challenge; its two workflow suites have 100 scenarios each.
