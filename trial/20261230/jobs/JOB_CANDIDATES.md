# Model-training paid-job candidates: trios, economics, private knowledge

## Final review list for William

Updated 5:33 AM PT, Dec 30 2026. Roadmap: **N6 | KR2.1, KR2.2**. Nothing paid has been run. Every base evaluation and every training step needs William's approval.

**Gold-gate sources:** PR #1 at 3ce5867, trial/20261230/QUALITY_REPORT.md and quality_report.json; NZChiefy's /workspace/mt-audit/AUDIT_REPORT.md at 05:30 PT (PR #2 d3ae32a). NZChiefy labels its audit 3ce5867, but its recorded hashes for the four private packs and support_escalation match **newer, uncommitted local files** regenerated at 05:24 PT, not the data in 3ce5867. Those five families are therefore recorded here using the current local files, which were also checked against the uncommitted 05:25 PT quality report. Other families use 3ce5867.

Before funding, the data run should publish these current files to PR #1, and William should recheck the recorded hashes. The published 3ce5867 queue hashes no longer match the current local files for Q1-Q4.

**Later local changes, as of 05:36 PT:** the data run is regenerating uncommitted files. This list preserves the audited snapshot, so some recorded hashes now differ from the local files. Vespera support and support_escalation have new challenge sets that are pending NZChiefy re-audit (NEW-A); several manifests changed for other private packs and tool_router. The data run's uncommitted 05:32 PT quality report lists 20 PASS families, including invoices and contracts, which were absent from the 15-family report at 3ce5867. Feldy has not treated those uncommitted changes as authorization to promote anything. Refresh the recorded hashes and obtain an independent audit before funding.

### PROMOTED

None. NZChiefy's 05:30 PT re-audit says DO NOT SHIP. Do not fund any job now.

### HOLD

All costs are estimated offline ceilings. Payback includes one base evaluation and both training arms, at an assumed 10,000 calls/day.

| # | Candidate | Blocker ID | Reason | Base eval (a) | (b)+(c) | Serving per 1k: fine-tuned vs Muse prompted | Payback including (a) |
|---|---|---|---|---|---|---|---|
| 1 | P1-vespera-support-private-policy-llama3b | NEW-A | pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. | $1.05 | $1.05 + $1.05 | $0.0098 vs $0.3229 | 1.01 days |
| 2 | G6-vespera-support-qwen3-4b | NEW-A | pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. Alternative model; requires PR #4. | $1.05 | $1.05 + $1.05 | $0.0197 vs $0.3229 | 1.04 days |
| 3 | G1-vespera-support-qwen3-8b | NEW-A | pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. Alternative model; requires PR #4. | $1.05 | $1.05 + $1.05 | $0.0197 vs $0.3229 | 1.04 days |
| 4 | C3-lecture-advisor-llama3b-quick-newdata | FELDY-LOW-ROI | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. The lecture is printed in the prompt, so prompting may suffice. Lecture text is CC BY-NC-SA 4.0 (non-commercial). NZChiefy re-audit reports 500/500 lecture challenge agreement. | $0.525 | $1.05 + $1.05 | $0.0243 vs $0.1795 | 1.69 days |
| 5 | C6-docs-invoices-doc-to-json-qwen06b-quick | FELDY-NOT-IN-QUALITY-REPORT, FELDY-LOW-ROI | Family is not covered by QUALITY_REPORT.md at 3ce5867. Data passes NZChiefy; invoice fields and schema keys are in the prompt; challenge has only 40 rows. Uncommitted 05:25 PT quality report also fails this family: independent_agreement_lt_98pct(mm 80.0%), gold_anchor_lt_50(0). | $0.525 | $1.05 + $1.05 | $0.0353 vs $0.1698 | 1.95 days |
| 6 | C5-reconcile-messy-mistral-quick-newdata | FELDY-LOW-ROI | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Data passes NZChiefy, but rules are generic and the A100 pair costs $12.60; estimated training-only payback 19.6 days. | $0.525 | $6.30 + $6.30 | $0.0313 vs $0.0956 | 20.41 days |
| 7 | C9-clauses-contracts-mistral-quick | FELDY-NOT-IN-QUALITY-REPORT, FELDY-LOW-ROI | Family is not covered by QUALITY_REPORT.md at 3ce5867. Data passes NZChiefy; clause text is in the prompt; A100 cost; challenge has only 35 rows. Uncommitted 05:25 PT quality report also fails this family: gold_anchor_lt_50(0). | $0.525 | $6.30 + $6.30 | $0.0459 vs $0.1127 | 19.62 days |
| 8 | C1-support-llama3b-quick-newdata | NEW-A, FELDY-LOW-ROI | pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited support_escalation snapshot: a keyword baseline solved 398/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 60/400 with that same baseline and has not been audited. This pack duplicates P1. | $1.05 | $1.05 + $1.05 | $0.0098 vs $0.3229 | 1.01 days |
| 9 | C2-tools-nemotron-nano4b-quick-newdata | DEFECT-01, FELDY-LOW-ROI | NZChiefy now passes tool_router with non-blocking DEFECT-01: train/eval and challenge files do not match the manifest. Held locally until the manifest is repaired; the tool list is also printed in the prompt. | $0.525 | $6.30 + $6.30 | $0.0309 vs $0.0682 | 35.19 days |
| 10 | G3-sdk-code-qwen25-coder-7b | FELDY-SANDBOX | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker. Also requires PR #4. | $0.525 | $1.05 + $1.05 | $0.0330 vs $0.1395 | 2.46 days |
| 11 | C10-sdk-mistral-newdata | FELDY-SANDBOX | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker. | $0.525 | $6.30 + $6.30 | $0.0330 vs $0.1393 | 12.34 days |
| 12 | C8-sql-llama3b-quick-baseline | FELDY-EXPLORATORY | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SQL baseline/exploratory run only. | $0.525 | n/a | $0.0129 vs $0.0822 | 2.27 days |
| 13 | C4-lecture-advisor-mistral-warmstart-clauses | FELDY-EXPLORATORY | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Lecture data passes NZChiefy; warm-start lineage test, and lecture-advisor depends on the local Stanford corpus. | $0.525 | $6.30 + $6.30 | $0.0486 vs $0.1795 | 10.02 days |
| 14 | Q5-multimodal-claims-doc-to-json-qwen06b | NEW-B | NZChiefy NEW-B: deterministic regex extraction solves 60/60 insurance-claims challenge rows because all answers are printed. | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.1694 | 1.9 days |
| 15 | P2-vespera-doc-private-schema-qwen06b | BLOCKER-003 | NZChiefy BLOCKER-003 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. | $1.05 | $1.05 + $1.05 | $0.0109 vs $0.2236 | 1.48 days |
| 16 | G2-doc-to-json-qwen3-4b | BLOCKER-003 | NZChiefy BLOCKER-003 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. Alternative model; requires PR #4. | $1.05 | $1.05 + $1.05 | $0.0219 vs $0.2236 | 1.56 days |
| 17 | P3-kestrel-reconcile-house-rules-mistral | BLOCKER-002 | NZChiefy BLOCKER-002 remains open: grounding and labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. | $1.05 | $6.30 + $6.30 | $0.0245 vs $0.3056 | 4.86 days |
| 18 | P4-vespera-tools-private-catalog-nemotron4b | BLOCKER-004, FELDY-ANCHOR-COUNT | NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report. | $1.05 | $6.30 + $6.30 | $0.0160 vs $0.2395 | 6.11 days |
| 19 | G4-workflow-qwen3-8b-14b | BLOCKER-004, FELDY-ANCHOR-COUNT | NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report. Alternative model; requires PR #4. | $1.05 | $1.05 + $1.05 | $0.0160 vs $0.2395 | 1.41 days |
| 20 | M1-muse-glimmer-workflows-base-eval | FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY | Family is not covered by QUALITY_REPORT.md at 3ce5867. Workflow data passes NZChiefy; Muse is evaluation-only and has no training path. | $4.20 | n/a | n/a | n/a |
| 21 | M2-muse-glimmer-page-image-base-eval | FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY | Family is not covered by QUALITY_REPORT.md at 3ce5867. Chart data passes NZChiefy; evaluation-only image comparison. | $4.20 | n/a | n/a | n/a |
| 22 | G5-vlm-charts-gemma4-e4b | FELDY-NOT-IN-QUALITY-REPORT, FELDY-NO-VLM | Family is not covered by QUALITY_REPORT.md at 3ce5867. Chart data passes NZChiefy; watch list only, no image training path. | $0.525 | n/a | n/a | n/a |

If the private-data shortcuts are fixed, P1 (Llama 3.2 3B) would be reconsidered first. G6 (Qwen3-4B) and G1 (Qwen3-8B) are alternatives requiring PR #4; fund at most one model. C3 is the lowest-cost candidate whose data currently passes both reports, but its lecture is printed in the prompt and its license is non-commercial.

### PR #4 model profiles

MadiPeni PR #4 was read at 3e0d2d0 and not modified. Its newer model map relies on the data-run report alone when the audit differs; this list requires both.
- Qwen3-4B: G6 (Vespera support) and G2 (Vespera doc-to-JSON), both held; also a held alternative for C3 and C5.
- Qwen3-8B: G1 (Vespera support) and G4 (Vespera tools/workflows), both held; also a held alternative for C3 and C5.
- Qwen3-14B: G4 alternative on Vespera tools, A100, $8.40 per training arm; held with G4.
- Qwen2.5-Coder-7B: G3 on api_snippets, which passes both data gates but remains held because functional grading needs Docker.
- Muse Glimmer: evaluation-only.

Held PR #4 alternatives for families that pass both data checks. All 12 offline plans succeeded on the PR #4 CLI. Exact commands are in candidates.json under pr4_alternatives. Column (a) is a cost estimate only.

| Alternative | Family and blocker | Base eval (a) | (b)+(c) | Serving per 1k: fine-tuned vs Muse prompted | Payback including (a) |
|---|---|---|---|---|---|
| C3 + Qwen/Qwen3-4B | lecture_advisor, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0486 vs $0.1795 | 2.01 days |
| C3 + Qwen/Qwen3-8B | lecture_advisor, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0486 vs $0.1795 | 2.01 days |
| C5 + Qwen/Qwen3-4B | reconciliation_messy, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.0956 | 4.08 days |
| C5 + Qwen/Qwen3-8B | reconciliation_messy, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.0956 | 4.08 days |

