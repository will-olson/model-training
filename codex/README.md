# Training platform engineering record

Start with the [implementation log](updates/implementation.md), [verification record](artifacts/verification.json) and [sample sweep](artifacts/sweep.yaml). This directory contains shareable evidence and scripts. Private run receipts, datasets and adapters belong in the ignored runs directory.

## Reproduce verification

From the repository root, with uv, Node and Bash available, run

```bash
bash codex/scripts/verify.sh
bash codex/scripts/verify.sh --workers
```

The first command synchronizes the development environment, tests the application, checks generated interfaces and JavaScript, and builds a wheel. The second also installs the CPU dependencies into a separate temporary environment and executes the generated workers on random miniature weights. Dependency installation requires network access. The training tests run offline. Neither command submits cloud jobs.

Run `uv run python codex/scripts/schemas.py` after changing domain models. Review generated schema changes alongside the code. Use `git log --stat -- codex` to follow changes. Record the baseline, changed behavior, commands, results and open issues for each batch. Never commit secrets, raw private data or unredacted provider logs.

## Extension points

| Change | Implementation | Verification |
| --- | --- | --- |
| Compatible causal LM | Add catalog/models/ID.yaml matching [model schema](../schemas/model.schema.json). Choose projection names, rank, alpha, task or chat formatting, and supported methods. | Run train catalog, plan each supported combination and verify a small local run before cloud use. |
| Task | Add recipes/KEY/recipe.yaml and train/eval rows. Reference a default_model ID or provide a legacy repo. Use unique preset IDs. | Validate held-out rows, reference labels and preference pairs. Check the oracle with eval score. |
| Strategy | Update catalog.py, worker dispatch, domain types and bundled requirements. | Add a miniature CPU execution case and explicitly reject unsupported combinations. |
| Evaluation | Register a normalizer in eval/graders.py for binary comparisons or a continuous metric in eval/metrics.py. | Check missing predictions, invalid output and small samples. |
| Compute | Inject a provider into TrainingService for the HF lifecycle. Local execution uses a separate subprocess. | Exercise admission, retries, uncertain outcomes, cancellation and artifact validation with a fake API. |

The dependency order is catalog → resolved plan → live admission → durable reservation → staging → execution → artifact verification → evaluation. The UI, API, CLI and MCP share planning. Local runs use the same worker code and record results in the same SQLite registry.

## Operating procedures

For paid work, review the authenticated plan and use its exact paid_cli_command only after approval. An offline quote cannot authorize submission. The command carries a plan fingerprint and a stable key. A repeat with the same key recovers the previous run. Use a fresh key for a deliberate repeat only after checking existing jobs. A plan ID detects drift and does not authenticate the operator.

For an interrupted submission run `uv run train jobs list --sync --json`. The provider searches for one exact plan/run label match for submitting records. If no unique match exists, inspect HF Jobs and the private Space status before any new submission. A failed staging claim stays reserved. Do not delete database rows to retry. Back up the entire runs directory with writers stopped. Keep CLI, UI and agents on the same registry. Separate machines do not coordinate reservations.

Course admission includes 23 hours of controller time and every child timeout. The controller checks each child's live cost against its approved allocation. The estimate excludes storage, network, queue and third-party costs. Cancel active children separately in HF Jobs and verify their terminal states. The upstream scripts control their own output visibility. Inspect them before providing sensitive inputs.

## Boundaries and follow-up

* CPU evidence covers execution and artifact integrity on synthetic data. It establishes no real-task improvement. GPU QLoRA, gated models, Trackio, live pricing, child scripts and cancellation need authorized staging tests.
* The supported model loader is causal text. New modalities, full fine-tuning and general GRPO need additional implementations. Chat templates depend on tokenizer support.
* Profiling streams records with memory proportional to unique keys. Validation and training still materialize rows. Add sharded staging and resumable optimizer checkpoints before large runs.
* Sweeps execute sequentially and resume at job boundaries. They use one dataset and metric. Distributed scheduling, cross-host locks, a provider-neutral cloud protocol and general dependency graphs remain future work.
* Export compares digests against the worker report. A compromised producer could replace both. Older adapters without digests require independent verification. The registry is single-user. Keep the web app on loopback.
