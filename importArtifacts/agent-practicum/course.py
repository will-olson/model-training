# /// script
# requires-python = ">=3.10"
# dependencies = ["huggingface_hub==2.8.0"]
# ///
"""Agent Practicum. The local launcher and remote controller share this file."""

import argparse, json, os, re, secrets, time, urllib.request
from pathlib import Path
from huggingface_hub import CommitOperationAdd, HfApi, Volume, hf_hub_download

UP = "huggingface/training-agents-course"
ROOT = Path(__file__).resolve().parent
FILES = ["LICENSE", "course.py"]
BASE = "Qwen/Qwen3-1.7B"
DATA = "Qwen/Qwen3.5-2B"


def plan(prefix, through=7):
    steps = []

    def add(u, name, gpu, limit, file="", args="", output="", mounts=()):
        if u <= through:
            steps.append(
                dict(
                    unit=u,
                    name=name,
                    flavor=gpu,
                    timeout=limit,
                    file=file,
                    args=args.split(),
                    output=output,
                    mounts=list(mounts),
                    state="waiting",
                )
            )

    add(0, "Check Jobs", "cpu-basic", "5m")
    add(1, "Measure baseline", "l4x1", "45m", "unit1/evaluate", f"--models {BASE} --num-samples 3")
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
            f"--models {BASE} /models/{key} --tokenizer {BASE} --num-samples 3",
            "",
            [key],
        )
    add(5, "Train full episodes", "a100-large", "6h", "unit5/train_grpo_data", "", "sync")
    add(
        5,
        "Evaluate episodes",
        "a100-large",
        "2h",
        "unit5/evaluate_data",
        f"--models base={DATA} sync=/models/sync --num-samples 8",
        "",
        ["sync"],
    )
    add(
        6,
        "Train asynchronously",
        "h200x2",
        "2h",
        "unit6/train_async_grpo_data",
        "--num-tasks 885",
        "async",
    )
    add(
        6,
        "Compare three agents",
        "a100-large",
        "3h",
        "unit5/evaluate_data",
        f"--models base={DATA} sync=/models/sync async=/models/async --num-samples 8",
        "",
        ["sync", "async"],
    )
    add(7, "Summarize public evaluation", "controller", "0")
    return steps


def revision(pin):
    if not pin:
        with urllib.request.urlopen(
            f"https://api.github.com/repos/{UP}/commits/main", timeout=30
        ) as f:
            pin = json.load(f)["sha"]
    if not re.fullmatch("[0-9a-f]{40}", pin):
        raise ValueError("Expected a full course commit SHA")
    return pin


def url(sha, file):
    return f"https://raw.githubusercontent.com/{UP}/{sha}/scripts/{file}.py"


def launch(api, doc, step):
    opts = dict(flavor=step["flavor"], timeout=step["timeout"], attempts=1)
    if step["unit"] == 0:
        return api.run_job(
            image="python:3.12", command=["python", "-c", "print('Jobs ready')"], **opts
        )
    args = step["args"].copy()
    if step["output"]:
        opts["secrets"] = {"HF_TOKEN": os.environ["HF_TOKEN"]}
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
    return api.run_uv_job(url(doc["sha"], step["file"]), script_args=args, **opts)


def metrics(lines):
    out = []
    for line in lines:
        for s in line.splitlines():
            if "[compare]" in s or "[eval] RESULT" in s:
                s = s[s.index("[compare]" if "[compare]" in s else "[eval] RESULT") :]
                out.append(re.sub(r"hf_[A-Za-z0-9]{12,}", "[redacted]", s[:280]))
    return out[-18:]


def report(lines):
    for s in lines:
        m = re.search(r"async - base:\s*([+\-.\d]+)\s*\[([+\-.\d]+),\s*([+\-.\d]+)\]", s)
        if m:
            gain, lo, hi = map(float, m.groups())
            return [
                f"Async vs base {gain * 100:+.2f} pp · 95% interval [{lo * 100:+.2f}, {hi * 100:+.2f}] pp",
                "Positive gain supported on public tasks."
                if lo > 0
                else "Positive gain unproven on public tasks.",
            ]
    return ["No paired async comparison parsed. Inspect the Unit 6 job logs."]


