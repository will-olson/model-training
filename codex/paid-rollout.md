# Paid training rollout

Use the recorded pilot to check grading. Use a separately approved, small paid job to check provider behavior. A simulated Hub and local CPU runs cannot establish cloud runtime, cost or GPU compatibility.

## First paid canary

1. Start with `uv run train demo`. Confirm that the recorded Qwen device-command test has 32 IDs, with 23 and 20 correct for seeds 42 and 43. Inspect the volume-down failures.
2. Use the bundled synthetic rows. Configure a dedicated fine-grained token outside chat. Run `uv run train quick --budget 3` to check live pricing. Check account billing controls independently. A successful quote does not prove repo creation or job submission permission.
3. If authorized, run `uv run train quick --budget 3 --paid` in a private terminal. Approve only after reviewing the live plan. The provider checks pricing and visibility again after staging. The same plan in this local registry uses the same retry key.
4. Confirm exactly one job in the Hub dashboard. Record queue time, training time, hardware, final billed cost and job status. Check that an unauthenticated visitor cannot access either repository. Keep private URLs and raw run data out of public issues.
5. After completion, run `uv run train jobs evidence RUN_ID --json`. Check hashes, 32 evaluation IDs, both model revisions, score changes and regressions. Load the exported adapter on the matching base with `uv run train eval compare RUN_ID --prompt "Return only one label (ON, OFF, UP, DOWN). Request: Turn off the kitchen speaker"`. A single prompt checks loading, not generalization.
6. Decide separately whether to fund a second run with `--seed 43`. Reconcile actual billing before scaling. Test cancellation on an explicitly approved canary and wait for the provider's terminal status.

## Recovery and cleanup

- A dropped connection after submission may leave the job running. Reconnect with the same account. Run `uv run train jobs list --sync --json` and compare the run and plan labels in the Hub dashboard. Resolve ambiguity before issuing a new key. Retry protection is local to the registry.
- If staging fails before submission, inspect both private repositories for partial uploads. Fix the cause. For an already reserved key, use `train jobs plan` and a fresh explicitly approved key only after confirming no provider job exists.
- If the provider completed but export failed, retry `uv run train jobs export RUN_ID`. Check account, visibility and hashes. Preserve suspect files for investigation. Never replace an integrity failure with a successful score.
- Rotate credentials and clean up Hub datasets, model repos and local exports according to retention needs. Deleting a checkout does not revoke a token or erase remote data.

## Before expanding beyond a single operator

| Risk | Evidence needed for release |
|---|---|
| Weak baseline or leakage | Compare against chat prompting and few-shot examples. Split by customer or template family, use an independent final test set and set a regression threshold per critical label before training. |
| Unmeasured model compatibility | Check licenses, real tokenizers and context limits including custom targets. Run a paid canary per model, GPU and backend. Record memory, failure rates, elapsed time and billed dollars by data size. |
| Duplicate spend across machines | Move reservations to shared transactional storage with reconciliation, quota accounting, alerts and a global stop control. Test lost responses and concurrent workers. |
| Artifact or data exposure | Use separate operator and worker credentials where supported, tenant isolation, signed provenance, private storage and retention enforcement. Local hashes detect drift but do not authenticate the publisher. |
| Bad deployment | Reload in a fresh inference environment, compare latency and costs, shadow representative traffic and retain the previous approved adapter for rollback. |

The loopback server is designed for one trusted operator. Do not expose it as a shared authenticated production service.
