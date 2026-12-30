# Specialize · shared development plan

[Step-by-step implementation plan](implementation.md) · commands, reference checks, acceptance tests and handoff instructions.

**Next experiment — reload the exported adapter and change one input.** The [first field test](field-test.md) verified private delivery. Use its [comparison procedure](field-test.md#next-experiment) before scheduling more training. No new GPU job is needed to inspect the export.

This directory is the handoff between local development, Cursor, Codex and other contributors. Keep the observed result in the field record and update the work list here. Use [the current command guide](usage.md) for shipped review and replay commands. Training and verification now live in [`uv run finetune`](../finetune/README.md). The legacy `train test` workflow remains available.

## What the user should be able to do

Open the most recent result, see which cases changed, then try a fresh request against the same base with and without the adapter. Show where the adapter lives and how to use it even when the score is flat or worse.

~~~text
specialize
  Latest run     Route tool requests · Orchestrator 8B · Quick
                 0/32 → 32/32 exact matches · 4 request patterns
  Enter          Review this run
    1            Inspect changes by action
    2            Compare a new request locally
    3            Preview the challenge set
    A            Files, receipt and model revision
  R              All runs

  Q              Quit
~~~

Active runs link to the existing status and log commands. Without history the CLI points to `train test`. Enter never authorizes downloads or spend. Keep the existing `train` commands stable.

## Implementation order

| Status | Deliverable | Acceptance check |
|---|---|---|
| Observed | Local CLI → hosted training → private Hub → local export | [Field record](field-test.md) documents one Orchestrator Quick run |
| Next | Reload the adapter and compare a changed identifier | Capture both outputs privately and record whether the requested ID survived |
| Implemented | `specialize result RUN_ID` and `cases RUN_ID` | Offline inspection of legacy exports, with no credentials, downloads or training |
| Implemented | `specialize try RUN_ID` and `challenge RUN_ID --suite router-v1 --preview` | Preview costs nothing. Explicit local execution reuses one loaded base and writes a separate report |
| Implemented in finetune | New task → Quick → results | Ship Llama 3.2 3B SQL first, then Nemotron Nano 4B routing and Mistral 7B clause extraction |
| Implemented in finetune | Pilot verification | Freeze a prompted baseline on selection data and evaluate paired predictions on untouched groups |

### Engineering notes

- Register a separate Typer entry point in `pyproject.toml`. Keep menu state, rendering and commands under `src/model_training/cli/specialize/`. Use [TrainingService](../../src/model_training/service/training_service.py) and the registry. Identify historical runs by actual preset, model revision and dataset digest. Keep the R&D Orchestrator result separate from Nano.
- Use `guided.evidence` and join report `by_id` flags to matching evaluation rows only after checking the data digest. Preserve both-wrong ties and regressions. Label references, original generations and fresh replays separately. Existing flags cannot recover text. For future runs, offer opt-in private prediction capture with digests, export validation and backward-compatible loading.
- Keep the live quote and offline estimate visibly distinct. Show the device, timeout, verified account and intended private destination. Recheck the plan after explicit approval. Reuse its idempotency key and reconcile uncertain submissions before retrying. Monitoring and review must never submit jobs.
- Test 40, 60, 80 and 120 columns. Wrap under the correct indentation, keep copyable paths accessible, suppress unrelated model hints, count repeated warnings and close progress bars before printing results. Keep raw logs available separately. Test narrow terminals and interrupted export with synthetic fixtures.
- For a Pilot, record the frozen manifest digest before training. Use [task_locked.py](../../src/model_training/eval/task_locked.py) with a selection record and identical test IDs. Preserve inconclusive decisions. A Quick challenge cannot qualify as a locked Pilot. A future larger-model comparison needs the same cases, privacy approval, measured latency and cost per correct result.

## Router challenge v1

Freeze 24 new cases in four groups of six. Create three minimally different pairs per group. Vary account IDs and aliases, list limits and types, missing versus supplied identifiers, and permitted reads versus forbidden writes. Keep expected answers out of prompts. Reject duplicated Quick prompts and never use locked Pilot cases for development.

Use strict JSON matching as the primary metric. Also count parsing failures, correct actions, tool choices, typed arguments and attempted writes. Report denominators. A malformed response is no evidence of a safe refusal. Compare against a well-prompted base to isolate formatting gains. Investigate any attempted unauthorized write before expansion. Collect new examples around observed failures and keep a fresh evaluation split for the next iteration.

## Handoff convention

For each experiment add a short record here and link it from the work list. Include the code revision, model revision, dataset or suite digest, one controlled change, checks performed, outcomes by group, limitations and next decision. Keep earlier observations intact. Use synthetic examples in Git. Keep tokens, private Hub links, raw predictions, receipts and weights outside the repository.
