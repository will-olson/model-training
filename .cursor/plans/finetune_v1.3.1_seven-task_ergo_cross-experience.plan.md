# FineTune v1.3.1: seven trusted jobs, Ergo options, and cross-experience delivery

## Outcome

Keep `sql`, `tools`, and `clauses` intact and add four jobs to `uv run finetune`:

1. `support` — policy-aware support queue and escalation.
2. `reconcile` — grounded payment-evidence extraction with deterministic reconciliation.
3. `sdk` — functionally tested Python SDK request generation.
4. `lecture-advisor` — cited lecture answers that correct false premises, explain plainly, quote verbatim, and cite course/lecture.

Add **Amazon Ergo** as a model option for at least `sdk` and `lecture-advisor`, and deliver every new job/model consistently through the CLI, localhost UI, API, MCP, and portable agent workflows.

All seven retain `list → show → quote → run → watch → result → verify → examples → value`, private artifacts, live quotes, explicit paid confirmation, plan binding, and deterministic idempotency. Ergo starts as an **evaluation-only frontier baseline**, not a fake LoRA training option. Lecture-advisor additionally supports warm-starting from the existing private Mistral clause-extraction adapter, with explicit base/adapter lineage and a corpus-readiness gate.

## Phase 0: Repair shared foundations first

These fixes from the preceding analysis apply across old and new tasks:

- **Unify experiment decisions:** `Gate.assess()` returns `passed`, while `sweep()` checks for `accepted` in `src/model_training/experiments.py`. Introduce one decision literal and fix `selected` / `stop_on_accept`, with a passing-candidate regression test.
- **Make credential storage match its label:** in `src/model_training/core/auth.py`, stop `persist="hf"` from also writing `.env`; define and implement whether `clear_token()` clears the HF cache; make API persistence explicitly opt-in rather than inheriting the current `env` default.
- **Add recoverable submission states:** distinguish `failed_before_submit`, `submission_uncertain`, and `submitted` so a staging failure cannot poison a generated retry command, while an uncertain remote submission still requires reconciliation. Preserve deterministic idempotency and never replay an uncertain paid call.
- **Harden comparisons:** include base revision, template, decoding settings, worker digest, and grader version in experiment cohort fingerprints. Add multi-seed comparison support and use grouped intervals wherever family/lecture metadata exists.
- **Avoid history regressions:** paginate run listing and cache report summaries instead of parsing every report on every request. These improvements can follow the correctness fixes but should land before the new task catalog substantially increases run volume.

## Phase 1: Make the finetune catalog data-driven and model-aware

Refactor `src/model_training/cli/finetune/catalog.py` and `src/model_training/cli/finetune/app.py`:

- Replace positional menu logic (`choice in ("1", "2", "3")`) and fixed task count messaging with data-driven keys and task ordering.
- Separate a **task contract** from a **model/tier offer**:
  - Task: recipe, metric, rubric, example, instruction, evaluator adapter, safety rules.
  - Offer: model profile, preset ID or external provider, capability (`train`, `evaluate`, `import`), hardware, timeout, price, local-verification capability, license, and availability reason.
- Add CLI forms:
  - `uv run finetune list`
  - `uv run finetune show TASK [--model MODEL] [--tier quick|pilot]`
  - `uv run finetune quote TASK [--model MODEL] [--tier ...]`
  - `uv run finetune run TASK [--model MODEL] [--tier ...]`
  - `uv run finetune evaluate TASK --model MODEL ...` for evaluation-only models.
- Keep existing command forms working with their current defaults.
- Include `task`, `model`, `tier`, and `capability` in every JSON response; retain deterministic ordering for automation.
- Ensure `identify(record)` resolves old receipts and new model-specific preset IDs without changing historical records.

## Phase 2: Add an evaluator adapter boundary

Implement the evaluator interface under `src/model_training/cli/finetune/evaluators/`:

- Route `sql`, `tools`, `clauses`, and `lecture-advisor` to a common locked-task adapter while preserving their specialized grading and safety checks.
- Route family-based `support`, `reconcile`, and `sdk` packs through `src/model_training/eval/portfolio.py`.
- Preserve frozen manifests, prompt selection, paired local predictions, exposure tracking, result schemas, and tamper-evident verification.
- Extend `src/model_training/cli/finetune/verify.py` so safety groups and business comparators are task-specific rather than inferred only from JSON keys.
- Keep `task_locked.TASKS` and `task_graders.TASK_METRICS` explicit; do not silently make the lecture pack satisfy the seven-task manifest format.
- For SDK functional evaluation, pass the selection record into the gate. Missing or unreviewed isolated infrastructure remains `inconclusive`.

