"""Keep optional model dependencies and raw prompts out of the CLI process arguments."""

import json
import os
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from model_training.backends.workers.bundler import bundle_worker
from model_training.core.config import TRAIN_REQUIREMENTS
from model_training.eval import canonical, digest

from .challenge import CONTROLS, score, select_control, selection_rows


def preflight(folder):
    config = json.loads((folder / "report.json").read_text())
    if config.get("method") != "lora":
        raise ValueError("Local replay supports LoRA exports only.")
    cache = Path(
        os.getenv("HF_HUB_CACHE")
        or os.path.join(os.getenv("HF_HOME", "~/.cache/huggingface"), "hub")
    ).expanduser()
    snapshot = (
        cache
        / ("models--" + config["model"].replace("/", "--"))
        / "snapshots"
        / config["revision"]
    )
    cached = any(snapshot.glob("*.safetensors"))
    while not cache.exists():
        cache = cache.parent
    free = shutil.disk_usage(cache).free / 2**30
    try:
        ram = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
        memory = f"{ram:.1f} GiB physical RAM"
    except (ValueError, OSError, AttributeError):
        memory = "RAM unknown"
    nvidia = shutil.which("nvidia-smi")
    device = "CPU FP32 likely"
    if nvidia:
        try:
            info = subprocess.run(
                [nvidia, "--query-gpu=name,memory.free", "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )
            device = "GPU detected · " + info.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            device = "GPU memory unknown"
    return (
        f"{device} · {memory} · {free:.1f} GiB free on cache volume · "
        f"cached weights {'detected' if cached else 'unconfirmed'}. "
        "Local replay may download dependencies and base weights. "
        "CUDA uses BF16. CPU FP32 can require over 32 GB for 8B. "
        "Check available memory before continuing. No hosted job."
    )


@contextmanager
def worker_session(folder, *, worker_python=None, token=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        code = bundle_worker(backend="peft", method="lora")
        (root / "training_worker.py").write_text(code)
        worker = root / "replay_worker.py"
        shutil.copyfile(Path(__file__).with_name(worker.name), worker)
        command = (
            [worker_python]
            if worker_python
            else [
                "uv",
                "run",
                "--no-project",
                "--python",
                "3.12",
                "--with-requirements",
                str(TRAIN_REQUIREMENTS),
                "python",
            ]
        )
        command.extend([str(worker), str(folder.resolve())])
        with subprocess.Popen(
            command,
            cwd=root,
            env={**os.environ, "HF_TOKEN": token} if token else None,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        ) as proc:

            def request(batch):
                proc.stdin.write(json.dumps(batch) + "\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    raise RuntimeError(
                        "Local inference failed. Check model access, dependencies and memory."
                    )
                response = json.loads(line)
                response["worker_sha256"] = digest(code.encode() + worker.read_bytes())
                return response

            try:
                yield request
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


@contextmanager
def session(folder, *, worker_python=None):
    with worker_session(folder, worker_python=worker_python) as request:

        def infer(prompts, control=False):
            if not control:
                return request({"base": prompts})
            rows = selection_rows()
            selection = request(
                {
                    "selection": {
                        name: {r["id"]: r["prompt"] + " " + suffix for r in rows}
                        for name, suffix in CONTROLS.items()
                    }
                }
            )
            choice = select_control(rows, selection["outputs"])
            suffix = CONTROLS[choice["selected"]]
            reply = request(
                {
                    "base": prompts,
                    "control": {k: p + " " + suffix for k, p in prompts.items()},
                }
            )
            reply["selection"] = choice
            return reply

        yield infer


def challenge_report(folder, rows, response):
    report = score(rows, response["outputs"], response["selection"]["selected"])
    config = json.loads((folder / "report.json").read_text())
    context = {
        k: response[k]
        for k in ("device", "dtype", "limit", "do_sample", "worker_sha256")
    }
    context.update(
        selection=response["selection"],
        model=config["model"],
        revision=config["revision"],
        artifacts=config["artifacts"],
        template=config.get("template", "task"),
        suite=report["suite_sha256"],
        control=report["control_sha256"],
    )
    report.update(schema_version=1, context=context)
    target = folder.parent / "challenges" / digest(canonical(context).encode())
    target.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=target, mode="w", delete=False) as tmp:
        json.dump(report, tmp, indent=2)
    path = Path(tmp.name).with_suffix(".json")
    os.replace(tmp.name, path)
    return report, path
