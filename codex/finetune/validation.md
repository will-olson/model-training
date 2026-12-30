# FineTune 1.2 validation and handoff

Baseline commit `9d9fd58`. The [launcher](README.md) is independent of the original guided test and the adapter review CLI. Both continue to use the existing service and run registry. The original [Orchestrator field test](../specialize/field-test.md) establishes one historical hosted delivery only.

## Evidence for this release

| Check | Scope | Interpretation |
|---|---|---|
| CLI and fake Hub | [Workflow tests](../../tests/finetune/test_launch.py) cover three Quick and three Pilot pairings, quotes, consent, account checks, drift, lost responses, detach, cancellation, export recovery and recorded spend | Provider simulation. Perfect candidate answers in positive fixtures exercise the passing path only. |
| Architecture fixtures | [Domain smoke](../scripts/domain_smoke.py) used miniature random Llama and Mistral architectures for the featured presets | Worker update, save and evaluation wiring for a small sample. No result for licensed production weights. |
| Negative control | [FineTune smoke](../scripts/finetune_smoke.py) runs an unrelated miniature adapter through local model loading, selection and 200 locked cases per task for SQL and clauses | The zero-gain control must be rejected for both tasks. |
| Shortcut check | Always return an empty quote list | The shortcut gets 147 of 200 right. The launcher rejects it even against a weaker baseline. The scorer tracks missing-clause rows separately from present clauses. |
| Regression | [Verification script](../scripts/verify.sh), format and lint checks, installed entry point and terminal navigation | Recheck the wheel, schema files and both older CLIs after dependency updates. |

### Reproduction

From a checkout with uv and Node installed, run

~~~bash
bash codex/scripts/verify.sh
uv run --extra dev pytest -q tests/finetune
uv run finetune list --json
uv run finetune show sql
uv run finetune show clauses
~~~

For the optional offline model check, supply an isolated Python 3.12 interpreter with the [training requirements](../../requirements-train.txt) and the CPU build of Torch installed. The smoke script sets Hub offline mode and builds disposable random weights.

~~~bash
uv run python codex/scripts/finetune_smoke.py /path/to/training-venv/bin/python
~~~

## Next decision

1. Choose SQL and clauses independently. Check the selected revision's license, dataset terms and provider access. Obtain a current quote for each. Approve each expense separately. The ability to load the model locally is essential for a Pilot.
2. For each funded run keep the actual provider invoice, local verification cost, first-use gate result, group counts and failure analysis private. Record sanitized counts and limitations here only when available.
3. If the candidate does not clear the gate, stop scaling. Compare error types, prompt quality, example diversity and label quality before modifying training. Keep a new evaluation pack for subsequent decisions.
4. If it passes, run a separate business validation using representative unseen cases and operational baselines. Reconcile actual avoided work, serving costs and errors over the same volume. Do not infer savings from benchmark gains alone.

## Reference checks

The [implementation plan](../specialize/implementation.md) specifies the reference sequence. Confirm current [Jobs](https://huggingface.co/docs/huggingface_hub/en/guides/jobs), [pricing](https://huggingface.co/docs/hub/en/jobs-pricing) and [token](https://huggingface.co/docs/hub/en/security-tokens) requirements before paid use. The host and worker have different SDK constraints. The [provider](../../src/model_training/backends/hf_jobs.py) owns staging and live admission. The new CLI reuses [PEFT replay](../../src/model_training/cli/specialize/replay_worker.py), [selection](../../src/model_training/eval/task_selection.py) and [grouped evaluation](../../src/model_training/eval/task_locked.py). Changes to contracts or data require revalidation. Keep the original checkout and pinned definitions for later review.
