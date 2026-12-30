"""Refactored multi-step Hugging Face Training Agents Course orchestrator."""

from __future__ import annotations

import json
import re
import secrets
import time
import urllib.request
from pathlib import Path
from typing import Any

from huggingface_hub import CommitOperationAdd, HfApi, Volume

from model_training.core.auth import redact_secrets
from model_training.core.models import RunRecord
from model_training.state import RunStore

UPSTREAM_REPO = "huggingface/training-agents-course"
BASE_MODEL = "Qwen/Qwen3-1.7B"
DATA_MODEL = "Qwen/Qwen3.5-2B"


def build_course_plan(prefix: str, through: int = 7) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []

    def add(u: int, name: str, gpu: str, limit: str, file: str = "", args: str = "", output: str = "", mounts: tuple[str, ...] = ()):
        if u <= through:
            steps.append(
                {
                    "unit": u,
                    "name": name,
                    "flavor": gpu,
                    "timeout": limit,
                    "file": file,
                    "args": args.split(),
                    "output": output,
                    "mounts": list(mounts),
                    "state": "waiting",
                }
            )

    add(0, "Check Jobs", "cpu-basic", "5m")
    add(1, "Measure baseline", "l4x1", "45m", "unit1/evaluate", f"--models {BASE_MODEL} --num-samples 3")
    add(
        2,
        "Collect passing traces",
        "h200",
        "1h",
        "unit2/generate_traces",
        "--teacher Qwen/Qwen3-32B --samples-per-problem 4",
        "traces",
    )
    for u, key, script in [
        (2, "sft", "train_sft"),
        (3, "distill", "train_distill"),
        (4, "grpo", "train_grpo"),
    ]:
        add(
            u,
            "Train " + key,
            "a100-large",
            "90m" if u == 4 else "1h",
            f"unit{u}/{script}",
            f"--dataset {prefix}-traces" if u == 2 else "",
            key,
        )
        add(
            u,
            "Evaluate " + key,
            "l4x1",
            "1h",
            "unit1/evaluate",
            f"--models {BASE_MODEL} /models/{key} --tokenizer {BASE_MODEL} --num-samples 3",
            "",
            (key,),
        )
    add(5, "Train full episodes", "a100-large", "6h", "unit5/train_grpo_data", "", "sync")
    add(
        5,
        "Evaluate episodes",
        "a100-large",
        "2h",
        "unit5/evaluate_data",
        f"--models base={DATA_MODEL} sync=/models/sync --num-samples 8",
        "",
        ("sync",),
    )
    add(6, "Train asynchronously", "h200x2", "2h", "unit6/train_async_grpo_data", "--num-tasks 885", "async")
    add(
        6,
        "Compare three agents",
        "a100-large",
        "3h",
        "unit5/evaluate_data",
        f"--models base={DATA_MODEL} sync=/models/sync async=/models/async --num-samples 8",
        "",
        ("sync", "async"),
    )
    add(7, "Summarize public evaluation", "controller", "0")
    return steps


def resolve_course_revision(pin: str | None = None) -> str:
    if not pin:
        with urllib.request.urlopen(f"https://api.github.com/repos/{UPSTREAM_REPO}/commits/main", timeout=30) as resp:
            pin = json.load(resp)["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", pin):
        raise ValueError("Expected a full 40-character upstream course commit SHA")
    return pin


def script_url(sha: str, file_path: str) -> str:
    return f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{sha}/scripts/{file_path}.py"


def parse_metrics(lines: list[str]) -> list[str]:
    out: list[str] = []
    for line in lines:
        for seg in line.splitlines():
            if "[compare]" in seg or "[eval] RESULT" in seg:
                marker = "[compare]" if "[compare]" in seg else "[eval] RESULT"
                seg = seg[seg.index(marker) :]
                out.append(redact_secrets(seg[:280]))
    return out[-18:]


def summarize_report(lines: list[str]) -> list[str]:
    for seg in lines:
        m = re.search(r"async - base:\s*([+\-.\d]+)\s*\[([+\-.\d]+),\s*([+\-.\d]+)\]", seg)
        if m:
            gain, lo, hi = map(float, m.groups())
            return [
                f"Async vs base {gain * 100:+.2f} pp · 95% interval [{lo * 100:+.2f}, {hi * 100:+.2f}] pp",
                (
                    "Positive gain supported on public tasks."
                    if lo > 0
                    else "Positive gain unproven on public tasks."
                ),
            ]
    return ["No paired async comparison parsed. Inspect the Unit 6 job logs."]


