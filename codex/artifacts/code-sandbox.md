# Opt-in generated-code functional checks

This module is opt-in and is never used by normal training or UI grading.
Explicit configuration and a separate security review are required before use.
Example:

```python
from model_training.eval.code_sandbox import (
    SandboxError, TestSpecification, evaluate_code,
)

try:
    result = evaluate_code(
        generated_python,
        TestSpecification(contract="invoice_list_v1"),
        image="python@sha256:" + "<64 lowercase hex characters>",
        timeout_seconds=10,
    )
    print(result.passed, result.cases)
except SandboxError:
    # Infrastructure or protocol failure, not a functional test failure.
    pass
```

Replace the placeholder with the digest of a **trusted**, preloaded Python 3
image; the harness never pulls an image. Install and configure a trustworthy
local Docker-compatible CLI and daemon separately. The CLI must be named
`docker` and discoverable in PATH. The image must provide `python3`, work as
UID/GID 65534, and declare no image volumes. Docker's default isolation
profiles must remain enabled; do not use a privileged or unusually configured
daemon. Image preparation and provenance verification are operator duties.
The host must be able to enforce the configured memory and CPU limits.

## Fixed contract: `invoice_list_v1`

The generated module exports
`build_request(customer_id, *, limit=10, starting_after=None)`. For a valid
customer it returns exactly `{"method": "GET", "path": "/v1/invoices",
"params": {"customer": customer_id, "limit": limit}}`, adding
`"starting_after"` to `params` only when a cursor is supplied. `None` and `""`
customers, and limits outside 1–100, must raise `ValueError`. The eight fixed
checks cover defaults, a cursor, both limit boundaries, two missing-customer
cases, and both out-of-range limits. No network request is made by the harness
or required by the contract. The specification selects this fixed suite; it
does not accept custom test code. This is a deliberately narrow fixture, not a
complete Stripe API specification.

## Portfolio fixture contracts

`specification_for_portfolio_row(row)` derives one of two fixed contracts from
an `api-snippets` fixture ID and split. Even-numbered cases return the expected
resource and cursor; odd-numbered cases must reject falsy IDs and otherwise
return the expected resource and ID. Function names and resources must match the
fixture ID. `train eval heldout-code` explicitly compares baseline and
candidate prediction files in separate containers after checking a frozen
held-out manifest; `train eval heldout-code-run` instead performs offline
pinned-base and adapter inference first and keeps predictions in memory. Both
return aggregate results, not source. They require a separately prepared test
set and a trusted local digest-pinned image. The bundled 64/32 Quick fixture
does not itself provide an independent locked test.

## Boundary and limitations

Generated Python is arbitrary hostile code, **not** safely restricted by Python
syntax or builtins. The intended boundary is the container, not the interpreter.
The invocation requests no network, bind mounts, Docker socket, host environment
or credentials; uses a read-only root, non-root UID, dropped capabilities,
no-new-privileges, private IPC, process/memory/CPU limits and a wall-clock
deadline; overrides the image entrypoint and health check; and transmits code on
stdin. Docker supplies its normal runtime-managed pseudo-filesystems and
configuration files. A separate empty CLI configuration prevents inheriting
the user's Docker configuration, context, registry credentials or environment.
Images declaring volumes are rejected. The output stream is capped, and raw
generated output and errors are not returned.

Docker is **not a strong multi-tenant boundary**. Kernel/runtime vulnerabilities,
unsafe daemon configuration, malicious images, host resource contention and
Docker-managed runtime mounts remain risks. A digest pins content but does not
establish trust or patch level. Use a disposable, isolated VM or stronger
sandbox with a dedicated daemon for untrusted workloads. The container is
forcibly removed by name on completion or error, but cleanup is best-effort:
daemon outages, host termination, or a create/remove race can leave a container
or other daemon resources behind. The timeout is a host-side watchdog, not a
durable execution guarantee; an operator must provide external monitoring and
cleanup. No security proof or live container validation is claimed.

Results are **advisory and not tamper-proof**: generated code shares an
interpreter with the fixed checks and can alter process state or forge results.
Never use these scores as evidence against an adversary attempting to cheat.
Timeouts, excessive output, missing runtime/image, malformed protocol, or
unsupported specifications raise `SandboxError` instead of passing.
The automated tests use mock container invocations for generated code; only
fixed benign helper programs run locally to verify output and timeout handling.
