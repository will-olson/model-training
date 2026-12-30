"""Cloud admission, private data staging and durable job receipts."""

from decimal import Decimal
from pathlib import Path
import json, os, tempfile, secrets
from huggingface_hub import HfApi, Volume
from .evaluation import digest, canonical

ROOT = Path(__file__).resolve().parents[1]


def quote(api, flavor, minutes, budget):
    hw = next((h for h in api.list_jobs_hardware() if h.name == flavor), None)
    if hw is None or hw.unit_label != "minute":
        raise ValueError("Missing per-minute hardware rate")
    cost = Decimal(str(hw.unit_cost_usd)) * minutes
    if not cost.is_finite() or cost <= 0:
        raise ValueError("Unknown rate")
    if not budget.is_finite() or cost > budget:
        raise ValueError(f"Timeout estimate USD {cost:.4f} exceeds admission budget")
    return str(cost)


def bundle(method="lora"):
    deps = (ROOT / "requirements-train.txt").read_text().splitlines()
    if method == "qlora":
        deps.append("bitsandbytes==0.48.2")
    code = (ROOT / "practicum/worker.py").read_text()
    code = code.replace(
        "if __package__:\n    from .evaluation import *",
        (ROOT / "practicum/evaluation.py").read_text(),
    )
    return (
        '# /// script\n# requires-python = ">=3.10,<3.13"\n# dependencies = '
        + json.dumps(deps)
        + "\n# ///\n"
        + code
    )


def submit(api, p, rows, settings, *, minutes, budget, folder):
    if p["key"] == "inkling":
        raise ValueError("External evaluation only")
    estimate = quote(api, p["flavor"], minutes, budget)
    owner = api.whoami()["name"]
    revision = api.model_info(p["repo"]).sha
    if not revision:
        raise ValueError("Missing model revision")
    api.auth_check(p["repo"], repo_type="model")
    name = "practicum-" + p["key"] + "-" + secrets.token_hex(5)
    output = owner + "/" + name
    encoded = ("\n".join(map(canonical, rows)) + "\n").encode()
    code = bundle(settings.get("method", "lora"))
    cfg = dict(
        settings,
        model=p["repo"],
        revision=revision,
        output=output,
        data_sha256=digest(encoded),
        worker_sha256=digest(code.encode()),
        flavor=p["flavor"],
    )
    path = Path(folder) / name
    path.mkdir(parents=True)
    receipt = path / "receipt.json"

    def save(stage, **extra):
        tmp = receipt.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                dict(
                    config=cfg,
                    stage=stage,
                    timeout_minutes=minutes,
                    admission_usd=str(budget),
                    estimated_max_compute_usd=estimate,
                    **extra,
                ),
                indent=2,
            )
        )
        tmp.replace(receipt)

    print("Receipt", receipt, flush=True)
    save("staging")
    for kind in ("dataset", "model"):
        api.create_repo(output, repo_type=kind, private=True, exist_ok=False)
        if not api.repo_info(output, repo_type=kind).private:
            raise RuntimeError("Expected private repositories")
    cfg["data_revision"] = api.upload_file(
        path_or_fileobj=encoded, path_in_repo="data.jsonl", repo_id=output, repo_type="dataset"
    ).oid
    volume = Volume(
        type="dataset",
        source=output,
        revision=cfg["data_revision"],
        mount_path="/mnt/training",
        read_only=True,
    )
    with tempfile.TemporaryDirectory() as d:
        script = Path(d) / "train.py"
        script.write_text(code)
        save("submitting")
        job = api.run_uv_job(
            str(script),
            python="3.12",
            flavor=p["flavor"],
            attempts=1,
            timeout=f"{minutes}m",
            env={"AP_CONFIG": canonical(cfg)},
            secrets={"HF_TOKEN": os.environ["HF_TOKEN"]},
            volumes=[volume],
        )
    save("submitted", job_id=job.id)
    print(job.url)
    print("https://huggingface.co/" + output)
    print("uv run lab.py status", receipt)
    print("uv run lab.py export", receipt)


def follow(api, receipt, action):
    data = json.loads(receipt.read_text())
    if not data.get("job_id"):
        raise ValueError("No recorded job. Inspect HF Jobs before retrying.")
    job = api.inspect_job(job_id=data["job_id"])
    print(job.url, job.status.stage)
    if action == "export":
        if job.status.stage != "COMPLETED":
            raise ValueError("Wait for successful completion")
        out = receipt.parent / "adapter"
        if out.exists():
            raise ValueError("Destination already exists")
        with tempfile.TemporaryDirectory(dir=receipt.parent) as d:
            files = ["report.json", "adapter_model.safetensors", "adapter_config.json"]
            api.snapshot_download(data["config"]["output"], local_dir=d, allow_patterns=files)
            if any(not (Path(d) / f).is_file() for f in files):
                raise ValueError("Incomplete export")
            report = json.loads((Path(d) / "report.json").read_text())
            if any(report.get(k) != v for k, v in data["config"].items()):
                raise ValueError("Mismatched report")
            Path(d).rename(out)
        print(out)
