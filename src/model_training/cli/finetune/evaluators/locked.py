"""Adapter for the seven locked task packs (sql, tools, clauses)."""

from model_training.eval import canonical, digest, task_graders, task_locked, task_selection


def prepare(svc, task, expected):
    pack = svc.registry.recipe_dir(task.recipe)
    prepared = task_locked.prepare(pack, task.pin)
    rows = task_locked._rows((pack / "pilot.jsonl").read_bytes())
    if (
        digest(("\n".join(map(canonical, rows)) + "\n").encode()) != expected
        or not prepared["pilot_evidence_valid"]
    ):
        raise ValueError("Pilot dataset or eligibility differs from the pinned pack.")
    return pack, prepared, [r for r in rows if r["split"] == "eval"]


def selection_rows(prepared):
    _, _, rows = prepared
    return rows


def locked_rows(prepared):
    _, prepared_pack, _ = prepared
    return prepared_pack["rows"]


def select(prepared, outputs):
    pack, _, _ = prepared
    return task_selection.select(pack, pack.name and __import__(
        "model_training.cli.finetune.catalog", fromlist=["task_for"]
    ).task_for(pack.name).pin, outputs)


def select_with_task(task, prepared, outputs):
    pack, _, _ = prepared
    return task_selection.select(pack, task.pin, outputs)


def score(prepared, outputs, selection, task=None):
    _, prepared_pack, _ = prepared
    before, after = outputs["base"], outputs["adapter"]
    result = task_locked.score(prepared_pack, before, after, selection)
    flags = {}
    groups = {}
    for row in prepared_pack["rows"]:
        key = row["id"]
        target = __import__("json").loads(row["target"])
        group = "queries"
        if "quotes" in target:
            group = "present" if target["quotes"] else "absent"
        elif "action" in target:
            group = target["action"]
        pair = [
            int(
                task_graders.grade(
                    prepared_pack["task"],
                    text[key],
                    row["target"],
                    prepared_pack["metadata"][key]["context"],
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


def contract_extras(task):
    return {
        "grader": digest(open(task_graders.__file__, "rb").read()),
        "selection_code": digest(open(task_selection.__file__, "rb").read()),
        "gate": digest(open(task_locked.__file__, "rb").read()),
    }