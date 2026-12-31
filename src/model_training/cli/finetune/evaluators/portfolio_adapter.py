"""Adapter for family-based business packs (support, reconcile, sdk)."""

from pathlib import Path

from model_training.eval import canonical, digest, evaluate, portfolio, portfolio_code
from model_training.core.config import RESOURCE_ROOT


def _paths(svc, task):
    pack = svc.registry.recipe_dir(task.recipe)
    return pack, {
        "manifest_path": pack / "eval-manifest.json",
        "test_path": pack / "locked.jsonl",
        "train_path": pack / "pilot.jsonl",
        "test_groups_path": pack / "locked-groups.json",
        "train_groups_path": pack / "training-groups.json",
    }


def prepare(svc, task, expected):
    pack, paths = _paths(svc, task)
    if not all(path.is_file() for path in paths.values()):
        raise ValueError("Portfolio pack is missing frozen manifest or group sidecars.")
    prepared = portfolio.prepare(**paths)
    rows = portfolio._rows(
        (pack / "pilot.jsonl").read_bytes(), pack / "pilot.jsonl",
        prepared["manifest"]["metric"], single=False,
    )
    if digest(("\n".join(map(canonical, rows)) + "\n").encode()) != expected:
        raise ValueError("Pilot dataset differs from the pinned pack.")
    return pack, prepared, [r for r in rows if r["split"] == "eval"]


def selection_rows(prepared):
    _, _, rows = prepared
    return rows


def locked_rows(prepared):
    _, prepared_pack, _ = prepared
    return prepared_pack["test"]


def select_with_task(task, prepared, outputs):
    _, prepared_pack, _ = prepared
    return portfolio.select_baseline(prepared_pack, outputs)


def select(prepared, outputs):
    _, prepared_pack, _ = prepared
    return portfolio.select_baseline(prepared_pack, outputs)


def _flags(prepared_pack, outputs):
    metric = prepared_pack["manifest"]["metric"]
    before = evaluate(prepared_pack["test"], outputs["base"], metric)
    after = evaluate(prepared_pack["test"], outputs["adapter"], metric)
    return {key: [before[key], after[key]] for key in before}


def _groups(result):
    return [
        {
            "name": g.get("group_sha256", "group")[:12],
            "n": g["n"],
            "before": g["baseline"],
            "after": g["candidate"],
        }
        for g in result.get("groups", [])
    ]


def _finalize(result, prepared_pack, outputs, selection):
    result["groups"] = _groups(result)
    result["declared_groups"] = result.get("bootstrap", {}).get("families", 0)
    result["interval"] = result.get("interval", [0.0, 0.0])
    result["prompt"] = selection.get("selected")
    result["prompt_scores"] = selection.get("scores")
    flags = _flags(prepared_pack, outputs)
    result["improved"] = list(flags.values()).count([0, 1])
    result["regressed"] = list(flags.values()).count([1, 0])
    return result, flags


def score(prepared, outputs, selection, task=None):
    _, prepared_pack, _ = prepared
    if prepared_pack["manifest"]["metric"] == "python":
        image = prepared_pack.get("sandbox_image")
        if not image:
            # Missing infrastructure yields inconclusive evidence, never a pass.
            result = portfolio.score(
                prepared_pack, outputs["base"], outputs["adapter"],
                baseline_selection=selection,
            )
            result["decision"] = "inconclusive"
            result["gate"] = {**result.get("gate", {}), "decision": "inconclusive"}
            result["warnings"] = result.get("warnings", []) + [
                "Functional SDK evaluation needs an explicitly configured isolated runtime; "
                "AST/JSON diagnostics cannot qualify a pilot."
            ]
            if task is not None:
                from model_training.cli.finetune.safety import apply as apply_safety

                result = apply_safety(task, prepared_pack["test"], outputs, result)
            return _finalize(result, prepared_pack, outputs, selection)
        result = portfolio_code.compare_predictions(
            prepared_pack, outputs["base"], outputs["adapter"],
            image=image, metadata=prepared_pack.get("generation"),
        )
        # Functional prompt selection is not implemented. Preserve the
        # evaluator's inconclusive gate and never substitute AST-derived flags
        # for the functional results.
        result["decision"] = "inconclusive"
        result["declared_groups"] = result.get("bootstrap", {}).get("families", 0)
        result["interval"] = result.get("interval", [0.0, 0.0])
        result["prompt"] = selection.get("selected")
        result["prompt_scores"] = selection.get("scores")
        result["groups"] = _groups(result)
        result["improved"] = None
        result["regressed"] = None
        return result, {}
    result = portfolio.score(
        prepared_pack, outputs["base"], outputs["adapter"],
        baseline_selection=selection,
    )
    gate = result.get("gate", {})
    result.update(
        decision=gate.get("decision", "inconclusive"),
        baseline_selected_on_selection=gate.get("baseline_selected_on_selection", False),
        safety_regression=gate.get("safety_regression", False),
        families_disjoint=gate.get("families_disjoint", False),
    )
    if task is not None:
        from model_training.cli.finetune.safety import apply as apply_safety

        result = apply_safety(task, prepared_pack["test"], outputs, result)
    return _finalize(result, prepared_pack, outputs, selection)


def contract_extras(task):
    manifest = RESOURCE_ROOT / "recipes" / task.recipe / "eval-manifest.json"
    if not manifest.is_file():
        raise ValueError("Portfolio evaluation manifest is missing.")
    return {
        "evaluation_manifest_sha256": digest(manifest.read_bytes()),
        "grader": digest(Path(portfolio.__file__).read_bytes()),
        "selection_code": digest(Path(portfolio.__file__).read_bytes()),
        "gate": digest(Path(portfolio.__file__).read_bytes()),
    }