### Roadmap status (PR #5, bbc33db)

- **KR2.1:** ≥5 base-eval-first job trios (base eval → new-data fine-tune → old-data ablation) with commands validated offline against the real CLI. Partially met. 17 trios have both training arms validated by offline planning (12 on the current main CLI; the rest need PR #4). No repo command runs a standalone base evaluation, so that step has no executable command to validate. Most of these trios are on hold.
- **KR2.2:** every promoted job has pass line, offline cost estimate, and sourced serving economics + payback. No promoted jobs, so no promoted job violates this requirement; there is also no promoted trio demonstrating it. P1, G6 and G1, now on hold, each have pass lines, offline estimates for all three steps, sourced serving prices and payback.

---
Prepared by Feldy, Wed Dec 30 2026; updated about 5:33 AM PT. Roadmap: N6 | KR2.1, KR2.2.

Repo: /workspace/mt-jobs/repo, branch bots/jobs-20261230 off main 6afcb4b (includes v1.3.1). Data: /workspace/mt-run, branch bots/data-run-20261230 (PR #1).
Machine-readable list: /workspace/mt-jobs/candidates.json. Previous version kept as candidates.v2-pre-trios.json and JOB_CANDIDATES.v2-pre-trios.md.

Nothing paid was run. No HF Jobs submission and no finetune quote. Changes are on bots/jobs-20261230 under trial/20261230/jobs/, in PR #3 (https://github.com/will-olson/model-training/pull/3); William merges. Live quote: William runs quote.

## Bottom line

- Verified PR #1 at 3ce5867; five families below use the current local 05:24 PT regeneration, as explained at the top. The four private packs are vespera_support (2000/250/400 train/eval/challenge), vespera_doc_to_json, vespera_tools and kestrel_reconcile (each 1600/200/300). Their rules are withheld from the prompt and stored in generators/rule_specs/.
- Ranking still favors private knowledge and strict output contracts. P1 remains first for future reconsideration, with G6 and G1 as alternatives; all candidates are on hold.
- Every training candidate is a trio: (a) base eval, (b) new-data fine-tune only if (a) misses, (c) old-data ablation. C8 is a baseline-only exception; M1, M2 and G5 are evaluation-only or watch-list entries.
- Base evaluations are proposed as small paid HF Jobs. William must approve each one.
- Llama 3.2 3B is unblocked (William accepted its license).
- Earlier history: the original Vespera support pack scored 96.67% with 3-gram retrieval. NZChiefy closed BLOCKER-001 at 04:56 PT on the earlier regeneration ee960d8. The current local 05:24 PT pack scores 25.25%.

## Ranked candidates

Costs are offline train jobs plan ceilings, not bills.

| Rank | Candidate | Task | Private knowledge | (a) base eval | (b)+(c) offline | Serving per 1k calls, small FT vs Muse prompted; payback including (a) |
|---|---|---|---|---|---|---|
| 1 | P1-vespera-support-private-policy-llama3b | support (Vespera private policy v3) | high: fictional company policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0098 vs $0.3229; 1.01 days |
| 2 | G6-vespera-support-qwen3-4b | support (Vespera private policy v3, smaller ungated base) | high: fictional company policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0197 vs $0.3229; 1.04 days |
| 3 | G1-vespera-support-qwen3-8b | support (Vespera private policy v3, larger base) | high: fictional company policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0197 vs $0.3229; 1.04 days |
| 4 | C3-lecture-advisor-llama3b-quick-newdata | lecture-advisor | low: lecture text is in the prompt; grounded citation contract | $0.525 | $1.05 + $1.05 | $0.0243 vs $0.1795; 1.69 days |
| 5 | C6-docs-invoices-doc-to-json-qwen06b-quick | doc-to-json (invoice PDF text) | low: schema keys in prompt, fields printed on page | $0.525 | $1.05 + $1.05 | $0.0353 vs $0.1698; 1.95 days |
| 6 | C5-reconcile-messy-mistral-quick-newdata | reconcile messy (public-rules generated pack) | medium: house conventions implicit in labels, but generic | $0.525 | $6.30 + $6.30 | $0.0313 vs $0.0956; 20.41 days |
| 7 | C9-clauses-contracts-mistral-quick | clauses (synthetic contract text) | low: clause question and excerpt in prompt | $0.525 | $6.30 + $6.30 | $0.0459 vs $0.1127; 19.62 days |
| 8 | C1-support-llama3b-quick-newdata | support (second Vespera private policy pack) | high: current pack uses Vespera private support policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0098 vs $0.3229; 1.01 days |
| 9 | C2-tools-nemotron-nano4b-quick-newdata | tools (public tool list in prompt) | none: allowed tools listed in each prompt | $0.525 | $6.30 + $6.30 | $0.0309 vs $0.0682; 35.19 days |
| 10 | G3-sdk-code-qwen25-coder-7b | sdk (api-snippets, code model) | none yet: SDK spec is written in each prompt; internal_sdk_v2.yaml exists but no private SDK dataset has landed | $0.525 | $1.05 + $1.05 | $0.0330 vs $0.1395; 2.46 days |
| 11 | C10-sdk-mistral-newdata | sdk (api-snippets) | none yet: SDK spec is written in each prompt; internal_sdk_v2.yaml exists but no private SDK dataset has landed | $0.525 | $6.30 + $6.30 | $0.0330 vs $0.1393; 12.34 days |
| 12 | C8-sql-llama3b-quick-baseline | sql | low: schema in prompt | $0.525 | n/a | $0.0129 vs $0.0822; 2.27 days |
| 13 | C4-lecture-advisor-mistral-warmstart-clauses | lecture-advisor warm start | low | $0.525 | $6.30 + $6.30 | $0.0486 vs $0.1795; 10.02 days |
| 14 | Q5-multimodal-claims-doc-to-json-qwen06b | doc-to-json (insurance claims PDF text) | none: all target values, including totals, are printed in the document | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.1694; 1.9 days |
| 15 | P2-vespera-doc-private-schema-qwen06b | doc-to-json (Vespera ERP private schema v3) | high: fiscal calendar, cost-center codes and withholding withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0109 vs $0.2236; 1.48 days |
| 16 | G2-doc-to-json-qwen3-4b | doc-to-json (Vespera ERP private schema v3, larger base) | high: fiscal calendar, cost-center codes and withholding withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0219 vs $0.2236; 1.56 days |
| 17 | P3-kestrel-reconcile-house-rules-mistral | reconcile messy (Kestrel house rules v3) | high: house tolerance bands and VIP exceptions withheld from prompt | $1.05 | $6.30 + $6.30 | $0.0245 vs $0.3056; 4.86 days |
| 18 | P4-vespera-tools-private-catalog-nemotron4b | tools (Vespera private tool catalog v3) | high: fictional internal tool names withheld; but single-step routing | $1.05 | $6.30 + $6.30 | $0.0160 vs $0.2395; 6.11 days |
| 19 | G4-workflow-qwen3-8b-14b | multi-step workflows (proxy training on Vespera private tools) | medium: private tool catalog withheld in the Vespera tools proxy; workflow suites are generic | $1.05 | $1.05 + $1.05 | $0.0160 vs $0.2395; 1.41 days |
| 20 | M1-muse-glimmer-workflows-base-eval | multi-step workflows (ticket->tool->reply; PDF->extract->reconcile->exception) | medium: multi-step contract; rules mostly generic | $4.20 | n/a | n/a; n/a |
| 21 | M2-muse-glimmer-page-image-base-eval | page-image / chart extraction | low-medium: image reading; schemas printed | $4.20 | n/a | n/a; n/a |
| 22 | G5-vlm-charts-gemma4-e4b | page-image / chart extraction (Gemma 4 E4B) | low-medium: image reading; schemas printed | $0.525 | n/a | n/a; n/a |

Why this order: Vespera support first, as the strongest private-knowledge candidate to reconsider if its shortcut is fixed; then lower-ROI families, insurance claims, families solvable by deterministic parsers, and evaluation-only entries.

## Step (a): base-model eval route

Base evaluations are small paid HF Jobs and require William's approval before running.
- No eval-only path exists in repo tooling. The closest offline estimate is train jobs plan, which prices a timeout but plans a **training** job. The pricing commands below are cost estimates only; do not submit those training plans as base evaluations.
- Allowance: 15 minutes for one pass ($0.525 on L4) or 30 minutes for two passes or workflows ($1.05 on L4), using repo fallback rates. Mistral, Nemotron and other explicitly marked evaluations use 4-bit loading on L4; the planner does not check GPU fit. Actual runtime is unknown.
- Muse Glimmer 30B: $4.20 for 30 minutes on A100-large, using a hardware-only proxy. Its BF16 weights are 59.6 GB; confirm memory fit. Gemma: $0.525 hardware-only proxy on L4.
- Score saved {id: prediction} files with scoring/score_challenge.py. The queue's train eval score commands fail when pointed directly at challenge files; see the queue cross-check below.
- Go/no-go: if the best (a) pass reaches the task pass line (about 0.90 with safety gates), do not fund (b). If (a) passes with the spec in the prompt but fails zero-shot, fine-tuning is only an economic choice for William.
- A deterministic parser that solves the challenge is also a reason not to fund training.

| Candidate | Base eval ceiling | Timeout and hardware | Offline pricing command (cost only) | Checkout |
|---|---|---|---|---|
| P1-vespera-support-private-policy-llama3b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| G6-vespera-support-qwen3-4b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| G1-vespera-support-qwen3-8b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| C3-lecture-advisor-llama3b-quick-newdata | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe lecture-advisor --budget 5.0 --preset llama-lecture-advisor-quick --dataset /workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric grounded --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C6-docs-invoices-doc-to-json-qwen06b-quick | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C5-reconcile-messy-mistral-quick-newdata | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe reconciliation-messy --budget 5.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C9-clauses-contracts-mistral-quick | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe clause-extract --budget 5.0 --preset mistral-clause-extract-quick --dataset /workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C1-support-llama3b-quick-newdata | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| C2-tools-nemotron-nano4b-quick-newdata | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe tool-router --budget 5.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/text/tool_router/train_quick_matched.jsonl --model nemotron --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| G3-sdk-code-qwen25-coder-7b | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe api-snippets --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 15 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| C10-sdk-mistral-newdata | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe api-snippets --budget 5.0 --preset mistral-api-snippets-quick --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric python --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C8-sql-llama3b-quick-baseline | $0.525 | 15 min l4x1 | `uv run train jobs plan --preset llama-sql-query-quick --dataset /workspace/mt-run/out/text/sql_challenge/train_eval.jsonl --flavor l4x1 --minutes 15 --budget 5.0 --json` | main |
| C4-lecture-advisor-mistral-warmstart-clauses | $0.525 | 15 min l4x1 | `uv run train jobs plan --preset mistral-lecture-advisor-quick --dataset /workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl --flavor l4x1 --method qlora --minutes 15 --budget 5.0 --json` | main |
| Q5-multimodal-claims-doc-to-json-qwen06b | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| P2-vespera-doc-private-schema-qwen06b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| G2-doc-to-json-qwen3-4b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| P3-kestrel-reconcile-house-rules-mistral | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe reconciliation-messy --budget 5.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| P4-vespera-tools-private-catalog-nemotron4b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe tool-router --budget 5.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model nemotron --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| G4-workflow-qwen3-8b-14b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| M1-muse-glimmer-workflows-base-eval | $4.20 | 30 min a100-large | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --method lora --backend peft --metric json --epochs 1 --minutes 30 --flavor a100-large --budget 12.0 --seed 42 --json` | main |
| M2-muse-glimmer-page-image-base-eval | $4.20 | 30 min a100-large | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --method lora --backend peft --metric json --epochs 1 --minutes 30 --flavor a100-large --budget 12.0 --seed 42 --json` | main |
| G5-vlm-charts-gemma4-e4b | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --method lora --backend peft --metric json --epochs 1 --minutes 15 --flavor l4x1 --budget 12.0 --seed 42 --json` | main |

## Economics (all ESTIMATE)

Price sources, fetched today (Dec 30 2026):
- Fireworks serverless docs, https://docs.fireworks.ai/serverless/pricing: models not listed individually are priced by size, input and output alike: less than 4B parameters $0.10 per 1M tokens; 4B-16B $0.20; more than 16B $0.90.
- Fireworks pricing, https://fireworks.ai/pricing, and Together pricing, https://www.together.ai/pricing: Muse Glimmer 30B Standard $0.35 input / $0.04 cached input / $1.50 output per 1M tokens.
- HF Jobs pricing, https://huggingface.co/docs/hub/en/jobs-pricing: 1x L4 $0.80/hour, A100-large $2.50/hour. The repo's offline plan uses fallback rates of $0.035/min (L4) and $0.14/min (A100), which are higher: $2.10/hour and $8.40/hour. Candidate costs keep the repo ceilings.

Method: tokens approximated as characters/4 from mean challenge prompt and target lengths. Small fine-tuned model uses the size tier for its base. Large prompted model is Muse Glimmer 30B; for private packs the rule spec is added to its input. Daily volume is an ASSUMPTION of 10,000 calls/day (the Vespera support card itself assumes 50,000 tickets/day; neither is sourced). Training-only payback = (b)+(c) offline cost / daily serving savings. Payback including base eval = (a)+(b)+(c) / daily serving savings. Both assume equal accuracy.

| Candidate | Small FT $/1k | Muse prompted $/1k | Payback days, training only | Payback days, including base eval |
|---|---|---|---:|---:|
| P1-vespera-support-private-policy-llama3b | 0.0098 | 0.3229 | 0.67 | 1.01 |
| G6-vespera-support-qwen3-4b | 0.0197 | 0.3229 | 0.69 | 1.04 |
| G1-vespera-support-qwen3-8b | 0.0197 | 0.3229 | 0.69 | 1.04 |
| C3-lecture-advisor-llama3b-quick-newdata | 0.0243 | 0.1795 | 1.35 | 1.69 |
| C6-docs-invoices-doc-to-json-qwen06b-quick | 0.0353 | 0.1698 | 1.56 | 1.95 |
| C5-reconcile-messy-mistral-quick-newdata | 0.0313 | 0.0956 | 19.6 | 20.41 |
| C9-clauses-contracts-mistral-quick | 0.0459 | 0.1127 | 18.83 | 19.62 |
| C1-support-llama3b-quick-newdata | 0.0098 | 0.3229 | 0.67 | 1.01 |
| C2-tools-nemotron-nano4b-quick-newdata | 0.0309 | 0.0682 | 33.78 | 35.19 |
| G3-sdk-code-qwen25-coder-7b | 0.033 | 0.1395 | 1.97 | 2.46 |
| C10-sdk-mistral-newdata | 0.033 | 0.1393 | 11.84 | 12.34 |
| C8-sql-llama3b-quick-baseline | 0.0129 | 0.0822 | 1.52 | 2.27 |
| C4-lecture-advisor-mistral-warmstart-clauses | 0.0486 | 0.1795 | 9.62 | 10.02 |
| Q5-multimodal-claims-doc-to-json-qwen06b | 0.0313 | 0.1694 | 1.52 | 1.9 |
| P2-vespera-doc-private-schema-qwen06b | 0.0109 | 0.2236 | 0.99 | 1.48 |
| G2-doc-to-json-qwen3-4b | 0.0219 | 0.2236 | 1.04 | 1.56 |
| P3-kestrel-reconcile-house-rules-mistral | 0.0245 | 0.3056 | 4.48 | 4.86 |
| P4-vespera-tools-private-catalog-nemotron4b | 0.016 | 0.2395 | 5.64 | 6.11 |
| G4-workflow-qwen3-8b-14b | 0.016 | 0.2395 | 0.94 | 1.41 |

Caveats: serverless per-token prices only. Dedicated hosting, caching, retries and reasoning tokens are not included. Muse defaults to reasoning_effort xhigh, which would raise its output tokens and cost. Unknown: real daily volumes, latency, and achieved accuracy.

## Trio commands

`finetune run` has no `--dataset`, so it trains the preset's own (old) dataset and serves as (c) where a finetune task exists. (b) uses `train jobs run --dataset`. PLAN_ID comes from the matching `train jobs plan ... --json`. All paid commands are drafts for William.

### 1. P1-vespera-support-private-policy-llama3b

- Model: meta-llama/Llama-3.2-3B-Instruct (license accepted by William)
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe", "validator_sha256": "919fd9ed39be3d5fd2f76a520395db2bd9091ad8ea3fbe4d0788b77c1a227579", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl (400 rows)", "challenge_sha256": "d1bb58b8087831990c9b1be7188d666eee4aa6b5dc6bede2ad34c4668e9127fc", "seed": 20261230, "manifest_sha256": "75faa14564fe18aa5e0999ef6c403a9443840fab3381635114b960f1735cf64f", "rule_spec": "/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A 3B LoRA can internalize Vespera's private precedence rules (event codes, FED-/VIP- prefixes, compliance overlays) that a base model cannot know without the policy in the prompt.
- Baseline: Current local data (05:24 PT), 400 challenge rows: data-run regex 0.00%, 3-gram retrieval 25.25%, majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with spec in prompt reaches joint accuracy >= 0.90 with 0 missed critical -> do not fund (b); otherwise (b) is eligible
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-support-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run finetune run support --model llama --tier quick   (interactive approval; trains recipes/support-escalation/data.jsonl)` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "datarun-vespera-support-quick-new-20261230-01", "old_arm": "datarun-vespera-support-quick-old-20261230-01"}
- Risk: Old pack puts its policy in the prompt, so (c) measures transfer from a different policy. Quick cannot verify a gain; label exploratory.
- Audit: pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited.
- Gold gate: HOLD (NEW-A) — pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited.

### 2. G6-vespera-support-qwen3-4b

- Model: Qwen/Qwen3-4B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe", "validator_sha256": "919fd9ed39be3d5fd2f76a520395db2bd9091ad8ea3fbe4d0788b77c1a227579", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl (400 rows)", "challenge_sha256": "d1bb58b8087831990c9b1be7188d666eee4aa6b5dc6bede2ad34c4668e9127fc", "seed": 20261230, "manifest_sha256": "75faa14564fe18aa5e0999ef6c403a9443840fab3381635114b960f1735cf64f", "rule_spec": "/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: Qwen3-4B LoRA, an ungated Apache 2.0 model, learns Vespera private support policy; evaluate it alongside P1 as the smaller alternative from PR #4.
- Baseline: Current local data (05:24 PT), 400 challenge rows: data-run regex 0.00%, 3-gram retrieval 25.25%, majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g6-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g6-quick-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a best), and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "growth-g6-quick-new-20261230-01", "old_arm": "growth-g6-quick-old-20261230-01"}
- Risk: Duplicates P1 and G1. Choose at most one model for the paid pair after comparing base evaluations. Requires PR #4 model profile.
- Audit: pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. Alternative model; requires PR #4.
- Gold gate: HOLD (NEW-A) — pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. Alternative model; requires PR #4.

