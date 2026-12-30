# Gold-Standard Quality Report (`python -m generators.gold_gate`)

**Updated:** 2026-12-30 05:17 PT  
**Spec Lint:** PASS (4 specs checked)  
**Hard Shortcut Threshold:** ALL 5 baselines (`regex`, `nn_ngram_3`, `baselines.py`, `majority`, `empty`) MUST be **< 70%** on `challenge.jsonl`.

| Family | Recipe | Train / Eval / Chal | Quar | Spec | Schema | Regex | nn-3g | Base.py | Maj | Gold Anchor | Verdict |
|---|---|---|---:|---|---|---:|---:|---:|---:|---|---|
| `kestrel_reconcile` | `reconciliation-messy` | 1600/200/300 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `vespera_doc_to_json` | `doc-to-json` | 1600/200/300 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `vespera_tools` | `tool-router` | 1600/200/300 | 0 | OK | OK | 50.0% | 33.3% | 0.0% | 16.7% | 60r | **PASS** |
| `vespera_support` | `support-escalation` | 2000/250/400 | 0 | OK | OK | 0.0% | 25.0% | 0.0% | 15.5% | 60r | **PASS** |
| `support_escalation` | `support-escalation` | 2000/250/400 | 0 | OK | OK | 0.0% | 22.2% | 0.0% | 15.5% | 60r | **PASS** |
| `reconciliation_messy` | `reconciliation-messy` | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `tool_router` | `tool-router` | 5000/400/500 | 0 | OK | OK | 0.0% | 54.4% | 0.0% | 32.8% | 60r | **PASS** |
| `lecture_advisor` | `lecture-advisor` | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `api_snippets` | `api-snippets` | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `sql_challenge` | `sql-query` | 120/40/400 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `mm_purchase_orders` | `doc-to-json` | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `mm_payroll_stubs` | `doc-to-json` | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `mm_insurance_claims` | `doc-to-json` | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `mm_shipping_manifests` | `doc-to-json` | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
| `mm_medical_billing` | `doc-to-json` | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 60r | **PASS** |
