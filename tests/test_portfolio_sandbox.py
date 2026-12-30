import json
import subprocess
import sys

import pytest

from model_training.eval import code_sandbox


@pytest.mark.parametrize(
    ("row_id", "contract", "function", "resource", "names"),
    [
        ("api-snippets-eval-000", "portfolio_cursor_v1", "build_e000", "eval_000",
         ("cursor", "cursor_none", "cursor_number")),
        ("api-snippets-eval-001", "portfolio_guard_v1", "build_e001", "eval_001",
         ("valid", "missing_none", "missing_empty", "missing_zero")),
    ],
)
def test_fixture_uses_matching_container_contract(monkeypatch, row_id, contract, function, resource, names):
    row = {"id": row_id, "split": "eval"}
    spec = code_sandbox.specification_for_portfolio_row(row)
    assert (spec.contract, spec.function, spec.resource) == (contract, function, resource)
    calls = []
    monkeypatch.setattr(code_sandbox.shutil, "which", lambda _: "/usr/bin/docker")
    monkeypatch.setattr(code_sandbox.subprocess, "run", lambda *args, **kwargs: None)

    def command(args, payload, env, timeout):
        if args[1:3] == ["image", "inspect"]:
            return 0, b"null"
        calls.append(json.loads(payload))
        return 0, json.dumps({"cases": dict.fromkeys(names, True)}).encode()

    monkeypatch.setattr(code_sandbox, "_command", command)
    result = code_sandbox.evaluate_code("not executed", spec, image="python@sha256:" + "a" * 64)
    assert result.passed
    assert calls == [{"code": "not executed", "contract": contract, "function": function,
                      "resource": resource, "case_names": list(names)}]


def test_untrusted_or_mismatched_specifications_are_rejected(monkeypatch):
    monkeypatch.setattr(code_sandbox.shutil, "which", lambda _: pytest.fail("runtime contacted"))
    with pytest.raises(code_sandbox.SandboxError, match="row"):
        code_sandbox.specification_for_portfolio_row({"id": "api-snippets-eval-001", "split": "train"})
    spec = code_sandbox.TestSpecification("portfolio_guard_v1", "build_e001", "eval_002")
    with pytest.raises(code_sandbox.SandboxError, match="specification"):
        code_sandbox.evaluate_code("not executed", spec, image="python@sha256:" + "a" * 64)


@pytest.mark.parametrize(
    ("code", "contract", "function", "resource", "expected"),
    [
        ("def build_e000(cursor):\n return {'resource':'eval_000','cursor':cursor}",
         "portfolio_cursor_v1", "build_e000", "eval_000", True),
        ("def build_e000(cursor):\n return {'resource':'wrong','cursor':cursor}",
         "portfolio_cursor_v1", "build_e000", "eval_000", False),
        ("def build_e001(item_id):\n if not item_id: raise ValueError()\n return {'resource':'eval_001','id':item_id}",
         "portfolio_guard_v1", "build_e001", "eval_001", True),
        ("def build_e001(item_id):\n return {'resource':'eval_001','id':item_id}",
         "portfolio_guard_v1", "build_e001", "eval_001", False),
    ],
)
def test_fixed_runner_with_handwritten_trusted_examples(code, contract, function, resource, expected):
    # Only these fixed, human-authored test strings run here; model output never does.
    cases = code_sandbox._PORTFOLIO_CASES[contract]
    process = subprocess.run(
        [sys.executable, "-I", "-S", "-c", code_sandbox._RUNNER],
        input=json.dumps({"code": code, "contract": contract, "function": function,
                          "resource": resource, "case_names": cases}),
        text=True, capture_output=True, check=True, timeout=5,
    )
    result = json.loads(process.stdout)["cases"]
    assert set(result) == set(cases)
    assert all(result.values()) is expected