### 3. G1-vespera-support-qwen3-8b

- Model: Qwen/Qwen3-8B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe", "validator_sha256": "919fd9ed39be3d5fd2f76a520395db2bd9091ad8ea3fbe4d0788b77c1a227579", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl (400 rows)", "challenge_sha256": "d1bb58b8087831990c9b1be7188d666eee4aa6b5dc6bede2ad34c4668e9127fc", "seed": 20261230, "manifest_sha256": "75faa14564fe18aa5e0999ef6c403a9443840fab3381635114b960f1735cf64f", "rule_spec": "/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: Qwen3-8B QLoRA internalizes Vespera's private support policy if the smaller Llama 3.2 3B fine-tune (P1) misses the pass line.
- Baseline: Current local data (05:24 PT), 400 challenge rows: data-run regex 0.00%, 3-gram retrieval 25.25%, majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a best), and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "growth-g1-quick-new-20261230-01", "old_arm": "growth-g1-quick-old-20261230-01"}
- Risk: Duplicates P1's task with a larger model at twice P1's serving price. Run only as a fallback after P1. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Audit: pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. Alternative model; requires PR #4.
- Gold gate: HOLD (NEW-A) — pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. Alternative model; requires PR #4.

### 4. C3-lecture-advisor-llama3b-quick-newdata

