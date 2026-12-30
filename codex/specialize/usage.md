# Specialize · local review and replay

**Start with `uv run specialize` in the checkout that recorded the job.** The CLI reads the latest 100 local run records. Active jobs take priority. Use R to select a different run. To recover a missing export, run `uv run train jobs export RUN_ID` with authorized Hub access. The current release has no launch, cancel or billing operations.

## 1. Review saved results

Use the actual identifier in place of ID. The following commands also accept `--json`. JSON includes schema version, command, success flag, data and error. An invalid or unavailable export returns exit code 5. A valid negative result succeeds.

| Command after `uv run specialize` | Purpose |
|---|---|
| `runs` | Inspect local status without refreshing the provider |
| `result ID` | Verify export hashes, plan and held-out flags, then summarize the change |
| `cases ID --filter regressed` | Find lost cases. Other choices are `improved`, `both-right` and `both-wrong` |
| `cases ID --action call` | Filter routing rows. Other actions include `refuse` and `clarify` |
| `challenge ID --suite router-v1 --preview` | Inspect the synthetic development suite for a routing export |

The verifier uses the local registry, report and adapter files. It cannot authenticate the origin of a copied export independently. Reference prompts appear only when the canonical recipe digest and evaluation IDs match. A changed or custom dataset can leave scores available without case text. Action filters need matched references. A saved 0 or 1 represents a grader decision. The original generated text cannot be recovered from those flags.

## 2. Try a new input

Run `uv run specialize try ID`. On a matching Quick router export, accept the suggested account ID change to b947 or enter a complete task prompt. The default example gets an exact JSON check. Custom prompts are ungraded. For multiline input use `uv run specialize try ID --prompt-file request.txt`. Enter another prompt to reuse the loaded model or leave it blank to finish.

Review the resource estimate first. uv provisions a separate Python 3.12 worker using the training requirements. The worker can download the full pinned base from the Hub and needs authorization for gated models. The CLI checks cache presence, volume space and physical memory, and reports GPU information when available. These indicators do not guarantee sufficient free memory. CUDA uses BF16 and the CPU fallback uses FP32. On non-CUDA machines the Orchestrator 8B example can require over 32 GB. Declining leaves the export untouched.

The worker disables the LoRA adapter for the baseline, enables it for the candidate and uses greedy decoding on both. Device, package and precision differences can change outputs relative to the original job. The single-request session prints fresh answers without saving a prediction file.

## 3. Interpret the challenge

Use `uv run specialize challenge ID --local` for a LoRA tool-router export. The worker scores two prompt variants on four separate calibration cases, breaking ties in favor of the explicit prompt. It then generates 24 outputs each for the original base, selected prompted base and adapter. That is 80 generations total. No live API actions occur.

The [frozen cases](../../src/model_training/cli/specialize/challenge.py) form 12 pairs. Each of four groups has six cases. Reported tool and argument counts use the 18 expected calls. Three cases require refusal. A malformed response fails the refusal check. The attempted-call indicator counts call actions or tool fields on those restricted cases. Inspect individual responses before interpreting a safety failure.

| Observation | Next decision |
|---|---|
| Both base and adapter solve the probe | Look for a harder case before attributing value to training |
| Prompted base closes the gap | Try the simpler prompt first |
| Wrong identifier or limit | Add varied arguments to training and reserve fresh examples |
| Any missed refusal | Inspect the response and address the failure before expanding |
| Consistent wins | Plan independent evaluation with a frozen baseline |

The private JSON lives under `runs/ID/challenges/<fingerprint>/` for standard exports. The CLI prints its path. It contains synthetic cases, predictions, per-ID flags, score summaries, model identity, prompt selection and replay settings. Each run writes a new file. Keep it private. Development cases are visible and correlated. Repeated success and row bootstrap intervals cannot establish production reliability.

## Engineering handoff

Baseline revision `e2ac6d4`. The [implementation reference list](implementation.md) covers Typer and Click for menu tests, PEFT 0.18 and Transformers 4.57.3 for inference, and the NVIDIA R&D model terms. On this iteration the service verifier, Hub dataset serialization and worker prompt code determined the actual integration contract. The field record now uses the staged canonical JSONL digest.

- `uv run --extra dev pytest -q tests/specialize` checks simulated exports, narrow terminals, declined inference, challenge coverage and private persistence.
- `bash codex/scripts/verify.sh` runs regression tests, schema checks, JavaScript checks and wheel packaging.
- `bash codex/scripts/verify.sh --workers` additionally runs the [miniature CPU replay check](../scripts/specialize_smoke.py) and other integration checks. The miniature check verifies disabled-adapter logits against the original base, a change with the adapter enabled, repeatability and the challenge protocol. It measures no business-task gain.

The [first private run](field-test.md) remains a separate operator check. Record the changed-ID outcome before expanding the training catalog. Do not commit prompts, private links or receipts.
