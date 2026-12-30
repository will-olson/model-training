# /// script
# requires-python = ">=3.10"
# dependencies = ["huggingface_hub==2.8.0"]
# ///
"""Agent Practicum. Offline by default."""

import argparse, json, os, subprocess, sys, webbrowser
from pathlib import Path
from decimal import Decimal
from huggingface_hub import HfApi, CommitOperationAdd
from practicum.cloud import ROOT, submit, follow
from practicum.evaluation import load_rows

KEYS = ["qwen", "nemotron", "llama", "liquid", "inkling"]


def profile(key):
    return json.loads((ROOT / "kits" / key / "profile.json").read_text())


def main(args=None):
    argv = sys.argv[1:] if args is None else args
    if argv and argv[0] == "run" and "--model" in argv:
        argv = ["train"] + argv[1:]
    if argv and argv[0] in ("course", "run", "resume", "plan"):
        rest = argv[1:] if argv[0] == "course" else argv
        if "--all" in rest:
            rest = ["run", "--through", "7"] + [v for v in rest if v != "--all"]
        return subprocess.call([sys.executable, str(ROOT / "course.py"), *rest])
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        nargs="?",
        choices=[
            "explore",
            "launch",
            "models",
            "validate",
            "train",
            "status",
            "export",
            "publish",
            "smoke",
            "compare",
        ],
        default="explore",
    )
    p.add_argument("path", nargs="?", type=Path)
    p.add_argument("--model", choices=KEYS, default="qwen")
    p.add_argument("--dataset", type=Path)
    p.add_argument("--metric", choices=["exact", "python", "json", "crm"])
    p.add_argument("--method", choices=["lora", "dpo", "qlora"], default="lora")
    p.add_argument("--budget", type=Decimal, default=Decimal("5"))
    p.add_argument("--minutes", type=int, choices=range(5, 121), metavar="5..120", default=60)
    p.add_argument("--epochs", type=int, choices=range(1, 6), default=2)
    p.add_argument("--paid", action="store_true")
    p.add_argument("--public", action="store_true")
    p.add_argument("--prompt")
    a = p.parse_args(argv)
    if a.action in ("explore", "launch"):
        uri = (ROOT / "index.html").as_uri()
        print(uri)
        webbrowser.open(uri)
        return
    if a.action == "models":
        for k in KEYS:
            print(k, profile(k)["repo"], profile(k)["mode"])
        return
    if a.action in ("smoke", "compare"):
        if a.action == "compare" and (not a.prompt or not a.path):
            p.error("Pass an adapter folder and --prompt")
        extra = []
        if (
            a.action == "compare"
            and json.loads((a.path / "report.json").read_text()).get("method") == "qlora"
        ):
            extra = ["--with", "bitsandbytes==0.48.2"]
        return subprocess.call(
            [
                "uv",
                "run",
                *extra,
                "--no-project",
                "--python",
                "3.12",
                "--with-requirements",
                str(ROOT / "requirements-train.txt"),
                "python",
                "-m",
                "practicum.worker",
                a.action,
                str((a.path or Path("runs/smoke")).resolve()),
            ]
            + ([a.prompt] if a.action == "compare" else []),
            cwd=ROOT,
        )
    if a.action in ("train", "validate"):
        spec = profile(a.model)
        metric = a.metric or spec["metric"]
        rows = load_rows(a.dataset or ROOT / "kits" / a.model / "data.jsonl", metric)
        if a.method == "dpo" and any("rejected" not in r for r in rows if r["split"] == "train"):
            p.error(
                "DPO requires rejected in every training row. Try --dataset kits/nemotron/preferences.jsonl"
            )
        print(
            spec["repo"],
            spec["mode"],
            a.method,
            metric,
            {s: sum(r["split"] == s for r in rows) for s in ("train", "eval")},
        )
        if a.action == "validate":
            return
        if a.model == "inkling" or any("image" in r for r in rows):
            p.error("Vision requires an external runtime. Use score.py.")
        print(spec["flavor"], a.minutes, "minute timeout, USD admission threshold", a.budget)
        if not a.paid:
            print("Preview only. No data sent or compute requested.")
            return
    if not os.getenv("HF_TOKEN"):
        p.error("Set HF_TOKEN locally")
    api = HfApi(token=os.environ["HF_TOKEN"])
    if a.action in ("status", "export"):
        if not a.path:
            p.error("Pass receipt.json")
        return follow(api, a.path, a.action)
    if a.action == "publish":
        if not a.public:
            p.error("Public source publication requires --public")
        repo = api.whoami()["name"] + "/agent-practicum-v2"
        files = json.loads((ROOT / "public-files.json").read_text())
        ops = [CommitOperationAdd(path_in_repo=f, path_or_fileobj=str(ROOT / f)) for f in files]
        api.create_repo(repo, repo_type="space", space_sdk="static", private=False, exist_ok=False)
        api.create_commit(
            repo_id=repo,
            repo_type="space",
            operations=ops,
            commit_message="Publish Agent Practicum",
        )
        print("https://huggingface.co/spaces/" + repo)
        return
    submit(
        api,
        spec,
        rows,
        dict(metric=metric, epochs=a.epochs, method=a.method),
        minutes=a.minutes,
        budget=a.budget,
        folder="runs",
    )


if __name__ == "__main__":
    sys.exit(main())
