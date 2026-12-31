"""Local selection and paired evaluation. No inference endpoint or supplied predictions."""

import json
import tempfile
import time
from pathlib import Path

from model_training.cli.specialize.replay import preflight, worker_session
from model_training.cli.specialize.results import review
from model_training.cli.specialize.views import say
from model_training.eval import canonical, digest, task_graders, task_locked, task_selection

from .catalog import identify
from .evaluators import for_task
from .storage import directory, fingerprint, read, write


def frozen(svc, task, expected):
    adapter = for_task(task)
    return adapter.prepare(svc, task, expected)


def check_machine(svc, plan, confirm):
    """Prove the pinned base actually loads before funding a Pilot."""
    config = dict(
        plan.manifest["settings"],
        model=plan.model_repo,
        revision=plan.manifest["revision"],
        method="lora",
        probe_only=True,
    )
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "report.json").write_text(json.dumps(config))
        say(preflight(folder))
        say(
            "Pilot requires local generations after training. This first check loads the pinned base and generates one token."
        )
        if not confirm("Run local readiness check?"):
            return False
        with worker_session(folder, token=svc.auth.require_token()) as send:
            probe = send({})
        say(f"Local check passed · {probe['device']} · {probe['dtype']}")
        return True


def contract(task, manifest, plan_id):
    adapter = for_task(task)
    base = {
        "version": 1,
        "plan": plan_id,
        "pack": task.pin,
        "data": manifest["data_sha256"],
        "model": manifest["model_repo"],
        "revision": manifest["revision"],
        "seed": manifest["settings"]["seed"],
        "generation_limit": manifest["settings"]["limit"],
        "greedy": True,
        "training_worker": manifest["worker_sha256"],
        "template": manifest["settings"]["template"],
        "prompts": {"default": "", "explicit": "\n" + task.instruction},
    }
    base.update(adapter.contract_extras(task))
    if study := manifest["settings"].get("lecture_study"):
        base["lecture_study"] = study
    if manifest.get("init_adapter"):
        base["init_adapter"] = manifest["init_adapter"]
    return base


def bound(svc, record):
    task, tier = identify(record)
    if tier != "pilot":
        raise ValueError("Quick samples cannot verify a gain. Use a Pilot run.")
    folder = directory(svc, record)
    plan_id = record.config["plan_id"]
    if fingerprint(record.config["manifest"]) != plan_id:
        raise ValueError("Plan fingerprint mismatch.")
    path = svc.store.runs_dir / "finetune-plans" / (plan_id + ".json")
    if not path.is_file():
        raise ValueError(
            "This run has no pre-training Pilot contract. Only a Pilot launched by finetune is eligible."
        )
    approved = read(path)
    expected = contract(task, record.config["manifest"], plan_id)
    candidates = [expected]
    # Before the reconciliation prompt correction, the explicit alternative
    # described a different dataset. Retain that historic contract unchanged.
    if task.key == "reconcile":
        old_prompt = dict(expected)
        old_prompt["prompts"] = {
            "default": "",
            "explicit": "\nExtract invoice references, amounts in minor units, currency and evidence spans. Ambiguity requires review.",
        }
        candidates.append(old_prompt)
    # Older portfolio jobs did not bind their evaluation manifest at launch.
    # They remain readable but cannot establish a prospective locked result.
    if task.evaluator in ("portfolio", "portfolio_code"):
        candidates.extend([{k: v for k, v in candidate.items()
                            if k != "evaluation_manifest_sha256"}
                           for candidate in list(candidates)])
    if approved not in candidates:
        raise ValueError("The Pilot contract changed. Restore the approved version.")
    return task, folder, approved


def saved(svc, record):
    path = directory(svc, record) / "verification.json"
    if not path.exists():
        return None
    task, _, approved = bound(svc, record)
    result = read(path)
    if result["contract"] != approved or result["report_sha256"] != digest(
        Path(record.report_path).read_bytes()
    ):
        raise ValueError("Verification belongs to a different export.")
    if read(path.parent / "selection.json") != {
        k: result[k]
        for k in ("contract", "selection", "report_sha256", "worker", "locked_ids")
    }:
        raise ValueError("Verification differs from the frozen selection.")
    summary = dict(result["summary"])
    if task.evaluator in ("portfolio", "portfolio_code") and "evaluation_manifest_sha256" not in approved:
        summary["original_decision"] = summary.get("decision")
        summary["decision"] = "inconclusive"
        summary["legacy_unpinned_manifest"] = True
    return selection_quality(summary, approved)


def selection_quality(summary, approved):
    """Do not promote a run with a known saturated selection baseline."""
    from .baselines import known_selection_retrieval

    baseline = known_selection_retrieval(approved.get("data"))
    if baseline and baseline["n"] and baseline["correct"] == baseline["n"]:
        summary["selection_baseline"] = baseline
        summary["selection_quality_warning"] = (
            "A train-only retrieval baseline saturates the selection set; "
            "use an independently prepared selection set before claiming a qualifying result."
        )
        if summary.get("decision") == "passed":
            summary["original_decision"] = "passed"
            if "reason" in summary:
                summary["original_reason"] = summary["reason"]
            summary["reason"] = summary["selection_quality_warning"]
            summary["decision"] = "inconclusive"
    return summary