## Phase 3: Ship the three v1.3 business jobs

### 3.1 `support`

- Create `recipes/support-escalation` with Quick and Pilot LoRA presets, initially Meta Llama 3.2 3B Instruct.
- Return strict JSON containing `queue`, `escalation`, and `reason_code` under a supplied company policy.
- Include ambiguous, multi-intent, urgent, and benign lookalike examples; hold out incident threads, accounts, and paraphrase families.
- Add a free baseline report to `show`: sample counts, priority-rule baseline, strongest prompted baseline, headroom, known shortcuts, and verification requirements.
- Gate on joint correctness, per-queue macro F1, critical recall, false escalations, and review coverage. Any missed critical case or breached predeclared false-escalation limit blocks advancement.

### 3.2 `reconcile`

- Preserve the current Mistral reconciliation presets as controls.
- Create a versioned messy-evidence pack for remittance notes, multi-invoice payments, credits, partials, duplicates, currency conflicts, and missing references.
- Extract grounded invoice references, minor-unit amounts, currency, and evidence spans. Deterministic code performs arithmetic and controls the recommendation; ambiguous cases require review.
- Compare rules alone, prompted extraction plus rules, and adapted extraction plus identical rules.
- Require zero observed false matches and improved correct coverage at a fixed review policy. No ledger writes or money movement.

### 3.3 `sdk`

- Keep `api-snippets` as a wiring fixture.
- Create versioned mock SDK contracts covering pagination, field mapping, typed filters, version differences, and invalid input handling; hold out endpoint families and combinations.
- Compare against a schema-driven generator, the strongest prompted trainable base, and **Ergo as a frontier evaluation baseline**.
- Integrate `src/model_training/eval/portfolio_code.py` and `src/model_training/eval/code_sandbox.py` with one functional metric for prompt selection and locked comparison.
- Require a reviewed, digest-pinned isolated runtime with no network, credentials, or host mounts. Never execute predictions in the app process; AST remains diagnostic only.

For each pack: start with 64 train / 32 evaluation for Quick, then target 1,200 train / 160 selection / 200 locked across at least 40 meaningful held-out families for Pilot. Version changed datasets and manifests independently; never overwrite old pins or receipts.

## Phase 4: Add `lecture-advisor` with model selection

### User experience

Expose the existing recipe as a first-class task:

- `uv run finetune show lecture-advisor`
- `uv run finetune show lecture-advisor --model mistral`
- `uv run finetune quote lecture-advisor --model mistral --tier quick`
- `uv run finetune run lecture-advisor --model mistral --tier quick`
- `uv run finetune evaluate lecture-advisor --model ergo`

The menu should show lecture-advisor once, then offer model choices with capability, estimates, access requirements, and license notes. Do not require users to know preset IDs.

### Default Mistral training path

Use the existing `catalog/models/mistral.yaml` profile:

- Base: `mistralai/Mistral-7B-Instruct-v0.3`.
- Authenticate through the existing `AuthManager` env/dotenv/HF-cache resolution; never print or accept the token in command arguments.
- Create private dataset and model repos under the authenticated Hugging Face account.
- Deliver the result as a private LoRA adapter plus receipt and evaluation report, not a copied full model.
- Add `mistral-lecture-advisor-quick` and `mistral-lecture-advisor-pilot` presets to `recipes/lecture-advisor/recipe.yaml`, using the existing clause-task Mistral hardware profile as the initial sizing reference and validating with tokenizer/preflight checks before enabling paid launch.
- Make Mistral the curated default because the task’s strict JSON, exact quote extraction, and false-premise correction closely resemble the existing contract-extraction workflow.

### Warm-start from the trained clause-extraction adapter

