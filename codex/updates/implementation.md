# Implementation log

Baseline 8098c4d. Verify worker execution, harden admission, separate catalog dimensions and add repeatable experiments.

## 0.4.0 · execution and admission

Replaced greedy package stripping with AST-scoped import removal. Smoke success now requires optimizer updates, finite loss, held-out evaluation and nonempty files. PEFT and TRL emit hashes for the adapter and its configuration. Export checks both downloaded and cached files.

Paid submission now requires a fresh live plan ID and a stable idempotency key. The plan covers the owner, model revision, canonical data digest, resolved settings, worker source and quote. SQLite serializes reservations. Provider labels support recovery after a lost response. Job status handling accepts real SDK enums. Course plans include child costs and protect the initial controller document with a pinned Space commit.

## 0.4.0 · composition and evaluation

Model profiles can be selected independently of recipe tasks. A small Qwen profile demonstrates the extension. Planning rejects unsupported TRL quantization and resolves DPO preferences independently of YAML order. Added local jobs, streaming profiles, pinned Hub file retrieval, optional Parquet input, continuous evaluation, plan reconstruction, comparison, sequential sweeps and minimum-sample gates. The UI exposes model selection, compatible strategies, course costs and exported evaluation summaries.

## Verification

See [verification.json](../artifacts/verification.json). The tests include generated worker execution, empty smoke results, concurrent claims, changed approvals, command round trips, SDK enum recovery, per-step course admission, cached export tampering and sweep resumption. Manual browser checks exercised the localhost application. No paid jobs were launched. See the [operating boundaries](../README.md#boundaries-and-follow-up) before deployment.

## 0.5.0 · guided training and paired evidence

Baseline 835376b. Added three curated domain jobs per text model, including Mistral 7B Instruct and Nemotron Orchestrator. The two Inkling profiles support external packs and prediction imports. The pinned worker lacks multimodal Inkling training support. See [validation coverage](../README.md#quick-mode-validation) and [preflight results](../artifacts/domain-preflight.txt).

The Quick launcher keeps a supplied token in server memory and displays estimated compute at timeout. A selected plan binds its seed, answer limit and held-out ID digest. The results screen recomputes paired changes from the exported flags and groups recent comparable runs by owner, model revision, worker, training settings, hardware and dataset. It checks up to 100 completed runs for the task. A repeated seed does not count as a new seed.

### Device-command pilot

Actual local CPU LoRA on Qwen3-0.6B with 64 examples and two epochs. Each column below uses the same 32 held-out rows. [Paired row flags and hashes](../../recipes/intent/pilot.json) are included with the recipe.

| Correct | Base | Seed 42 | Seed 43 |
|---|---:|---:|---:|
| ON | 0/8 | 8/8 | 8/8 |
| OFF | 0/8 | 8/8 | 8/8 |
| UP | 0/8 | 4/8 | 4/8 |
| DOWN | 0/8 | 3/8 | 0/8 |
| Total | 0/32 | 23/32 | 20/32 |

The two adapters improved strict format accuracy on these templates. Volume changes remain unreliable. Before using a model in a device controller, compare against a chat-prompted baseline and evaluate independently authored commands, ambiguous utterances and refusal cases. No paid jobs were submitted. Hosted lifecycle checks use a fake Hub. No other pairing has a real-weight benchmark in this release.

Local verification passed with 34 pytest tests, schema and JavaScript checks, the package build, the extracted wheel menu outside the repository, Chromium at widths 320 through 1280, four PEFT and TRL integrations, and 21 miniature preset runs. Use the commands in the [engineering record](../README.md) to repeat these checks.

## 0.6.0 · first run and private delivery

Baseline 9113343, integrated over the 2797ff1 logo update. The README now leads with the adapter, measured outcomes, model cards, all 21 Quick IDs and where the artifacts live. Run `uv run train demo` to recompute the recorded pilot or use the MCP tool `replay_demo`. The interactive `quick` command prompts privately if needed, quotes by default and requires both `--paid` and an affirmative terminal response for submission. Automated callers continue through approved plans and stable keys.

The provider rechecks prices and privacy after upload, records failed staging, and uses provider status after cancellation. Export checks ownership and both repositories, pins the model repository commit and records the report hash in the downloaded folder. `jobs evidence` and MCP `job_evidence` check the local adapter against the report and return private links with row flags. Older exports have no recorded adapter commit.

Verification covered 40 tests, four worker integrations, 21 miniature preset checks, Chromium against a simulated Hub, and an offline demo. No paid jobs were submitted. See the [paid rollout checklist](../paid-rollout.md) for outstanding cloud checks and operational limits.

## Full studio · model and job selection

Baseline cd1d300. The launch page previously rendered every trainable recipe as a model. It now joins the model catalog to recipe presets, groups training variants by task and keeps course runs separate from adapter jobs. Unpaired tasks are available through Custom pairing. Example inputs come from the training split. Both modes preserve shared model and job selections across the toggle. Changing the model or task clears the uploaded data and invalidates paid confirmation.

Verified with `bash codex/scripts/verify.sh` and `PYTHONPATH=. uv run --extra dev --with playwright python codex/scripts/quick_browser.py`. Chromium checked the 21 shared pairings, provider quote updates, CRM DPO, course controls, custom selection, mobile layouts and mode switching with a simulated Hub. No paid job ran.