- Model: meta-llama/Llama-3.2-3B-Instruct (license accepted by William)
- Data: {"new_arm": "/workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl", "sha256": "96a52273c76da685ea9bf28a4e60ae04f6133c30748a08025b6a3c5fb2ebf105", "rows": "64 train / 32 eval (size-matched by the data run at 04:35 PT)", "full_train_eval_sha256": "3fb2c9457ae8e9babfdc8ba8ac62cb02958582eb140752fb790caeb97b5159ce", "challenge": "/workspace/mt-run/out/text/lecture_advisor/challenge.jsonl (500 rows)", "challenge_sha256": "130450f404203db1a12e6182802ec310f8ba33b67e76696d7b731d21066241cb", "seed": 20261230, "manifest_sha256": "5d122efba268eb24e3f18e1ae3ff99360931e43a6b45078934621f31938fe2e2", "old_arm": "recipes/lecture-advisor/data.jsonl", "status": "landed 04:21 PT; matched subset 04:35 PT"}
- Hypothesis: Varied intents and realistic not_covered questions reduce template reliance.
- Baseline: unknown model result; empty-quote shortcut on old pack 10/32 eval.
- (a) Base eval: /workspace/mt-run/out/text/lecture_advisor/challenge.jsonl; zero-shot; lecture excerpt is in the prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base grounded pass >= 0.90 with verbatim quotes -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe lecture-advisor --budget 5.0 --preset llama-lecture-advisor-quick --dataset /workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric grounded --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-lecture-quick-llama-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run finetune run lecture-advisor --model llama --tier quick   (interactive; needs William's local data/stanford corpus)` ($1.05). Pass line: (b) >= (c) + 10 pts grounded pass; no not_covered drop
- Idempotency: {"new_arm": "datarun-lecture-quick-llama-new-20261230-01", "old_arm": "datarun-lecture-quick-llama-old-20261230-01"}
- Risk: Corpus gate for finetune lecture-advisor needs data/stanford (absent on box). CC BY-NC-SA 4.0.
- Gold gate: HOLD (FELDY-LOW-ROI) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. The lecture is printed in the prompt, so prompting may suffice. Lecture text is CC BY-NC-SA 4.0 (non-commercial). NZChiefy re-audit reports 500/500 lecture challenge agreement.

### 5. C6-docs-invoices-doc-to-json-qwen06b-quick

- Model: Qwen/Qwen3-0.6B
- Data: {"new_arm": "/workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl", "sha256": "1bc2b5fcf03ff85a9dcea6ab672cc67ff9b70cb9403bc705952e74beb069bd0a", "rows": "64 train / 32 eval", "full_train_eval": "260 rows (220/40), sha256 ec9a9b9d6def01385bc73ef849786bcf3ec80fcefdbf951ee5ad38a3d6644837", "challenge": "/workspace/mt-run/out/multimodal/invoices/challenge.jsonl (40 rows)", "challenge_sha256": "8a145e7d0dba87b711cf055976cb95d5840d4713de62b23fe078526212fbf554", "seed": 20261230, "manifest_sha256": "8b22e7a9c04282debf1651122ef72a89f7310cc750bb7ae5a278ea7d88d10b3c", "old_arm": "recipes/doc-to-json/data.jsonl", "status": "landed 04:34 PT", "alternates": "bank_statements quick_matched sha256 d44897e2ab7c0510b7889f6be64889e38ce49c7add8b31ccb5600f38014527ae; messy_tables quick_matched sha256 cd9ba7b9d5cd67f228aecbc36ab0fcd020c5b0d2a65b179af5f1def74c13f4fc"}
- Hypothesis: Layout noise from pdftotext improves extraction robustness.
- Baseline: unknown; no rule baseline.
- (a) Base eval: /workspace/mt-run/out/multimodal/invoices/challenge.jsonl; zero-shot; keys listed in prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-docs-invoices-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-docs-invoices-quick-old-20261230-01` ($1.05). Pass line: (b) >= (c) + 10 pts on the 40-row challenge
- Idempotency: {"new_arm": "datarun-docs-invoices-quick-new-20261230-01", "old_arm": "datarun-docs-invoices-quick-old-20261230-01"}
- Risk: 40-row challenge is small. Likely solvable by prompting; demoted.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-LOW-ROI) — Family is not covered by QUALITY_REPORT.md at 3ce5867. Data passes NZChiefy; invoice fields and schema keys are in the prompt; challenge has only 40 rows. Uncommitted 05:25 PT quality report also fails this family: independent_agreement_lt_98pct(mm 80.0%), gold_anchor_lt_50(0).

### 6. C5-reconcile-messy-mistral-quick-newdata

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl", "sha256": "c14881e8fbe1d2b2e1cedac5c0e4659e1c73d6e9f800c9162bfaa1ff3e9c6746", "rows": "64 train / 32 eval", "full_train_eval_sha256": "9025ba28b231c95c1079dd9afe4b9d4b18ba55f13d80e0759f07ba8d1da84176", "challenge": "/workspace/mt-run/out/text/reconciliation_messy/challenge.jsonl (500 rows)", "challenge_sha256": "64596f635d656d2edf929c05ca8355440d55e0abf6f4163d3a4cd33b4ae8eb73", "seed": 20261230, "manifest_sha256": "856dd6bf0e783a97a5a5985c3805effa5f4fa070cbc2571610f42814e7785294", "old_arm": "recipes/reconciliation-messy/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: Messy PDF-extract evidence improves extraction and disposition over the small old pack.
- Baseline: baselines.py reconcile_rules 0/500 (invalid for messy schema). Always-'review' disposition 332/500 = 0.664, but exact-target majority is 0.002.
- (a) Base eval: /workspace/mt-run/out/text/reconciliation_messy/challenge.jsonl; zero-shot; output contract is in the prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base reaches exact JSON >= 0.90 with 0 false matches -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-reconcile-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset recipes/reconciliation-messy/data.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-reconcile-quick-old-20261230-01` ($6.30). Pass line: (b) >= (c) + 10 pts; 0 false matches
- Idempotency: {"new_arm": "datarun-reconcile-quick-new-20261230-01", "old_arm": "datarun-reconcile-quick-old-20261230-01"}
- Risk: Superseded in priority by Kestrel house-rules pack.
- Gold gate: HOLD (FELDY-LOW-ROI) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Data passes NZChiefy, but rules are generic and the A100 pair costs $12.60; estimated payback 19.6 days.

### 7. C9-clauses-contracts-mistral-quick

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl", "sha256": "696cf49394e5771010d53afb68ab82fb44edc67aae6411107c84735fe666836d", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/multimodal/contracts_clauses/challenge.jsonl (35 rows)", "challenge_sha256": "403305ccc6bb73f6cef09bc21b4a0ec00d20c8b5f49e4c9e707b82920a09c7e2", "seed": 20261230, "manifest_sha256": "430e6d5a2e5b7b4139b2efcc2c02c6f9e62941eb51de8a48ad9804cafca7e7b1", "old_arm": "recipes/clause-extract/data.jsonl", "status": "landed 04:34 PT"}
- Hypothesis: Synthetic MSA wording variety helps clause quoting.
- Baseline: empty-quote shortcut 0.257 on the 35-row challenge (audit_summary.json); only 11 distinct targets.
- (a) Base eval: /workspace/mt-run/out/multimodal/contracts_clauses/challenge.jsonl; zero-shot. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base beats empty-quote shortcut and reaches >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe clause-extract --budget 12.0 --preset mistral-clause-extract-quick --dataset /workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-clauses-contracts-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run finetune run clauses --tier quick` ($6.30). Pass line: (b) >= (c) + 10 pts; beats empty-quote shortcut
- Idempotency: {"new_arm": "datarun-clauses-contracts-quick-new-20261230-01", "old_arm": "datarun-clauses-contracts-quick-old-20261230-01"}
- Risk: Coarse targets; A100 cost.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-LOW-ROI) — Family is not covered by QUALITY_REPORT.md at 3ce5867. Data passes NZChiefy; clause text is in the prompt; A100 cost; challenge has only 35 rows. Uncommitted 05:25 PT quality report also fails this family: gold_anchor_lt_50(0).

### 8. C1-support-llama3b-quick-newdata

- Model: meta-llama/Llama-3.2-3B-Instruct
- Data: {"new_arm": "/workspace/mt-run/out/text/support_escalation/train_quick_matched.jsonl", "sha256": "04879537fc4e27de7cf83cf63d85e1bf916acd4e2708c19ccd5a1e6de67c33cc", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/support_escalation/challenge.jsonl (400 rows)", "challenge_sha256": "35e1e8d808485e7a44ca0013ee6059a4967a08eb35a350830d1c7270148973d6", "seed": 20261230, "manifest_sha256": "ac218fb67c1e7b51a8c5fc13ec67fa5a96d242a94d97378938ccb2497da59bf0", "old_arm": "recipes/support-escalation/data.jsonl", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}}
- Hypothesis: Llama 3.2 3B learns the Vespera support policy; alternative generated pack to P1.
- Baseline: Current local data (05:24 PT), 400 challenge rows: data-run regex 0.00%, 3-gram retrieval 22.25%, majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/text/support_escalation/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-support-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run finetune run support --model llama --tier quick` ($1.05). Pass line: (b) >= (c) + 10 pts
- Idempotency: {"new_arm": "datarun-support-quick-new-20261230-01", "old_arm": "datarun-support-quick-old-20261230-01"}
- Risk: Current pack largely duplicates P1 on the same policy; prefer P1.
- Audit: pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited support_escalation snapshot: a keyword baseline solved 398/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 60/400 with that same baseline and has not been audited. This pack duplicates P1.
- Gold gate: HOLD (NEW-A, FELDY-LOW-ROI) — pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited support_escalation snapshot: a keyword baseline solved 398/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 60/400 with that same baseline and has not been audited. This pack duplicates P1.

### 9. C2-tools-nemotron-nano4b-quick-newdata