def launch_course_step(api: HfApi, doc: dict[str, Any], step: dict[str, Any], token: str):
    opts: dict[str, Any] = {"flavor": step["flavor"], "timeout": step["timeout"], "attempts": 1}
    if step["unit"] == 0:
        return api.run_job(image="python:3.12", command=["python", "-c", "print('Jobs ready')"], **opts)
    args = step["args"].copy()
    if step["output"]:
        opts["secrets"] = {"HF_TOKEN": token}
        args += ["--push-to", doc["prefix"] + "-" + step["output"]]
    if step["mounts"]:
        opts["volumes"] = [
            Volume(
                type="model",
                source=doc["prefix"] + "-" + m,
                mount_path="/models/" + m,
                read_only=True,
            )
            for m in step["mounts"]
        ]
    return api.run_uv_job(script_url(doc["sha"], step["file"]), script_args=args, **opts)


def drive_course(api: HfApi, doc: dict[str, Any], save, token: str, pause=time.sleep) -> None:
    for step in doc["steps"]:
        if step["state"] == "done":
            continue
        if step["unit"] == 7:
            step["results"] = summarize_report(doc["steps"][-2].get("results", []))
            step["state"] = "done"
            save()
            continue
        if step["state"] == "waiting":
            step["state"] = "submitting"
            save()
            job = launch_course_step(api, doc, step, token)
            step.update(job=job.id, state="active")
            save()
        if step["state"] != "active":
            raise RuntimeError("Check HF Jobs before recovering a failed or ambiguous submission.")
        while True:
            state = api.inspect_job(job_id=step["job"]).status.stage
            state = getattr(state, "value", state)
            if state in ("COMPLETED", "CANCELED", "ERROR", "DELETED", "FAILED", "CANCELLED", "TIMEOUT"):
                break
            pause(45)
        if state != "COMPLETED":
            step.update(state="failed", reason=state)
            save()
            raise RuntimeError(state)
        if not step["output"] and step["unit"]:
            step["results"] = parse_metrics(list(api.fetch_job_logs(job_id=step["job"])))
        step["state"] = "done"
        save()


def submit_course_pipeline(
    api: HfApi,
    token: str,
    store: RunStore,
    *,
    through: int = 2,
    slug: str | None = None,
    sha: str | None = None,
    preset_id: str | None = None,
    plan,
    idempotency_key: str | None = None,
) -> RunRecord:
    if not plan.quote.live or not plan.quote.within_budget:
        raise ValueError("Course requires an admitted live plan")
    user = api.whoami()["name"]
    name = slug or f"mt-course-{secrets.token_hex(4)}"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}[a-z0-9]", name):
        raise ValueError("Invalid Space slug (lowercase alphanumeric and hyphens, 3-42 chars)")
    repo = f"{user}/{name}"
    resolved_sha = resolve_course_revision(sha) if through else ""
    steps = build_course_plan(repo, through)
    for step, approved in zip(steps, plan.course_steps, strict=True):
        if step["unit"] != 7:
            step.update(minutes=approved["minutes"], max_usd=approved["max_usd"])
    doc = {"prefix": repo, "sha": resolved_sha, "steps": steps, "plan_id": plan.plan_id}

    for file_path in sorted({s["file"] for s in steps if s["file"]}):
        with urllib.request.urlopen(script_url(resolved_sha, file_path), timeout=30) as resp:
            if b"# /// script" not in resp.read():
                raise ValueError(f"Upstream script missing PEP 723 header: {file_path}")

    api.create_repo(repo, repo_type="space", space_sdk="static", private=True, exist_ok=False)
    if not api.repo_info(repo, repo_type="space").private:
        raise RuntimeError("Course runner requires a private Space")

    controller_script = _build_standalone_course_controller()
    ops = [
        CommitOperationAdd(path_in_repo="status.json", path_or_fileobj=json.dumps(doc, indent=2).encode("utf-8")),
        CommitOperationAdd(path_in_repo="controller.py", path_or_fileobj=controller_script.encode("utf-8")),
    ]
    initial = api.create_commit(repo_id=repo, repo_type="space", operations=ops, commit_message="Initialize course run")

    now = int(time.time())
    record = RunRecord(
        run_id=name,
        recipe="qwen",
        preset_id=preset_id,
        kind="course",
        model_repo=BASE_MODEL,
        method="course",
        backend="course",
        metric="python",
        flavor="cpu-basic",
        stage="submitting",
        output_repo=repo,
        output_url=f"https://huggingface.co/spaces/{repo}",
        space_url=f"https://huggingface.co/spaces/{repo}",
        timeout_minutes=1380,
        admission_usd=str(plan.budget_usd),
        estimated_max_compute_usd=str(plan.quote.estimated_max_usd),
        idempotency_key=idempotency_key,
        created_at=now,
        updated_at=now,
        config={"manifest": plan.manifest, "plan_id": plan.plan_id, "through": through, "sha": resolved_sha, "prefix": repo, "steps": len(steps)},
    )
    store.upsert(record)
    import tempfile

    with tempfile.TemporaryDirectory() as tmp_dir:
        ctrl = Path(tmp_dir) / "controller.py"
        ctrl.write_text(controller_script, encoding="utf-8")
        job = api.run_uv_job(
            str(ctrl),
            flavor="cpu-basic",
            labels={"plan": plan.plan_id, "run": name},
            timeout="23h",
            attempts=1,
            secrets={"HF_TOKEN": token},
            env={"LAB_REPO": repo, "LAB_HEAD": initial.oid},
        )

    record.stage = "submitted"
    record.job_id = job.id
    record.job_url = getattr(job, "url", None)
    return store.upsert(record)


