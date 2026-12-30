---
name: Jobs, CLI, Paid Testing
overview: Fix how improvement is measured, add 14 model/job pairings (two per trainable model), and give `train` a numbered menu that uses the same commands as agents. Finish with a `paid-testing` guide, then commit and push to main.
todos:
  - id: fix-measurement
    content: Fix splits, grader parity, chat format, prompted baselines and the pass rule; repair the existing portfolio jobs
    status: completed
  - id: add-jobs
    content: Add seven task types and 14 model pairings with Quick and Pilot sizes, locked sets and data attribution
    status: completed
  - id: distill-multimodal
    content: Add checked offline teacher-answer import and the Inkling image evaluation pack
    status: completed
  - id: numbered-cli
    content: Build the numbered menu, secure token entry, recipe filters and matching agent/MCP commands
    status: completed
  - id: verify
    content: Run offline verification and tokenizer checks; get live quotes if authenticated; submit no paid jobs
    status: completed
  - id: paid-testing-guide
    content: Add paid-testing/README.md with job priorities, reasons, commands, costs, stop rules and a results log
    status: completed
  - id: commit-push
    content: Commit in reviewed groups, test a clean checkout, and push to origin/main without the railway work
    status: completed
isProject: false
---

# Expand training jobs, prove gains, and add a numbered CLI

## Audit: what is and isn't on main

**The new jobs are not on main yet.** The last pushed commit, `ee4fe27`, only reorganises the Studio UI. The Stripe, reconciliation, contract-renewal and api-snippets jobs, and their evaluation tools, are still uncommitted here. This plan fixes them and ships them with the new work.

No portfolio job has run on real model weights, so none has a proven gain. These problems come first:

- **Test leakage:** the 200 locked Stripe rows come from 10 templates, and their IDs reveal the split. The overlap check always passes.
- **Weak pass rule:** `Gate` ignores the confidence interval and safety cases, and the locked evaluation never calls it.
- **Possibly inflated gains:** instruct models are tested with a generic prompt instead of their own chat format. No worker turns off Qwen3 thinking, which could use up the 128-token answer limit.
- **Small default runs:** the default Stripe jobs train on 64 rows, not the 1,200-row set.
- **Uneven grading:** the worker's JSON grader is looser than the locked grader.
- **Copying:** the api-snippets prompts contain the full solution, so a pass mostly measures copying.
- **CLI:** bare `train` only prints help, and `auth set --token` can leave a token in shell history.

## 1. Make improvement verifiable

- Compare each tuned model with the **best prompted version of the same base model**: native chat format, clear output rules, and a few examples.
- Add a per-job template setting and turn Qwen3 thinking off in [peft_worker.py](src/model_training/backends/workers/peft_worker.py) and [trl_worker.py](src/model_training/backends/workers/trl_worker.py). Existing jobs keep their current format.
- Split data by contract, database schema, API or template family, never by row. Use neutral IDs and a check that fails on overlap.
- Use one strict grader in training, sweeps and locked evaluation.
- Pass a pilot only if:
  - it gains at least 10 points over the best prompted base;
  - the lower end of the grouped 95% interval is above zero;
  - no safety group gets worse, such as clarify, refuse or "not found".
- Rebuild the Stripe locked set, add locked sets for reconciliation and contract-renewal, and remove solutions from the api-snippets prompts.

Each new pairing has two sizes, set by a new `tier` field:

- **Quick:** 64 training and 32 test rows. It checks that the job works and is not proof of improvement.
- **Pilot:** 1,200 training, 160 selection and 200 locked rows, with at least 40 locked groups. This can reliably detect gains of roughly 11 points or more, and grouping makes it somewhat less sensitive.

## 2. Add two jobs per model

Seven task types cover the 14 pairings. Six are shared between models, so results can be compared on the same locked rows.

**Task types**

- `sql-query`: schema and question to a read-only query, graded by running it in SQLite.
- `api-request`: API spec excerpt and request to a typed method, path, query and body.
- `tool-router`: choose a tool and arguments, ask for missing details, or refuse.
- `workflow-plan`: business request to an ordered set of tool steps with dependencies.
- `finance-formula`: financial table and question to a restricted formula, graded by running it.
- `clause-extract`: contract passage to clause type and exact quote, or "not found".
- `doc-to-json`: messy invoice, statement or form text to typed JSON.

**Pairings** (the strength/weakness labels are hypotheses to test)

