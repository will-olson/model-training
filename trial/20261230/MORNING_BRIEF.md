# Morning Brief - Unattended Corpus Expansion & Paid-Job Queue (2026-12-30)

## One-Screen Summary
- **Repo / Branch:** will-olson/model-training rebased onto **v1.3.1 (7f58472)**, branch bots/data-run-20261230 (PROVISIONAL dropped for all landed v1.3.1 contracts).
- **Total Generated Output (out/):** **5,581 files** (128.52 MB, well under 6 GB cap) containing **41,907 supervised rows** across 15 families: 6 large-scale v1.3.1 text packs (30,060 rows + size-matched Quick/Pilot subsets), 4 high-ROI private-knowledge packs (8,697 rows backed by 5 versioned internal rule specs), 6 multimodal document/table/chart families (**1,040 PDFs**, **508 PNGs**, **300 CSVs**, **300 messy XLSXs**, **300 Parquets**, **790 Markdowns**, **2,600 QA rows**), and **200 multi-step workflow scenarios**.
- **Audits vs PLAN.md Section 10 Thresholds:** **10/10 audited datasets PASS** every threshold - skeletons/row >= 0.969 (threshold >= 0.50), top_skeleton <= 0.008 (threshold <= 0.05), **0 exact & 0 near-duplicate leaks** against all v1.3.1 locked sets, **0 locked Stanford lectures used**, **100% determinism** (byte-identical sha256 across 2 runs), **10/10 text/doc-extracted datasets pass train data validate**, and git diff recipes/ is **empty**.
- **Safety:** 0 paid commands run, 0 HF Jobs submitted, 0 HF tokens read, 0 changes to recipes/, manifests, or pins.

### Top 5 Paid-Job Candidates (Run Cheap Base-Model Eval FIRST as Go/No-Go!)
| Rank | Candidate | Base Model | Pair Est. (Offline) | Why Fine-Tune Beats Prompting/Rules |
|---:|---|---|---:|---|
| 1 | **Vespera Private Support Policy v2.0** (support-escalation) | Llama 3.2 3B | **USD 2.10** | 18 private precedence rules (~3,400 tokens); support_priority_rule = **28.0%** (67% headroom); saves ~170M input tokens/day at 50k tickets/day. |
| 2 | **Vespera ERP Doc-to-JSON v2.0** (doc-to-json) | Qwen3-0.6B | **USD 2.10** | Proprietary Feb-1 fiscal calendar, CC-* codes, regional withholding; base fails ~100% without schema prompt; ultra-cheap 0.6B serving. |
| 3 | **Vespera Private Tool Catalog v2.0** (tool-router) | Nemotron Nano 4B | **USD 12.60** | Overlapping internal US/EU GDPR & hot/cold audit tools + write refusals; replaces 4-pattern template; 1,568+ distinct targets. |
| 4 | **Kestrel House-Rules Reconcile v2.0** (reconciliation-messy) | Mistral 7B | **USD 12.60** | House tolerance bands (USD<=50c non-VIP, EUR<=100c, VIP/GBP 0 tol, SWIFT fee review); 0 false matches; reconcile_rules = 0% on messy text. |
| 5 | **PDF-Extracted Invoices -> JSON** (doc-to-json) | Qwen3-0.6B | **USD 2.10** | 300 ReportLab PDFs -> pdftotext -> strict integer-cent JSON; avoids expensive VLM image tokens at 25k invoices/day. |