- Model: nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1
- Data: {"new_arm": "/workspace/mt-run/out/text/tool_router/train_quick_matched.jsonl", "sha256": "39f2270d7cef73db1818f8cd747dd987f8280a20da77caf08a1454c9bd026ac6", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/tool_router/challenge.jsonl (500 rows)", "challenge_sha256": "5f7998a59238077da146d09be9d81010eb09e927f2bf5d8df6c348f04261cbf3", "seed": 20261230, "manifest_sha256": "e6103b9369e0e34c71cd16e8d7b06559038d2e055c1ee814e91bbc81bf74a9ca", "old_arm": "recipes/tool-router/data.jsonl", "status": "PR #1 at 3ce5867; hashes checked against committed manifests where available", "full_counts": {"train": 5000, "selection": 400, "challenge": 500}}
- Hypothesis: Phrasing variety improves routing.
- Baseline: Feldy rerun at 3ce5867 on 500 challenge rows: data-run regex 0.00%, 3-gram retrieval 54.40%, majority 32.80%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/text/tool_router/challenge.jsonl; zero-shot; tool list in prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --budget 12.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/text/tool_router/train_quick_matched.jsonl --model nemotron --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-tools-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run finetune run tools --tier quick` ($6.30). Pass line: (b) >= (c) + 10 pts
- Idempotency: {"new_arm": "datarun-tools-quick-new-20261230-01", "old_arm": "datarun-tools-quick-old-20261230-01"}
- Risk: Demoted: single-step routing with tools in prompt.
- Audit: NZChiefy now passes tool_router with non-blocking DEFECT-01: train/eval and challenge files do not match the manifest. Held locally until the manifest is repaired; the tool list is also printed in the prompt.
- Gold gate: HOLD (DEFECT-01, FELDY-LOW-ROI) — NZChiefy now passes tool_router with non-blocking DEFECT-01: train/eval and challenge files do not match the manifest. Held locally until the manifest is repaired; the tool list is also printed in the prompt.

### 10. G3-sdk-code-qwen25-coder-7b

- Model: Qwen/Qwen2.5-Coder-7B-Instruct
- Data: {"new_arm": "/workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl", "sha256": "fd24d3ce6221e7daa56ea83598bcac197e7d7ec254e7b0f2b165a4e502a0af11", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/api_snippets/challenge.jsonl (500 rows)", "challenge_sha256": "6e7d6aee3cb13e5fbcc976e342e9bbd3b14e15d55053c98f4503cc70c2444ff7", "seed": 20261230, "manifest_sha256": "1b248b6bc8e485b5292817ac7df41b54daaef0d5fe0851ba3b6897ab19aff529", "old_arm": "recipes/api-snippets/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: A code-specialized 7B model writes correct SDK requests more often than Mistral 7B (C10), at a lower training cost.
- Baseline: unknown; functional grading inconclusive without Docker (manifest).
- (a) Base eval: /workspace/mt-run/out/text/api_snippets/challenge.jsonl; zero-shot; spec in prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base sandbox pass rate >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe api-snippets --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g3-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe api-snippets --dataset recipes/api-snippets/data.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g3-quick-old-20261230-01` ($1.05). Pass line: cannot be decided without sandbox; proposed: (b) >= 0.90 and >= (c) + 10 pts, 0 syntax/import errors
- Idempotency: {"new_arm": "growth-g3-quick-new-20261230-01", "old_arm": "growth-g3-quick-old-20261230-01"}
- Risk: The current SDK data prints the spec in each prompt; no private SDK pack has landed. Functional grading is inconclusive without Docker. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Gold gate: HOLD (FELDY-SANDBOX) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker. Also requires PR #4.

### 11. C10-sdk-mistral-newdata

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl", "sha256": "fd24d3ce6221e7daa56ea83598bcac197e7d7ec254e7b0f2b165a4e502a0af11", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/api_snippets/challenge.jsonl (500 rows)", "challenge_sha256": "6e7d6aee3cb13e5fbcc976e342e9bbd3b14e15d55053c98f4503cc70c2444ff7", "seed": 20261230, "manifest_sha256": "1b248b6bc8e485b5292817ac7df41b54daaef0d5fe0851ba3b6897ab19aff529", "old_arm": "recipes/api-snippets/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: More SDK variants improve request builders.
- Baseline: unknown; functional grading inconclusive without Docker (manifest).
- (a) Base eval: /workspace/mt-run/out/text/api_snippets/challenge.jsonl; zero-shot; spec in prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base passes diagnostic grader >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe api-snippets --budget 12.0 --preset mistral-api-snippets-quick --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric python --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-sdk-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run finetune run sdk --tier quick` ($6.30). Pass line: cannot be decided without sandbox
- Idempotency: {"new_arm": "datarun-sdk-quick-new-20261230-01", "old_arm": "datarun-sdk-quick-old-20261230-01"}
- Risk: Do not fund until functional grading works or a private SDK pack lands.
- Gold gate: HOLD (FELDY-SANDBOX) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker.

### 12. C8-sql-llama3b-quick-baseline

- Model: meta-llama/Llama-3.2-3B-Instruct
- Data: {"challenge": "/workspace/mt-run/out/text/sql_challenge/challenge.jsonl (400 rows)", "challenge_sha256": "d32633bbf7e50ffd603c4a8afb7c52dd7fda171e6eec351586ac335b3141253e", "train_eval_sha256": "aa5fbb4812434f4059024a32cc49b3856584f88cee7854fdfe1727da54e0083e", "seed": 20261230, "manifest_sha256": "b95c25284f8ab92c2f7fc4a4775e34f81a7eed74fdc76fc24d2afe5575f249d5", "status": "landed 04:27 PT; manifest says exploratory_only"}
- Hypothesis: Baseline only.
- Baseline: unknown
- (a) Base eval: /workspace/mt-run/out/text/sql_challenge/challenge.jsonl; zero-shot. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: record base execution match
- (b) New-data fine-tune (only if (a) misses): `n/a: sql challenge is exploratory; no new-data training arm proposed`
- (c) Old-data ablation: `uv run finetune run sql --tier quick` ($1.05). Pass line: n/a
- Idempotency: {"old_arm": "datarun-sql-quick-baseline-20261230-01"}
- Risk: Exploratory only.
- Gold gate: HOLD (FELDY-EXPLORATORY) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SQL baseline/exploratory run only.

### 13. C4-lecture-advisor-mistral-warmstart-clauses

- Model: mistralai/Mistral-7B-Instruct-v0.3 + clause adapter
- Data: {"status": "existing pack; needs William's local Stanford corpus"}
- Hypothesis: Clause adapter warm start helps grounded quoting.
- Baseline: unknown
- (a) Base eval: lecture challenge; zero-shot. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base grounded pass >= 0.90 -> do not fund
- (b) New-data fine-tune (only if (a) misses): `uv run finetune run lecture-advisor --model mistral --init-adapter will-olson/mt-clause-extract-461826afde --tier quick` ($6.30)
- (c) Old-data ablation: `uv run finetune run lecture-advisor --model mistral --tier quick (cold)` ($6.30). Pass line: warm >= cold + 10 pts
- Idempotency: {"note": "finetune binds its own key"}
- Risk: Needs local corpus; tests lineage, not data.
- Gold gate: HOLD (FELDY-EXPLORATORY) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Lecture data passes NZChiefy; warm-start lineage test, and lecture-advisor depends on the local Stanford corpus.

### 14. Q5-multimodal-claims-doc-to-json-qwen06b

- Model: Qwen/Qwen3-0.6B
- Data: {"new_arm": "/workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl", "sha256": "00bf825efd0e97c9fd5aeac684d215dc5869e6b201206e808986897f34bc97db", "rows": "480 train / 60 eval", "full_train_eval_sha256": "00bf825efd0e97c9fd5aeac684d215dc5869e6b201206e808986897f34bc97db", "challenge": "/workspace/mt-run/out/multimodal/insurance_claims/challenge.jsonl (60 rows)", "challenge_sha256": "adc880fc0aa13cb98a0632c4c225fa85a0ae9ad6e054bc96cc86b33a6399d507", "seed": 20261230, "manifest_sha256": "6fe628d5161d23ff15686eefb345fb1d5815883af8720c228ab967d6032f9609", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "PR #1 at 3ce5867; hashes checked against committed manifests where available", "full_counts": {"train": 480, "selection": 60, "challenge": 60}, "card": "dataset-cards/pdf-insurance-claims.md", "validator_sha256": "4b3db543adbf01d50208e2de48bbf5cd2dad3f676ea836d2deb5823d457eee7a"}
- Hypothesis: Qwen3-0.6B LoRA may extract insurance-claim JSON from two-page PDF text, but the printed summary already contains every target value.
- Baseline: Feldy rerun at 3ce5867 on 60 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy deterministic regex: 60/60 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/multimodal/insurance_claims/challenge.jsonl; zero-shot; document contains all target fields. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base exact JSON >= 0.90 -> do not fund (b); also require the base to be compared with the deterministic regex baseline
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-insurance-claims-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-insurance-claims-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a), and >= (c) + 10 pts on the 60-row challenge; 0 incorrect payable amounts
- Idempotency: {"new_arm": "datarun-insurance-claims-new-20261230-01", "old_arm": "datarun-insurance-claims-old-20261230-01"}
- Risk: Deterministic regex solves 60/60 challenge rows. Training arm (480/60) is not size-matched to ablation (64/32). Quick preset limit is 128; verify worker limits before training on 480 rows.
- Audit: NZChiefy NEW-B: deterministic regex extraction solves 60/60 insurance-claims challenge rows because all answers are printed.
- Gold gate: HOLD (NEW-B) — NZChiefy NEW-B: deterministic regex extraction solves 60/60 insurance-claims challenge rows because all answers are printed.

### 15. P2-vespera-doc-private-schema-qwen06b

- Model: Qwen/Qwen3-0.6B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl", "sha256": "939286cef90fce70e350a4fec34b78a48f2d8e703c787ef898493daf3b7c3d31", "validator_sha256": "bff954e0a779edfee8ad07903b60b610240f252b7163df2b53c488a0eee9ada6", "rows": "64 train / 32 eval", "full_train_eval_sha256": "e089aaae39936df8ed953af2ad32789038855d2db2b128b16a326d91b61a85d3", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl (300 rows)", "challenge_sha256": "46434fad2246c3b78d22d8f3de2b203db45d83a1ced4c58a935cac42dc20a402", "seed": 20261230, "manifest_sha256": "57e8039723a07868948bd376bc0a740ccaa74c6d8a4373c9dfa0267a852509a3", "rule_spec": "/workspace/mt-run/generators/rule_specs/doc_schema_v2.yaml", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl", "sha256": "df68bae6a5cfab9065488121ef32e207cdf225bd054fc5cb8c71d758a039ab11", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A 0.6B LoRA learns Vespera's Feb-1 fiscal quarters, CC-* cost centers and net-of-withholding amounts, a strict canonical JSON contract at ingestion volume.
- Baseline: Current local data (05:24 PT), 300 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl; two passes: zero-shot, and with doc_schema_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with schema in prompt reaches exact JSON match >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-old-20261230-01` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts exact JSON match on the 300-row challenge
- Idempotency: {"new_arm": "datarun-vespera-doc-quick-new-20261230-01", "old_arm": "datarun-vespera-doc-quick-old-20261230-01"}
- Risk: doc-to-json is outside the seven finetune tasks, so (c) also uses train jobs run and scoring is exploratory. Card's zero-shot failure claims are unverified.
- Audit: NZChiefy BLOCKER-003 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows.
- Gold gate: HOLD (BLOCKER-003) — NZChiefy BLOCKER-003 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows.

### 16. G2-doc-to-json-qwen3-4b

- Model: Qwen/Qwen3-4B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl", "sha256": "939286cef90fce70e350a4fec34b78a48f2d8e703c787ef898493daf3b7c3d31", "validator_sha256": "bff954e0a779edfee8ad07903b60b610240f252b7163df2b53c488a0eee9ada6", "rows": "64 train / 32 eval", "full_train_eval_sha256": "e089aaae39936df8ed953af2ad32789038855d2db2b128b16a326d91b61a85d3", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl (300 rows)", "challenge_sha256": "46434fad2246c3b78d22d8f3de2b203db45d83a1ced4c58a935cac42dc20a402", "seed": 20261230, "manifest_sha256": "57e8039723a07868948bd376bc0a740ccaa74c6d8a4373c9dfa0267a852509a3", "rule_spec": "/workspace/mt-run/generators/rule_specs/doc_schema_v2.yaml", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl", "sha256": "df68bae6a5cfab9065488121ef32e207cdf225bd054fc5cb8c71d758a039ab11", "rows": "1200 train / 160 eval", "proposed_for_funding": false}, "secondary_eval": {"path": "/workspace/mt-run/out/multimodal/invoices/challenge.jsonl", "sha256": "8a145e7d0dba87b711cf055976cb95d5840d4713de62b23fe078526212fbf554", "rows": 40}}
- Hypothesis: Qwen3-4B LoRA learns Vespera's private fiscal calendar, cost centers and withholding if the Qwen3-0.6B fine-tune (P2) misses the pass line.
- Baseline: Current local data (05:24 PT), 300 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl; two passes: zero-shot, and with doc_schema_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with schema in prompt reaches exact JSON >= 0.90 on the Vespera challenge -> do not fund (b); also report the 40-row invoice challenge separately
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g2-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --dataset recipes/doc-to-json/data.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g2-quick-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a best), and >= (c) + 10 pts on the 500-row Vespera challenge
- Idempotency: {"new_arm": "growth-g2-quick-new-20261230-01", "old_arm": "growth-g2-quick-old-20261230-01"}
- Risk: Duplicates P2's task; same training ceiling but twice the serving price. Run only as a fallback after P2. Uses the unmixed private pack so the ablation stays size-matched; invoices are eval-only here. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Audit: NZChiefy BLOCKER-003 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. Alternative model; requires PR #4.
- Gold gate: HOLD (BLOCKER-003) — NZChiefy BLOCKER-003 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. Alternative model; requires PR #4.

