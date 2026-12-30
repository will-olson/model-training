# Gold-Standard Quality Report (`python -m generators.gold_gate`)

**Updated:** 2026-12-30 05:15 PT  
**Spec Lint:** PASS (4 specs checked)  
**Hard Shortcut Threshold:** ALL 5 baselines (`regex`, `nn_ngram_3`, `baselines.py`, `majority`, `empty`) MUST be **< 70%** on `challenge.jsonl`.

| Family | Recipe | Train / Eval / Chal | Quar | Spec | Schema | Regex | nn-3g | Base.py | Maj | Gold Anchor | Verdict |
|---|---|---|---:|---|---|---:|---:|---:|---:|---|---|
| `kestrel_reconcile` | `reconciliation-messy` | 1600/200/300 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `vespera_doc_to_json` | `doc-to-json` | 1600/200/300 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `vespera_tools` | `tool-router` | 1600/200/300 | 0 | OK | OK | 50.0% | 33.3% | 0.0% | 16.7% | 60r | **PASS** |
| `vespera_support` | `support-escalation` | 4000/400/500 | 0 | OK | OK | 0.0% | 6.2% | 18.6% | 14.0% | pending | **PASS** |
| `support_escalation` | `support-escalation` | 5000/400/500 | 0 | OK | OK | 0.0% | 6.2% | 25.6% | 6.4% | pending | **PASS** |
| `reconciliation_messy` | `reconciliation-messy` | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | pending | **PASS** |
| `tool_router` | `tool-router` | 5000/400/500 | 0 | OK | OK | 0.0% | 54.4% | 0.0% | 32.8% | pending | **PASS** |
| `lecture_advisor` | `lecture-advisor` | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | pending | **PASS** |
| `api_snippets` | `api-snippets` | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | pending | **PASS** |
| `sql_challenge` | `sql-challenge` | 120/40/400 | 0 | OK | FAIL | 0.0% | 0.0% | 0.0% | 0.0% | pending | **FAIL** (schema_validate_failed) |
