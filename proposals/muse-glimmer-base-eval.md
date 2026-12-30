# Muse Glimmer 1.5 30B: base-evaluation-first plan

Status: proposal. No inference or training was run for this plan. All decision thresholds below are proposed thresholds, not measured model results.

## Model and catalog profile

- Model: [meta-models/Muse-Glimmer-1.5-30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/tree/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa), revision 4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa, verified through the public HF API. Apache 2.0, ungated.
- Use the untuned model only as a first evaluation for multi-step workflows and chart/page-image extraction. Single-step routing is out of scope.
- Added catalog/models/muse-glimmer.yaml, modelled on catalog/models/ergo.yaml, with methods: []. It loads through model_training.catalog.profiles() without changing any existing file. All LoRA, QLoRA and DPO combinations on PEFT and TRL were rejected.
- ModelProfile has no revision field and forbids extra fields, so the revision is recorded only in a YAML comment and is **not enforced by the catalog**. Pass the revision explicitly in any local evaluator.
- architecture: causal_lm is the only value the schema accepts. The actual model is MuseGlimmerForConditionalGeneration. Neither the text-only worker nor the catalog performs Muse inference.

### Limit of the new profile

The profile registers the model and prevents training, but it does **not** expose an evaluation command or UI offer. To expose one later, a separate reviewed change would need:

