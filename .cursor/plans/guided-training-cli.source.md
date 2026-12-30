---
name: Guided Quick training CLI
overview: "Evolve train test into a short interactive journey. Show recorded evidence offline, let the user choose one of three Quick jobs, quote and approve one run, then return its verified result and private adapter."
todos:
  - id: add-recommended-cli
    content: Resolve the fixed Quick shortlist and build an offline home screen with a verified replay, job previews and resume.
    status: pending
  - id: register-command
    content: Register train test and document its one-line entry, spend boundary and recovery commands.
    status: pending
  - id: live-review
    content: Add just-in-time authentication, selected-model access checks, live quote and one default-no confirmation per job.
    status: pending
  - id: track-and-recover
    content: Show provider progress, redacted logs, detach and resume through the existing run registry.
    status: pending
  - id: prove-value
    content: Verify exports and show paired scores, failure examples, asset locations and an actionable next step.
    status: pending
  - id: add-tests
    content: Cover navigation, access, payment boundaries, recovery, evidence integrity and terminal usability with a fake Hub.
    status: pending
  - id: run-pytest
    content: Run the offline suite and record sanitized transcripts. Do not launch a paid job.
    status: pending
isProject: false
---

# From one command to a private adapter and a measured result

**Cursor handoff** — Revise `hardcoded_test_cli_8af6c591.plan.md` using this brief. Preserve the original four task IDs and incorporate the additional tasks above. Reconcile the paths and CLI signatures with the current checkout before implementation. This is a proposed plan, reviewed against [main at 655016f](https://github.com/will-olson/model-training/tree/655016f). The new command is still to be built.

## Product decision

Keep one entry point, `uv run train test`. Replace the mandatory three-job walkthrough with **one useful choice at a time**. Default to a free, recorded result. Recommend the three jobs in the original order and let the user start anywhere, stop after one or return to an existing run.

A first-time user should be able to answer three questions before entering credentials.

- What behavior could I teach this model?
- How would I know whether training helped?
- What would I pay, and what would I keep?

**Success targets** — On a warm installation, show the first useful result within two seconds without a network call. Reach a job preview with one number and Enter. From that preview, a connected user needs one action to request pricing and one explicit decision to spend. Resume a known run without collecting the training settings again. Treat these as targets to test.

## 1. Start with evidence, then offer a choice

Proposed first screen on a fresh checkout, illustrated with the actual recorded scores.

```text
model-training                                      Quick tests

What changed after fine-tuning?
Recorded CPU example · Qwen3 0.6B · Device commands · Free
Original     0/32 correct
Tuned       23/32 correct (seed 42)    20/32 (seed 43)
Both learned ON/OFF. Seed 43 missed all 8 volume-down requests.
Same 32 synthetic examples · strict action codes · no new training

Choose a job to preview                              Est. at timeout
1  Route tool requests     NVIDIA Orchestrator 8B    $6.30   45 min
2  Check payments          Mistral 7B               $6.30   45 min
3  Generate read-only SQL  Meta Llama 3.2 3B        $1.05   30 min
   1  R&D only      3  Requires Meta access

Enter  Explore recorded example     r  My runs     q  Quit
```

Use `guided.replay` to verify the bundled data and recompute the results. Derive the headline and counts from the returned flags. Explain the strict six-token evaluation and the shared test set on expansion. Include one example where performance changed and one failure. Match IDs to local rows. Show the expected code and pass/fail if generated text is unavailable. Never reconstruct a model response from a flag.

This Qwen example demonstrates how scoring works. It is separate from the three selectable jobs. If replay verification fails, show “Recorded example unavailable” and a diagnostic action. Keep browsing available. Never substitute sample numbers. If a run is unfinished, put **Resume RUN_ID** above the choices and collapse the replay to one line.

## 2. Make the three job choices concrete

Keep a fixed, ordered tuple of preset IDs. Resolve everything else through the registry. Each recommendation is a specific model paired with one outcome. Keep the full model catalog, Pilot presets, sweeps, custom data and course jobs in their existing interfaces.

| Choice and exact preset ID | What to show before spending | What to inspect after training |
|---|---|---|
| 1 · `orchestrator-tool-router-quick` | NVIDIA Nemotron Orchestrator 8B. Show an account lookup and its expected JSON tool call. Surface the recipe's research-and-development-only license notice. | Did valid calls improve? Separately inspect missing-ID clarifications and refusals of writes. A reference match is an offline check. No tools execute. |
| 2 · `mistral-reconciliation-quick` | Mistral 7B Instruct v0.3. Show an invoice and payment with conflicting references and the expected mismatch fields. | Did it identify the exact discrepancy? Flag any previously correct mismatch or insufficient-information case that regressed. No payments execute. |
| 3 · `llama-sql-query-quick` | Meta Llama 3.2 3B Instruct. Show the schema, question and expected SQL. Explain gated access and source terms. | Did the query return the expected result on the bounded fixtures? This checks supplied cases only. Never connect to a user's database. |

Choose examples from the **training split** of the resolved Quick data. Use a short excerpt with an expand option for long prompts. Show whether data is generated or public. Never use locked cases for onboarding. Only display subgroup results where the exact fixture and trusted metadata support them. Otherwise show verified row outcomes for manual review.

### Example job preview

```text
1 / 3   Route tool requests                   NVIDIA Orchestrator 8B
Goal    Choose a tool, ask for missing details, or refuse a write.
Input   Look up account a1.                         [training excerpt]
Target  {"action":"call","tool":"read_account","arguments":{"id":"a1"}}
Score   Exact JSON match, ignoring key order
Data    64 train / 32 evaluation · generated · Quick
Cost    About $6.30 offline · A100 Large · 45 min limit
Use     Research and development only
Keep    Private Hub adapter + dataset, local receipt and scored report

Enter  Get live quote     d  Details     b  Back     q  Quit
```

Use numbers and Enter throughout, with `b` back, `?` contextual help and `q` exit. Preserve the selected job on back. No hidden default that spends money. On narrow terminals stack rows, wrap text and keep costs and IDs legible. Respect `NO_COLOR`, support plain text and avoid full-screen redraws. Leave command history and the result readable in scrollback.

## 3. Ask for credentials only when needed

1. Check both stdin and stdout are TTYs before accessing credentials. Otherwise exit nonzero with pointers to `uv run train demo --json` and `uv run train jobs plan --preset PRESET --json`. No credential prompt or submission.
2. Validate the selected preset's actual file, method, metric and splits locally. Missing, malformed or incompatible data blocks the affected choice. Never substitute another dataset or model.
3. On **Get live quote**, reuse configured credentials or prompt once with hidden input. Default to memory for the current process. Offer opt-in storage separately, after verification, describing the local `.env` file. Never show a token, put one in shell arguments or ask for it in chat.
4. Check the selected model and account. For Llama, check access by exact repo ID and show [Meta's access page](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) if blocked. Offer retry or back. A gated model must never block the other two.
5. Request a fresh plan. Require a live positive finite rate and estimate, an in-budget quote, verified owner, pinned revision, correct preset and complete plan ID. If unavailable, explain what failed and offer one recovery action. Offline pricing can never authorize a launch.

### Paid review

Use actual service values. The following braces are placeholders.

```text
Review one paid job                              @{owner}
{model_repo} @ {revision_short}                  {preset_id}
{gpu} · {minutes} min limit · {train_rows} train / {eval_rows} test
Live compute estimate at timeout     USD {estimated_max_usd}
Admission budget                     USD {budget_usd}
Actual billing may vary. This budget is not a provider billing cap.
Private Hub dataset and adapter · local export after completion
{license and plan warnings}

Submit this paid job? [y/N]
```

Only an explicit affirmative response approves this displayed plan. Blank, no, EOF or invalid input never submits. Offer back, skip or quit without a second confirmation loop. Reject changed inputs and request a new review. Use the full approved plan ID for both `plan_id` and `idempotency_key`. Preserve existing service checks and stricter approval rules in other commands. Never authorize a second job through a previous answer.

## 4. Make progress and recovery visible in the same terminal

```text
Tracking {run_id}                            {provider_job_url}
Submitted > Queued > Running > Export > Verify
Running · elapsed 04:22 · last checked 14:08:15
Latest worker message    {redacted line, if available}

l  Logs     d  Detach     c  Request cancellation
Resume later with uv run train test, then r
```

- Print the run ID, provider link and exact cancellation command immediately. Display observed states only. Label elapsed time as wall time. Avoid invented percentages, ETAs, billing or losses. A quiet queue is a normal state.
- Poll status about every 15 seconds with bounded retry and backoff. Keep log streaming optional, redacted and independent of status polling. Stop readers on exit. If inline controls cannot be implemented reliably across terminals, ship a plain status loop plus copyable commands first. Never advertise inactive keys.
- Detach, Ctrl-C and terminal closure leave the remote job running. Explain this before the wait. Cancellation needs a separate default-no confirmation and provider status verification.
- **My runs** reads the existing registry. Offer track, retry export or reopen evidence based on state. Reauthenticate for remote actions if needed. Do not submit on resume. If submission is uncertain, reconcile provider labels via sync before any retry. Never silently generate a new key.
- A separate terminal needs its own configured credentials when the first session used memory-only authentication. Keep monitoring available in the original session.

Existing fallback commands, rendered with the actual run ID when known:

```bash
uv run train jobs list --sync
uv run train jobs status RUN_ID
uv run train jobs logs RUN_ID --follow
uv run train jobs export RUN_ID
uv run train jobs evidence RUN_ID --json
```

Keep `uv run train jobs cancel RUN_ID --yes` separate from monitoring commands. It requests cancellation immediately.

## 5. Make the end result the main event

On provider completion, export and verify automatically. Put the result before file paths. Render the following from `guided.evidence` with no invented values.

```text
{job_name}                                      {run_id}
{more correct / fewer correct / unchanged on this Quick set}
Before {base_correct}/{n}    After {tuned_correct}/{n}    {delta_pp} pp
{better} improved · {tied} tied · {worse} regressed
Paired 95% interval   {lo_pp} to {hi_pp} percentage points
{one improved case if available}     {one regression or remaining miss}

Quick check · Limited evidence. Locked evaluation has not run.
Private adapter   {adapter_url}
Local report      {report_path}

Enter  Inspect examples    a  Artifacts    n  Next job    q  Finish
```

Compute correct counts directly from paired flags. If the interval includes zero, explicitly say “No clear difference.” Report negative and flat outcomes as prominently as gains. For a ceiling result, recommend more discriminating examples. For a safety regression, recommend reviewing the affected cases before expanding. Do not infer specific incorrect actions from binary flags or claim production readiness.

Under **Artifacts**, include the base and adapter revisions, private dataset link, local adapter folder, receipt, report and copyable evidence command. Explain that inference loads the adapter with the matching base model. If export or integrity checks fail, show “Training finished · evidence unavailable” and a recovery action. No score or success badge.

**Next job** opens a preview only. **Finish** summarizes jobs attempted, skipped, blocked and completed, with one line per run and a link to its evidence. Never total estimates as actual spend. Keep Pilot evaluation in a separate workflow with its own review and approval.

## 6. Implementation map for Cursor

| Area | Change |
|---|---|
| `src/model_training/cli/main.py` | Register the proposed Typer command `test`. Preserve no-argument menu behavior, existing flags, JSON contracts, CLI and MCP approval flows. |
| `src/model_training/cli/recommended.py` | Own the shortlist, navigation and rendering. Use an iterative state loop. Resolve and verify all three IDs on entry. Disable an invalid card visibly and fail closed if none resolve. Require Quick tier, adapter kind, LoRA and expected model/task binding. |
| `cli/menu.py` and `cli/quick.py` | Reuse TTY checks, connection handling and delivery formatting. Existing menu connection handles failure internally, so check authentication again. Keep the existing menu's typed approval intact. Avoid invoking another interactive command from this command. |
| `service/training_service.py` and `state/store.py` | Use existing validate, plan, submit, status, logs, cancel, export and registry operations. Use provider fallback pricing without resolving credentials on home. Preserve the full preset template, explicit dataset and model binding. Never create a second state store. |
| `guided.py` | Reuse `replay` and `evidence`. Keep training examples, grading references, verified flags and actual generations distinct. |
| `tests/test_recommended_cli.py` | Script terminal input with Typer's runner, fake Hub, temporary store and fake clock. Use isolated credentials. Extend existing CLI tests where shared code changes. |

**Delivery order** — First ship offline evidence, previews, one approved run and automatic verified results with plain status and recovery. Then add inline logs, resume navigation and case inspection. Keep the command usable without new infrastructure. Do not add a general-purpose training wizard, new paid presets or a separate training backend.

## 7. Acceptance checklist

- [ ] Fresh offline launch shows the verified example with zero network calls. Missing or altered evidence never yields a fabricated score. Enter at home cannot spend.
- [ ] Exactly the three approved Quick choices appear in order. Direct selection of 2 or 3 works. Back, skip, invalid input, help and narrow terminals work. No Pilot is selectable.
- [ ] Non-TTY input or output exits safely. Tokens never appear in transcripts, exceptions, receipts or logs. Storage requires explicit consent. A blocked Llama choice leaves the other jobs usable.
- [ ] Failed validation, missing revision, offline or stale pricing, over-budget quote, account drift and declined confirmation create no paid jobs. No job can start solely through repeated Enter presses.
- [ ] Each approved choice reaches the expected model, dataset and grader. Simulate one submission, resume and export. Confirm exactly one provider job, no implicit next job and no second charge after a lost response.
- [ ] Verify detach during queueing, retry after connection failure, cancel pending versus canceled, and failed export recovery. Confirm no duplicate job and no leaked log reader.
- [ ] Test positive, flat, negative, inconclusive and tampered reports. Verify counts, percentage points, display of regressions, private destinations and the Quick evidence disclaimer.
- [ ] Keep `train demo`, `train menu`, `train quick`, existing agent commands and machine-readable output compatible. Run `uv run --extra dev pytest -v` with isolated fakes. No live paid tests.
- [ ] Update README with the one-line entry, free versus paid boundary and resume instructions. Include sanitized first-run, declined, gated and completed transcripts in the implementation handoff. Record actual checks and remaining gaps.

**Definition of done** — A new user can see a real recorded outcome before authentication, understand one job from its example, knowingly approve exactly one chargeable run, leave and return, and locate both the private adapter and evidence of where it helped or failed.
