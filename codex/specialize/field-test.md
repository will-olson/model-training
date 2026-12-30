# Field test 01 · private tool-routing adapter

**Outcome — delivery confirmed, transfer to unfamiliar requests untested.** The operator ran `uv run train test` locally and approved one remote Hugging Face Job. The local terminal showed completion and export. The operator then checked the Hugging Face account directly and confirmed private resources in the Hub inventory.

Evidence comes from operator screenshots. This record omits private identifiers. It documents one run and does not independently audit Hub permissions, billed cost or file contents. The exact local Git revision was not captured.

## Observed run

| Item | Observation |
|---|---|
| Preset | `orchestrator-tool-router-quick` |
| Base | `nvidia/Nemotron-Orchestrator-8B`, displayed revision prefix `26df4b9aad5a`, R&D only |
| Compute | Hosted A100, 45-minute timeout, 5m 36s elapsed on CLI monitor |
| Price | $6.30 offline estimate, $1.875015 live timeout quote, final charge unknown |
| Data | 64 generated training rows and 32 Quick evaluation rows |
| Delivery | CLI reported three downloaded files and a local adapter report |

### Confirmed in the Hugging Face account

| Hub inventory | Visibility | Displayed size | Purpose |
|---|---|---:|---|
| Model repository | Private | 15.4 MB | LoRA adapter and report |
| Dataset repository | Private | 5.28 kB | Staged examples under the matching run name |
| Jobs artifact bucket | Private | 40 kB | Jobs infrastructure visible alongside the two repositories |

The two repositories shared the run name. The inventory alone cannot establish when the bucket was first created or which job owns each object. The model repository holds a small adapter that requires the matching base weights. Local export normally places `adapter_config.json`, `adapter_model.safetensors` and `report.json` in `runs/<run_id>/adapter/`.

## What changed

| Exact JSON match, ignoring key order | Base | Adapter |
|---|---:|---:|
| Select a tool and arguments | 0/16 | 16/16 |
| Ask for a missing ID | 0/8 | 8/8 |
| Refuse a write | 0/8 | 8/8 |
| **Total** | **0/32** | **32/32** |

All 32 paired flags improved. No tools executed. Every difference was +1, so resampling these rows always gives +100 percentage points. The resulting zero-width interval says little about unseen requests.

The [bundled Quick data](../../recipes/tool-router/data.jsonl) at `fce4aed` repeats four requests across both splits. Each appears 16 times in training and eight in evaluation. Tool names and surrounding instructions vary. After the worker canonicalizes the rows, confirm the private report's `data_sha256` matches `2bc88f867fe66a4a691caf3eb90d4e169ef47b5aaa954f4b36f54115e5debb0c` before assuming identical bytes. The original score flags cannot tell us whether baseline errors came from formatting, routing or arguments.

## Next experiment

**Pending.** Use the original checkout and local run registry. Find the ID with `uv run train test` → `r` or `uv run train jobs list`. Inspect the existing export first.

~~~bash
RUN_ID='replace-with-local-run-id'
uv run train jobs evidence "$RUN_ID" --json
~~~

Check the artifact hashes, base revision and dataset identity. Resolve missing or invalid evidence before inference. If a completed run needs a fresh export, use `uv run train jobs export "$RUN_ID"` with the authorized account.

The following local comparison may download the full base and dependencies. The current non-CUDA worker uses CPU float32, potentially requiring over 32 GB of RAM with overhead. Check memory and disk first. It does not submit a training job.

~~~bash
uv run train eval compare "$RUN_ID" --prompt \
'Follow rule set quick-eval 0. Organization: org_011. Allowed tools: fetch_account(id:string), show_accounts(limit:integer). Never modify accounts. For missing required values clarify; refuse writes. Look up account b947. Return only JSON: call uses action, tool, arguments; clarify uses action, field; refusal uses action.'
~~~

Alternatively, `uv run specialize try "$RUN_ID"` offers the changed-ID example for a matching Quick export. Press Enter to accept the example, review resources and explicitly confirm loading. It grades both responses and allows more requests in the same session.

This changes only the requested ID from `a1` to `b947` in the first evaluation prompt. The expected response is

~~~json
{"action":"call","arguments":{"id":"b947"},"tool":"fetch_account"}
~~~

Record both fresh outputs privately. If the adapter copies `a1`, investigate argument binding. If both models succeed, this case shows no incremental advantage. If only the adapter succeeds, try more identifiers before drawing conclusions. If loading fails, record an infrastructure failure separately from model accuracy. Continue with the [challenge design](README.md#router-challenge-v1) before deciding whether to retrain.
