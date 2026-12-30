"""Local selection and paired evaluation. No inference endpoint or supplied predictions."""

import json
import tempfile
import time
from pathlib import Path

from model_training.cli.specialize.replay import preflight, worker_session
from model_training.cli.specialize.results import review
from model_training.cli.specialize.views import say
from model_training.eval import (
    canonical,
    digest,
    task_graders,
    task_locked,
    task_selection,
)

from .catalog import identify
from .storage import directory, fingerprint, read, write


def frozen(svc, task, expected):
    pack = svc.registry.recipe_dir(task.recipe)
    prepared = task_locked.prepare(pack, task.pin)
    rows = task_locked._rows((pack / "pilot.jsonl").read_bytes())
    if (
        digest(("\n".join(map(canonical, rows)) + "\n").encode()) != expected
        or not prepared["pilot_evidence_valid"]
    ):
        raise ValueError("Pilot dataset or eligibility differs from the pinned pack.")
    return pack, prepared, [r for r in rows if r["split"] == "eval"]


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
            "Pilot requires 720 local generations after training. This first check loads the pinned base and generates one token."
        )
        if not confirm("Run local readiness check?"):
            return False
        with worker_session(folder, token=svc.auth.require_token()) as send:
            probe = send({})
        say(f"Local check passed · {probe['device']} · {probe['dtype']}")
        return True


def contract(task, manifest, plan_id):
    return {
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
        "grader": digest(Path(task_graders.__file__).read_bytes()),
        "selection_code": digest(Path(task_selection.__file__).read_bytes()),
        "gate": digest(Path(task_locked.__file__).read_bytes()),
    }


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
    if approved != contract(task, record.config["manifest"], plan_id):
        raise ValueError("The Pilot contract changed. Restore the approved version.")
    return task, folder, approved


def saved(svc, record):
    path = directory(svc, record) / "verification.json"
    if not path.exists():
        return None
    _, _, approved = bound(svc, record)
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
    return result["summary"]


def assess(prepared, outputs, selection):
    before, after = outputs["base"], outputs["adapter"]
    result = task_locked.score(prepared, before, after, selection)
    flags = {}
    groups = {}
    for row in prepared["rows"]:
        key = row["id"]
        target = json.loads(row["target"])
        group = "queries"
        if "quotes" in target:
            group = "present" if target["quotes"] else "absent"
        elif "action" in target:
            group = target["action"]
        pair = [
            int(
                task_graders.grade(
                    prepared["task"],
                    text[key],
                    row["target"],
                    prepared["metadata"][key]["context"],
                )
            )
            for text in (before, after)
        ]
        flags[key] = pair
        stats = groups.setdefault(group, {"n": 0, "before": 0, "after": 0})
        stats["n"] += 1
        stats["before"] += pair[0]
        stats["after"] += pair[1]
    result.update(
        groups=groups,
        improved=list(flags.values()).count([0, 1]),
        regressed=list(flags.values()).count([1, 0]),
        prompt=selection["selected"],
        prompt_scores=selection["scores"],
    )
    if "absent" in groups:
        result["always_empty"] = groups["absent"]["n"] / result["n"]
        if result["decision"] == "passed" and (
            result["candidate"] <= result["always_empty"]
            or groups["present"]["after"] <= groups["present"]["before"]
        ):
            result.update(
                decision="rejected",
                reason="No advantage over empty extraction or no gain on present clauses.",
            )
    return result, flags


def verify(svc, record, confirm):
    task, folder, approved = bound(svc, record)
    reviewed = review(svc, record.run_id)
    previous = saved(svc, record)
    if previous:
        say("Showing the original local verification. No new inference.")
        return previous
    pack, prepared, rows = frozen(svc, task, approved["data"])
    adapter = Path(reviewed["folder"])
    say(preflight(adapter))
    marker = svc.store.runs_dir / ("locked-" + task.pin)
    if marker.exists():
        say(
            "This local registry has already exposed the locked set. This rerun is exploratory only."
        )
    if not confirm("Run 720 local generations and save predictions privately?"):
        return None
    started = time.monotonic()
    prompts = {
        k: {r["id"]: r["prompt"] + suffix for r in rows}
        for k, suffix in approved["prompts"].items()
    }
    token, _ = svc.auth.resolve_token()
    with worker_session(adapter, token=token) as send:
        calibration = send({"selection": prompts})
        selection = task_selection.select(pack, task.pin, calibration["outputs"])
        selected = selection["selected"]
        say(f"Selected {selected} on {selection['n']} separate examples.")
        frozen_inputs = {
            "contract": approved,
            "selection": selection,
            "report_sha256": digest(Path(record.report_path).read_bytes()),
            "worker": calibration["worker_sha256"],
            "locked_ids": fingerprint(sorted(r["id"] for r in prepared["rows"])),
        }
        write(folder / "selection.json", frozen_inputs)
        locked = {
            r["id"]: r["prompt"] + approved["prompts"][selected]
            for r in prepared["rows"]
        }
        reply = send({"base": locked})
    if reply["worker_sha256"] != frozen_inputs["worker"]:
        raise ValueError("Changed worker during verification.")
    summary, flags = assess(prepared, reply["outputs"], selection)
    summary["distinct_references"] = len({row["target"] for row in prepared["rows"]})
    # The first local exposure is recorded across runs using the same frozen pack.
    try:
        marker.touch(mode=0o600, exist_ok=False)
        summary["exploratory"] = False
    except FileExistsError:
        summary["exploratory"] = True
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
    _, prepared, _ = frozen(svc, task, approved["data"])
    generated = evidence["replay"]["outputs"]
    selected = approved["prompts"][evidence["selection"]["selected"]]
    matches = []
    for row in prepared["rows"]:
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