*(All prices are offline hardware timeout ceilings from uv run train jobs plan, live: false. William runs live quotes with HF_TOKEN. All new-data runs use uv run train jobs run --dataset ... per Feldy finding #1.)*

---

## Output Counts & Sizes by Format
| Format | Files | Size (MB) |
|---|---:|---:|
| .jsonl | 93 | 82.94 |
| .png | 778 | 32.84 |
| .pdf | 1,190 | 5.61 |
| .json | 27 | 3.37 |
| .xlsx | 300 | 1.55 |
| .txt | 1,190 | 1.01 |
| .parquet | 300 | 0.51 |
| .md | 803 | 0.42 |
| .html | 200 | 0.12 |
| .csv | 300 | 0.07 |
| .xml | 200 | 0.06 |
| .tsv | 200 | 0.03 |

## Audit Results vs PLAN.md Section 10 Thresholds
| Dataset | Train | Challenge | Skel/Row (>=0.5) | Top Skel (<=0.05) | Distinct Targets | Locked Leaks (0) | Challenge Majority Shortcut | Pass |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| api_snippets | 5,000 | 500 | 1.000 | 0.000 | 5,900 | 0/0 | 0.00 | PASS |
| lecture_advisor | 5,000 | 500 | 1.000 | 0.000 | 3,400 | 0/0 | 0.04 | PASS |
| mm_bank_statements | 180 | 35 | 1.000 | 0.006 | 250 | 0/0 | 0.03 | PASS |
| mm_contracts_clauses | 180 | 35 | 1.000 | 0.006 | 11 | 0/0 | 0.26 | PASS |
| mm_invoices | 220 | 40 | 1.000 | 0.004 | 300 | 0/0 | 0.03 | PASS |
| mm_messy_tables | 880 | 160 | 1.000 | 0.001 | 907 | 0/0 | 0.08 | PASS |
| reconciliation_messy | 5,000 | 500 | 0.969 | 0.001 | 5,900 | 0/0 | 0.00 | PASS |
| sql_challenge | 120 | 400 | 1.000 | 0.008 | 560 | 0/0 | 0.00 | PASS |
| support_escalation | 5,000 | 500 | 1.000 | 0.000 | 16 | 0/0 | 0.06 | PASS |
| tool_router | 5,000 | 500 | 0.997 | 0.000 | 1,568 | 0/0 | 0.33 | PASS |

## Deprioritized / Dropped Families (Where Rules or Prompts Suffice, or Runtime Missing)
- **api-snippets / SDK:** No Docker on box -> container functional grading is inconclusive (diagnostic AST + in-process reference check only). Defer paid training until isolated sandbox runtime exists.
- **Clean reconciliation:** baselines.py deterministic rules already score 75%+ on clean JSON records; focus spend on reconciliation-messy and Kestrel house rules.
- **sql-query (single-table):** Public data is already varied; kept as 400-row multi-table JOIN/HAVING challenge suite only.
- **CUAD clause-extract (text-only):** Did not fabricate legal text for CUAD per PLAN.md 4.6; synthetic contracts are isolated under out/multimodal/contracts_clauses/ clearly marked SYNTHETIC.
- **charts_vlm:** Text-only recipes reject image rows; 300 PNG charts + 600 Chart QA rows are staged for future VLM recipes.

## Key Decisions & Peer Integration
- **v1.3.1 Rebase:** Rebased cleanly onto 7f58472; imported pinned Stanford corpus (uv run train stanford import --json, 6,384 chunks, zero cost, no HF token).
- **Feldy (/workspace/mt-jobs):** Incorporated all 6 findings - uv run train jobs run --dataset ... path, explicit reconciliation-messy targeting, exact size-matched Quick (64/32) & Pilot subsets for fair ablations, reconcile_rules format-mismatch note, SDK low-priority, and merged Feldy's candidate rankings into queue.json.
- **NZChiefy (/workspace/mt-audit):** AUDIT_REPORT.md was not yet present at wrap-up; all local generators, manifests, seeds, and samples are committed in /workspace/mt-run for independent audit.
- **GitHub Actions Guard:** .github/workflows/verify.yml has on: [push, pull_request]. Commits include [skip ci] and the Draft PR was **skipped** to avoid triggering GitHub Actions on the USD 0 Actions budget.

## What William Needs to Do (Last Mile)
1. **Run Step-0 base-model evals** on the top 1-3 challenge sets (vespera_support, vespera_doc_to_json, vespera_tools) to confirm base models miss the pass line.
2. **Run live quotes** (HF_TOKEN on local machine) for the Quick ablation pairs you want to fund.
3. **Approve paid Quick ablations** using the exact uv run train jobs run --dataset ... --paid commands in trial/20261230/queue.json, then enter billed/realized amounts into value.py.
4. **Optional PR/Push:** Grant write scope on GITHUB_PUSH_TOKEN for will-olson/model-training (returned 403 during push attempt) and decide whether to disable verify.yml PR trigger before opening a PR.
