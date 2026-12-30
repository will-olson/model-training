# Implementation log

Baseline 8098c4d. Verify worker execution, harden admission, separate catalog dimensions and add repeatable experiments.

## 0.4.0 · execution and admission

Replaced greedy package stripping with AST-scoped import removal. Smoke success now requires optimizer updates, finite loss, held-out evaluation and nonempty files. PEFT and TRL emit hashes for the adapter and its configuration. Export checks both downloaded and cached files.

Paid submission now requires a fresh live plan ID and a stable idempotency key. The plan covers the owner, model revision, canonical data digest, resolved settings, worker source and quote. SQLite serializes reservations. Provider labels support recovery after a lost response. Job status handling accepts real SDK enums. Course plans include child costs and protect the initial controller document with a pinned Space commit.

## 0.4.0 · composition and evaluation

Model profiles can be selected independently of recipe tasks. A small Qwen profile demonstrates the extension. Planning rejects unsupported TRL quantization and resolves DPO preferences independently of YAML order. Added local jobs, streaming profiles, pinned Hub file retrieval, optional Parquet input, continuous evaluation, plan reconstruction, comparison, sequential sweeps and minimum-sample gates. The UI exposes model selection, compatible strategies, course costs and exported evaluation summaries.

## Verification

See [verification.json](../artifacts/verification.json). The tests include generated worker execution, empty smoke results, concurrent claims, changed approvals, command round trips, SDK enum recovery, per-step course admission, cached export tampering and sweep resumption. Manual browser checks exercised the localhost application. No paid jobs were launched. See the [operating boundaries](../README.md#boundaries-and-follow-up) before deployment.
