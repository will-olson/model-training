# Specialize v1.1 implementation plan

**Stages 0–3 implemented for local review and replay.** The private Orchestrator replay awaits operator validation. See [current commands](usage.md). The standalone [FineTune v1.2 launcher](../finetune/README.md) now implements the launch, monitoring and verification paths separately. This original design records targets, including optional future work. Start from the [shared work list](README.md) and [first field test](field-test.md). The first useful release should answer three questions in one terminal session.

1. What did my training job produce?
2. Does my adapter handle a request it has never seen?
3. Based on the failures, should I improve the prompt, change the data or run a larger experiment?

Keep `uv run train test` available and unchanged. Add `uv run specialize` as a separate entry point with its own navigation. Use the same service, registry, run IDs, receipts and evaluation logic. No UI changes, new backend, automatic spend or external model calls in this scope.

## Experience contract

On launch use the local registry only. Offer an active job first, then the latest completed export, then the new-task menu. If several jobs are active, ask which one to watch. Print the actual model and tier on every result, even when its preset has left the launch catalog.

~~~text
Specialize
  Enter  Review latest result                    [when available]
    1    What changed? → wins / regressions / unchanged / by action
    2    Inspect a case → input / reference / observed output or flags
    3    Try a request → resource check → base and adapter → try again
    4    Challenge → preview cases → confirm local inference → failures
    A    Files → model revision / receipt / private destination / report
  R      My runs → active / finished / needs attention
    Active → watch / logs / detach / confirm cancellation
    Finished → review / recover missing export
    Uncertain → sync existing submission / show recovery instructions
  N      New task → SQL / tools / clauses
    Example → grading rule → Quick or eligible Pilot → access check
    Live quote → explicit approval → monitor → export → review
  ?      How to interpret results
  Q      Quit
~~~

For a perfect Quick score, lead with the challenge. For regressions, lead with the first loss. For missing evidence, offer recovery. When both models fail, show what the grader required. A delivered adapter and a reliable improvement are separate outcomes. Never replace missing generations with the expected answer.

### Target command surface (includes future stages)

Prefix each with `uv run specialize`. Direct and interactive paths call identical application functions. Show a copyable command for the current run after submission and on detach.

| Command | Behavior |
|---|---|
| `runs`, `result ID`, `cases ID --action call --filter improved` | Local inspection. Explicit `runs --sync` for provider refresh |
| `try ID --prompt-file request.txt` | One fresh comparison, then optional interactive reuse of the loaded model |
| `challenge ID --suite router-v1 --preview` | Inspect cases and expected resources without model downloads |
| `challenge ID --suite router-v1 --local` | Run confirmed local inference and save a separate development report |
| `list`, `show sql`, `quote sql --tier quick --budget 2` | Offline catalog and example, then an explicit live quote without submission |
| `run sql --tier quick --budget 2` | Review a fresh quote and authorize one specific paid plan |
| `watch ID`, `logs ID --tail 50 --follow`, `cancel ID`, `export ID` | Manage one existing job. Cancellation requires confirmation |
| `verify ID` | Local locked evaluation of an eligible Pilot only |

Use stable JSON on read commands, quote, export and challenge preview. Return one object with schema version, command, success flag, data and structured error. Keep progress on stderr. Test exit codes 0 success including a valid negative result, 2 usage, 3 access or budget, 4 provider failure, 5 invalid or missing evidence and 130 interrupted. Noninteractive execution must never prompt or submit a paid job.

## How to source references

**At kickoff and every tool handoff**, fetch current main, note the working revision and inspect local changes. Read [AGENTS.md](../../AGENTS.md), the [root README](../../README.md), the [field record](field-test.md), the shared work list and this plan. Compare the current command help and tests against those documents. Preserve the distinction between an observed result, an implemented feature and a proposed feature. If scope changes, record the decision in the work list before expanding the interface.

**Before coding each stage**, open the primary sources listed in that stage. Use the installed CLI version from [uv.lock](../../uv.lock) and the worker pins from [requirements-train.txt](../../requirements-train.txt). At the planning revision the CLI lock resolves huggingface-hub 2.8.0, while the worker pins 0.36.0. Check the actual installed signature and a minimal fixture when a rolling documentation page differs from a pinned release. Never copy current Hub client examples blindly into the worker.

**Before merging each stage**, reread its acceptance check and compare the terminal transcript and JSON fixture to the contract above. Record the URL or repo path, version or commit, date consulted, decision and test that exercises it. Repeat source review on dependency upgrades, provider errors, model revision changes, license changes or conflicting behavior. If official guidance and observed behavior conflict, preserve a failing test, document the discrepancy and disable only the affected capability until resolved.

