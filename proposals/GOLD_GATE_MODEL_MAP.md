# Gold-gate model map

Author: MadiPeni (Growth). Written 2026-12-30 PT. Proposal only: no training, no inference, no paid calls.

## Sources

- **Gold gate:** `trial/20261230/QUALITY_REPORT.md` on PR #1, read from `origin/bots/data-run-20261230` at `fe7abb5` (commit "N1, N2 | KR1.1, KR1.4, KR4.1: publish 10-family QUALITY_REPORT.md...", 05:15 PT). The file did not exist at the earlier PR #1 head `c67af47`; it was added in `fe7abb5`. Machine-readable copy: `trial/20261230/quality_report.json` (`generated_at_pt`: "2026-12-30 05:15 PT").
- **Gate rule, quoted:** "Hard Shortcut Threshold: ALL 5 baselines (`regex`, `nn_ngram_3`, `baselines.py`, `majority`, `empty`) MUST be **< 70%** on `challenge.jsonl`." Also "Spec Lint: PASS (4 specs checked)".
- **Independent audit, for comparison:** `/workspace/mt-audit/AUDIT_REPORT.md` (NZChiefy, updated 05:06 PT, audited `c67af47`). It predates the gold-gate fixes in `b501a7c` and `fe7abb5`, so where they differ, the gold-gate report is used.

## Families that PASS the gold gate

Quoted from the QUALITY_REPORT.md table:

| Family | Verdict (quoted) | Train / Eval / Chal | Gold Anchor column |
|---|---|---|---|
| kestrel_reconcile | **PASS** | 1600/200/300 | 60r |
| vespera_doc_to_json | **PASS** | 1600/200/300 | 60r |
| vespera_tools | **PASS** | 1600/200/300 | 60r |
| vespera_support | **PASS** | 4000/400/500 | pending |
| support_escalation | **PASS** | 5000/400/500 | pending |
| reconciliation_messy | **PASS** | 5000/400/500 | pending |
| tool_router | **PASS** | 5000/400/500 | pending |
| lecture_advisor | **PASS** | 5000/400/500 | pending |
| api_snippets | **PASS** | 5000/400/500 | pending |

## Families excluded

| Family | Status | Reason |
|---|---|---|
| sql_challenge | **FAIL** (schema_validate_failed) | Quoted verdict: "**FAIL** (schema_validate_failed)". `quality_report.json` records `"reasons": ["schema_validate_failed"]` and `"schema_ok": false`. **UNCONFIRMED cause:** the gate calls `train data validate` with recipe `sql-challenge` (`generators/gold_gate.py`), while the repo recipe key is `sql-query`. Whether this recipe-name mismatch causes the FAIL is UNCONFIRMED. The challenge file hash `d32633bb...` matches the audit's determinism hash. Excluded until the gate passes it. |
| mm_invoices, mm_bank_statements, mm_contracts_clauses, mm_business_docs, mm_charts_vlm, mm_messy_tables, mm_html_xml_feeds, mm_quarterly_reports, workflows | Not in the gold-gate report | The report covers 10 families. The audit table (05:06 PT, `c67af47`) marked all of these **PASS**, but that is not a gold-gate verdict. Not mapped until the gold gate reports them. |
| insurance_claims, medical_billing, payroll_stubs, purchase_orders, shipping_manifests, vlm_staging, and the four newer workflow suites | No verdict | Not in either verdict table. |

### sql_challenge status

- The PR #1 gold-gate report at `fe7abb5` records sql_challenge as **FAIL** (schema_validate_failed). sql_challenge remains excluded.
- A possible cause is that `generators/gold_gate.py` validates this family with recipe `sql-challenge`, whereas `recipes/sql-query/recipe.yaml` defines `sql-query`. **UNCONFIRMED:** this mismatch has not been shown to cause the failure.

## Model to family map

| Model | Passing families mapped | Why |
|---|---|---|
| qwen3-4b | vespera_doc_to_json, vespera_support | Smallest new model; private doc schema and private support policy |
| qwen3-8b | vespera_support, support_escalation, kestrel_reconcile, reconciliation_messy, vespera_tools, tool_router | Mid-size model for policy, reconciliation and tool choice |
| qwen3-14b | kestrel_reconcile, reconciliation_messy, vespera_doc_to_json | Larger model for reconciliation and extraction |
| qwen25-coder-7b | api_snippets | Code model. sql_challenge is excluded because it fails the gold gate. |
| muse-glimmer (eval-only) | none yet | Its planned targets, workflows and mm_charts_vlm, have no gold-gate verdict. Hold until they are gated. |

lecture_advisor passes but is not mapped: its lecture text is CC BY-NC-SA 4.0 (non-commercial), and it needs the Stanford import that is missing in this environment.

## Base-eval-first plans

