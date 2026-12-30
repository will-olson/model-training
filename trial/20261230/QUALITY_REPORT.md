# Gold-Standard Quality Report (`python -m generators.gold_gate`)

**Updated:** 2026-12-30 08:17 PT  
**Spec Lint:** PASS (9 specs checked)  
**Bar:** strict  
**Hard gates:** schema valid; every shortcut baseline < 70% on challenge; independent re-derivation agreement >= 98% on train_eval and challenge (NZChiefy `audit_independent.api` when registered, otherwise multimodal grounding/uniqueness re-derivation); gold anchor >= 50 rows. Default bar is strict: NZChiefy strong spec/regex baselines at or above 70% on challenge fail the family. Pass --bar relaxed to report those scores without failing. William has not yet chosen between strict and relaxed. Caveat: NZChiefy's support checkers (`vespera_support`, `support_escalation`) only verify that the target tuple is in the policy enum; they do not re-read the prompt. Prompt-to-label consistency for those families is checked against provenance `rule_id`.

| Family | Kind | Train / Eval / Chal | Quar | Spec | Schema | Regex | nn-3g | Base.py | Maj | Indep. agree | Anchor | Auditor strong (challenge) | Verdict |
|---|---|---|---:|---|---|---:|---:|---:|---:|---|---:|---|---|
| `kestrel_reconcile` | text | 1600/200/300 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 100.0%/100.0% | 60 | spec_solver: 100.0% >=70% | **FAIL** (auditor_strong_baseline_ge_70pct(1.0), manifest_hold(HOLD)) |
| `vespera_doc_to_json` | text | 1600/200/300 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 100.0%/100.0% | 60 | spec_regex: 0.0% <70% | **FAIL** (manifest_hold(HOLD)) |
| `vespera_tools` | text | 1600/200/300 | 0 | OK | OK | 33.3% | 33.3% | 0.0% | 16.7% | 100.0%/100.0% | 60 | spec_phrase_table: 33.3% <70% | **FAIL** (manifest_hold(HOLD)) |
| `vespera_support` | text | 2000/250/400 | 0 | OK | OK | 0.0% | 56.8% | 0.0% | 15.5% | 100.0%/100.0% | 60 | spec_keyword: 16.0% <70% | **FAIL** (phrasebank_p1(nzchiefy_fuzzy_nn_challenge=0.9025), manifest_hold(HOLD)) |
| `vespera_support_v3` | text | 2000/250/400 | 0 | OK | OK | 0.0% | 11.2% | 0.0% | 17.8% | 100.0%/100.0%/100.0% | 60 | n/a | **FAIL** (prompt_spec_parser_ge_70pct(1.0000)) |
| `kestrel_refund_adjudication` | text | 1600/200/300 | 0 | OK | OK | 0.0% | 34.3% | 0.0% | 43.3% | 100.0%/100.0%/100.0% | 60 | n/a | **FAIL** (prompt_spec_parser_ge_70pct(1.0000)) |
| `vespera_access_approval` | text | 1600/200/300 | 0 | OK | OK | 0.0% | 25.7% | 0.0% | 54.7% | 100.0%/100.0%/100.0% | 60 | n/a | **FAIL** (prompt_spec_parser_ge_70pct(1.0000)) |
| `insurance_claim_triage` | text | 1600/200/300 | 0 | OK | OK | 0.0% | 29.7% | 0.0% | 45.3% | 100.0%/100.0%/100.0% | 60 | n/a | **FAIL** (prompt_spec_parser_ge_70pct(1.0000)) |
| `support_escalation` | text | 2000/250/400 | 0 | OK | OK | 0.0% | 46.5% | 0.0% | 15.5% | 100.0%/100.0% | 60 | spec_keyword: 15.0% <70% | **FAIL** (phrasebank_p1(feldy_fuzzy_nn_challenge=0.8850), manifest_hold(HOLD)) |
| `reconciliation_messy` | text | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 100.0%/100.0% | 60 | n/a | **PASS** |
| `tool_router` | text | 5000/400/500 | 0 | OK | OK | 0.0% | 54.4% | 0.0% | 32.8% | 100.0%/100.0% | 60 | n/a | **PASS** |
| `lecture_advisor` | text | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 100.0%/100.0% | 60 | n/a | **PASS** |
| `api_snippets` | text | 5000/400/500 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 100.0%/100.0% | 60 | n/a | **PASS** |
| `sql_challenge` | text | 120/40/400 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | 100.0%/100.0% | 60 | n/a | **PASS** |
| `mm_invoices` | multimodal | 220/40/40 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | n/a | **PASS** |
| `mm_bank_statements` | multimodal | 180/35/35 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | n/a | **PASS** |
| `mm_contracts_clauses` | multimodal | 180/35/35 | 0 | OK | OK | 0.0% | 54.3% | 0.0% | 25.7% | mm 100.0% | 60 | n/a | **PASS** |
| `mm_quarterly_reports` | multimodal | 110/20/20 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | n/a | **PASS** |
| `mm_messy_tables` | multimodal | 880/160/160 | 0 | OK | OK | 0.0% | 6.2% | 0.0% | 8.1% | mm 100.0% | 60 | n/a | **PASS** |
| `mm_purchase_orders` | multimodal | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | mm_regex_extraction: 0.0% <70% | **FAIL** (manifest_hold(HOLD)) |
| `mm_payroll_stubs` | multimodal | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | mm_regex_extraction: 0.0% <70% | **FAIL** (manifest_hold(HOLD)) |
| `mm_insurance_claims` | multimodal | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | mm_regex_extraction: 0.0% <70% | **FAIL** (manifest_hold(HOLD)) |
| `mm_shipping_manifests` | multimodal | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | trunc 0/60 | **PASS** |
| `mm_medical_billing` | multimodal | 480/60/60 | 0 | OK | OK | 0.0% | 0.0% | 0.0% | 0.0% | mm 100.0% | 60 | mm_regex_extraction: 0.0% <70% | **FAIL** (manifest_hold(HOLD)) |
