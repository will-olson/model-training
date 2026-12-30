# Paid testing priorities

These are **proposed experiments, not evidence of improvement**. The bundled
synthetic Quick sets are wiring checks. The larger synthetic sets share
programmatic patterns across partitions, so do not treat their scores as
real-world generalization. First establish independently sourced, correctly
licensed test data, leakage-resistant family splits, model-tokenizer fit and
the locked evaluation protocol. No paid run is authorized by this guide.
The [public-data importer](../codex/artifacts/public-dataset-import.md) offers
pinned CUAD and SQL sources, but does not itself wire them into presets; its
SQL data lacks execution fixtures, and CUAD excerpts have a negative-label bias.

## Suggested Quick canaries

All amounts below are **offline timeout-times-rate estimates**, not live quotes,
actual charges, billing caps, or the cost of locked inference. Provider pricing,
queue behavior and hardware availability can change. Order is a hypothesis:

1. Qwen 0.6B `qwen-small-sql-query-quick`, Llama 3.2 3B
   `llama-clause-extract-quick`, Qwen 1.7B `qwen-api-request-quick`, and
   LFM2.5 `liquid-doc-to-json-quick`. These combine low-cost wiring checks
   with published task evidence or model-card fit. Llama requires gated access.
   Offline estimate: **$4.20** for four L4, 30-minute jobs.
2. Mistral `mistral-finance-formula-quick`, Nemotron Nano
   `nemotron-tool-router-quick`, Qwen 0.6B `qwen-small-doc-to-json-quick`,
   Qwen 1.7B `qwen-tool-router-quick`, Llama `llama-sql-query-quick`, and
   LFM2.5 `liquid-api-request-quick`. Offline estimate: **$16.80**.
3. Nemotron Nano `nemotron-finance-formula-quick`, Mistral
   `mistral-clause-extract-quick`, and Orchestrator
   `orchestrator-workflow-plan-quick` and `orchestrator-tool-router-quick`.
   Offline estimate: **$25.20**. Orchestrator is research-and-development only;
   verify all model licenses before use.

The total estimated timeout compute is $46.20 (L4 $0.035/minute; A100 Large
$0.14/minute). These figures do not authorize a run. Prior external studies
used different data, prompts and configurations; their gains do not transfer
automatically. Legal and finance outputs require expert review.

## Stanford lecture jobs

These are later experiments, not authorized runs. Start with Qwen3 1.7B, LFM2.5 1.2B and gated Llama 3.2 3B on L4. Six Quick runs cost at most $6.30 at offline rates; six three-hour pilots cost at most $37.80. Each job still needs a live quote and explicit approval. Compare the tuned model with the same base model, prompt and lecture excerpt. Pass only if the gain is at least 10 points, the lecture-grouped 95% interval stays above zero, and `not_covered` accuracy does not drop. Until the 150 locked cards are reviewed, report results as AI-drafted, not human-verified. Lecture data is CC BY-NC-SA 4.0.

## Plan, approve, run, and evaluate

1. Use the numbered menu to connect for that session, or use
   `uv run train auth set --persist env` in a private terminal to save the
   hidden-input token for later CLI processes. This explicitly writes a
   permission-restricted local `.env`; session-only credentials do not survive
   the process. Never paste credentials into chat or put them in command
   arguments. Confirm access with `uv run train auth status --json`.
2. Validate the selected dataset and run the free smoke check. For example:

   ```sh
   uv run train data validate --recipe sql-query --json
   uv run train smoke --json
   uv run train jobs plan --preset qwen-small-sql-query-quick --json
   ```

3. Review the **live** quote, model repository, hardware, timeout, dataset,
   license, expected maximum estimate, and budget. Obtain explicit approval for
   that exact job and scope before submitting. Retain the returned `plan_id`.
   The quoted timeout estimate is not a provider billing cap.
4. Only after approval, submit with the same preset and the plan ID and a stable,
   unique idempotency key:

   ```sh
   uv run train jobs run --preset qwen-small-sql-query-quick \
     --paid --plan-id PLAN_ID --idempotency-key sql-quick-01 --json
   ```

   Check for an existing provider job before retrying an ambiguous submission.
   The key's reservation is local, not a cross-machine spending control.
5. Inspect `train jobs status RUN_ID --json`, `train jobs logs RUN_ID --json`,
   and `train jobs export RUN_ID --json`. A successful Quick run confirms only
   execution. Measure elapsed time, memory, final billed cost, provenance and
   errors before considering a separately quoted pilot.
6. Select prompts and configurations on selection data only. Freeze a
   representative, family-disjoint locked set and grading policy before looking
   at locked predictions. Compare to the same base model's best
   selection-chosen prompt using matched inference settings. Report absolute
   score, paired gain, grouped uncertainty, sample and family counts, and
   safety subgroups. Do not infer detection power from row count alone.

For the bundled synthetic packs, the following commands consume supplied
predictions; they never run inference or authenticate prediction provenance.
The current locked-score decision is always inconclusive.

```sh
uv run train eval task-select-baseline --pack recipes/sql-query \
  --manifest-sha256 FROZEN_MANIFEST_SHA256 --predictions selection.json --json
uv run train eval task-locked-score --pack recipes/sql-query \
  --manifest-sha256 FROZEN_MANIFEST_SHA256 \
  --baseline before.json --candidate after.json --json
```

Stop on unexpectedly high pricing, inaccessible/gated model, a privacy or
license concern, context truncation, invalid outputs, safety regressions,
unexpected resource usage, or uncertain duplicate-submission state. See
[`codex/paid-rollout.md`](../codex/paid-rollout.md) for recovery and cleanup.
Image-input references can be prepared using
[`codex/artifacts/image-evaluation.md`](../codex/artifacts/image-evaluation.md);
they are not multimodal training.

## Results log

Record only sanitized summaries: date, model and pinned revision, job/preset,
data and prompt fingerprints, training and locked family counts, base and
candidate scores, gain and interval, safety findings, runtime and billed cost,
outcome, and limitations. Keep private data, predictions, credentials, private
URLs and raw logs out of the repository.