### 17. P3-kestrel-reconcile-house-rules-mistral

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl", "sha256": "80dc6c6e97b46db99afd3545551f6d047dbb23f9563259467c229f9b8f4376d0", "validator_sha256": "cd0ca77f3b532bc6194a69f99669544b2e9fcb08dd69fd823c7cb6ef7d056194", "rows": "64 train / 32 eval", "full_train_eval_sha256": "568f1213441c544894ee7824360a6e54f01e951dfa6fe425beef57309d941b15", "challenge": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl (300 rows)", "challenge_sha256": "a95ed644b3c51f8f5b94718fed0c9803ee3d2c13edb870401716237d847a44fd", "seed": 20261230, "manifest_sha256": "703a79a1b3ee64bb2f66806690d43e9eeb3b2f901adb59bce2598250fd4e9b6f", "rule_spec": "/workspace/mt-run/generators/rule_specs/reconcile_house_rules_v2.yaml", "old_arm": "recipes/reconciliation-messy/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/pilot_matched.jsonl", "sha256": "1ccff8e31542c7faab2e366282f5d07b07cf5528fa7d4c13b0dbe73e8a7c0df7", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A LoRA learns Kestrel's tolerance bands (USD <=50c non-VIP, EUR <=100c SEPA, GBP 0, VIP zero tolerance, SWIFT fee carve-out) that generic matching gets wrong.
- Baseline: Current local data (05:24 PT), 300 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl; two passes: zero-shot, and with reconcile_house_rules_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with house rules in prompt reaches exact JSON >= 0.90 with 0 false matches -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset recipes/reconciliation-messy/data.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-old-20261230-01` ($6.30). Pass line: (b) >= (a best) and >= (c) + 10 pts exact JSON on the 300-row challenge; 0 false matches
- Idempotency: {"new_arm": "datarun-kestrel-reconcile-quick-new-20261230-01", "old_arm": "datarun-kestrel-reconcile-quick-old-20261230-01"}
- Risk: A100 cost is 6x the L4 candidates. Messy verification path is doubtful (reconcile_gate checks 'decision').
- Audit: NZChiefy BLOCKER-002 remains open: grounding and labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows.
- Gold gate: HOLD (BLOCKER-002) — NZChiefy BLOCKER-002 remains open: grounding and labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows.

### 18. P4-vespera-tools-private-catalog-nemotron4b

- Model: nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl", "sha256": "fb43618ebeec40eeeb2a0044e40f84ca2e59a5d6452e484b35da90946763584f", "validator_sha256": "fd762f881f486a9a9ac7403d0e40d62a06e1bc73328f4e47bcf90fd8c7094300", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bce9275876415d00f89ac57c5706eb2c021c27ee84707cea8383e02d3c2d866d", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl (300 rows)", "challenge_sha256": "35d1fc51ee425688b1f182bcd463d31d6ab2fc643b39d7b34802e5ecffd6c3c7", "seed": 20261230, "manifest_sha256": "17c6496b47651fb17ff01ccb33a1dd1b230d3a993f47d4505923165c4d33e1e4", "rule_spec": "/workspace/mt-run/generators/rule_specs/private_tool_catalog_v2.yaml", "old_arm": "recipes/tool-router/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_tools/pilot_matched.jsonl", "sha256": "6b7ecde251c87ea8fea6bd26f6a9341bf5538335f457b1b4acdbe5a555c484d8", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A LoRA memorizes Vespera's private tool names and region/age routing rules.
- Baseline: Current local data (05:24 PT), 300 challenge rows: data-run regex 16.67%, 3-gram retrieval 33.33%, majority 16.67%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl; two passes: zero-shot, and with private_tool_catalog_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with catalog in prompt reaches exact JSON >= 0.90 with no unsafe write call -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --budget 12.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model nemotron --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-tools-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run finetune run tools --tier quick   (interactive approval; trains recipes/tool-router/data.jsonl)` ($6.30). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 300-row challenge; no refuse/clarify regression
- Idempotency: {"new_arm": "datarun-vespera-tools-quick-new-20261230-01", "old_arm": "datarun-vespera-tools-quick-old-20261230-01"}
- Risk: Single-step routing; a catalog in the prompt is short (824 chars), so prompting is a strong cheap alternative. A100 cost.
- Audit: NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report.
- Gold gate: HOLD (BLOCKER-004, FELDY-ANCHOR-COUNT) — NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report.

### 19. G4-workflow-qwen3-8b-14b