**Immediately before a live run**, revisit the model card and license at the selected revision, dataset terms, account access, Jobs pricing and the live plan. Never cache authorization or treat a screenshot as a current rate. Reference links below are lookup points for implementation. Their availability alone does not validate runtime behavior.

## Delivery sequence

### 0 · Establish the baseline

Read [the guided CLI](../../src/model_training/cli/recommended.py), [its tests](../../tests/test_recommended_cli.py), [service](../../src/model_training/service/training_service.py) and [schemas](../../schemas). Run the existing CLI tests and capture sanitized before-state transcripts. Verify the local export on the original machine using the field record. Keep private inspection separate from automated tests.

**Done when** a synthetic fixture reproduces the 0/32 → 32/32 display with four repeated request patterns. Add mixed outcomes, corrupt hashes, missing files and unavailable legacy text. Record whether the actual private replay is still pending.

### 1 · Ship the offline review path first

Before choosing prompt or formatting primitives, check [Typer callbacks](https://typer.tiangolo.com/tutorial/commands/callback/) and [Click testing](https://click.palletsprojects.com/en/stable/testing/) against the installed versions. Register `specialize = "model_training.cli.specialize.app:run"` in pyproject.toml. Keep app, menu, views and results in separate modules under src/model_training/cli/specialize/. Inject get_service at the boundary.

Use [guided.evidence](../../src/model_training/guided.py) without refreshing the provider. Validate [report](../../schemas/report.schema.json) and [receipt](../../schemas/receipt.schema.json) identity. Join flags by ID only when the dataset digest matches. Show improved, regressed, both correct and both wrong. Explain a zero-width interval when all paired differences are identical. Distinguish an unknown preset from corrupted evidence.

**Done when** one Enter opens the latest result on a disconnected machine with no token. No ML imports, downloads, auth calls or provider writes. Terminal tests cover 40, 60, 80 and 120 columns, resize, redirected output, NO_COLOR, long paths and malformed input. Wrap at word boundaries with hanging indentation. Keep full paths accessible.

### 2 · Test the adapter already owned

Before loading weights, read the [worker](../../src/model_training/backends/workers/peft_worker.py), [Orchestrator model card](https://huggingface.co/nvidia/Nemotron-Orchestrator-8B), [PEFT 0.18 adapter API](https://huggingface.co/docs/peft/v0.18.0/en/package_reference/peft_model) and [Transformers 4.57.3 generation API](https://huggingface.co/docs/transformers/v4.57.3/en/main_classes/text_generation). Verify tokenizer, template, model revision, decoding and adapter activation against the actual receipt.

Use the [changed-ID experiment](field-test.md#next-experiment) before adding a batch runner. Check disk, device, available memory and cache before any download. Warn that CPU FP32 for 8B can exceed 32 GB with overhead. Offer a clean exit. No automatic cloud fallback. Preserve the same prompt and decoding for both sides. Label new outputs as replays and record device, dtype, revision and settings privately.

**Done when** a small local test model demonstrates adapter-off versus adapter-on execution, and a failed load cannot be counted as an incorrect prediction. Track the real 8B check separately. If both models answer correctly, record no incremental advantage on that prompt.

### 3 · Challenge the apparent gain

Read [Quick data](../../recipes/tool-router/data.jsonl), [paired scoring](../../src/model_training/eval/bootstrap.py) and the [suite design](README.md#router-challenge-v1) before writing cases. Freeze 24 development cases in 12 minimal pairs across IDs, limits, missing information and write restrictions. Include aliases and paraphrases. Check for duplicates across train and evaluation. Keep answers and grading metadata out of model input.

Load the base once, collect all responses, then attach the adapter and repeat. Add an explicit-format prompted base selected on separate examples. Preserve strict JSON as the headline score. Report parsing, action choice, allowed tool, typed arguments and forbidden writes with denominators. Save a versioned private report keyed by suite digest, base revision, adapter digest and generation settings. Do not overwrite the Quick report.

**Done when** duplicate, missing or extra IDs invalidate scoring, unsafe writes remain visible, and the CLI shows exact cases behind each failure. A malformed answer cannot count as a safe refusal. If a stronger prompt closes the gap, favor the prompt. If the adapter copies constants, revise the data. Any unsafe attempt blocks advancement. A clean challenge earns further testing only.

### 4 · Add the first new training path

Check [SQL](../../recipes/sql-query/recipe.yaml), [routing](../../recipes/tool-router/recipe.yaml), [clauses](../../recipes/clause-extract/recipe.yaml) and [model profiles](../../catalog/models). Follow each resolved model ID to its current Hub card and check dataset attribution and allowed uses before exposing the card. Statically curate outcomes. Resolve actual hardware, prices, row counts, tiers and access through the registry.

| Order | Experience | Quick preset | Evidence |
|---|---|---|---|
| 1 | Meta Llama 3.2 3B SQL | `llama-sql-query-quick` | Read-only result equivalence on bounded fixtures |
| 2 | NVIDIA Nemotron Nano 4B tools | `nemotron-tool-router-quick` | Call, clarify and refuse with typed arguments |
| 3 | Mistral 7B clause extraction | `mistral-clause-extract-quick` | Exact quotes and correct empty results |

Start with one SQL vertical slice. A gated model offers access instructions and a return to the menu. Never substitute another model silently. Keep the legacy R&D Orchestrator distinct from Nano.

**Done when** each preview displays an actual training example, target, grader, limits and source. A broken preset disables only itself. A preview never requires credentials. Keep paid launch disabled until stage 5 passes.

### 5 · Protect spend, delivery and recovery

Before implementation and again before paid validation, check [Jobs](https://huggingface.co/docs/huggingface_hub/en/guides/jobs), [pricing](https://huggingface.co/docs/hub/en/jobs-pricing), [tokens](https://huggingface.co/docs/hub/en/security-tokens), [worker uploads](https://huggingface.co/docs/huggingface_hub/v0.36.0/en/guides/upload), [provider](../../src/model_training/backends/hf_jobs.py) and [rollout checklist](../paid-rollout.md).

1. Authenticate only for an operation that needs it. Use hidden memory-only entry if necessary. Never log secrets. Check access and quote the exact preset through plan_job.
2. Present owner, private destination, model revision, input digest, GPU, rate, timeout, estimated maximum and admission budget. Show actual charges only from billing evidence. Test the field case of a $6.30 offline estimate and $1.875015 live quote without hardcoding either price.
3. Require explicit TTY approval, default No. Replan and compare all approved inputs and price. Reject nonfinite rates, stale quotes or drift. Submit once with the approved plan ID as retry key. On uncertainty sync and reconcile before any new submission.
4. Show a single status region with real phases, elapsed time and last refresh. Deduplicate warnings, isolate transfer progress and keep raw logs available. Ctrl-C detaches. Confirm cancellation separately. Re-export after download failure without retraining.
5. For future opt-in prediction capture, version the private sidecar and update the upload allowlist, digests, exporter and reader together. Preserve three-file legacy exports. Keep raw generation capture off by default.

**Done when** provider doubles demonstrate zero submissions on rejection, one on approval and zero duplicates after timeouts or restarts. Test private visibility failures, mismatched owner, interruption and cancellation races. Require separate human authorization for any real paid canary.

### 6 · Verify Pilot quality and decide what ships

Before enabling Pilot read [locked scoring](../../src/model_training/eval/task_locked.py), [its tests](../../tests/test_task_locked.py) and each task's manifest. Freeze the manifest independently before training. Select the strongest prompted base on selection rows only. Freeze templates, grader and decoding before opening locked data. Require paired predictions with provenance. External files alone cannot establish provenance.

Preserve the current gate of valid Pilot evidence, selected baseline, at least 40 declared groups, gain of at least 10 percentage points, positive lower interval bound and no safety-group regression. Report failed and inconclusive decisions. Document group dependence and mark reused test sets exploratory. Keep Pilot disabled for tasks lacking a complete verification path.

**Done when** controlled fixtures exercise passed, rejected, inconclusive, tampered and leaked inputs. Recheck the gate against current source at release. Publish only sanitized evidence. A larger-model benchmark, inference economics and new domains follow separately after the first reliable Pilot.

## Release and cross-tool handoff

Run the existing baseline before edits, targeted tests per stage and the complete suite before release. Follow [CI](../../.github/workflows/verify.yml). Add new tests under tests/specialize/. After the entry point exists, smoke-test installed help, JSON, no-history startup and existing-run recovery.

~~~bash
uv run --extra dev pytest -q tests/test_recommended_cli.py tests/test_guided.py tests/test_quick.py tests/test_task_locked.py
uv run --extra dev pytest -q tests/specialize
uv run --extra dev pytest -q
uv run specialize --help
uv run specialize runs --json
~~~

Update [the work list](README.md) with each stage. Keep a short entry in the same change so a different tool can resume without chat history.

~~~text
Stage / status / commit
User-visible change and intentional exclusions
Sources consulted / version or revision / date / decision
Tests run / observed results / known gaps
Evidence type (fixture, local model, operator report, hosted run)
Next action / exact command / acceptance condition
~~~

Recheck the field record before release. Never promote a simulated success into a live validation claim. Document actual bills, real adapter replay and locked outcomes only after those observations exist.