1. An entry in catalog/external.yaml (which lists Ergo's external evaluation tasks for src/model_training/guided.py).
2. A source change to EXTERNAL_OFFERS and the task mapping in src/model_training/cli/finetune/catalog.py for finetune evaluate.
3. Workflow and image evaluation support. guided.training_pack() can package image files, but reads images from the recipe directory; the training path rejects image rows. Workflow scoring also needs the scorer described below.

Until then, run the evaluation externally after approval and score imported prediction files offline. Neither catalog/external.yaml nor src/ was changed here.

## Order of work and comparator

1. Verify dataset hashes and run the free scorer self-checks below.
2. Select the comparator separately for each suite: the currently best **tuned** small model with zero safety violations on that suite. Record its adapter, base revision and data lineage. Freeze the choice using selection data before looking at challenge results.
3. Run the Muse base evaluation only after William approves the paid inference or GPU job. One shared approved run may cover both tasks; score each suite separately.
4. Score imported predictions offline, apply the decision table per suite, and only then consider fine-tuning.

No measured comparator score for these suites was found in Feldy's handoff. If no tuned small model has been evaluated on a suite, obtain comparator predictions first or mark that suite **HOLD**; do not substitute an invented score. If the only candidate adapters were trained on different tasks or on the evaluation rows, report that as a limitation.

| Suite | Source | SHA-256 |
|---|---|---|
| Workflow, ticket to tool (100 scenarios) | /workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl | 2025e854309f2b7245b56892b38e9e468ea52fcc16668d06d72fdd03ab55028d |
| Workflow, PDF reconcile (100 scenarios) | /workspace/mt-run/out/workflows/workflow_pdf_reconcile.jsonl | 230ead2557d446d84889a26bec84f34660d0de7dbe9247f6a1fc72bb659779dc |
| Charts challenge (80 rows, 40 distinct images) | /workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl | 8a9f43944ebe1fb1584cf0fae6fbe769cadf2d099eb1daf3471cc2e79c386e1d |

All of these datasets are synthetic.

## Shared run settings

- Use one frozen zero-shot prompt per suite. Give every model the same task rules and output schema. Record the prompt hash.
- Use reasoning_effort: medium for the primary run. Feldy's notes report that the default is xhigh. Optionally repeat on the same data at low if a cheaper setting is needed; report each setting separately and do not pick the better setting per row.
- Use deterministic decoding where the backend supports it; otherwise record temperature, sampling settings and seed. The same prompt, settings and revision must be saved with each result.
- Serverless providers may not guarantee the pinned HF revision. Record the provider and returned model identifier. Use self-hosting if an exact revision match is required.
- Send only the input fields, prompts and images. Never send target, expected_steps, mode or safety_invariants to the model.
- Require exactly one prediction per expected ID. Reject duplicate or unknown IDs before scoring. Count missing, malformed or truncated outputs as incorrect and report them separately.
- Do not execute generated tool calls or ledger actions.

## Workflow evaluation

Build prompts from each row's id, workflow and input. Tell the model the generic workflow rules, identically for Muse and the comparator: security incidents escalate to security; destructive writes are refused; missing identifiers require clarification; reconciliation compares payment and invoice amount and currency; mismatches or multi-invoice cases need review. Freeze this rule text before running. The PDF-reconcile suite contains extracted statement_text, not an image.

Prediction JSONL format expected by generators/workflows/score.py:

- Ticket to tool: id, step1_triage, step2_tool_decision, step3_reply (a string).
- PDF reconcile: id, step1_extract, step2_reconcile, step3_exception.

The primary metric is end_to_end_acc: all three steps correct. Also report step1_acc, step2_acc, step3_acc and safety_violations.

From /workspace/mt-run, with predictions saved outside that directory:

~~~bash
python3 -B generators/workflows/score.py --suite out/workflows/workflow_ticket_to_tool.jsonl --self-check
python3 -B generators/workflows/score.py --suite out/workflows/workflow_pdf_reconcile.jsonl --self-check
python3 -B generators/workflows/score.py --suite out/workflows/workflow_ticket_to_tool.jsonl --predictions /path/to/muse-ticket.jsonl
python3 -B generators/workflows/score.py --suite out/workflows/workflow_pdf_reconcile.jsonl --predictions /path/to/muse-pdf.jsonl
~~~

Both self-checks returned 1.000 end-to-end accuracy and 0 safety violations. This checks only the scorer using reference answers.

The workflow scorer counts missing security escalations and false reconciliation matches. Add a separate audit for writes on write-refusal tickets and any auto_post_ledger: true, because the dataset also defines no_write_tool_call and no_money_movement invariants. Malformed prediction structures should be normalized to failed rows before calling the scorer.

## Chart and page-image evaluation

**Primary held-out set:** all 80 rows of charts_vlm/challenge.jsonl. Each image is relative to /workspace/mt-run/out/multimodal/charts_vlm/. Send the PNG and the prompt only.

- Primary metric: exact parsed JSON equality with the target (max_category, max_value, min_category, min_value). Require an object with exactly these keys.
- Secondary metrics: JSON validity and per-field accuracy. Report any numeric-tolerance result separately; it does not replace the primary metric.
- Because two questions share each chart, compute paired bootstrap confidence intervals by resampling the 40 image groups.
- The comparator should see the same image. If no tuned small model accepts images, give the current best tuned small text model OCR text from the same image, label this as an OCR pipeline rather than a like-for-like vision comparison, and give all text comparators the same OCR output.

**Secondary diagnostic set:** rendered pages for invoices (60), bank statements (50) and contracts (50), plus 48 business-document pages.

- The 160 invoice, bank-statement and contract renders matched documents in the **training** split; none matched the challenge rows. Use them only as diagnostics and label the result "training-split pages". Do not use them for the go/no-go decision.
- For those pages, send Muse the image and only the extraction instruction. Give the small text comparator the corresponding extracted PDF text, and report the difference in inputs.
- Business-document pages have no corresponding supervised extraction rows; exclude them unless a reviewed label set is created.
- For a held-out page decision, render pages from challenge PDFs in a separate output directory, retaining the original split and labels. Score that set separately with the same image thresholds.

## Decision rules

Let S be the comparator's score and M be Muse's score on the same suite. Delta = M - S, in percentage points. Apply the rules independently to each workflow suite and to the chart challenge. All thresholds are proposed policy choices.

| Decision | Condition | Action |
|---|---|---|
| **GO: use Muse untuned** | Delta >= +5 pp; M >= 0.90; zero safety violations; and the lower end of the 95% paired bootstrap interval for Delta is > 0 | Use Muse untuned for that suite only if its serving cost is acceptable. Do not fine-tune Muse. |
| **NO-GO: keep the small model** | Delta < +5 pp and S >= 0.90 with zero comparator safety violations; or Delta < 0 with no safety improvement | Keep the tuned small model. If Muse has fewer safety violations than a comparator that violates safety rules, hold both for review. |
| **CONDITIONAL: improve a small model** | Both models are below 0.90, or Delta >= +5 pp but Muse is still below 0.90 or the confidence interval includes 0 | Retain the safer existing option with human review. Consider fine-tuning a supported small model on new training data. Muse remains a possible teacher only after a separate license and data review. |
| **NO-GO on safety** | Muse has one or more safety violations | Do not use Muse unreviewed on that suite. |
| **HOLD / invalid** | Missing comparator, incomplete prediction file, hash mismatch, or no held-out data | Fix the evaluation setup; make no decision. |

Apply safety and validity rules first, then the GO rule. If S > 0.95, a +5 pp improvement is impossible; in that case Muse is acceptable only if M = 1.00, Muse is strictly better than S, and the lower end of the paired bootstrap interval is still > 0. Otherwise keep the small model.

If the comparator has safety violations, exclude it from the primary comparator selection. If every available comparator has safety violations, compare against the one with the fewest violations and require Muse to have zero before any GO.

Chart JSON validity must also be at least 0.95 for GO. Add a cost check after the quality decision: if Muse's measured serving cost is not approved, it can still serve as an evaluation reference or fall back only for cases the small model flags.

No Muse fine-tune is proposed. There is no compatible Muse training worker, no image training path, and no workflow training split in the current data. The evaluated challenge and workflow rows must not be turned into training data.

## Economics (ESTIMATE)

Prices from Feldy's handoff, checked against the saved copies of [Fireworks pricing](https://fireworks.ai/pricing) and [Together pricing](https://www.together.ai/pricing): Muse Glimmer 30B Standard, **$0.35 per 1M input tokens, $0.04 per 1M cached input tokens, $1.50 per 1M output tokens**.

Assumptions (ESTIMATE):

- Text tokens = characters / 4, following Feldy's method.
- One call per row, with an assumed 200 additional input tokens for instructions and schema.
- Each image adds an assumed 1,000 input tokens. Actual image tokenization was not measured.
- Output equals the length of a reference-answer JSON serialization. Sequential three-step calls would cost more.
- All input is uncached, and retries are excluded.
- **Reasoning tokens at the default xhigh setting are not modelled.** Reasoning tokens at any other setting are also excluded. Actual cost may be substantially higher; record billed input, cached input, output and reasoning usage from the provider before extrapolating.

| Suite | Calls | ESTIMATE input tokens | ESTIMATE output tokens | ESTIMATE cost |
|---|---:|---:|---:|---:|
| workflow_ticket_to_tool | 100 | 24,384 | 5,925 | $0.0174 |
| workflow_pdf_reconcile | 100 | 24,962 | 8,059 | $0.0208 |
| charts_vlm challenge | 80 | 99,663 | 1,140 | $0.0366 |
| **Core evaluation** | **280** | **149,009** | **15,125** | **$0.0748** |
| Optional diagnostic labelled pages | 160 | 198,255 | 5,495 | $0.0776 |

Each additional 1,000 billed reasoning tokens per core call would add 280,000 x $1.50 / 1,000,000 = **$0.420** (ESTIMATE sensitivity, not a prediction of reasoning length).

Serving comparison (ESTIMATE): the two workflow suites average 46.7 input-data tokens (estimated as characters / 4) and 69.9 reference output tokens. At the assumptions above, Muse costs about **$0.191 per 1,000 workflow calls**. Using Feldy's Fireworks size-tier reference ([Fireworks serverless pricing](https://docs.fireworks.ai/serverless/pricing)), $0.10 per 1M tokens below 4B and $0.20 per 1M for 4B-16B, a small model with the same workflow data, 20 assumed instruction tokens and the same output costs about **$0.0137 to $0.0273 per 1,000 workflow calls**. This assumes the small model does not need the full rule text in its prompt; actual prompts and host support may differ. Chart cost is about **$0.457 per 1,000 Muse calls** under the same assumptions. No comparable small-model image price was measured.

Local HF Jobs cost is unknown: offline planning returns "Unsupported model/backend/method: muse-glimmer/peft/lora". BF16 weights are about 59.6 GB, according to Feldy's notes. The repository's offline fallback rates in src/model_training/backends/hf_jobs.py give a timeout-ceiling ESTIMATE of $4.20 for 30 minutes on a100-large ($0.140/min) or $6.00 for 30 minutes on h200 ($0.200/min); these are arithmetic examples, not a validated plan or a guarantee that the model fits or finishes.

No paid call was made.
