---
title: Agent Practicum
emoji: 🧪
colorFrom: green
colorTo: gray
sdk: static
app_file: index.html
license: apache-2.0
---

# Agent Practicum 2 · developer preview

Learn the course, train a text adapter or compare model outputs offline. Private cloud artifacts by default. Independent project with no course submission or grading.

**Open index.html first.** The standalone app works offline with five synthetic kits. Try Data lab, then Playground. Drop `examples/report.json` into Evaluate to inspect a constructed comparison. The interface never requests a token. It builds commands for your terminal. All example data and reference answers are synthetic. No checkpoint is included.

## Start without spending

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then open a terminal at this directory. The first launch downloads dependencies.

```sh
uv run lab.py models
uv run lab.py course plan --through 2
uv run lab.py validate --model nemotron
uv run lab.py train --model nemotron
python3 score.py nemotron examples/after.json --baseline examples/before.json
```

Optional local check with a miniature random Qwen3 and no model downloads. Torch and its dependencies can be large. Use a fresh output path each time.

```sh
uv run lab.py smoke runs/tiny
```

## Choose one path

| Path | Data and output | Verification |
|---|---|---|
| Course | Official scripts, private Space, verified traces and full checkpoints | Plan and simulated controller tested. Real jobs pending |
| Qwen text kit | Python function syntax, LoRA adapter | Miniature CPU architecture tested |
| Nemotron text kit | Structured CRM calls, LoRA adapter | Llama architecture substitute tested on CPU |
| Llama text kit | Support queue labels, LoRA adapter | Miniature CPU architecture tested. Model terms apply |
| Liquid text kit | Owner/action extraction, LoRA adapter | Miniature hybrid CPU architecture tested |
| Inkling kit | 12 chart images, external predictions and JSON grader | Offline grading tested. Training and vision inference external |

The text pilots use the same simple task / answer prompt. They do not implement the models' native tool protocols. CRM actions stay in memory. No Salesforce integration or real writes. The independent coding kit compares Python syntax without running generated code. For executable tests use the official course path. Other model families, quantization and open-ended grading require additional validation.

## Connect once

Create a dedicated [token](https://huggingface.co/settings/tokens) with Jobs, script storage, approved model access, and creation/read/write permissions for the private resources needed. Check billing and available hardware. On macOS Zsh run each line separately, supplying the token at the hidden prompt.

```zsh
read -rs "HF_TOKEN?HF token: "
export HF_TOKEN
```

Do not paste credentials in chat, the HTML or Git. Revoke or rotate credentials after jobs finish. See SECURITY.md. If a gated model requires consent, accept its terms in your account first.

## Course path

[Full guide](COURSE.md) · [Upstream course](https://huggingface.co/learn/training-agents-course/unit0/introduction) · [Original scripts](https://github.com/huggingface/training-agents-course). The first paid command below runs a CPU check. Each other command starts a new paid experiment. Pick one.

```sh
uv run lab.py course run --through 0 --paid
uv run lab.py course run --through 2 --paid
uv run lab.py course --all --paid
```

Original `plan`, `run --through N` and `resume` aliases remain available. Use `--sha` with the exact reviewed upstream commit for a repeatable script version. The default resolves main once per launch. Save both printed URLs. Close your terminal after the remote controller is accepted. Watch the private course Space for job links and parsed logs. Inspect logs if parsing fails. The full run uses independent training methods and changes base model in Unit 5. The final step reuses public evaluation. The optional custom OpenEnv build and independent capstone remain manual.

Course jobs do **not** enforce a dollar limit. A timeout is set per job. Prevent duplicate charges by reading COURSE.md before resuming. The course's published costs are approximate. Never rely on the published benchmark as a personal result.

## Train an adapter

Run without `--paid` to inspect the plan. Add the flag only to authorize a new paid cloud run. The pilot runs in one HF Job. A new private dataset and model repository share a generated name. The receipt records the data hash, base revision, worker hash, budget estimate and job ID. The status command checks the live job. There is no separate private Space for this route.

```sh
uv run lab.py train --model nemotron --budget 5 --minutes 60 --paid
uv run lab.py status runs/RUN/receipt.json
uv run lab.py export runs/RUN/receipt.json
uv run lab.py compare runs/RUN/adapter --prompt "Your full task description"
```

Replace RUN with the folder printed by your launch. The comparison command loads the pinned model and adapter locally. Allow space for weights and enough RAM or GPU memory. QLoRA requires a compatible CUDA setup. Open adapter/report.json in Evaluate. Never load an untrusted adapter folder. Review output quality before connecting an application.

A launch performs a one-time check of the [Jobs](https://huggingface.co/docs/huggingface_hub/en/guides/jobs) price per minute times the timeout against `--budget` (USD 5 by default). Unknown rates block submission. This is not a billing cap. Extra services, storage, and separate runs can cost more. The preview is offline and does not quote a live rate. Failed jobs do not automatically retry. If a receipt is stuck on submitting, check the provider before rerunning. Cancel a running job directly in HF Jobs.

## Your own examples

Use JSONL or UTF-8 CSV with string fields id, split, prompt and target. See kits/ for examples. Set split to train or eval. DPO requires a distinct rejected answer on every training row. Keep prompts unique. Avoid account, template or document leakage between splits. Use redacted IDs, since the report includes row IDs. No secrets, real customer records or unapproved content. Use external dataset paths rather than editing bundled fixtures.

```sh
uv run lab.py validate --model llama --dataset my.csv
uv run lab.py train --model qwen --dataset my.jsonl --metric exact --epochs 2
uv run lab.py train --model nemotron --method dpo --dataset kits/nemotron/preferences.jsonl
uv run lab.py train --model liquid --method qlora
```

Pilot inputs use a 1,024-token total limit and 128-token answer limit including EOS, checked by the worker after launch. The default trainer runs two epochs, one example at a time, on every training row. Inspect the data first. The synthetic kits are intentionally small. They demonstrate wiring and cannot establish real-world model quality. See [evaluation](docs/evaluation.md).

## Release

See CONTRIBUTING.md for tests, publishing and rebuilding. The included HTML and source are the local release. No GitHub remote or public Space is provisioned by opening the project. The optional `publish --public` command is a separate action on a reviewed source checkout. The original Apache 2.0 license covers project code. Model weights and brand marks retain their own terms. See NOTICE.
