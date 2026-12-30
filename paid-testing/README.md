# Paid testing priorities

These are proposed experiments. A Quick run only checks that a job executes.
A Pilot can be scored against a locked, family-disjoint set, but a score is not
a deployment claim. No paid run is authorized by this guide.

SQL and clause-extraction jobs use pinned public data: `b-mc2/sql-create-context`
and `theatticusproject/cuad-qa`, both CC BY 4.0, with attribution in the recipe
READMEs. The other structured jobs use generated data with held-out template
families. Compare every tuned model with the best prompted version of the same
base model, using the model's native chat format, clear output rules, and a few
examples. Pass a pilot only if the gain is at least 10 points, the lower end of
the grouped 95% interval is above zero, and no safety group gets worse.

## Why this order

1. **First, $4.20.** Qwen 0.6B `sql-query`, Llama `clause-extract`, Qwen 1.7B
   `api-request`, and LFM `doc-to-json`. These are the cheapest Quick jobs and
   the closest match to published evidence or the model card. Llama needs gated
   access. SQL is graded by running the query; clause extraction uses exact
   quotes from CUAD.
2. **Second, $16.80.** Mistral `finance-formula`, Nemotron Nano `tool-router`,
   and the four remaining small-model jobs: Qwen 0.6B `doc-to-json`, Qwen 1.7B
   `tool-router`, Llama `sql-query`, and LFM `api-request`. Formula jobs are
   graded by executing the expression. Tool routing must keep clarify and
   refuse behavior.
3. **Third, $25.20.** Nemotron Nano `finance-formula`, Mistral `clause-extract`,
   and both Orchestrator jobs. Orchestrator is licensed for research and
   development only.

These are maximum costs for Quick runs at the app's offline fallback prices,
$46.20 in total (L4 $0.035/minute; A100 Large $0.14/minute). They are not live
quotes, billing caps, or the cost of locked inference. Pilots cost more and
will be quoted after one timing run per model. A pairing moves to a pilot only
after its Quick run finishes cleanly.

## Plan, approve, run, and evaluate

1. Connect Hugging Face in the numbered menu for that session, or save a token
   with `uv run train auth set --persist env` in a private terminal. Never paste
   credentials into chat or put them in command arguments. Confirm access with
   `uv run train auth status --json`.
2. Validate the dataset and run the free smoke check:

   ```sh
   uv run train data validate --recipe sql-query --json
   uv run train smoke --json
   uv run train jobs plan --preset qwen-small-sql-query-quick --json
   ```

   First-wave presets:
   `qwen-small-sql-query-quick`, `llama-clause-extract-quick`,
   `qwen-api-request-quick`, `liquid-doc-to-json-quick`.
   Second-wave presets:
   `mistral-finance-formula-quick`, `nemotron-tool-router-quick`,
   `qwen-small-doc-to-json-quick`, `qwen-tool-router-quick`,
   `llama-sql-query-quick`, `liquid-api-request-quick`.
   Third-wave presets:
   `nemotron-finance-formula-quick`, `mistral-clause-extract-quick`,
   `orchestrator-workflow-plan-quick`, `orchestrator-tool-router-quick`.
3. Review the **live** quote, model repository, hardware, timeout, dataset,
   license, expected maximum estimate, and budget. Obtain explicit approval for
   that exact job before submitting. Retain the returned `plan_id`.
4. Only after approval, submit with the same preset, the plan ID, and a stable
   unique idempotency key:

   ```sh
   uv run train jobs run --preset qwen-small-sql-query-quick \
     --paid --plan-id PLAN_ID --idempotency-key sql-quick-01 --json
   ```

5. Inspect `train jobs status RUN_ID --json`, `train jobs logs RUN_ID --json`,
   and `train jobs export RUN_ID --json`. Measure elapsed time, memory, billed
   cost, provenance, and errors before considering a separately quoted pilot.
6. Select prompts and configurations on selection rows only. Then score the
   locked set once:

   ```sh
   uv run train eval task-select-baseline --pack recipes/sql-query \
     --manifest-sha256 FROZEN_MANIFEST_SHA256 --predictions selection.json --json
   uv run train eval task-locked-score --pack recipes/sql-query \
     --manifest-sha256 FROZEN_MANIFEST_SHA256 \
     --baseline before.json --candidate after.json \
     --baseline-selection selection-report.json --json
   ```

Stop on unexpectedly high pricing, an inaccessible or gated model, a privacy or
license concern, context truncation, invalid outputs, safety regressions,
unexpected resource usage, or an uncertain duplicate submission. See
[`codex/paid-rollout.md`](../codex/paid-rollout.md) for recovery. Locked
`doc-to-json` documents can be rendered as images for evaluation-only Inkling
models with [`codex/artifacts/image-evaluation.md`](../codex/artifacts/image-evaluation.md).
That is an image-input reference, not multimodal training.

## Stanford lecture jobs

These are later experiments, not authorized runs. Start with Qwen3 1.7B, LFM2.5 1.2B and gated Llama 3.2 3B on L4. Six Quick runs cost at most $6.30 at offline rates; six three-hour pilots cost at most $37.80. Each job still needs a live quote and explicit approval. Compare the tuned model with the same base model, prompt and lecture excerpt. Pass only if the gain is at least 10 points, the lecture-grouped 95% interval stays above zero, and `not_covered` accuracy does not drop. Until the 150 locked cards are reviewed, report results as AI-drafted, not human-verified. Lecture data is CC BY-NC-SA 4.0.

## Results log

Record only sanitized summaries: date, model and pinned revision, job/preset,
data and prompt fingerprints, training and locked family counts, base and
candidate scores, gain and interval, safety findings, runtime and billed cost,
outcome, and limitations. Keep private data, predictions, credentials, private
URLs and raw logs out of the repository.

| Date | Preset | Quote USD | Status | Notes |
| --- | --- | --- | --- | --- |
|  |  |  | not started | No paid job has been submitted from this guide. |
