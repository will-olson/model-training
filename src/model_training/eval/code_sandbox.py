"""Opt-in, containerized functional checks for generated request builders.

See codex/artifacts/code-sandbox.md for the contract and security limitations.
This module is not connected to the normal evaluation pipeline.
"""

from __future__ import annotations

import json
import os
import re
import selectors
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from typing import Any


_IMAGE = re.compile(
    r"(?:[a-z0-9]+(?:[._-][a-z0-9]+)*(?::[0-9]+)?/)*"
    r"[a-z0-9]+(?:[._-][a-z0-9]+)*@sha256:[0-9a-f]{64}\Z"
)
_MAX_CODE = 32 * 1024
_MAX_OUTPUT = 16 * 1024
_CASES = (
    "default", "pagination", "limit_min", "limit_max",
    "missing_none", "missing_empty", "limit_low", "limit_high",
)
_PORTFOLIO_CASES = {
    "portfolio_cursor_v1": ("cursor", "cursor_none", "cursor_number"),
    "portfolio_guard_v1": ("valid", "missing_none", "missing_empty", "missing_zero"),
}

# Fixed program, never interpolated with generated code or caller-supplied tests.
_RUNNER = r'''
import contextlib
import json
import sys

class Discard:
    def write(self, text):
        return len(text)
    def flush(self):
        pass

payload = json.load(sys.stdin)
results = dict.fromkeys(payload.get("case_names", (
    "default", "pagination", "limit_min", "limit_max",
    "missing_none", "missing_empty", "limit_low", "limit_high",
)), False)
try:
    with contextlib.redirect_stdout(Discard()), contextlib.redirect_stderr(Discard()):
        namespace = {"__name__": "generated"}
        exec(compile(payload["code"], "<generated>", "exec"), namespace)
        build = namespace[payload.get("function", "build_request")]

        def same(actual, expected):
            if type(actual) is not type(expected):
                return False
            if type(expected) is dict:
                return (actual.keys() == expected.keys() and
                        all(same(actual[key], value) for key, value in expected.items()))
            return actual == expected

        def exact(name, args, kwargs, expected):
            try:
                results[name] = same(build(*args, **kwargs), expected)
            except BaseException:
                results[name] = False

        def invalid(name, args, kwargs):
            try:
                build(*args, **kwargs)
            except ValueError:
                results[name] = True
            except BaseException:
                results[name] = False
            else:
                results[name] = False

        def request(customer, limit, cursor=None):
            params = {"customer": customer, "limit": limit}
            if cursor is not None:
                params["starting_after"] = cursor
            return {"method": "GET", "path": "/v1/invoices", "params": params}

        contract = payload.get("contract", "invoice_list_v1")
        if contract == "portfolio_cursor_v1":
            resource = payload["resource"]
            exact("cursor", ("next_page",), {}, {"resource": resource, "cursor": "next_page"})
            exact("cursor_none", (None,), {}, {"resource": resource, "cursor": None})
            exact("cursor_number", (5,), {}, {"resource": resource, "cursor": 5})
        elif contract == "portfolio_guard_v1":
            resource = payload["resource"]
            exact("valid", ("item_1",), {}, {"resource": resource, "id": "item_1"})
            invalid("missing_none", (None,), {})
            invalid("missing_empty", ("",), {})
            invalid("missing_zero", (0,), {})
        else:
            exact("default", ("cus_alpha",), {}, request("cus_alpha", 10))
            exact("pagination", ("cus_beta",), {"limit": 25, "starting_after": "in_123"},
                  request("cus_beta", 25, "in_123"))
            exact("limit_min", ("cus_alpha",), {"limit": 1}, request("cus_alpha", 1))
            exact("limit_max", ("cus_alpha",), {"limit": 100}, request("cus_alpha", 100))
            invalid("missing_none", (None,), {})
            invalid("missing_empty", ("",), {})
            invalid("limit_low", ("cus_alpha",), {"limit": 0})
            invalid("limit_high", ("cus_alpha",), {"limit": 101})
except BaseException:
    pass
print(json.dumps({"cases": results}, separators=(",", ":")))
'''


class SandboxError(RuntimeError):
    """The sandbox could not produce a valid, complete test result."""