Add a first-class **“Start from my trained adapter”** option using [will-olson/mt-clause-extract-461826afde](https://huggingface.co/will-olson/mt-clause-extract-461826afde):

- CLI: `uv run finetune run lecture-advisor --model mistral --init-adapter will-olson/mt-clause-extract-461826afde --tier quick`.
- Also support selecting a compatible local export from `uv run finetune runs`, so users do not need to know a Hub repo ID.
- Treat the artifact as a **LoRA adapter on the pinned Mistral base**, never as a standalone base model. Its `adapter_config.json` and `report.json` identify `mistralai/Mistral-7B-Instruct-v0.3` at revision `c170c708c41dac9275d15a8fff4eca08d52bab71`, `r=8`, `alpha=16`, `q_proj`/`v_proj` targets, chat template, and generation limit 128. Resolve the adapter revision at runtime, verify the adapter files and digests, and confirm all compatibility fields before quoting.
- Require access through the user’s env/dotenv/HF-cache token and verify the source repo is private/accessible. Never print the token or copy the source adapter into a public location.
- Add an explicit worker warm-start mode: load the pinned base, attach the source adapter, then create/continue the lecture-advisor adapter and save a new adapter under a new private run repo. Record `init_adapter_repo`, `init_adapter_revision`, `init_adapter_sha256`, `base_model`, `base_revision`, and the parent run ID in the plan manifest and receipt.
- Preserve a control comparison: base Mistral, clause-adapter replay, and lecture-advisor warm-start adapter on identical lecture rows. This shows whether warm-starting helped rather than assuming transfer from contracts to lectures. The source adapter’s clause score is not evidence of lecture-advisor performance.
- `specialize` remains the no-training replay/review path for the existing adapter. `finetune` owns the new paid warm-start training path; do not imply that `specialize` itself trains on a prior adapter.
- If the adapter cannot be validated or its base differs, disable warm-start with a concrete reason and offer the ordinary Mistral base path instead.

### Lecture corpus and card readiness gate

The lecture-advisor job must run against the real prepared lecture corpus, not a synthetic substitute:

- Require a valid pinned corpus import (`chunks.jsonl`, `courses.json`, `splits.json`, source hashes) and the frozen `recipes/stanford-cards/manifest.sha256` (`64b087e3bb1a5428f7236b49b5a0f423321f84536aedabe940f79b04ee38365e`).
- Verify the 615 cards, whole-lecture train/selection/locked assignments, exact source chunk hashes, quote offsets, correction spans, and derived `data.jsonl`, `pilot.jsonl`, and `locked.jsonl` hashes before any quote or launch.
- Train only on derived rows whose prompt includes the real excerpt and whose target contains a verbatim human lecture quote plus `course lecture` citation. Preserve `answer`, `false_premise`, and `not_covered` variants.
- Keep locked lectures out of training, prompt selection, and warm-start development. Record corpus commit, card manifest, row hashes, review status, and license in the plan and receipt.
- Surface `AI-drafted, not human-verified` until the 150 locked cards are reviewed. Never describe generated answers as human-authored professor answers; the quote is human lecture text, while the answer is model-generated.
- Fail closed if the corpus is missing, stale, quarantined, or the manifest differs. Offer `uv run train stanford import --json`, `build`, and `check` as the recovery path.

### Other model options

Build offers from compatible entries in `catalog.profiles()` rather than a second hard-coded model list:

- **Trainable candidates:** existing Qwen3 1.7B, Liquid LFM2.5, Llama 3.2, Qwen3 0.6B, Mistral, NVIDIA Nemotron, and NVIDIA Orchestrator profiles, subject to per-model tokenizer, memory, template, and worker checks.
- Preserve existing Qwen, Liquid, and Llama lecture-advisor preset IDs and receipts.
- Add only validated new model/tier presets; show incompatible or unverified options as unavailable with a concrete reason rather than allowing a paid launch.
- Llama remains gated and requires accepted model terms.
- **Inkling and Ergo:** show as evaluation-only. Provide baseline/import-predictions paths using the existing guided evaluation flow; do not claim trainable LoRA adapters.
- Compare models on the same lecture splits and report absolute score, gain, cost, and safety by model. A larger gain on a weaker base must not automatically rank first.

### Grounded evaluation and safety

Reuse the `grounded` metric in `src/model_training/eval/task_graders.py`:

- Require exactly `answer`, `quote`, and `citation`.
- Require required terms in the answer.
- Require citation to equal the supplied course/lecture.
- Require a nonempty quote to be a verbatim excerpt substring; `not_covered` requires an empty quote.

Add lecture-specific reporting for answer/quote/citation validity, false-premise correction, `not_covered` behavior, false-attribution regressions, quote exactness, required-term coverage, lecture-grouped intervals, AI-drafted status, and CC BY-NC-SA 4.0 notices. Present the result as a lecture-grounded advisor, not a “Stanford professor.”

## Phase 5: Integrate Ergo as an evaluation-only frontier option

Use [Amazon-FMR/Ergo](https://huggingface.co/Amazon-FMR/Ergo) as the initial model card and `Amazon-FMR/Ergo-bf16` as the full-precision reference. Ergo is a 1.1T-parameter MoE; the published MXFP4 checkpoint is about 626 GB and BF16 about 2.22 TB. It does not fit the current single-job LoRA worker or local verification assumptions.

### Scope in v1.3.1

- Add `ergo` to the model catalog with `capability: evaluate`, repo, revision, license link, context limit, provider metadata, and explicit `training_available: false` reason.
- Offer Ergo for **`sdk`** and **`lecture-advisor`** in CLI and UI.
- Support two evaluation paths:
  1. **Bring your own predictions:** export the task’s evaluation pack, run Ergo through a user-selected provider or local deployment, then import baseline/candidate prediction JSON for deterministic grading.
  2. **Optional provider adapter:** add a narrowly scoped inference-provider interface only after credentials, pricing, data-sharing, and model revision can be represented safely. Never send private lecture/business data to a third party without a separate explicit disclosure and confirmation.
- Keep the existing paid training quote flow disabled for Ergo. Show “Evaluation only” instead of Quick/Pilot training controls.
- Use Ergo as a **prompted frontier comparator**, not as proof that fine-tuning is unnecessary and not as a teacher unless its outputs pass the same review, provenance, and locked-data isolation rules.
- For `sdk`, compare functional success, invalid-input regressions, latency, and cost against trainable adapters.
- For `lecture-advisor`, compare grounded exactness, citation validity, false-premise handling, `not_covered`, latency, and cost against Mistral and other trainable adapters.
- Record provider, endpoint, model revision, decoding settings, timestamp, and supplied-prediction provenance. Supplied predictions remain unverified unless generated through a reproducible, digest-pinned evaluation job.
- Do not add Ergo to local `verify` until a compatible deployment and resource preflight exist. Local verification must not attempt to download the full weights.

### Future training gate

Only add `train` capability after a separate approved design proves a compatible distributed/parameter-efficient method, hardware budget, checkpoint format, worker image, export path, and local/remote evaluation strategy. Do not silently substitute the BF16 checkpoint or a smaller unrelated model.

## Phase 6: Carry the experience across CLI, UI, API, and agents

### Shared contract and CLI parity

- Add one capability/catalog response used by all surfaces. It must describe tasks, models, tiers, `train`/`evaluate`/`import` capabilities, estimates, license, and unavailable reasons.
- Add API endpoints for finetune task/model offers and external evaluation packs; keep CLI/UI/MCP behavior backed by the same service methods.
- Preserve existing `/api/v1/guided`, `/jobs`, and recipe endpoints for backward compatibility.
- **`uv run finetune`:** primary seven-job experience, including model selection, training offers, and Ergo evaluation.
- **`uv run train` / `train test`:** expose the same task/model catalog and capability badges; preserve existing preset IDs and guided flows while adding the new jobs and evaluation-only routes.
- **`uv run specialize`:** continue to review exported adapters and local comparisons for trainable models; show imported Ergo evaluation evidence where meaningful, but never imply that an Ergo adapter exists.
- Keep JSON output and deep-link identifiers consistent across all three CLIs so a run or evaluation can move between terminal and browser without translation.

### Localhost UI/UX

Extend the existing mode navigation in `src/model_training/web/index.html` and `app.js` rather than creating a separate app:

- **Quick mode:** add a task-first “Workflows” experience for all seven jobs, then model selection. Keep the existing model-first flow as a compatible alternate view.
- **Stanford mode:** add lecture-advisor model selection, including Mistral training, the trained clause-adapter warm start, and Ergo evaluation, with grounded examples, license/review status, corpus readiness, and quote/citation previews.
- Show an **Initialize from** selector with `Mistral base` and `My clause-extraction adapter`; display the source adapter revision, parent run, and base revision before quote approval.
- Add a corpus-readiness panel that explains missing/stale corpus, card review status, exact quote/citation coverage, and the `train stanford import/build/check` recovery commands.
- **Full studio:** add a “FineTune v1.3” collection/filter for the new jobs and model capabilities, preserving current model/job deep links.
- Add a new **Evaluate** experience toggle for evaluation-only models (Ergo and Inkling): download pack, upload predictions, inspect paired results, and see provenance/limitations. No paid-training button.
- Add deep links such as `?mode=quick&task=lecture-advisor&model=mistral`, `?mode=stanford&task=lecture-advisor&model=ergo`, and `?mode=evaluate&task=sdk&model=ergo`.
- Show capability badges (`Train adapter`, `Evaluate only`, `Gated`, `External provider`) and keep unsupported actions disabled with an explanation.
- Reuse existing responsive styles and add browser-level coverage for keyboard navigation, 40-column/mobile layouts, focus, errors, and no-token browsing.

### Agent and MCP surfaces

- Extend `train recipes list` / MCP `list_recipes` filters with task and capability without breaking existing callers.
- Add a read-only `finetune_catalog` MCP tool and an `evaluate_external` tool matching the CLI/API contract.
- Keep paid `submit_job` behavior unchanged: plan ID, explicit paid approval, and idempotency key remain mandatory.
- Update `AGENTS.md`, README, and the portable skill with the seven-task and Ergo evaluation workflows.

## Phase 7: Verification and release gates

Extend `tests/finetune/test_launch.py` and add task/UI test modules:

- Offline browsing performs no token lookup or network access.
- Menu keys, task ordering, model choices, JSON schema, 40-column rendering, and long model names.
- Existing SQL/tools/clauses quotes, runs, receipts, verification, and `specialize` compatibility.
- Each new task’s happy path, declined paid launch, plan drift, wrong model/data, duplicate holdout exposure, missing predictions, and failed sandbox.
- Lecture-advisor on Mistral and at least one existing Qwen preset using the fake Hub; assert private repos, env-token authentication, correct model revision, and adapter destination.
- Warm-start from `will-olson/mt-clause-extract-461826afde` using a synthetic adapter fixture: verify base/adapter compatibility, immutable source revision, new private destination, parent lineage, and base-vs-source-vs-warm-start controls. Reject mismatched base, missing files, altered digests, or inaccessible private repos.
- Corpus readiness tests must reject missing/stale source hashes, card-manifest drift, quote offsets, correction overlap, locked-lecture leakage, and derived-row hash changes.
- Verify that the real lecture prompt/target pairs contain exact source excerpts, human quotes, and citations, and that the UI/CLI display AI-drafted status and CC BY-NC-SA 4.0 terms.
- Ergo appears for `sdk` and `lecture-advisor` with `evaluate` capability only; no training quote, paid submission, or local weight download is possible.
- External prediction import rejects missing/extra IDs, records provenance, and never presents supplied predictions as verified.
- Grounded quote/citation failures, false-premise cases, `not_covered` regressions, lecture-grouped intervals, and license messaging.
- Inkling and Ergo are never offered as trainable.
- UI deep links, mode toggles, capability badges, evaluation-only flow, and API/CLI/MCP parity.
- Gate decision compatibility, `stop_on_accept`, credential persistence/clearing, and safe retry versus uncertain submission.
- Perfect deterministic baselines suppress paid recommendations.
- Aggregate gains cannot hide critical/safety-group regressions.
- Schema checks, wheel build, worker compilation, tokenizer preflight, JS syntax, browser tests, and existing `codex/scripts/verify.sh --workers`.

No paid jobs or paid third-party inference are part of implementation or CI. Real-weight and paid validation require separate explicit approval with a fresh quote and idempotency key.

## Phase 8: Value measurement and rollout

Extend `src/model_training/cli/finetune/value.py` and history aggregation:

- Aggregate all attempts for a task/model/version, including failed jobs, labeling, verification, review, and external evaluation costs.
- Keep actual invoices separate from estimates and preserve unknown amounts.
- Measure labor savings, avoided error costs, serving costs, and total project investment without double counting.
- Require better expected business utility than the best applicable alternative before projecting value.
- Keep forecasts disabled until a qualifying, non-exploratory locked result.

Release in this order:

1. Shared correctness and recovery fixes.
2. Data-driven/model-aware CLI, evaluator boundary, and shared capability API.
3. Cross-experience shell: Quick task-first workflows, Stanford lecture-advisor, Full studio collection, and Evaluate mode.
4. Lecture-advisor on existing presets, the new Mistral path, and the validated clause-adapter warm start.
5. Ergo evaluation-only support for `sdk` and `lecture-advisor`.
6. Support.
7. Reconcile.
8. SDK training after its isolated functional evaluator is proven.

This delivers seven workflows and a frontier comparator without weakening the platform’s differentiator: private, cost-aware training whose claimed gains are reproducible, safety-checked, and tied to measurable workflow value.