def assess(prepared, outputs, selection, task=None):
    if task is not None:
        return for_task(task).score(prepared, outputs, selection, task=task)
    # Backward-compatible direct locked-pack state: (pack, prepared, rows).
    from .evaluators import locked

    return locked.score((None, prepared, None), outputs, selection)


def evaluation_rows(svc, task, approved):
    study = approved.get("lecture_study")
    if not study:
        return frozen(svc, task, approved["data"])
    from model_training.study.design import data_hash

    if task.key != "lecture-advisor":
        raise ValueError("Invalid study task.")
    prepared = frozen(svc, task, study["pilot_sha256"])
    if (data_hash(prepared["rows"]) != study["locked_sha256"]
            or data_hash(prepared["selection"]) != study["selection_sha256"]):
        raise ValueError("Study evaluation set drift.")
    return prepared


def verify(svc, record, confirm):
    task, folder, approved = bound(svc, record)
    reviewed = review(svc, record.run_id)
    previous = saved(svc, record)
    if previous:
        say("Showing the original local verification. No new inference.")
        return previous
    if task.evaluator in ("portfolio", "portfolio_code") and "evaluation_manifest_sha256" not in approved:
        raise ValueError("This older Pilot did not freeze its evaluation manifest before training; a qualifying verification is unavailable.")
    adapter = for_task(task)
    prepared = evaluation_rows(svc, task, approved)
    adapter_dir = Path(reviewed["folder"])
    say(preflight(adapter_dir))
    marker = svc.store.runs_dir / ("locked-" + (task.pin or task.recipe))
    if marker.exists():
        say(
            "This local registry has already exposed the locked set. This rerun is exploratory only."
        )
    rows = adapter.locked_rows(prepared)
    count = len(rows) * 2 + len(adapter.selection_rows(prepared)) * len(approved["prompts"])
    if not confirm(f"Run {count} local generations and save predictions privately?"):
        return None
    started = time.monotonic()
    prompts = {
        k: {r["id"]: r["prompt"] + suffix for r in adapter.selection_rows(prepared)}
        for k, suffix in approved["prompts"].items()
    }
    token, _ = svc.auth.resolve_token()
    with worker_session(adapter_dir, token=token) as send:
        calibration = send({"selection": prompts})
        if approved.get("inference_worker") and calibration["worker_sha256"] != approved["inference_worker"]:
            raise ValueError("Inference worker differs from the pre-training contract.")
        selection = adapter.select_with_task(task, prepared, calibration["outputs"])
        selected = selection["selected"]
        say(f"Selected {selected} on {len(adapter.selection_rows(prepared))} separate examples.")
        frozen_inputs = {
            "contract": approved,
            "selection": selection,
            "report_sha256": digest(Path(record.report_path).read_bytes()),
            "worker": calibration["worker_sha256"],
            "locked_ids": fingerprint(sorted(r["id"] for r in rows)),
        }
        write(folder / "selection.json", frozen_inputs)
        locked = {
            r["id"]: r["prompt"] + approved["prompts"][selected]
            for r in rows
        }
        # Reserve exposure atomically before sending any locked examples. An
        # interrupted worker still consumed the set; concurrent runs cannot
        # both claim a first-use result.
        try:
            marker.touch(mode=0o600, exist_ok=False)
            exploratory = False
        except FileExistsError:
            exploratory = True
        reply = send({"base": locked})
    if reply["worker_sha256"] != frozen_inputs["worker"]:
        raise ValueError("Changed worker during verification.")
    summary, flags = adapter.score(prepared, reply["outputs"], selection, task=task)
    summary = selection_quality(summary, approved)
    summary["distinct_references"] = len({row["target"] for row in rows})
    summary["exploratory"] = exploratory
    summary["elapsed_seconds"] = round(time.monotonic() - started, 2)
    write(
        folder / "verification.json",
        dict(
            **frozen_inputs,
            summary=summary,
            flags=flags,
            replay=reply,
            selection_outputs=calibration["outputs"],
        ),
    )
    say(f"Private evidence · {folder / 'verification.json'}")
    return summary


def examples(svc, record, outcome, limit):
    """Show actual paired generations from a verified Pilot only."""
    review(svc, record.run_id)
    if not saved(svc, record):
        raise ValueError(f"Run uv run finetune verify {record.run_id} first.")
    task, folder, approved = bound(svc, record)
    evidence = read(folder / "verification.json")
    adapter = for_task(task)
    prepared = evaluation_rows(svc, task, approved)
    generated = evidence["replay"]["outputs"]
    selected = approved["prompts"][evidence["selection"]["selected"]]
    matches = []
    if not evidence.get("flags"):
        raise ValueError("Per-case functional results are unavailable for this verification.")
    for row in adapter.locked_rows(prepared):
        key = row["id"]
        before, after = evidence["flags"][key]
        change = (
            "improved"
            if after > before
            else "regressed"
            if before > after
            else "unchanged"
        )
        if outcome != "all" and change != outcome:
            continue
        matches.append(
            {
                "id": key,
                "change": change,
                "prompt": row["prompt"] + selected,
                "reference": row["target"],
                "baseline": generated["base"][key],
                "adapter": generated["adapter"][key],
                "correct_before": before,
                "correct_after": after,
            }
        )
    matches.sort(
        key=lambda r: ("regressed", "improved", "unchanged").index(r["change"])
    )
    return {"total": len(matches), "examples": matches[:limit]}