@dataclass(frozen=True)
class TestSpecification:
    """Select a built-in fixed contract; arbitrary Python tests are not accepted."""

    contract: str = "invoice_list_v1"
    function: str | None = None
    resource: str | None = None


@dataclass(frozen=True)
class SandboxResult:
    cases: dict[str, bool]

    @property
    def passed(self) -> bool:
        return all(self.cases.values())


def specification_for_portfolio_row(row: dict[str, Any]) -> TestSpecification:
    """Derive a fixed test contract from a trusted api-snippets fixture ID."""
    if not isinstance(row, dict) or not isinstance(row.get("id"), str):
        raise SandboxError("Invalid portfolio row")
    match = re.fullmatch(r"api-snippets-(train|eval)-([0-9]{3})", row["id"])
    if match and row.get("split") == match.group(1):
        split, index = match.groups()
        return TestSpecification(
            contract="portfolio_cursor_v1" if int(index) % 2 == 0 else "portfolio_guard_v1",
            function=f"build_{split[0]}{index}",
            resource=f"{split}_{index}",
        )
    prompt = row.get("prompt")
    if row.get("split") not in {"train", "eval"} or not isinstance(prompt, str):
        raise SandboxError("Invalid portfolio row")
    function = re.search(r"function named (fn_[0-9a-f]{8})", prompt)
    resource = re.search(r"resource name (res_[0-9a-f]{8})", prompt)
    if not function or not resource:
        raise SandboxError("Invalid portfolio row")
    contract = "portfolio_cursor_v1" if "argument named cursor" in prompt else (
        "portfolio_guard_v1" if "argument named item_id" in prompt else None
    )
    if contract is None:
        raise SandboxError("Invalid portfolio row")
    return TestSpecification(contract=contract, function=function.group(1), resource=resource.group(1))


def _command(
    args: list[str], payload: bytes, env: dict[str, str], timeout: float
) -> tuple[int, bytes]:
    """Stream pipes with a combined output cap and a wall-clock deadline."""
    deadline = time.monotonic() + timeout
    try:
        process = subprocess.Popen(
            args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=env, close_fds=True, start_new_session=True,
        )
    except OSError as exc:
        raise SandboxError("Container runtime could not be started") from exc

    output = bytearray()
    errors = bytearray()
    sent = 0
    try:
        with selectors.DefaultSelector() as selector:
            assert process.stdin and process.stdout and process.stderr
            for stream in (process.stdin, process.stdout, process.stderr):
                os.set_blocking(stream.fileno(), False)
            selector.register(process.stdout, selectors.EVENT_READ, output)
            selector.register(process.stderr, selectors.EVENT_READ, errors)
            if payload:
                selector.register(process.stdin, selectors.EVENT_WRITE)
            else:
                process.stdin.close()
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise SandboxError("Container command timed out")
                for key, _ in selector.select(remaining):
                    if key.fileobj is process.stdin:
                        try:
                            sent += os.write(process.stdin.fileno(), payload[sent:sent + 4096])
                        except BrokenPipeError:
                            sent = len(payload)
                        if sent == len(payload):
                            selector.unregister(process.stdin)
                            process.stdin.close()
                    else:
                        chunk = os.read(key.fd, 4096)
                        if not chunk:
                            selector.unregister(key.fileobj)
                            key.fileobj.close()
                        else:
                            key.data.extend(chunk)
                            if len(output) + len(errors) > _MAX_OUTPUT:
                                raise SandboxError("Container output exceeded limit")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SandboxError("Container command timed out")
            try:
                code = process.wait(timeout=remaining)
            except subprocess.TimeoutExpired as exc:
                raise SandboxError("Container command timed out") from exc
            return code, bytes(output)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream and not stream.closed:
                stream.close()


