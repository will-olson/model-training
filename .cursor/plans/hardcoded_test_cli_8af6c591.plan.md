---
name: Hardcoded test CLI
overview: "Evolve uv run train test into a short interactive journey: show recorded evidence offline, let the user choose one of three Quick jobs, quote and approve one run, then return its verified result and private adapter."
todos:
  - id: add-recommended-cli
    content: Resolve the fixed Quick shortlist and build an offline home screen with a verified replay, job previews and resume.
    status: completed
  - id: register-command
    content: Register train test and document its one-line entry, spend boundary and recovery commands.
    status: completed
  - id: live-review
    content: Add just-in-time authentication, selected-model access checks, live quote and one default-no confirmation per job.
    status: completed
  - id: track-and-recover
    content: Show provider progress, redacted logs, detach and resume through the existing run registry.
    status: completed
  - id: prove-value
    content: Verify exports and show paired scores, failure examples, asset locations and an actionable next step.
    status: completed
  - id: add-tests
    content: Cover navigation, access, payment boundaries, recovery, evidence integrity and terminal usability with a fake Hub.
    status: completed
  - id: run-pytest
    content: Run the offline suite and record sanitized transcripts. Do not launch a paid job.
    status: completed
isProject: false
---

# Guided Quick training CLI

## Source of truth

This plan is governed by the attached brief [guided-training-cli.plan.md](/Users/willolson/.cursor/projects/Users-willolson-Development-model-training/attachments/0af96bcb-1c60-415c-bab5-158d731f2942/guided-training-cli.plan.md). That brief is the vision and scope reference. If this plan and the brief ever disagree, stop and reconcile against the brief before continuing.

On implementation start, copy the brief into the repo as [`.cursor/plans/guided-training-cli.source.md`](/Users/willolson/Development/model-training/.cursor/plans/guided-training-cli.source.md) so later milestone reviews do not depend on the session attachment path. Re-read that copy at each of the three fidelity checkpoints below. Do not proceed past a checkpoint with an unresolved mismatch.