- **Qwen3 0.6B**
  - Strength: `doc-to-json`, short and tightly structured output.
  - Weakness: `sql-query`. A [published run](https://github.com/daanialmirza5/text2sql-lora) went from 55.9% to 85.6%, though joins stayed weak.
- **Qwen3 1.7B**
  - Strength: `api-request`. A [similar tool-calling run](https://huggingface.co/zubairz4far/qwen3-1.7b-tool-calling) went from 74% to 95%.
  - Weakness: `tool-router`. In that same run, asking for clarification fell from 37% to 0%.
- **Llama 3.2 3B**
  - Strength: `clause-extract`. A [published run](https://huggingface.co/Z-Nadjib/Llama-3.2-3B-ClauseLM) raised span F1 from 9.6 to 61.7, using longer passages than ours.
  - Weakness: `sql-query`, tested on unseen schemas.
- **LFM2.5 1.2B**
  - Strength: `doc-to-json`. Its model card recommends data extraction.
  - Weakness: `api-request`, strict nested arguments. General coding is avoided because the card advises against it.
- **Nemotron Nano 4B**
  - Strength: `tool-router` with reasoning off.
  - Weakness: `finance-formula`. Its published coding score is much lower with reasoning off (61.9% vs 85.8%).
- **Mistral 7B**
  - Strength: `finance-formula`. [Published work](https://arxiv.org/html/2408.12337) raised runnable code from 57% to 99.5%.
  - Weakness: `clause-extract`, especially exact quotes and "not found".
- **Nemotron Orchestrator 8B**
  - Strength: `workflow-plan`.
  - Weakness: `tool-router`, one short decision instead of a long plan.
  - Its licence is research and development only.

**Data:** use CUAD contracts and `sql-create-context` (both CC BY 4.0, with attribution). The other tasks use generated data with known answers and held-out template families.

**Training settings:** pilots compare the current small LoRA with rank 16 across attention and MLP layers. The selection set picks the winner, and the locked set is scored once.

**Distillation:** add an offline import for teacher answers that keeps only rows passing the task's grader. Compare it with the original labels on `tool-router`. This plan makes no paid teacher calls.

**Multimodal:** the training workers accept text only. I will render the locked `doc-to-json` documents as images for the evaluation-only Inkling 2 models, which gives an image-input reference on the same documents. Training on images needs a new worker and is outside this plan.

Main files: new folders under [recipes/](recipes), a generator in [codex/scripts/](codex/scripts), and graders in [src/model_training/eval/](src/model_training/eval).

## 3. Build the numbered CLI

In a terminal, bare `train` opens the menu, and `train menu` does the same. In scripts and agent sessions, bare `train` still prints help.

```text
Model Training            Hugging Face: not connected

1  Connect Hugging Face
2  Choose a job by model
3  Choose a job by workflow
4  Runs and results
5  Free checks
6  Open Studio

Number to select, b back, ? help, q quit
```

- **Token:** hidden entry, kept for the session by default. Saving it is a separate choice. `--token` still works but is hidden from help and shows a warning.
- **Job page:** shows the example, dataset size, metric, evidence, hardware, time limit and maximum cost. It then offers `1 Validate`, `2 Free smoke check`, `3 Get quote`, `4 Run`.
- **Paid runs:** require a live quote and a typed confirmation, and reuse the existing flow in [quick.py](src/model_training/cli/quick.py).
- **Same commands as agents:** every action calls the same service as the CLI and prints its command, such as `uv run train jobs plan --preset ... --json`. Tests check that each printed command works.
- **Agent access:** add model, workflow and size filters to `recipes list`, and expose locked evaluation through MCP. Bring [AGENTS.md](AGENTS.md) up to date.
- **Recovery:** clear next steps for a missing token, gated model, changed price, failed upload or interrupted wait. Leaving the menu never cancels a running job.

## 4. Verify without spending

- Run the full tests, schema check, package build, CPU smoke check and menu tests, including Ctrl-C, bad input and token redaction.
- Check every row against each model's real tokenizer so nothing is cut off. Gated Llama needs your access.
- Request live quotes if Hugging Face is connected. Otherwise, mark prices as offline estimates.
- Submit no paid jobs.

## 5. Add the `paid-testing` guide

Create `paid-testing/README.md` with the order below, the reason for each choice, exact plan and run commands, stop rules and a results log. It links to [codex/paid-rollout.md](codex/paid-rollout.md) for recovery steps.

- **First, $4.20:** Qwen 0.6B `sql-query`, Llama `clause-extract`, Qwen 1.7B `api-request`, LFM `doc-to-json`. These are the cheapest, with the best evidence or model fit.
- **Second, $16.80:** Mistral `finance-formula`, Nemotron Nano `tool-router`, and the four remaining small-model jobs.
- **Third, $25.20:** Nemotron Nano `finance-formula`, Mistral `clause-extract`, and both Orchestrator jobs.

These are maximum costs for Quick runs at the app's offline fallback prices, $46.20 in total. Pilots cost more and will be quoted after one timing run per model. A pairing moves to a pilot only after its Quick run finishes cleanly.

## 6. Commit and push to main

- Use separate commits for the existing portfolio, evaluation fixes, new jobs, CLI and `paid-testing` guide.
- **Leave out the uncommitted railway animation work**, which predates these changes. Tell me if you want it included as its own commit.
- Stage files by name, scan for secrets, and run the tests on a clean checkout of the exact commits.
- Push to `origin/main` without force. If main has moved or a check fails, stop and report.
