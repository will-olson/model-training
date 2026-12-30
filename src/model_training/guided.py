"""Curated presets for the compact launcher and portable external evaluation sets."""

from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import io
import json
import zipfile

import yaml
from pydantic import BaseModel
from model_training.backends.hf_jobs import export_origin, verify_adapter_files
from model_training.catalog import profiles
from model_training.eval import canonical, digest, evaluate, load_rows, paired


class Predictions(BaseModel):
    baseline: dict[str, str]
    candidate: dict[str, str]


def filtered_recipes(svc, *, trainable_only=False, model=None, workflow=None, size=None):
    """Return recipe copies containing only matching presets, without mutating the registry."""
    items = svc.list_recipes(trainable_only=trainable_only)
    if not any((model, workflow, size)):
        return items
    known_models = profiles(svc.registry) if model else {}
    matches = []
    for spec in items:
        if workflow and workflow.casefold() not in {spec.key.casefold(), spec.name.casefold()}:
            continue
        presets = []
        for preset in spec.presets:
            model_id = preset.model_id or spec.default_model or spec.key
            profile = known_models.get(model_id)
            if model and model.casefold() not in {
                model_id.casefold(), (profile.repo if profile else spec.repo).casefold()
            }:
                continue
            tier = getattr(preset, "tier", None)
            if size and (tier or "").casefold() != size.casefold():
                continue
            presets.append(preset)
        if presets:
            matches.append(spec.model_copy(update={"presets": presets}))
    return matches


def external_models(registry):
    path = registry.recipes_dir.parent / "catalog/external.yaml"
    return yaml.safe_load(path.read_text()) if path.exists() else []


def label_counts(registry, key, fingerprint, flags):
    """Only use public bundled targets when the full training and evaluation data match."""
    spec = registry.get(key)
    if spec.metric != "exact":
        return {}
    rows = load_rows(registry.dataset_path(key), spec.metric)
    if digest(("".join(canonical(row) + "\n" for row in rows)).encode()) != fingerprint:
        return {}
    groups = defaultdict(lambda: dict(n=0, before=0, after=0))
    for row in rows:
        if row["split"] == "eval":
            group = groups[row["target"]]
            before, after = flags[row["id"]]
            group["n"] += 1
            group["before"] += before
            group["after"] += after
    return dict(groups) if len(groups) <= 12 else {}


def replay(registry, key="intent"):
    """Recompute the published CPU pilot without authentication, downloads or inference."""
    pilot = json.loads((registry.recipe_dir(key) / "pilot.json").read_text())
    rows = load_rows(registry.dataset_path(key), pilot["metric"])
    expected = {row["id"] for row in rows if row["split"] == "eval"}
    if digest(("".join(canonical(row) + "\n" for row in rows)).encode()) != pilot["data_sha256"]:
        raise ValueError("The bundled dataset has changed since the pilot")
    for trial in pilot["runs"]:
        flags = trial["by_id"]
        if set(flags) != expected or any(len(v) != 2 or set(v) - {0, 1} for v in flags.values()):
            raise ValueError("Invalid pilot evaluation rows")
        scores = paired({k: v[0] for k, v in flags.items()}, {k: v[1] for k, v in flags.items()})
        if any(trial[k] != value for k, value in scores.items()):
            raise ValueError("Published pilot scores disagree with row flags")
        trial["labels"] = label_counts(registry, key, pilot["data_sha256"], flags)
    return dict(source="Recorded CPU pilot, recomputed from paired flags", **pilot)


def menu(svc, collection="general"):
    if collection not in ("general", "stanford"):
        raise ValueError("Unknown job collection")
    jobs = defaultdict(list)
    for task in svc.registry.list(trainable_only=True):
        if task.collection != collection:
            continue
        for preset in task.presets:
            if preset.kind != "adapter" or not preset.model_id or preset.tier == "pilot":
                continue
            estimate = svc.provider.quote(
                None, preset.flavor, preset.minutes, Decimal(str(preset.budget_usd))
            )
            try:
                samples = svc.registry.load_sample_rows(task.key, limit=10)
            except (FileNotFoundError, OSError):
                continue
            first = next((row for row in samples if row["split"] == "train"), None)
            pilot = None
            if (svc.registry.recipe_dir(task.key) / "pilot.json").exists():
                try:
                    recorded = replay(svc.registry, task.key)
                    if recorded["preset"] == preset.id:
                        pilot = recorded
                except (ValueError, KeyError, OSError):
                    # An outdated demo must not block a fresh plan.
                    pass
            jobs[preset.model_id].append(
                dict(
                    id=preset.id,
                    name=task.name,
                    summary=task.task,
                    example=dict(prompt=first["prompt"], target=first["target"]) if first else None,
                    pilot=pilot,
                    recipe=task.key,
                    metric=task.metric,
                    minutes=preset.minutes,
                    estimate=estimate.estimated_max_usd,
                )
            )
    result = [
        dict(id=m.id, repo=m.repo, gated=m.gated, jobs=jobs[m.id], external=False)
        for m in profiles(svc.registry).values()
        if jobs[m.id]
    ]
    for model in external_models(svc.registry) if collection == "general" else ():
        options = []
        for key in model["tasks"]:
            task = svc.registry.get(key)
            options.append(dict(id=key, name=task.task, summary=task.goal, metric=task.metric))
        result.append(dict(id=model["id"], repo=model["repo"], external=True, jobs=options))
    return result


def external_data(registry, model, task):
    entry = next((m for m in external_models(registry) if m["id"] == model and task in m["tasks"]), None)
    if not entry:
        raise ValueError("Unknown external model or task")
    spec = registry.get(task)
    rows = load_rows(registry.dataset_path(task), spec.metric)
    return entry["repo"], spec.metric, rows


