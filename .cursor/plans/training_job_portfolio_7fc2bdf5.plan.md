---
name: Training Job Portfolio
overview: Create a durable, privacy-safe portfolio of job designs and evidence, then add four staged, measurable jobs spanning vendor tools, finance, documents, and coding. Start with a Stripe invoice-read pilot supported by external fine-tuning evidence; treat all model-specific forecasts as hypotheses until tested.
todos:
  - id: portfolio-artifacts
    content: Create privacy-safe, versioned job portfolio artifacts and document forecast/evidence conventions.
    status: completed
  - id: stripe-pilot
    content: Implement the first Stripe invoice-read task, model presets, independent datasets and safety cases.
    status: completed
  - id: portfolio-jobs
    content: Add finance, document and coding recipes with the proposed model pairings and explicit task contracts.
    status: completed
  - id: evaluation
    content: Implement locked-test evaluation, subgroup reporting and isolated functional checks for coding.
    status: completed
  - id: verify-and-quote
    content: Run offline verification and prepare live quotes for separate user approval; do not launch paid jobs.
    status: pending
  - id: todo-1798613641289-vusqcizdv
    content: update readme based on the latets enhancements, explanation of how the jobs work, incremental value and primitives that they represent and how could scale, fine tuned model applications with predited/hypotheszied business , etc; commit and push to remote main
    status: pending
isProject: false
---

# Training Job Portfolio

## Scope and evidence
- Add four new task recipes and curated model pairings, covering all seven existing trainable models. Implement the Stripe pilot first; add the remaining recipes incrementally. Do not launch paid jobs as part of implementation.
- The strongest initial analogue is a [Qwen3-1.7B tool-calling study](https://huggingface.co/zubairz4far/qwen3-1.7b-tool-calling): reported strict call accuracy rose from 74.17% to 95.00% on a 240-example synthetic held-out set after QLoRA on 1,200 examples. Its clarification accuracy also fell on a separate benchmark. This supports a testable hypothesis, not a promise for our dataset, LoRA configuration, or prompt.

## Durable artifact directory
- Add [`codex/artifacts/job-portfolio/`](codex/artifacts/job-portfolio/) with a README and one versioned directory per job: a concise task contract, source/license and dataset provenance, model-pairing forecasts, evaluation protocol, valid sweep YAML, and an append-only evidence summary. Keep forecast metadata separate from strict [`Experiment`](src/model_training/experiments.py) YAML.
- Record candidate absolute-score and paired-gain forecasts separately, with confidence, rationale, evaluation version, and later observed results. Initial rankings below are **low-confidence hypotheses**, not measured scores; do not invent numerical probabilities or transfer another study's percentages to our jobs.
- Commit only public or synthetic inputs and sanitized summaries. Keep private datasets, raw predictions, receipts, URLs, model weights, and logs in ignored [`runs/`](.gitignore). Link the portfolio from [`codex/README.md`](codex/README.md).

## Incremental job portfolio
1. **Vendor tools — Stripe invoice read, first pilot.** Convert a request into an offline JSON action for `GET /v1/invoices/:id` or `GET /v1/invoices` with supported `customer`, `status`, and `limit`; ask for clarification when a required identifier is missing. Cite [retrieve](https://docs.stripe.com/api/invoices/retrieve) and [list](https://docs.stripe.com/api/invoices/list). No HTTP calls or write actions. Expected value: safer, faster support and finance lookup. Forecast: Qwen3-1.7B = medium-high absolute / medium gain; Qwen3-0.6B = medium absolute / larger potential gain; Nemotron Orchestrator 8B = medium-high absolute / uncertain gain. All are unvalidated for this task.
2. **Finance — reconciliation exception triage.** From a short invoice/payment record, output a typed match, mismatch, or insufficient-information decision with exact evidence fields; do not execute payments or calculate tax. Forecast: Mistral 7B = medium-high absolute / medium gain; Nemotron Nano 4B = medium absolute / medium gain. Include negatives and missing-data cases.
3. **Documents — contract renewal extraction.** Extract effective date, term, and renewal notice period from text, with explicit nulls for missing fields; no image/OCR claim. Forecast: Llama 3.2 3B = medium-high absolute / medium gain; Liquid 1.2B = medium absolute / larger potential gain. Llama requires authorized gated access.
4. **Coding — Python API-integration snippets.** Generate a narrowly specified Python request-building function for a documented, mocked API contract, including pagination or a missing-input check. Forecast: Mistral 7B = medium-high absolute / medium gain; Qwen3-1.7B = medium absolute / medium gain. Existing AST grading is a strict syntax proxy, not proof the code works; add isolated functional evaluation before claiming functional improvement.

## Dataset and implementation
- Add each task under [`recipes/`](recipes/) with unique model-specific presets, JSONL and oracle; reuse [`catalog.py`](src/model_training/catalog.py), the existing PEFT LoRA worker, and current privacy/approval controls. Avoid changing the eight existing generated tasks or invalidating the published intent pilot.
- Keep curated Quick fixtures at the existing tested 64 train / 32 eval size; explicitly label them wiring checks. For the substantive first pilot, create a separately versioned synthetic dataset targeting approximately 1,200 train / 160 selection / 200 locked-test scenarios, adjusted after feasibility and token profiling. Split by scenario/template family before paraphrasing; keep entities and wording distinct across partitions, and document scenario groups and license. Use actual measured counts in manifests.
- The service supports only `train` and `eval` rows. Put the selection split in the training dataset's `eval` rows, and keep the locked test in a separate file excluded from training and model selection. Add a read-only offline evaluation path for base and exported adapter predictions against that file; do not silently reuse the selection set as the final test. Store subgroup membership in a sidecar, not unsupported row columns.
- Reuse canonical JSON scoring for the first three tasks. For coding, retain AST match as a diagnostic and add a deliberately isolated, resource-limited test harness with no network or credentials; never execute generated code in the app process. Document and test the isolation boundary before using functional results.

## Measurement and gates
- Freeze task schemas, splits, prompts, model revisions, decoding, and gates before collecting results. Compare each base and adapter on identical IDs and prompts; also measure a stronger prompted base separately. Report absolute accuracy, paired gain with confidence interval, parse/schema validity, subgroup scores and regressions, plus cost and latency where measured.
- Proposed pilot success criterion, not a forecast: at least 85% strict action accuracy, at least +5 percentage points paired gain over the same-prompt base, a paired interval excluding zero, and no predefined regression on missing-information/unsafe-action cases. If the base is already near ceiling, report the result rather than weakening the gate after seeing it. Report selection and locked-test results separately.
- Use multiple training seeds when authorized; current sweeps do not expose per-candidate seeds, so plan separate seeded jobs through the existing job API/CLI rather than claiming sweep support. Preserve model/task pairings and mark unsupported or untested combinations accordingly.

## Verification and spending
- Add tests for dataset provenance and split isolation, oracle accuracy, valid/invalid/ambiguous Stripe actions, subgroup scoring, code-harness isolation, model/preset resolution, and privacy-safe evidence serialization. Run existing recipe, guided, worker, and schema checks; adjust the fixture-size test only if intentionally changing the Quick contract.
- Run offline validation and miniature smoke tests first. Local real-weight runs are optional and require available compute and pinned weights. Before **each** paid job or sweep, present the live quote with model, flavor, timeout and maximum estimated USD, then obtain explicit approval; use the approved plan and a stable unique idempotency key. A quote is not a billing cap.