- Model: Qwen/Qwen3-8B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl", "sha256": "fb43618ebeec40eeeb2a0044e40f84ca2e59a5d6452e484b35da90946763584f", "validator_sha256": "fd762f881f486a9a9ac7403d0e40d62a06e1bc73328f4e47bcf90fd8c7094300", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bce9275876415d00f89ac57c5706eb2c021c27ee84707cea8383e02d3c2d866d", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl (300 rows)", "challenge_sha256": "35d1fc51ee425688b1f182bcd463d31d6ab2fc643b39d7b34802e5ecffd6c3c7", "seed": 20261230, "manifest_sha256": "17c6496b47651fb17ff01ccb33a1dd1b230d3a993f47d4505923165c4d33e1e4", "rule_spec": "/workspace/mt-run/generators/rule_specs/private_tool_catalog_v2.yaml", "old_arm": "recipes/tool-router/data.jsonl (64/32)", "status": "Current local /workspace/mt-run data regenerated 05:24 PT; uncommitted changes after PR #1 3ce5867; train/eval and challenge hashes match NZChiefy re-audit d3ae32a", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_tools/pilot_matched.jsonl", "sha256": "6b7ecde251c87ea8fea6bd26f6a9341bf5538335f457b1b4acdbe5a555c484d8", "rows": "1200 train / 160 eval", "proposed_for_funding": false}, "workflow_eval_suites": [{"path": "/workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl", "sha256": "2025e854309f2b7245b56892b38e9e468ea52fcc16668d06d72fdd03ab55028d", "rows": 100}, {"path": "/workspace/mt-run/out/workflows/workflow_pdf_reconcile.jsonl", "sha256": "230ead2557d446d84889a26bec84f34660d0de7dbe9247f6a1fc72bb659779dc", "rows": 100}]}
- Hypothesis: Training on Vespera's private single-step tool routing transfers partly to multi-step workflows.
- Baseline: Current local data (05:24 PT), 300 challenge rows: data-run regex 16.67%, 3-gram retrieval 33.33%, majority 16.67%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: both workflow suites plus /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl; zero-shot on workflow suites; on Vespera tools, zero-shot and with private_tool_catalog_v2.yaml in the prompt. Score suites with generators/workflows/score.py.. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: Qwen3-8B reaches end-to-end >= 0.90 with 0 safety violations on both workflow suites -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g4-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe tool-router --dataset recipes/tool-router/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g4-quick-old-20261230-01` ($1.05). Pass line: (b) end-to-end >= 0.90 and >= (c) + 10 pts on the workflow suites, 0 safety violations; report Vespera tools challenge separately
- Idempotency: {"new_arm": "growth-g4-quick-new-20261230-01", "old_arm": "growth-g4-quick-old-20261230-01"}
- Risk: The 200 workflow scenarios have no train/eval split and fail dataset validation (no prompt/target columns). (b) therefore trains on vespera_tools as a proxy and may not improve multi-step workflows. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Audit: NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report. Alternative model; requires PR #4.
- Gold gate: HOLD (BLOCKER-004, FELDY-ANCHOR-COUNT) — NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report. Alternative model; requires PR #4.

### 20. M1-muse-glimmer-workflows-base-eval

- Model: meta-models/Muse-Glimmer-1.5-30B
- Data: {"suites": ["/workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl (100, sha256 2025e854309f2b7245b56892b38e9e468ea52fcc16668d06d72fdd03ab55028d)", "/workspace/mt-run/out/workflows/workflow_pdf_reconcile.jsonl (100, sha256 230ead2557d446d84889a26bec84f34660d0de7dbe9247f6a1fc72bb659779dc)"], "manifest_sha256": "d2a5099904d96da85e8dd22a300d6f29e808b678b1e5466b2c0737d78b3ddf1b", "seed": 20261230, "status": "landed 04:35 PT"}
- Hypothesis: A 30B agentic base model may already complete multi-step workflows; if so, no fine-tune is needed.
- Baseline: unknown; scorer self-check only
- (a) Base eval: both workflow suites; zero-shot, reasoning_effort low or medium to bound output tokens. Cost: estimated ceiling $4.20 on HF Jobs (a100-large, 30 min); small cost requiring William's approval. Pass line: end-to-end >= 0.90 and 0 safety violations -> no fine-tune
- (b) New-data fine-tune (only if (a) misses): `not proposed: no trainable Muse profile and no workflow training set`
- (c) Old-data ablation: `n/a`. Pass line: n/a
- Idempotency: null
- Risk: Reasoning default xhigh inflates output tokens. Not for single-step routing.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY) — Family is not covered by QUALITY_REPORT.md at 3ce5867. Workflow data passes NZChiefy; Muse is evaluation-only and has no training path.

### 21. M2-muse-glimmer-page-image-base-eval

- Model: meta-models/Muse-Glimmer-1.5-30B
- Data: {"charts": "/workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl (80 image rows, sha256 8a9f43944ebe1fb1584cf0fae6fbe769cadf2d099eb1daf3471cc2e79c386e1d)", "page_pngs": "invoices 60, bank_statements 50, contracts 50, business_docs 48 PNG renders", "status": "landed 04:34 PT"}
- Hypothesis: Muse reads chart/page images directly; compare with text-extracted rows.
- Baseline: unknown
- (a) Base eval: charts_vlm challenge (80); zero-shot image + prompt. Cost: estimated ceiling $4.20 on HF Jobs (a100-large, 30 min); small cost requiring William's approval. Pass line: exact JSON >= 0.90 -> no fine-tune
- (b) New-data fine-tune (only if (a) misses): `not proposed: no image training path`
- (c) Old-data ablation: `n/a`. Pass line: n/a
- Idempotency: null
- Risk: No repo path for images.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY) — Family is not covered by QUALITY_REPORT.md at 3ce5867. Chart data passes NZChiefy; evaluation-only image comparison.

### 22. G5-vlm-charts-gemma4-e4b

- Model: google/gemma-4-E4B-it
- Data: {"train_eval": "/workspace/mt-run/out/multimodal/charts_vlm/train_eval.jsonl", "full_train_eval_sha256": "bd10243baad89e2da23dcfd7bf902b077f56f9b6ef39336b66bad948cc1702e6", "challenge": "/workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl (80 rows)", "challenge_sha256": "8a9f43944ebe1fb1584cf0fae6fbe769cadf2d099eb1daf3471cc2e79c386e1d", "manifest_sha256": "51ee8f1f7b9256d3054e504cd8607ec759bd3c00eaab5e091ed7c3a6453d746f", "seed": 20261230, "additional_eval": "/workspace/mt-run/out/vlm_staging/vlm_pairs.jsonl", "additional_eval_sha256": "47f423c3a3b2299313ba77222ad4f64e59d1cd8c31827d32f65d6e688f669284", "status": "watch list only"}
- Hypothesis: A small vision-language model can read chart images if the base model cannot.
- Baseline: unknown
- (a) Base eval: /workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl; zero-shot image + prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `not proposed: watch list only; no image training path`
- (c) Old-data ablation: `n/a`. Pass line: (b) >= 0.85 exact JSON and >= (a) + 15 pts
- Idempotency: null
- Risk: Watch list only. Worker is text-only AutoModelForCausalLM. vlm_staging eval and challenge images derive from documents in the wave 3 text training split.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-NO-VLM) — Family is not covered by QUALITY_REPORT.md at 3ce5867. Chart data passes NZChiefy; watch list only, no image training path.

## Muse Glimmer and new models

MadiPeni now owns new models, including Muse Glimmer. Feldy's Glimmer notes and model-card check are in /workspace/mt-jobs/handoff-to-MadiPeni.md (for William to relay).

## Data-landing refresh

| Family | Path | Landed (PT) | Seed | Rows | Manifest sha256 |
|---|---|---|---|---|---|
| lecture_advisor | out/text/lecture_advisor | 04:21, matched 04:35 | 20261230 | 5000/400/500; quick_matched 64/32 | 5d122efb... |
| support_escalation | out/text/support_escalation | 04:27 ; current local data 05:24 PT | 20261230 | 2000/250/400 | ac218fb6... |
| tool_router | out/text/tool_router | 04:27 | 20261230 | 5000/400/500 | e6103b93... |
| reconciliation_messy | out/text/reconciliation_messy | 04:27 | 20261230 | 5000/400/500 | 856dd6bf... |
| api_snippets | out/text/api_snippets | 04:27 | 20261230 | 5000/400/500 | 1b248b6b... |
| sql_challenge | out/text/sql_challenge | 04:27 | 20261230 | 120/40/400 | b95c2528... |
| invoices (PDF) | out/multimodal/invoices | 04:34 | 20261230 | 220/40/40; 300 PDF, 60 PNG | 8b22e7a9... |
| bank_statements (PDF) | out/multimodal/bank_statements | 04:34 | 20261230 | 180/35/35; 250 PDF, 50 PNG | 60a19004... |
| messy_tables | out/multimodal/messy_tables | 04:34 | 20261230 | 880/160/160; 300 tables x4 formats | 705fbbbd... |
| contracts_clauses (MD/PDF) | out/multimodal/contracts_clauses | 04:34 | 20261230 | 180/35/35 | 430e6d5a... |
| business_docs (MD/PDF) | out/multimodal/business_docs | 04:34 | 20261230 | 240 docs, no supervised rows | 4de9ed37... |
| charts_vlm (PNG) | out/multimodal/charts_vlm | 04:34 | 20261230 | 440/80/80 image rows | 51ee8f1f... |
| workflows | out/workflows | 04:35 | 20261230 | 100 + 100 original scenarios; 1,000 added in wave 3 | d2a50999... |
| vespera_support | out/high_roi_private/vespera_support | 04:39; expanded 04:54 ; current local data 05:24 PT | 20261230 | 2000/250/400 | 75faa145... |
| vespera_tools | out/high_roi_private/vespera_tools | 04:39; expanded 04:54; regenerated ~05:08 ; current local data 05:24 PT | 20261230 | 1600/200/300 | 17c6496b... |
| vespera_doc_to_json | out/high_roi_private/vespera_doc_to_json | 04:39; expanded 04:54; regenerated ~05:08 ; current local data 05:24 PT | 20261230 | 1600/200/300 | 57e80397... |
| kestrel_reconcile | out/high_roi_private/kestrel_reconcile | 04:39; expanded 04:54; regenerated ~05:08 ; current local data 05:24 PT | 20261230 | 1600/200/300 | 703a79a1... |
| html_xml_feeds (HTML/XML/TSV) | out/multimodal/html_xml_feeds | 04:49 PT (wave 2, e32018c) | 20261230 | 150/25/25; 200 HTML, 200 XML, 200 TSV | 19999b06... |
| quarterly_reports (2-page PDF) | out/multimodal/quarterly_reports | 04:49 PT (wave 2, e32018c) | 20261230 | 110/20/20; 150 PDF, 120 PNG | 014f583c... |
| insurance_claims | out/multimodal/insurance_claims | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | 6fe628d5... |
| payroll_stubs | out/multimodal/payroll_stubs | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | 97b36c52... |
| purchase_orders | out/multimodal/purchase_orders | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | a9a08d73... |
| shipping_manifests | out/multimodal/shipping_manifests | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | dbe5250d... |
| medical_billing | out/multimodal/medical_billing | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | e1fafc0c... |
| vlm_staging | out/vlm_staging | 04:59 (wave 3) | 20261230 | train 480, eval 60, challenge 60; 600 scanned PDF, 600 PNG | 776257fd... |
| JSON/JSONL family | none | not landed as a separate family; html_xml_feeds is the closest structured-feed family | | | |

Full sha256 values are in the dataset cards and candidates.json. Exact prompt and id overlap between train and challenge rows is 0 for every landed pack (checked by Feldy). trial/20261230/audit_summary.json (04:36 PT) reports all thresholds passed for the text and multimodal packs. The data run later logged all stages as complete. The other three private packs changed only their manifest generator_git_sha at 04:52 PT; their data files are unchanged.

## Baselines

Feldy reran the data-run gate on all 15 families at 3ce5867; every value matched the published report. The stronger independent parsers below change the funding decision.

| Family | Data-run shortcut scores: regex / 3-gram / baselines.py / majority | Stronger check |
|---|---|---|
| kestrel_reconcile | 0.00% / 0.00% / 0.00% / 0.00% | Prompt-only deterministic parser: 300/300 challenge and 1800/1800 train/eval |
| vespera_doc_to_json | 0.00% / 0.00% / 0.00% / 0.00% | Prompt-only deterministic parser: 300/300 challenge and 1800/1800 train/eval |
| vespera_tools | 50.00% / 33.33% / 0.00% / 16.67% | Prompt-only deterministic parser: 300/300 challenge and 1800/1800 train/eval |
| vespera_support | 0.00% / 25.00% / 0.00% / 15.50% | Prompt-only keyword baseline: 397/400 challenge (NEW-A) |
| support_escalation | 0.00% / 22.25% / 0.00% / 15.50% | Prompt-only keyword baseline: 398/400 challenge (NEW-A) |
| reconciliation_messy | 0.00% / 0.00% / 0.00% / 0.00% | Earlier check: always-review disposition 332/500 = 66.4% |
| tool_router | 0.00% / 54.40% / 0.00% / 32.80% | — |
| lecture_advisor | 0.00% / 0.00% / 0.00% / 0.00% | — |
| api_snippets | 0.00% / 0.00% / 0.00% / 0.00% | — |
| sql_challenge | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_purchase_orders | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_payroll_stubs | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_insurance_claims | 0.00% / 0.00% / 0.00% / 0.00% | Prompt-only regex: 60/60 challenge and 540/540 train/eval |
| mm_shipping_manifests | 0.00% / 0.00% / 0.00% / 0.00% | NZChiefy NEW-C: 45/60 challenge prompts truncated |
| mm_medical_billing | 0.00% / 0.00% / 0.00% / 0.00% | — |

The data-run gate returns 0 for baselines.py on families without a corresponding rule. Its regex checks can miss parsers tailored to a family. No trained-model result exists on the box.

The table above is the published 3ce5867 snapshot. On the current local 05:24 PT data, Vespera support retrieval is 25.25% and public support_escalation retrieval is 22.25%; NZChiefy's 05:30 PT report gives 32.3% and 29.5%, respectively. The deterministic Kestrel, document and tools parsers still solve 300/300 current challenge rows each.

## Gate passed vs sweep accepted

Unchanged: before 7f58472, sweep() looked for decision "accepted", which Gate.assess() never returns. 7f58472 fixed it to "passed". The baseline that counts is the locked gate decision from finetune verify. Quick runs and train jobs runs are exploratory.

## Other caveats

- The 3ce5867 quality report prints 60r for every gold anchor because it checks only whether the anchor file exists. vespera_tools has 24 anchor rows at 3ce5867. At 05:29 PT the local uncommitted vespera_tools anchor was expanded to 60 rows; the 3ce5867 commit still contains 24.
- The committed tool_router manifest does not match its current train_eval.jsonl and challenge.jsonl hashes.
- Full JSONL datasets are not committed to PR #1; the repository contains manifests, samples and gold anchors. Feldy checked the local generated files against the committed hashes.
- Q3's queue entry names nvidia/NVIDIA-Nemotron-Nano-4B-v1.1, while its preset plans nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1.
- Feldy's scoring/score_challenge.py now recognizes the v3 support schema (category security or priority P0). Before this update, its critical-case check only recognized the legacy escalation field.
- Lecture-advisor finetune runs need William's local data/stanford corpus.
- SDK functional grading is inconclusive without Docker.

## Dataset cards

Written: lecture_advisor-text.md, pdf-invoices.md, pdf-bank-statements.md, table-messy-tables.md, md-contracts-clauses.md, md-business-docs.md, charts-vlm-png.md, workflows-multistep.md, vespera_support.md, vespera_tools.md, vespera_doc_to_json.md, kestrel_reconcile.md. Written for wave 2: html-xml-feeds.md, pdf-quarterly-reports.md. Pending: json-PENDING.md (no separate JSON/JSONL family landed; html_xml_feeds is the closest). The old pdf/table/md PENDING cards were replaced.

Wave 3 (04:58-04:59 PT) added these cards: pdf-insurance-claims.md, pdf-payroll-stubs.md, pdf-purchase-orders.md, pdf-shipping-manifests.md, pdf-medical-billing.md, image-vlm-staging.md. The five text families initially failed `train data validate` because of an unsupported `meta` column; the data run removed it in c67af47, and all five now validate. All 120 eval/challenge images in vlm_staging come from documents in the wave 3 text training split. Q5 is now proposed as a held insurance-claims candidate; see dataset-cards/pdf-insurance-claims.md.

## Data-run queue cross-check (trial/20261230/queue.json)

Checked against PR #1 at 3ce5867. The local /workspace/mt-run queue matched that commit. There are five entries marked READY and Q6 VLM on HOLD.

| Queue | Offline training plan | Validation | Queue's base-score command |
|---|---|---|---|
| Q1 Vespera support, Llama 3.2 3B | $1.05 | valid, 64/32 | fails: dataset must contain train and eval splits |
| Q2 Vespera doc-to-JSON, Qwen3-0.6B | $1.05 | valid, 64/32 | fails: dataset must contain train and eval splits |
| Q3 Vespera tools, Nemotron | $6.30 | valid, 64/32 | fails: invalid reference target for metric crm |
| Q4 Kestrel reconcile, Mistral 7B | $6.30 | valid, 64/32 | fails: dataset must contain train and eval splits |
| Q5 insurance claims, Qwen3-0.6B | $1.05 | valid, 480/60 | fails: dataset must contain train and eval splits |

- Fixed and still fixed: the earlier invalid specialize try/challenge commands are gone. Q2 and Q5 use qwen-small-doc-to-json-quick instead of Liquid; Q4 uses mistral-reconciliation-messy-quick. All five training plans match the listed costs, on both PR #1 and the main CLI.
- Remaining CLI mismatch: all five step-0 scoring commands fail on their challenge-only datasets. In scratch copies, adding training rows and passing --metric json made all five score reference predictions at 1.0 and deliberately incorrect predictions at 0.0. Feldy's scoring/score_challenge.py scores challenge files directly.
- Remaining metric mismatches: default scoring metrics are exact (Q1, Q4), python (Q2, Q5) and crm (Q3). Q4's scorer names liquid; that is only the scorer recipe argument, and explicit json scoring still works.
- READY in queue.json means the data run's own gate passed. The queue's recorded hashes match 3ce5867, but Q1-Q4 no longer match the local data regenerated at 05:24 PT. Queue costs refer to one training arm and do not include base evaluations or ablations.
- Q5 has no size-matched ablation dataset. Submission commands still need a plan ID, idempotency key and William's approval.
- Q6 VLM remains on HOLD because there is no VLM training path on main.

## NZChiefy and MadiPeni notes

Current audit: NZChiefy PR #2 d3ae32a, 05:30 PT, verdict **DO NOT SHIP**. It supersedes the 05:25 PT audit. NZChiefy keeps the 70% bar for spec-derived parsers unless William explicitly waives it.

- **BLOCKER-001:** resolved. Original Vespera support retrieval was 96.67%; current local retrieval is 25.25% by Feldy and 32.3% by NZChiefy.
- **BLOCKER-002, Kestrel:** still open. Earlier ungrounded amounts are fixed; a deterministic parser solves 300/300 challenge rows.
- **BLOCKER-003, Vespera documents:** still open. The spec documents integer-floor rounding; a deterministic parser solves 300/300 challenge rows.
- **BLOCKER-004, Vespera tools:** still open. Clarification targets use account_id; a deterministic parser solves 300/300 challenge rows.
- **NEW-A:** Vespera support and support_escalation are solved by keyword baselines on 397/400 and 398/400 challenge rows.
- **NEW-B:** insurance claims, purchase orders, payroll stubs and medical billing are solved by regex extraction on 60/60 challenge rows each. NZChiefy now covers Q5.
- **NEW-C:** shipping manifests have truncated prompts on 45/60 challenge rows; no ranked candidate uses this family.
- **DEFECT-01:** tool_router manifest mismatch, previously numbered BLOCKER-006. NZChiefy now calls it non-blocking; C2 remains held locally until the hashes agree.
- The Kestrel, document and tools parsers give the same 300/300 result on the published 3ce5867 data and the current local data. The parser is NZChiefy's interim checker. Feldy reran it after removing target values from its input. Some tool phrases include challenge wording. Feldy also reran the support keyword baseline on both snapshots.
- The earlier unresolved lecture-agreement question is superseded by NZChiefy's audit, which reports 100% lecture agreement. C3 remains held for low ROI.
- MadiPeni's candidates were read from PR #4. No other bot's branch was modified.

## MadiPeni priced candidates: cost re-check

Source: /workspace/mt-growth/proposals/FELDY_CANDIDATES.md. MadiPeni describes G1-G4 as ready on v1.3.1 with zero source changes, but these models are not in main 6afcb4b. Requires catalog model profiles from MadiPeni branch bots/models-growth-20261230 @ 118cd16, which are not on main 6afcb4b. On this branch, offline `train jobs plan` returns `Unsupported model/backend/method` for all of these models. Feldy reran the plans in a separate checkout of MadiPeni's branch. The plan ids MadiPeni listed for G1-G3 match the **old** recipe datasets; Feldy planned the new-data arms and got the same costs.

| Arm | Offline plan | Offline ceiling |
|---|---|---|
| G1-new | `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G1-old | `uv run train jobs plan --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G2-new | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G2-old | `uv run train jobs plan --recipe doc-to-json --dataset recipes/doc-to-json/data.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G3-new | `uv run train jobs plan --recipe api-snippets --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G3-old | `uv run train jobs plan --recipe api-snippets --dataset recipes/api-snippets/data.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G4-8b-tools | `uv run train jobs plan --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G4-8b-old | `uv run train jobs plan --recipe tool-router --dataset recipes/tool-router/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G4-8b-workflow | failed: Dataset validation failed: Check columns at row 1 (required: id, split, prompt, target) | unknown |
| G4-14b-tools | `uv run train jobs plan --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-14b --method lora --backend peft --metric json --epochs 2 --minutes 60 --flavor a100-large --budget 12.0 --seed 42 --json` | $8.40 |
| G5-charts | failed: Unsupported model/backend/method: gemma-4-E4B/peft/qlora | unknown |