- Step 0 is the untuned base model on the family's `challenge.jsonl`. Fine-tune only if the base misses the go line.
- **Current baseline:** no base-model score has been measured for these new models on these families. The gold-gate shortcut columns are rule or retrieval shortcuts, not model scores. Measure the base first.
- **Proposed go/no-go line (policy choice, not a measurement):** GO to fine-tune if the base challenge score is below 0.90. NO-GO if it is already at least 0.90. After fine-tuning, pass if the tuned score beats the base by at least 10 points and reaches at least 0.90.
- `/workspace/mt-run/trial/20261230/queue.json` notes: "No standalone base-only eval CLI exists in repo tooling". Base predictions come from local inference or a run William approves.
- Scorer: `uv run train eval score <recipe> <predictions.json> --dataset <challenge.jsonl> --metric <metric> --json`. The recipe argument accepts qwen, nemotron, llama, liquid or inkling; `--metric` selects the grader. Predictions are a JSON mapping of eval row IDs to prediction strings. These commands were not run, because no predictions exist.
- Quotes: offline `uv run train jobs plan --recipe <recipe> --dataset <train_eval.jsonl> --model <model> --method lora --flavor l4x1 --minutes 30 --budget 5 --json`, from `/workspace/mt-growth/repo`. The planner prices the timeout and does not check GPU fit. 8B and 14B BF16 LoRA may need a larger GPU than l4x1 (scout estimate); QLoRA is the cheaper option.

| Model | Family | Train dataset | Challenge dataset | Scorer | Offline quote |
|---|---|---|---|---|---|
| qwen3-4b, qwen3-14b | vespera_doc_to_json | `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/train_eval.jsonl` | `.../vespera_doc_to_json/challenge.jsonl` | `uv run train eval score qwen <preds.json> --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl --metric json --json` | l4x1 30 min, $1.05 (qwen3-4b plan 9abadb86ae60) |
| qwen3-4b, qwen3-8b | vespera_support | `/workspace/mt-run/out/high_roi_private/vespera_support/train_eval.jsonl` | `.../vespera_support/challenge.jsonl` | `uv run train eval score llama <preds.json> --dataset /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl --metric json --json` | l4x1 30 min, $1.05 (qwen3-4b plan 03080e55370c) |
| qwen3-8b | support_escalation | `/workspace/mt-run/out/text/support_escalation/train_quick_matched.jsonl` | `.../support_escalation/challenge.jsonl` | `uv run train eval score llama <preds.json> --dataset /workspace/mt-run/out/text/support_escalation/challenge.jsonl --metric json --json` | l4x1 30 min, $1.05 (plan 06b4bf3f89e5) |
| qwen3-8b, qwen3-14b | kestrel_reconcile | `/workspace/mt-run/out/high_roi_private/kestrel_reconcile/train_eval.jsonl` | `.../kestrel_reconcile/challenge.jsonl` | `uv run train eval score nemotron <preds.json> --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl --metric json --json` | l4x1 30 min, $1.05 (qwen3-8b plan 8bf3d5eb5089) |
| qwen3-8b, qwen3-14b | reconciliation_messy | `/workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl` | `.../reconciliation_messy/challenge.jsonl` | `uv run train eval score nemotron <preds.json> --dataset /workspace/mt-run/out/text/reconciliation_messy/challenge.jsonl --metric json --json` | l4x1 30 min, $1.05 (qwen3-14b plan 9c68a603c02f) |
| qwen3-8b | vespera_tools | `/workspace/mt-run/out/high_roi_private/vespera_tools/train_eval.jsonl` | `.../vespera_tools/challenge.jsonl` | `uv run train eval score nemotron <preds.json> --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl --metric json --json` | l4x1 30 min, $1.05 (plan dd232c287629) |
| qwen3-8b | tool_router | `/workspace/mt-run/out/text/tool_router/train_quick_matched.jsonl` | `.../tool_router/challenge.jsonl` | `uv run train eval score nemotron <preds.json> --dataset /workspace/mt-run/out/text/tool_router/challenge.jsonl --metric json --json` | l4x1 30 min, $1.05 (plan 8e54cca9463f) |
| qwen25-coder-7b | api_snippets | `/workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl` | `.../api_snippets/challenge.jsonl` | `uv run train eval score qwen <preds.json> --dataset /workspace/mt-run/out/text/api_snippets/challenge.jsonl --metric python --json` | l4x1 30 min, $1.05 (plan f01ef620cabb) |
| muse-glimmer | none | none | none | none | none: `train jobs plan --model muse-glimmer` returns "Unsupported model/backend/method: muse-glimmer/peft/lora" |

All listed plans exited 0 with 1600 train / 200 eval rows for the private families, 4000 / 400 for vespera_support, and 64 / 32 for the quick-matched public families.