def _build_standalone_course_controller() -> str:
    return '''# /// script
# requires-python = ">=3.10"
# dependencies = ["huggingface_hub>=1.0.0,<3.0.0"]
# ///
"""Remote course controller executed on HF Jobs (cpu-basic)."""
import json, os, re, time
from decimal import Decimal
from pathlib import Path
from huggingface_hub import HfApi, Volume, hf_hub_download

UP = "huggingface/training-agents-course"

def url(sha, file):
    return f"https://raw.githubusercontent.com/{UP}/{sha}/scripts/{file}.py"

def metrics(lines):
    out = []
    for line in lines:
        for s in str(line).splitlines():
            if "[compare]" in s or "[eval] RESULT" in s:
                s = s[s.index("[compare]" if "[compare]" in s else "[eval] RESULT"):]
                out.append(re.sub(r"hf_[A-Za-z0-9]{12,}", "[redacted]", s[:280]))
    return out[-18:]

def report(lines):
    for s in lines:
        m = re.search(r"async - base:\\s*([+\\-.\\d]+)\\s*\\[([+\\-.\\d]+),\\s*([+\\-.\\d]+)\\]", s)
        if m:
            gain, lo, hi = map(float, m.groups())
            return [
                f"Async vs base {gain * 100:+.2f} pp · 95% interval [{lo * 100:+.2f}, {hi * 100:+.2f}] pp",
                "Positive gain supported on public tasks." if lo > 0 else "Positive gain unproven on public tasks.",
            ]
    return ["No paired async comparison parsed. Inspect the Unit 6 job logs."]

def main():
    token = os.environ["HF_TOKEN"]
    repo = os.environ["LAB_REPO"]
    api = HfApi(token=token)
    head = os.environ["LAB_HEAD"]
    doc = json.loads(Path(hf_hub_download(repo, "status.json", repo_type="space", revision=head)).read_text())

    def save():
        nonlocal head
        doc["updated"] = int(time.time())
        head = api.upload_file(
            repo_id=repo,
            repo_type="space",
            path_in_repo="status.json",
            path_or_fileobj=json.dumps(doc, indent=2).encode(),
            parent_commit=head,
        ).oid

    for step in doc["steps"]:
        if step["state"] == "done":
            continue
        if step["unit"] == 7:
            step["results"] = report(doc["steps"][-2].get("results", []))
            step["state"] = "done"
            save()
            continue
        if step["state"] == "waiting":
            hw = next(h for h in api.list_jobs_hardware() if h.name == step["flavor"])
            cost = Decimal(str(hw.unit_cost_usd)) * step["minutes"]
            if hw.unit_label != "minute" or not cost.is_finite() or not 0 < cost <= Decimal(step["max_usd"]):
                raise RuntimeError("Child price outside approved budget")
            step["state"] = "submitting"
            save()
            opts = dict(flavor=step["flavor"], timeout=step["timeout"], attempts=1)
            if step["unit"] == 0:
                job = api.run_job(image="python:3.12", command=["python", "-c", "print('Jobs ready')"], **opts)
            else:
                args = step["args"].copy()
                if step["output"]:
                    opts["secrets"] = {"HF_TOKEN": token}
                    args += ["--push-to", doc["prefix"] + "-" + step["output"]]
                if step["mounts"]:
                    opts["volumes"] = [
                        Volume(type="model", source=doc["prefix"] + "-" + m, mount_path="/models/" + m, read_only=True)
                        for m in step["mounts"]
                    ]
                job = api.run_uv_job(url(doc["sha"], step["file"]), script_args=args, **opts)
            step.update(job=job.id, state="active")
            save()
        while True:
            state = api.inspect_job(job_id=step["job"]).status.stage
            state = getattr(state, "value", state)
            if state in ("COMPLETED", "CANCELED", "ERROR", "DELETED", "FAILED", "CANCELLED", "TIMEOUT"):
                break
            time.sleep(45)
        if state != "COMPLETED":
            step.update(state="failed", reason=state)
            save()
            raise RuntimeError(state)
        if not step["output"] and step["unit"]:
            step["results"] = metrics(api.fetch_job_logs(job_id=step["job"]))
        step["state"] = "done"
        save()

if __name__ == "__main__":
    main()
'''
