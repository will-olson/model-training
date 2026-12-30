"""The generated samples below are passed to mocks, never executed."""

import json
import sys

import pytest

from model_training.eval import code_sandbox as sandbox


IMAGE = "python@sha256:" + "a" * 64
SPEC = sandbox.TestSpecification()
CODE = "raise RuntimeError('this code must never execute in tests')"


def test_fixed_runner_compiles_without_executing_generated_code():
    compile(sandbox._RUNNER, "<fixed-runner>", "exec")


def _result(**overrides):
    cases = {name: True for name in sandbox._CASES}
    cases.update(overrides)
    return json.dumps({"cases": cases}).encode()


@pytest.fixture
def runtime(monkeypatch):
    calls = []
    cleanup = []
    monkeypatch.setattr(sandbox.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(
        sandbox.subprocess, "run",
        lambda args, **kwargs: cleanup.append((args, kwargs)),
    )

    def invoke(args, payload, env, timeout):
        calls.append((args, payload, env.copy(), timeout))
        if args[1:3] == ["image", "inspect"]:
            return 0, b"null"
        return 0, _result()

    monkeypatch.setattr(sandbox, "_command", invoke)
    return calls, cleanup


def test_container_boundary_and_sanitized_environment(runtime, monkeypatch):
    calls, cleanup = runtime
    monkeypatch.setenv("HF_TOKEN", "should-not-be-passed")
    monkeypatch.setenv("DOCKER_HOST", "tcp://example.invalid:2375")
    monkeypatch.setenv("DOCKER_CONFIG", "/private/config")
    result = sandbox.evaluate_code(CODE, SPEC, image=IMAGE)
    assert result.passed
    assert len(calls) == 2
    inspect, run = calls
    assert inspect[0][1:] == [
        "image", "inspect", "--format", "{{json .Config.Volumes}}", IMAGE,
    ]
    command, payload, env, timeout = run
    assert json.loads(payload) == {"code": CODE}
    assert CODE not in command and CODE not in sandbox._RUNNER
    assert timeout == 10
    assert {
        "--rm", "--pull=never", "--no-healthcheck", "--network=none", "--user=65534:65534",
        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--pids-limit=32", "--memory=128m", "--memory-swap=128m", "--cpus=0.5",
        "--shm-size=8m", "--ipc=none", "--ulimit=nofile=64:64",
        "--ulimit=core=0:0", "--workdir=/",
    }.issubset(command)
    assert not any(arg.startswith(("--volume", "--mount", "--env", "--privileged")) for arg in command)
    assert command[command.index("--entrypoint=python3") + 2:] == [
        IMAGE, "-I", "-S", "-B", "-c", sandbox._RUNNER,
    ]
    assert set(env) == {"PATH", "HOME", "DOCKER_CONFIG"}
    assert env["DOCKER_CONFIG"] == env["HOME"]
    assert env["DOCKER_CONFIG"] != "/private/config"
    assert all("should-not-be-passed" not in value for value in env.values())
    assert cleanup[0][0][:3] == ["/usr/bin/docker", "rm", "--force"]
    assert cleanup[0][0][3] == command[command.index("--name") + 1]
    assert cleanup[0][1]["env"] == env
    assert cleanup[0][1]["timeout"] == 3


@pytest.mark.parametrize(
    "image",
    ["python:latest", "python@sha256:abc", "python@sha256:" + "A" * 64,
     "python@sha256:" + "a" * 64 + " extra", "-x@sha256:" + "a" * 64],
)
def test_invalid_image_fails_before_invocation(image, monkeypatch):
    monkeypatch.setattr(sandbox.shutil, "which", lambda name: pytest.fail("runtime contacted"))
    with pytest.raises(sandbox.SandboxError, match="digest-pinned"):
        sandbox.evaluate_code(CODE, SPEC, image=image)


def test_oversize_and_invalid_inputs_fail_closed(monkeypatch):
    monkeypatch.setattr(sandbox.shutil, "which", lambda name: pytest.fail("runtime contacted"))
    with pytest.raises(sandbox.SandboxError, match="size"):
        sandbox.evaluate_code("x" * (sandbox._MAX_CODE + 1), SPEC, image=IMAGE)
    with pytest.raises(sandbox.SandboxError, match="UTF-8"):
        sandbox.evaluate_code("\ud800", SPEC, image=IMAGE)
    with pytest.raises(sandbox.SandboxError, match="specification"):
        sandbox.evaluate_code(CODE, sandbox.TestSpecification("arbitrary"), image=IMAGE)
    for timeout in (0, 31, float("nan"), True):
        with pytest.raises(sandbox.SandboxError, match="Timeout"):
            sandbox.evaluate_code(CODE, SPEC, image=IMAGE, timeout_seconds=timeout)


def test_runtime_missing_fails_closed(monkeypatch):
    monkeypatch.setattr(sandbox.shutil, "which", lambda name: None)
    with pytest.raises(sandbox.SandboxError, match="not found"):
        sandbox.evaluate_code(CODE, SPEC, image=IMAGE)


@pytest.mark.parametrize("status,output", [(1, b"null"), (0, b'{"data":{}}'), (0, b"bad")])
def test_unavailable_or_volume_image_is_rejected(monkeypatch, status, output):
    monkeypatch.setattr(sandbox.shutil, "which", lambda name: "/usr/bin/docker")
    calls = []
    monkeypatch.setattr(
        sandbox, "_command",
        lambda *args: (calls.append(args) or (status, output)),
    )
    with pytest.raises(sandbox.SandboxError):
        sandbox.evaluate_code(CODE, SPEC, image=IMAGE)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "status,output",
    [(1, b""), (0, b"not-json"), (0, b'{"cases":{}}'),
     (0, b'{"cases":{},"extra":1}'),
     (0, _result(default=1))],
)
def test_container_failure_or_malformed_result_fails_closed(runtime, monkeypatch, status, output):
    calls, cleanup = runtime

    def invoke(args, payload, env, timeout):
        calls.append(args)
        return (0, b"{}") if args[1:3] == ["image", "inspect"] else (status, output)

    monkeypatch.setattr(sandbox, "_command", invoke)
    with pytest.raises(sandbox.SandboxError):
        sandbox.evaluate_code(CODE, SPEC, image=IMAGE)
    assert len(cleanup) == 1