def evaluate_code(
    code: str,
    specification: TestSpecification,
    *,
    image: str,
    timeout_seconds: float = 10,
) -> SandboxResult:
    """Evaluate generated code in a configured local Docker-compatible runtime.

    The image must already exist locally and be a trusted, volume-free Python 3
    image identified by repository@sha256:<digest>. Errors fail closed.
    """
    if not isinstance(image, str) or not _IMAGE.fullmatch(image):
        raise SandboxError("A digest-pinned image reference is required")
    if not isinstance(specification, TestSpecification):
        raise SandboxError("Unsupported test specification")
    contract = specification.contract
    expected_cases = _CASES
    details: dict[str, Any] = {}
    if contract == "invoice_list_v1":
        if specification.function is not None or specification.resource is not None:
            raise SandboxError("Unsupported test specification")
    elif contract in _PORTFOLIO_CASES:
        if not isinstance(specification.function, str) or not isinstance(specification.resource, str):
            raise SandboxError("Unsupported test specification")
        function = re.fullmatch(r"build_([te])([0-9]{3})", specification.function)
        resource = re.fullmatch(r"(train|eval)_([0-9]{3})", specification.resource)
        modern_function = re.fullmatch(r"fn_([0-9a-f]{8})", specification.function)
        modern_resource = re.fullmatch(r"res_([0-9a-f]{8})", specification.resource)
        legacy_ok = (
            function and resource and function.group(1) == resource.group(1)[0]
            and function.group(2) == resource.group(2)
            and (int(function.group(2)) % 2 == 0) == (contract == "portfolio_cursor_v1")
        )
        modern_ok = modern_function and modern_resource and modern_function.group(1) == modern_resource.group(1)
        if not legacy_ok and not modern_ok:
            raise SandboxError("Unsupported test specification")
        expected_cases = _PORTFOLIO_CASES[contract]
        details = {
            "contract": contract, "function": specification.function,
            "resource": specification.resource, "case_names": expected_cases,
        }
    else:
        raise SandboxError("Unsupported test specification")
    if not isinstance(code, str):
        raise SandboxError("Generated code must be a string")
    try:
        code_bytes = code.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise SandboxError("Generated code must be valid UTF-8") from exc
    if len(code_bytes) > _MAX_CODE:
        raise SandboxError("Generated code exceeds size limit")
    if (
        isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float))
        or not 1 <= timeout_seconds <= 30
    ):
        raise SandboxError("Timeout must be between 1 and 30 seconds")

    docker = shutil.which("docker")
    if not docker:
        raise SandboxError("Docker-compatible runtime not found")
    name = "model-training-sandbox-" + uuid.uuid4().hex
    payload = json.dumps({"code": code, **details}, ensure_ascii=True).encode("ascii")
    with tempfile.TemporaryDirectory(prefix="model-training-docker-") as config:
        # Never pass the caller's environment, Docker config, or credentials.
        env = {"PATH": "/usr/bin:/bin", "HOME": config, "DOCKER_CONFIG": config}
        inspect = [docker, "image", "inspect", "--format", "{{json .Config.Volumes}}", image]
        status, output = _command(inspect, b"", env, float(timeout_seconds))
        try:
            volumes: Any = json.loads(output)
        except (ValueError, UnicodeDecodeError) as exc:
            raise SandboxError("Could not verify image volumes") from exc
        if status != 0 or volumes not in (None, {}):
            raise SandboxError("Image unavailable or declares volumes")
        command = [
            docker, "run", "--rm", "--name", name, "--pull=never", "--no-healthcheck",
            "--network=none", "--user=65534:65534", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--pids-limit=32", "--memory=128m", "--memory-swap=128m",
            "--cpus=0.5", "--shm-size=8m", "--ipc=none",
            "--ulimit=nofile=64:64", "--ulimit=core=0:0",
            "--workdir=/", "--entrypoint=python3", "-i",
            image, "-I", "-S", "-B", "-c", _RUNNER,
        ]
        try:
            status, output = _command(command, payload, env, float(timeout_seconds))
        finally:
            # A killed CLI does not necessarily stop its container. Cleanup is
            # best-effort; see the documentation for daemon failure caveats.
            try:
                subprocess.run(
                    [docker, "rm", "--force", name], env=env, stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError):
                pass
    if status != 0:
        raise SandboxError("Container failed")
    try:
        result = json.loads(output)
    except (ValueError, UnicodeDecodeError) as exc:
        raise SandboxError("Invalid container result") from exc
    if not isinstance(result, dict) or set(result) != {"cases"}:
        raise SandboxError("Invalid container result")
    cases = result["cases"]
    if (
        not isinstance(cases, dict) or set(cases) != set(expected_cases)
        or any(type(value) is not bool for value in cases.values())
    ):
        raise SandboxError("Incomplete or invalid test results")
    return SandboxResult(cases={name: cases[name] for name in expected_cases})
