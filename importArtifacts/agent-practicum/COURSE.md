---
title: Agent Practicum
emoji: 🧪
colorFrom: green
colorTo: gray
sdk: static
app_file: index.html
license: apache-2.0
---

# Agent Practicum

Explore eight lessons in a browser, or launch the core [Hugging Face Training Agents exercises](https://huggingface.co/learn/training-agents-course/unit0/introduction) as a private experiment. Independent, unofficial project. No submission, review, hidden grading or certificate. The dashboard is read-only. Each learner uses their own HF account.

## Quick start

Open index.html directly for the offline preview. For the launcher install [uv](https://docs.astral.sh/uv/getting-started/installation/). Run commands from this directory. The script declares its dependencies. Check the plan first.

```sh
uv run course.py plan
```

Use a dedicated HF account or scoped token with access to Jobs, storage buckets for script staging, and creation and read/write of private Spaces, models and datasets. Check your plan allows private static Spaces, available GPUs and sufficient prepaid credits. GitHub provides the public upstream scripts. No GitHub login is required. In Bash, enter the token without echoing it.

```bash
read -rsp 'HF token > ' HF_TOKEN && export HF_TOKEN
echo
```

Pick one command at a time.

| Command | Effect |
|---|---|
| `uv run course.py run --paid --through 0` | New private Space, CPU controller and CPU smoke check. |
| `uv run course.py run --paid --through 1` | New run including the L4 baseline. |
| `uv run course.py run --paid --through 4` | New run through all three coding methods. |
| `uv run course.py run --paid` | New full experiment through the private project report. |

Save both printed URLs. Once the controller is accepted, close your terminal. Unset HF_TOKEN locally when finished. The cloud jobs retain their own secret until completion. Never enter tokens into the web app or commit them. A fresh run always starts from the beginning. The optional --name flag selects a new Space slug. Existing repositories are never replaced by these commands.

See the main repository for public publishing. Never mirror a private experiment.

## How it works

1. Resolve the current [official course](https://github.com/huggingface/training-agents-course) main commit once and check the required scripts are accessible. Supply `--sha FULL_40_CHARACTER_SHA` to reproduce a revision you reviewed. Treat upstream training code as trusted code. It receives a write credential. Pinning scripts alone does not pin remote datasets or model weights.
2. Create a private static Space. A separate CPU Job runs the controller for up to 23 hours. Static hosting does not run the training loop. Progress is written to status.json in Space Git history. The viewer polls every 45 seconds and updates after Space rebuilds. Inspect Jobs directly for live logs.
3. Run the CPU check and Qwen3-1.7B baseline, generate successful Qwen3-32B traces, then train and evaluate SFT, distillation and GRPO independently. Generate private artifacts prefixed with the Space name.
4. Train Qwen3.5-2B on full episodes and then use two H200 GPUs for the 885-task async run. Evaluation jobs mount checkpoints read-only and receive no HF_TOKEN from this launcher.
5. Reuse the three-way evaluation on 61 public tasks for a paired async-versus-base summary, including uncertainty. Results depend on upstream logs. If a result is missing, use the job links. Reference charts are fixed published course values.

This automates the main experiments. The optional custom OpenEnv exercise, alternate seeds, Trackio, quizzes and independent capstone variations remain self-directed. The scripts run from upstream under its own Apache 2.0 license. No course text or model weights are bundled. Check individual dataset and model licenses before redistribution.

## Cost and recovery

The course estimates about $21–23 for Units 1–6. Add the CPU controller, storage if applicable, and any repeated runs. This is an estimate, never a billing limit. Set account spending controls before starting. One full run launches 13 sequential jobs plus the controller. Hardware shortages, plan limits, changes upstream or timeouts may interrupt a run.

- To stop, cancel the controller first and then any outstanding child job in [HF Jobs](https://huggingface.co/jobs). Closing a tab or deleting a Space does not cancel jobs.
- After a controller interruption, verify it stopped, then run `uv run course.py resume --paid --name YOUR_PRIVATE_SLUG`. This reconnects to a recorded active job and skips completed steps. Use the same launcher version. Never start concurrent controllers.
- A failed child or an uncertain submission stops the workflow. Check Jobs and billing before editing status.json in the private Space. For a child that exists, set its step to "active" and "job" to the verified ID. Only if a new paid attempt is intended, reset that step to "waiting" and remove its old job and reason fields before resuming. Never edit an active run.
- Keep the Space private. Its history contains job identifiers, artifact names and selected evaluation lines. No browser action can launch compute.

## Development

Run `uv run --with huggingface_hub==2.8.0 python -m unittest -v`. Tests simulate the HF service and check job signatures, secrets, read-only mounts, failures, resumability and reporting. Verify with CPU and baseline runs before a full paid experiment. This release has not been tested on a funded cloud account.