def test_failed_case_is_reported(runtime, monkeypatch):
    def invoke(args, payload, env, timeout):
        if args[1:3] == ["image", "inspect"]:
            return 0, b"null"
        return 0, _result(pagination=False)

    monkeypatch.setattr(sandbox, "_command", invoke)
    result = sandbox.evaluate_code(CODE, SPEC, image=IMAGE)
    assert not result.passed
    assert not result.cases["pagination"]
    assert sum(result.cases.values()) == len(sandbox._CASES) - 1


def test_timeout_or_output_error_attempts_cleanup(runtime, monkeypatch):
    _, cleanup = runtime

    def invoke(args, payload, env, timeout):
        if args[1:3] == ["image", "inspect"]:
            return 0, b"null"
        raise sandbox.SandboxError("Container command timed out")

    monkeypatch.setattr(sandbox, "_command", invoke)
    with pytest.raises(sandbox.SandboxError, match="timed out"):
        sandbox.evaluate_code(CODE, SPEC, image=IMAGE)
    assert len(cleanup) == 1


def test_bounded_subprocess_transport_uses_only_trusted_scripts():
    # These are fixed test programs, not model-generated code.
    env = {"PATH": "/usr/bin:/bin"}
    status, output = sandbox._command(
        [sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
        b"test", env, 2,
    )
    assert status == 0 and output == b"test"
    with pytest.raises(sandbox.SandboxError, match="output exceeded"):
        sandbox._command(
            [sys.executable, "-c", "import sys; sys.stdout.write('x' * 20000)"],
            b"", env, 2,
        )
    with pytest.raises(sandbox.SandboxError, match="timed out"):
        sandbox._command(
            [sys.executable, "-c", "import time; time.sleep(2)"], b"", env, 0.1,
        )