def training_pack(registry, model, task):
    repo, metric, rows = external_data(registry, model, task)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for split in ("train", "eval"):
            subset = [dict(row) for row in rows if row["split"] == split]
            for row in subset:
                if split == "eval":
                    del row["target"]
                if "image" in row:
                    archive.write(registry.recipe_dir(task) / row["image"], row["image"])
            archive.writestr(split + ".jsonl", "".join(canonical(r) + "\n" for r in subset))
        ids = {r["id"]: "" for r in rows if r["split"] == "eval"}
        archive.writestr("predictions.json", json.dumps(dict(baseline=ids, candidate=ids), indent=2))
        archive.writestr(
            "README.txt",
            f"{repo} / {task} / {metric}\nUse only train.jsonl for tuning. "
            "Generate answers to eval.jsonl before and after tuning. Fill predictions.json with "
            "each raw response as a string and open it in Quick mode. Keep images relative to this folder.",
        )
    return buffer.getvalue()


def score_external(registry, model, task, predictions):
    repo, metric, rows = external_data(registry, model, task)
    expected = {row["id"] for row in rows if row["split"] == "eval"}
    for values in (predictions.baseline, predictions.candidate):
        if set(values) != expected or not all(v.strip() for v in values.values()):
            raise ValueError("Supply a nonempty prediction for every held-out ID in both groups.")
    result = paired(
        evaluate(rows, predictions.baseline, metric), evaluate(rows, predictions.candidate, metric)
    )
    return dict(
        **result,
        model=repo,
        metric=metric,
        source="user-supplied predictions",
        data_sha256=digest(("".join(canonical(r) + "\n" for r in rows)).encode()),
    )


def _checked(svc, run, *, check_weights=True):
    if not run.report_path or not run.config.get("manifest"):
        raise ValueError("Export a versioned adapter run first")
    folder = Path(run.report_path).parent
    origin = export_origin(folder)
    raw = json.loads(Path(run.report_path).read_text())
    if check_weights:
        verify_adapter_files(folder, raw)
    if any(raw.get(k) != v for k, v in run.config.items()):
        raise ValueError("Export metadata no longer matches the run receipt")
    report = svc.load_report(run.run_id)
    if run.stage != "COMPLETED" or not report.loss:
        raise ValueError("A completed job with training loss is required")
    manifest = run.config["manifest"]
    if digest(canonical(manifest).encode()) != run.config["plan_id"]:
        raise ValueError("Plan fingerprint mismatch")
    if manifest.get("eval_ids_sha256") != digest(canonical(sorted(report.by_id)).encode()):
        raise ValueError("Held-out IDs differ from the approved plan")
    if report.model != manifest["model_repo"] or report.metric != manifest["metric"]:
        raise ValueError("Model or metric mismatch")
    if (
        report.n != manifest["eval_rows"]
        or len(report.by_id) != report.n
        or any(len(pair) != 2 or set(pair) - {0, 1} for pair in report.by_id.values())
    ):
        raise ValueError("Invalid held-out row count or flags")
    # Recompute the paired statistics from raw flags before displaying the result.
    result = paired({k: v[0] for k, v in report.by_id.items()}, {k: v[1] for k, v in report.by_id.items()})
    if report.metric == "grounded":
        from model_training.stanford.gate import grouped_verdict
        result["warning"] += " Grounded checks are lexical diagnostics, not proof of factual correctness."
        result["stanford_gate"] = grouped_verdict(report.by_id)
        result["review_status"] = "ai_drafted_not_human_verified"
    if any(
        getattr(report, k) != result[k] for k in ("baseline", "candidate", "gain", "better", "worse", "tied")
    ):
        raise ValueError("Reported scores do not match held-out flags")
    return dict(
        **result,
        run_id=run.run_id,
        model=run.model_repo,
        metric=run.metric,
        plan_id=run.config["plan_id"],
        manifest=manifest,
        data_sha256=run.config["data_sha256"],
        versions=raw.get("versions"),
        artifacts=raw.get("artifacts"),
        adapter_url=f"https://huggingface.co/{run.output_repo}",
        dataset_url=f"https://huggingface.co/datasets/{run.output_repo}",
        data_revision=run.config["data_revision"],
        **origin,
    )


def _cohort(manifest):
    """Ignore price and seed, but keep all scientific inputs and implementation hashes."""
    return {
        **{
            key: manifest[key]
            for key in (
                "recipe",
                "model_repo",
                "revision",
                "data_sha256",
                "worker_sha256",
                "metric",
                "backend",
                "method",
                "epochs",
                "flavor",
                "eval_ids_sha256",
                "owner",
            )
        },
        "settings": {k: v for k, v in manifest["settings"].items() if k != "seed"},
    }


def evidence(svc, run_id):
    run = svc.get_run(run_id, refresh=False)
    result = _checked(svc, run)
    if run.recipe in {task.key for task in svc.registry.list(trainable_only=True)}:
        result["labels"] = label_counts(svc.registry, run.recipe, result["data_sha256"], result["by_id"])
    cohort = _cohort(result["manifest"])
    trials = []
    for other in svc.store.list(recipe=run.recipe, status="COMPLETED", limit=100):
        if not other.report_path or other.run_id == run.run_id:
            continue
        try:
            manifest = other.config["manifest"]
            if _cohort(manifest) != cohort:
                continue
            checked = _checked(svc, other, check_weights=False)
            trials.append(dict(run_id=other.run_id, seed=manifest["settings"]["seed"], gain=checked["gain"]))
        except (KeyError, ValueError, OSError):
            continue
    return dict(**result, related_runs=trials)