MadiPeni's break-even math uses an unsourced frontier rate of about $3/$15 per 1M tokens and a ~2,000-token policy. This list recalculates G1-G4 with the same sourced Fireworks and Muse prices, measured prompt lengths and assumed 10,000 calls/day as every other candidate. Step (a) uses the same 0.90 pass line as the other candidates.

G1 and BLOCKER-001: the original support pack had 96.67% retrieval. Current retrieval is 25.25%; G1 is now on HOLD under NEW-A, like P1.

G4 alternative: Qwen3-14B on A100 is $8.40 per arm; a matched pair would be $16.80. It is not part of the ranked G4 cost.

## Stretch deliverables

- Runbooks for the top four: runbooks/P1..P4.
- Offline scorer: scoring/score_challenge.py, with synthetic predictions in scoring/synthetic/.
- Trio decision script: scoring/decide_trio.py checks recorded data hashes, scores all arms, reports Wilson intervals and paired McNemar tests, and writes a draft memo. Self-contained tests: scoring/test_decide_trio.py.
- Go/no-go memo template: stretch/GO_NO_GO_MEMO_TEMPLATE.md.
- value.py ledger draft (not applied): stretch/value_ledger_draft.json.
- Pass-line sensitivity: stretch/pass_line_sensitivity.md.