def drive(api, doc, save, pause=time.sleep):
    for step in doc["steps"]:
        if step["state"] == "done":
            continue
        if step["unit"] == 7:
            step["results"] = report(doc["steps"][-2].get("results", []))
            step["state"] = "done"
            save()
            continue
        if step["state"] == "waiting":
            step["state"] = "submitting"
            save()  # compare-and-swap before spending
            job = launch(api, doc, step)
            step.update(job=job.id, state="active")
            save()
        if step["state"] != "active":
            raise RuntimeError("Check Jobs before recovering a failed or ambiguous submission.")
        while True:
            state = api.inspect_job(job_id=step["job"]).status.stage
            if state in (
                "COMPLETED",
                "CANCELED",
                "ERROR",
                "DELETED",
                "FAILED",
                "CANCELLED",
                "TIMEOUT",
            ):
                break
            pause(45)
        if state != "COMPLETED":
            step.update(state="failed", reason=state)
            save()
            raise RuntimeError(state)
        if not step["output"] and step["unit"]:
            step["results"] = metrics(api.fetch_job_logs(job_id=step["job"]))
        step["state"] = "done"
        save()


def controller(api, repo):
    head = api.repo_info(repo, repo_type="space").sha
    doc = json.loads(
        Path(hf_hub_download(repo, "status.json", repo_type="space", revision=head)).read_text()
    )
    if doc["prefix"] != repo or not doc["steps"]:
        raise ValueError("Invalid checkpoint")
    if len(doc["steps"]) > 1:
        if not doc.get("sha"):
            raise ValueError("Missing revision")
        revision(doc["sha"])
    expected = plan(repo, doc["steps"][-1]["unit"])
    if len(doc["steps"]) != len(expected) or any(
        actual.get(k) != v
        for actual, ref in zip(doc["steps"], expected)
        for k, v in ref.items()
        if k != "state"
    ):
        raise ValueError("Checkpoint does not match this version of the runner")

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

    drive(api, doc, save)


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "action", choices=["plan", "publish", "run", "resume", "worker"], default="plan", nargs="?"
    )
    p.add_argument("--through", type=int, choices=range(8), default=7)
    p.add_argument("--name", help="Space slug, without username")
    p.add_argument("--sha")
    p.add_argument("--paid", action="store_true")
    a = p.parse_args()
    if a.action == "publish":
        p.error("Use lab.py publish --public")
    if a.action == "plan":
        for s in plan("you/lab", a.through):
            print(s["unit"], s["name"], s["flavor"], s["timeout"], s["file"], *s["args"])
        return
    if a.action in ("run", "resume") and not a.paid:
        p.error("Paid HF compute requires --paid")
    token = os.environ.get("HF_TOKEN")
    if not token:
        p.error("Set HF_TOKEN in your shell")
    api = HfApi(token=token)
    if a.action == "worker":
        return controller(api, os.environ["LAB_REPO"])
    user = api.whoami()["name"]
    public = a.action == "publish"
    if a.action == "resume" and not a.name:
        p.error("Specify --name")
    name = a.name or ("agent-practicum" if public else "practicum-" + secrets.token_hex(4))
    if not re.fullmatch("[a-z0-9][a-z0-9-]{1,40}[a-z0-9]", name):
        p.error("Invalid slug")
    repo = user + "/" + name
    if a.action != "resume":
        if not public:
            sha = revision(a.sha) if a.through else ""
            doc = dict(prefix=repo, sha=sha, steps=plan(repo, a.through))
            for file in sorted({s["file"] for s in doc["steps"] if s["file"]}):
                with urllib.request.urlopen(url(sha, file), timeout=30) as f:
                    if b"# /// script" not in f.read():
                        raise ValueError(file)
        api.create_repo(
            repo, repo_type="space", space_sdk="static", private=not public, exist_ok=False
        )
        ops = [CommitOperationAdd(path_in_repo=f, path_or_fileobj=str(ROOT / f)) for f in FILES] + [
            CommitOperationAdd(path_in_repo=dest, path_or_fileobj=str(ROOT / src))
            for src, dest in [("COURSE.md", "README.md"), ("course.html", "index.html")]
        ]
        if not public:
            ops.append(
                CommitOperationAdd(
                    path_in_repo="status.json", path_or_fileobj=json.dumps(doc).encode()
                )
            )
        api.create_commit(
            repo_id=repo, repo_type="space", operations=ops, commit_message="Initialize practicum"
        )
    print("https://huggingface.co/spaces/" + repo, flush=True)
    if not public:
        if not api.repo_info(repo, repo_type="space").private:
            p.error("Requires private Space")
        job = api.run_uv_job(
            str(Path(__file__).resolve()),
            script_args=["worker"],
            flavor="cpu-basic",
            timeout="23h",
            attempts=1,
            secrets={"HF_TOKEN": token},
            env={"LAB_REPO": repo},
        )
        print("Controller", job.url)


if __name__ == "__main__":
    main()