The brief was reviewed against [main at 655016f](https://github.com/will-olson/model-training/tree/655016f). Reconcile paths and CLI signatures with the current checkout before writing code. Current checkout facts that the implementation must honor:

- `guided.replay` already verifies the bundled intent pilot and recomputes scores from row flags. Recorded result: original 0/32, seed 42 23/32, seed 43 20/32. The six-token limit belongs to that Qwen demo only. The three Quick jobs use `generation_limit: 128`.
- Home-screen examples must come from the **training** split. The first tool-router train row is the account lookup in the brief. The first reconciliation train row is a match; use a later training mismatch such as conflicting invoice IDs. Never use locked rows for onboarding.
- `train test` does not exist yet. Bare `train` still opens the numbered menu. `train quick`, `train demo`, and agent `jobs plan` / `jobs run` stay compatible.

## Product decision

Keep one entry point: `uv run train test`.

Replace the earlier mandatory three-job walkthrough with **one useful choice at a time**. Default to a free recorded result. Recommend the three jobs in the original order and let the user start anywhere, stop after one, or return to an existing run.

A first-time user should be able to answer three questions before entering credentials:

- What behavior could I teach this model?
- How would I know whether training helped?
- What would I pay, and what would I keep?

Success targets from the brief, to be tested rather than assumed:

- On a warm installation, show the first useful result within two seconds without a network call.
- Reach a job preview with one number and Enter.
- From that preview, a connected user needs one action to request pricing and one explicit decision to spend.
- Resume a known run without collecting the training settings again.

Pilot presets, sweeps, custom data, course jobs, and the full model catalog stay in their existing interfaces. Do not add a general-purpose training wizard, new paid presets, or a separate training backend.

## Fidelity checkpoints

Each checkpoint re-reads [`.cursor/plans/guided-training-cli.source.md`](/Users/willolson/Development/model-training/.cursor/plans/guided-training-cli.source.md), compares the current implementation to the cited brief sections, and records pass/fail notes before the next phase starts.

### Checkpoint 1 — Offline home and job choice

When: after `add-recommended-cli` and the command registration in `register-command`, before any live quote or credential work.

Re-read brief sections **Product decision**, **1. Start with evidence, then offer a choice**, and **2. Make the three job choices concrete**.

Must be true:

- Fresh `uv run train test` shows the verified Qwen recorded example with zero network calls and zero credential access.
- Replay failure shows “Recorded example unavailable” and never substitutes sample numbers.
- Exactly three Quick choices appear in order; 2 or 3 can be selected directly; no Pilot is selectable.
- Each preview uses a training-split example, data provenance, offline timeout estimate, and the Orchestrator R&D / Llama gated notes.
- Enter at home cannot spend. Back, help, quit, and invalid input work. Narrow terminals keep costs and IDs readable.

### Checkpoint 2 — Live review, one paid approval, and recovery

When: after `live-review` and `track-and-recover`, before result-screen polish.

Re-read brief sections **3. Ask for credentials only when needed**, **Paid review**, and **4. Make progress and recovery visible in the same terminal**.

Must be true:

- Non-TTY stdin or stdout exits nonzero with pointers to `train demo --json` and `train jobs plan`. No credential prompt or submission.
- Credentials are requested only on Get live quote, hidden, memory by default, with separate opt-in `.env` storage after verification.
- Llama access is checked by exact repo ID. A blocked Llama choice leaves the other two usable.
- Launch requires a live positive finite quote, in-budget estimate, verified owner, pinned revision, correct preset, and complete plan ID. Offline pricing never authorizes a launch.
- Only an explicit yes submits the displayed plan. Blank, no, EOF, or invalid input never submits. Repeated Enter cannot start a job.
- The approved plan ID is used as both `plan_id` and `idempotency_key`. Resume never submits and never silently generates a new key.
- Detach, Ctrl-C, and terminal closure leave the remote job running. Cancellation needs a separate default-no confirmation.
- If inline `l` / `d` / `c` keys cannot be implemented reliably, ship a plain status loop plus copyable commands and do not advertise inactive keys.

### Checkpoint 3 — Evidence, tests, and definition of done

When: after `prove-value`, `add-tests`, and `run-pytest`.

Re-read brief sections **5. Make the end result the main event**, **6. Implementation map for Cursor**, **7. Acceptance checklist**, and **Definition of done**.

Must be true:

- Results come from verified `guided.evidence`. Counts come from paired flags. Flat, negative, and inconclusive outcomes are as prominent as gains. Tampered or failed exports show “Training finished · evidence unavailable” with no success badge.
- Quick results state that locked evaluation has not run. Next job opens a preview only. Finish never totals estimates as actual spend.
- Acceptance checklist items in the brief are either checked or listed as remaining gaps.
- `uv run --extra dev pytest -v` passes with isolated fakes. No paid Hugging Face job is launched.
- README documents the one-line entry, free versus paid boundary, and resume instructions. The handoff includes sanitized first-run, declined, gated, and completed transcripts.

Definition of done, copied from the brief: a new user can see a real recorded outcome before authentication, understand one job from its example, knowingly approve exactly one chargeable run, leave and return, and locate both the private adapter and evidence of where it helped or failed.

## User flow

```mermaid
flowchart TD
  startCmd["uv run train test"] --> ttyCheck{"Interactive terminal?"}
  ttyCheck -->|no| failClosed["Exit with demo and plan pointers"]
  ttyCheck -->|yes| home["Offline home: verified replay plus three Quick choices"]
  home --> resume{"Unfinished run?"}
  resume -->|yes| myRuns["Resume RUN_ID above choices"]
  resume -->|no| pick["Choose 1, 2, or 3"]
  myRuns --> pick
  pick --> preview["Training example, cost, license, keep"]
  preview --> quoteAsk["Get live quote"]
  quoteAsk --> authCheck{"Token configured?"}
  authCheck -->|no| hiddenPrompt["Hidden HF token prompt"]
  hiddenPrompt --> persistAsk["Optional save to .env"]
  authCheck -->|yes| accessCheck["Selected model and account checks"]
  persistAsk --> accessCheck
  accessCheck --> liveQuote["Live paid review"]
  liveQuote --> confirm{"Submit this paid job? y/N"}
  confirm -->|no| home
  confirm -->|yes| track["Track, logs, detach, or cancel"]
  track --> result["Verified scores, examples, private adapter"]
  result --> nextPreview["Next job opens preview only"]
```

## Implementation

Delivery order from the brief: first ship offline evidence, previews, one approved run, and automatic verified results with plain status and recovery. Then add inline logs, resume navigation, and case inspection. Keep the command usable without new infrastructure.

### Command and shortlist

Register `@app.command("test")` in [`src/model_training/cli/main.py`](/Users/willolson/Development/model-training/src/model_training/cli/main.py). Preserve no-argument menu behavior, existing flags, JSON contracts, and CLI/MCP approval flows.

Add [`src/model_training/cli/recommended.py`](/Users/willolson/Development/model-training/src/model_training/cli/recommended.py) to own the shortlist, navigation, and rendering with an iterative state loop. Fixed ordered preset IDs:

1. `orchestrator-tool-router-quick`
2. `mistral-reconciliation-quick`
3. `llama-sql-query-quick`

Resolve and verify all three IDs on entry. Require Quick tier, adapter kind, LoRA, and the expected model/task binding. Disable an invalid card visibly and fail closed if none resolve.

### Reuse, do not fork

- [`src/model_training/cli/menu.py`](/Users/willolson/Development/model-training/src/model_training/cli/menu.py) and [`src/model_training/cli/quick.py`](/Users/willolson/Development/model-training/src/model_training/cli/quick.py): TTY checks, connection handling, delivery formatting. Existing menu connection handles failure internally, so check authentication again. Keep the existing menu's typed approval intact. Do not invoke another interactive command from `train test`.
- [`src/model_training/service/training_service.py`](/Users/willolson/Development/model-training/src/model_training/service/training_service.py) and [`src/model_training/state/store.py`](/Users/willolson/Development/model-training/src/model_training/state/store.py): validate, plan, submit, status, logs, cancel, export, and the existing registry. Use provider fallback pricing on home without resolving credentials. Preserve the full preset template, explicit dataset, and model binding. Never create a second state store.
- [`src/model_training/guided.py`](/Users/willolson/Development/model-training/src/model_training/guided.py): reuse `replay` and `evidence`. Keep training examples, grading references, verified flags, and actual generations distinct. Never reconstruct a model response from a flag.

### Screens

Home, preview, paid review, tracking, and result screens follow the brief's copy and information order. Render live values from the service. Use numbers and Enter, with `b` back, `?` contextual help, and `q` exit. Preserve the selected job on back. No hidden default that spends money. Respect `NO_COLOR`, support plain text, avoid full-screen redraws, and leave history readable in scrollback.

After training, show one improved case if available and one regression or remaining miss. Inspect subgroup results only where the exact fixture and trusted metadata support them. Otherwise show verified row outcomes for manual review.

Fallback commands, rendered with the actual run ID when known:

```bash
uv run train jobs list --sync
uv run train jobs status RUN_ID
uv run train jobs logs RUN_ID --follow
uv run train jobs export RUN_ID
uv run train jobs evidence RUN_ID --json
```

Keep `uv run train jobs cancel RUN_ID --yes` separate from monitoring commands.

## Tests

Add [`tests/test_recommended_cli.py`](/Users/willolson/Development/model-training/tests/test_recommended_cli.py). Script terminal input with Typer's runner, fake Hub, temporary store, and fake clock. Use isolated credentials. Extend existing CLI tests where shared code changes.

Cover the brief's acceptance checklist, including:

- Offline home, fabricated-score refusal, and Enter-at-home cannot spend
- Direct selection of jobs 2 or 3, back, skip, help, invalid input, and narrow terminals
- Non-TTY fail-closed, hidden tokens, opt-in storage, and Llama block leaving the other jobs usable
- Failed validation, missing revision, offline or stale pricing, over-budget quote, account drift, and declined confirmation create no paid jobs
- One simulated submission, resume, and export; exactly one provider job; no implicit next job; no second charge after a lost response
- Detach, retry after connection failure, cancel pending versus canceled, failed export recovery, and no leaked log reader
- Positive, flat, negative, inconclusive, and tampered reports
- Compatibility of `train demo`, `train menu`, `train quick`, agent commands, and machine-readable output

Run `uv run --extra dev pytest -v`. Do not launch any paid Hugging Face job.

## After it lands

In a real terminal:

```bash
cd /Users/willolson/Development/model-training
uv run train test
```

The first screen is free and recorded. Paste a token only at the hidden prompt if asked. Approve a paid job only after reviewing that job's live quote.
