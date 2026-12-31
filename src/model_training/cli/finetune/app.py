"""Fine-tuning launcher. No network access on entry or task browsing."""

import typer
import json
from pathlib import Path

from model_training.cli.specialize.app import emit, inspect_cases
from model_training.cli.specialize.views import say
from model_training.core.auth import redact_secrets
from model_training.service import get_service

from . import launch, views, study
from .catalog import TASKS, cards, describe, offers_for, task_for
from .value import history, value
from .verify import examples, verify

app = typer.Typer(
    invoke_without_command=True,
    add_completion=False,
    pretty_exceptions_enable=False,
    help="Train a private adapter and measure the gain. Start with list or show sql.",
)


def error(exc):
    if isinstance(exc, PermissionError):
        return 3, str(exc)
    if isinstance(exc, ValueError) and str(exc).startswith(
        ("Choose sql", "Choose quick", "Budget must", "Use finite")
    ):
        return 2, str(exc)
    if isinstance(exc, (KeyError, ValueError, FileNotFoundError)):
        return 5, str(exc)
    if isinstance(exc, RuntimeError):
        return 4, str(exc)
    return (
        4,
        "Operation unavailable. Check access and use uv run finetune runs --sync before retrying.",
    )


def dispatch(name, operation, as_json=False, render=None):
    try:
        data = operation()
        if as_json:
            emit(name, data)
        elif render:
            render(data)
    except (KeyboardInterrupt, EOFError, typer.Abort):
        say(
            "Detached. Remote jobs continue. Resume with uv run finetune runs.",
            error=True,
        )
        raise typer.Exit(130) from None
    except typer.Exit:
        raise
    except launch.PROVIDER_ERRORS as exc:
        code, message = error(exc)
        message = redact_secrets(message)
        if as_json:
            emit(
                name,
                error={
                    "code": code,
                    "message": message,
                    "recovery": "uv run finetune runs",
                },
            )
        else:
            say(message, error=True)
        raise typer.Exit(code) from None


study.register(app, dispatch)


def ask(label="Choose"):
    return input(f"{label} > ").strip().lower()


def record_value(svc, record):
    views.investment(value(svc, record))
    say("Enter cumulative USD for this run. Blank keeps the previous amount.")
    inputs = {}
    for key, label in [
        ("billed", "Actual HF bill"),
        ("other_cost", "Other costs"),
        ("realized", "Observed gross benefit"),
    ]:
        answer = ask(label)
        if answer:
            inputs[key] = float(answer)
    if ask("S model a usage scenario · Enter skip") == "s":
        for key, label in [
            ("volume", "Cases in period"),
            ("per_correct", "USD per extra correct case"),
            ("extra_per_case", "Extra USD per case"),
        ]:
            answer = ask(label)
            if answer:
                inputs[key] = int(answer) if key == "volume" else float(answer)
    if inputs:
        views.investment(value(svc, record, **inputs))


def completed(svc, key):
    data = launch.result(svc, key, export=True)
    views.report(data)
    while True:
        say("\nEnter  Inspect cases   F  Files   I  Investment")
        say(
            "V  Verify Pilot   X  Locked examples"
            if data["tier"] == "pilot"
            else "P  Preview Pilot"
        )
        say("B  Back   Q  Quit")
        choice = ask("Result")
        if choice == "q":
            raise typer.Exit()
        if choice == "b":
            return
        if not choice:
            inspect_cases(data)
        elif choice == "f":
            for field in ("adapter_url", "folder", "receipt", "revision"):
                say(data[field])
        elif choice == "i":
            record_value(svc, launch.local(svc, key))
        elif choice == "x" and data["tier"] == "pilot":
            views.examples(examples(svc, launch.local(svc, key), "all", 3))
        elif choice == "v" and data["tier"] == "pilot":
            views.verification(verify(svc, launch.local(svc, key), launch.confirm))
        elif choice == "p" and data["tier"] == "quick":
            _, preset = svc.registry.find_preset(data["preset"])
            views.preview(describe(svc, task_for(data["task"]), "pilot", model=preset.model_id))
            say(
                f"Separate paid review · uv run finetune run {data['task']} --tier pilot --model {preset.model_id}"
            )


def monitor(svc, key):
    if launch.watch(svc, key):
        completed(svc, key)


def start(svc, task, tier, budget, *, model=None, from_menu=False, init_adapter=None, mix=None, seed=42):
    if not launch.tty():
        raise PermissionError(
            "Paid launches require a terminal. Use finetune quote instead."
        )
    if tier == "pilot":
        say("Checking Pilot data and locked manifest…")
    if not from_menu or tier == "pilot":
        views.preview(describe(svc, task, tier, model=model))
    say("Checking model access and live pricing…")
    record = launch.launch(svc, task, tier, budget, model=model, init_adapter=init_adapter, mix=mix, seed=seed)
    if record:
        monitor(svc, record.run_id)
    else:
        say("No job submitted.")


def choose_model(svc, task, tier):
    """Show model choices for a task and return the selected model id."""
    offers = offers_for(svc, task, tier)
    if len(offers) == 1:
        return offers[0].model
    say("\nMODELS")
    for i, offer in enumerate(offers, 1):
        badge = "train" if offer.capability == "train" else offer.capability
        say(f"{i}  {offer.model} · {offer.lab} · {badge}")
        if offer.reason:
            say(f"   {offer.reason}")
    choice = ask("Model number · Enter default")
    if not choice:
        return task.model
    if choice.isdecimal() and 1 <= int(choice) <= len(offers):
        return offers[int(choice) - 1].model
    return choice


def browse(svc, task):
    index = 0
    model = task.model
    while True:
        card = describe(svc, task, index=index, model=model)
        views.preview(card, full=False)
        say("\n1  Quick · validate delivery")
        locked_count = 450 if task.key == "lecture-advisor" else 200
        say(f"2  Pilot · ~{views.money(card['pilot_estimate'])} offline · {locked_count} locked cases")
        say("M  Model   E  Another example   D  Details   B  Back   Q  Quit")
        action = ask("Preview")
        if action == "b":
            return
        if action == "q":
            raise typer.Exit()
        if action == "m":
            model = choose_model(svc, task, "quick")
        if action == "d":
            views.preview(card)
            views.preview(describe(svc, task, "pilot", model=model))
        if action == "e":
            index += 1
        if action in ("1", "2"):
            tier = "quick" if action == "1" else "pilot"
            model = choose_model(svc, task, tier)
            start(svc, task, tier, None, model=model, from_menu=True)
            return


def run_menu(svc):
    data = history(svc)
    views.history(data)
    choice = ask("Run number · S sync · Enter back")
    if choice == "s":
        launch.access(svc)
        views.history(history(svc, True))
    elif choice.isdecimal() and 1 <= int(choice) <= len(data["runs"]):
        row = data["runs"][int(choice) - 1]
        key = row["run_id"]
        if row["stage"] == "COMPLETED":
            completed(svc, key)
        else:
            choice = ask("W watch · L logs · C cancel · I costs · Enter back")
            if choice == "w":
                monitor(svc, key)
            elif choice == "l":
                launch.logs(svc, key, 50, False)
            elif choice == "c":
                launch.cancel(svc, key)
            elif choice == "i":
                record_value(svc, launch.local(svc, key))


def menu():
    svc = get_service()
    items = cards(svc)
    while True:
        views.catalog(items)
        say("R  My runs and costs   ?  Scoring   Q  Quit")
        choice = ask()
        try:
            if choice == "q":
                return
            if choice == "?":
                say(
                    "Quick tests the workflow. Pilot compares the adapter against a selected base prompt on locked cases. Lecture Pilots also need semantic review. Require +10 pp, positive lower interval and no safety-group regression. Record actual costs separately."
                )
            elif choice == "r":
                run_menu(svc)
            elif choice:
                task = (
                    TASKS[int(choice) - 1]
                    if choice.isdecimal() and 1 <= int(choice) <= len(TASKS)
                    else task_for(choice)
                )
                browse(svc, task)
        except (typer.Exit, typer.Abort, EOFError):
            raise
        except launch.PROVIDER_ERRORS as exc:
            say(error(exc)[1], error=True)


@app.callback()
def home(ctx: typer.Context):
    if ctx.invoked_subcommand:
        return
    if not launch.tty():
        say(
            "Use uv run finetune list --json or open an interactive terminal.",
            error=True,
        )
        raise typer.Exit(2)
    dispatch("home", menu)


@app.command("list")
def list_tasks(as_json: bool = typer.Option(False, "--json")):
    """Browse available tasks offline."""
    dispatch("list", lambda: cards(get_service()), as_json, views.catalog)


@app.command()
def show(
    task: str,
    tier: str = "quick",
    model: str | None = None,
    as_json: bool = typer.Option(False, "--json"),
):
    """Show a real training example, grading and offline estimate."""
    dispatch(
        "show",
        lambda: describe(get_service(), task_for(task), tier, model=model),
        as_json,
        views.preview,
    )


@app.command()
def quote(
    task: str,
    tier: str = "quick",
    budget: float | None = None,
    model: str | None = None,
    mix: str | None = None,
    seed: int = 42,
    as_json: bool = typer.Option(False, "--json"),
):
    """Get live timeout pricing without submitting a job."""

    def operation():
        plan = launch.quote(get_service(), task_for(task), tier, budget, not as_json, model=model, mix=mix, seed=seed)
        return (
            plan.model_dump(exclude={"cli_command", "paid_cli_command", "warnings"})
            if as_json
            else plan
        )

    dispatch("quote", operation, as_json, launch.display_quote)


@app.command("run")
def train(
    task: str,
    tier: str = "quick",
    budget: float | None = None,
    model: str | None = None,
    init_adapter: str | None = None,
    mix: str | None = None,
    seed: int = 42,
):
    """Review and explicitly approve a single paid job."""
    dispatch(
        "run",
        lambda: start(
            get_service(), task_for(task), tier, budget, model=model, init_adapter=init_adapter, mix=mix, seed=seed
        ),
    )


@app.command("lecture")
def lecture_quick():
    """Open Qwen lecture-advisor Quick, review the live quote and confirm."""
    from .corpus import check
    say("LECTURE ADVISOR · Qwen3 1.7B · Quick")
    say("64 training / 32 diagnostic cases · L4 · 30-minute timeout")
    say("AI-drafted cards · CC BY-NC-SA 4.0 · non-commercial source")
    say("Quick tests the workflow; it does not establish teaching accuracy.")
    def operation():
        svc, task = get_service(), task_for("lecture-advisor")
        info = check(svc, task)
        if "locked_reviewed" in info:
            say(f"Locked card approvals · {info['locked_reviewed']}/{info['card_splits']['locked']}")
            say(f"Source chunk flags · {info['source_flags']['quarantine_flags_by_card']}")
            say("Flags apply to source chunks; inspect affected cards before using their labels.")
        start(svc, task, "quick", None, model="qwen")
    dispatch("lecture", operation)


@app.command("lecture-audit")
def lecture_audit(as_json: bool = typer.Option(False, "--json")):
    """Validate pinned source, excerpt provenance, splits and review status offline."""
    from .corpus import check
    def operation():
        return check(get_service(), task_for("lecture-advisor"))
    def render(report):
        say(f"Pinned corpus · {report['corpus_lectures']} lectures · {report['corpus_chunks']} chunks")
        say(f"Source-bound cards · {report['source_bound_cards']}/{report['cards']}")
        say(f"Locked approvals · {report['locked_reviewed']}/{report['card_splits']['locked']}")
        overlap = report["cross_split_excerpt_overlap"]
        say(f"Cross-split excerpt overlap · {overlap['exact_pairs']} exact · {overlap['near_pairs']} near pairs")
        say(f"Source chunk quarantine flags by card · {report['source_flags']['quarantine_flags_by_card']}")
        say("AI-drafted until reviewed · CC BY-NC-SA 4.0 · non-commercial")
        for warning in report["limitations"]:
            say(warning)
    dispatch("lecture-audit", operation, as_json, render)


@app.command("lecture-scorecard")
def lecture_scorecard(path: Path, as_json: bool = typer.Option(False, "--json")):
    """Summarize paired, manually reviewed lecture annotations from a JSON file."""
    from model_training.stanford.scorecard import scorecard
    def operation():
        return scorecard(json.loads(path.read_text(encoding="utf-8")))
    def render(result):
        say(f"{result['regime']} · {result['cases']} cases · {result['lectures']} lectures")
        for name, item in result["dimensions"].items():
            say(f"{name} · {item['base_correct']}/{item['paired']} → {item['adapter_correct']}/{item['paired']} · {item['regressed']} regressions")
        say(result["note"])
    dispatch("lecture-scorecard", operation, as_json, render)


@app.command("lecture-review-pack")
def lecture_review_pack(run_id: str):
    """Create a private blinded packet and separate answer key for a Pilot."""
    import secrets
    from .catalog import identify
    from .storage import directory, write
    from model_training.eval import digest
    from model_training.stanford.review_packet import blind

    def operation():
        svc = get_service()
        record = launch.local(svc, run_id)
        task, tier = identify(record)
        if task.key != "lecture-advisor" or tier != "pilot":
            raise ValueError("A verified lecture-advisor Pilot is required.")
        cases = examples(svc, record, "all", 100000)["examples"]
        evidence = directory(svc, record) / "verification.json"
        packet, key = blind(cases, run_id=record.run_id, evidence_sha256=digest(evidence.read_bytes()))
        folder = directory(svc, record) / "review-packets" / secrets.token_hex(12)
        folder.mkdir(mode=0o700, parents=True, exist_ok=False)
        write(folder / "packet.json", packet)
        write(folder / "key.json", key)
        say(f"Private blinded packet · {folder / 'packet.json'}")
        say(f"Keep the answer key private · {folder / 'key.json'}")
        say("Reference cards may be AI-drafted. Review source support independently.")
    dispatch("lecture-review-pack", operation)


@app.command("lecture-review-score")
def lecture_review_score(folder: Path, annotations: Path, as_json: bool = typer.Option(False, "--json")):
    """Unblind manually scored A/B responses and summarize paired judgments."""
    from .storage import read
    from model_training.stanford.review_packet import summarize
    def operation():
        return summarize(read(folder / "packet.json"), read(folder / "key.json"),
                         json.loads(annotations.read_text(encoding="utf-8")))
    def render(result):
        say(f"Reviewed {result['reviewed_cases']}/{result['packet_cases']} cases")
        for name, item in result["dimensions"].items():
            say(f"{name} · {item['base_correct']}/{item['paired']} → {item['adapter_correct']}/{item['paired']}")
        say(result["note"])
    dispatch("lecture-review-score", operation, as_json, render)


@app.command()
def evaluate(
    task: str,
    model: str = "ergo",
    tier: str = "quick",
    as_json: bool = typer.Option(False, "--json"),
):
    """Prepare an evaluation-only pack for an external/frontier model."""
    from .catalog import EXTERNAL_OFFERS

    def operation():
        spec = task_for(task)
        if model not in EXTERNAL_OFFERS:
            raise ValueError("Evaluation-only models: " + ", ".join(EXTERNAL_OFFERS) + ".")
        if task not in ("sdk", "lecture-advisor"):
            raise ValueError("Ergo/Inkling evaluation is available for sdk and lecture-advisor.")
        info = EXTERNAL_OFFERS[model]
        return {
            "task": spec.key,
            "model": model,
            "capability": "evaluate",
            "repo": info["repo"],
            "license": info["license"],
            "reason": info["reason"],
            "pack": f"/api/v1/guided/{model}/{spec.recipe}/pack",
            "instructions": "Download the pack, run the external model, then import predictions.json.",
        }

    dispatch("evaluate", operation, as_json)


@app.command()
def runs(sync: bool = False, as_json: bool = typer.Option(False, "--json")):
    """List compatible runs, bills and recorded investment."""

    def operation():
        svc = get_service()
        if sync:
            launch.access(svc, not as_json)
        return history(svc, sync)

    dispatch("runs", operation, as_json, views.history)


@app.command()
def watch(run_id: str):
    """Follow job state, then export a completed run."""
    dispatch(
        "watch",
        lambda: (
            monitor(get_service(), run_id) if launch.tty() else passive_watch(run_id)
        ),
    )


def passive_watch(key):
    svc = get_service()
    if launch.watch(svc, key):
        views.report(launch.result(svc, key, True, False))


@app.command()
def logs(run_id: str, tail: int = typer.Option(50, min=1), follow: bool = False):
    """Print recent logs or stream logs from the provider."""
    dispatch("logs", lambda: launch.logs(get_service(), run_id, tail, follow))


@app.command()
def cancel(run_id: str):
    """Confirm cancellation and check provider state."""
    dispatch("cancel", lambda: launch.cancel(get_service(), run_id))


@app.command()
def result(run_id: str, as_json: bool = typer.Option(False, "--json")):
    """Read an exported result offline."""
    dispatch(
        "result", lambda: launch.result(get_service(), run_id), as_json, views.report
    )


@app.command()
def export(run_id: str, as_json: bool = typer.Option(False, "--json")):
    """Recover an existing completed export without training."""
    dispatch(
        "export",
        lambda: launch.result(get_service(), run_id, True, not as_json),
        as_json,
        views.report,
    )


@app.command("verify")
def verify_run(run_id: str):
    """Confirm local verification of an eligible Pilot."""
    svc = get_service()
    dispatch(
        "verify",
        lambda: verify(svc, launch.local(svc, run_id), launch.confirm),
        False,
        views.verification,
    )


@app.command("examples")
def paired_examples(
    run_id: str,
    outcome: str = typer.Option("all", "--filter"),
    limit: int = typer.Option(3, min=1, max=200),
    as_json: bool = typer.Option(False, "--json"),
):
    """Inspect actual locked Pilot generations, with regressions first."""
    if outcome not in ("regressed", "improved", "unchanged", "all"):
        raise typer.BadParameter("Choose improved, regressed, unchanged or all.")
    svc = get_service()
    dispatch(
        "examples",
        lambda: examples(svc, launch.local(svc, run_id), outcome, limit),
        as_json,
        views.examples,
    )


@app.command()
def rollup(
    task: str | None = None,
    as_json: bool = typer.Option(False, "--json"),
):
    """Aggregate all attempts, costs and benefits for a task."""
    from .value import task_rollup

    dispatch(
        "rollup",
        lambda: task_rollup(get_service(), task),
        as_json,
    )


@app.command("value")
def investment(
    run_id: str,
    billed: float | None = None,
    other_cost: float | None = None,
    data_cost: float | None = None,
    evaluation_cost: float | None = None,
    review_cost: float | None = None,
    serving_cost: float | None = None,
    period_start: str | None = None,
    period_end: str | None = None,
    baseline: str | None = None,
    realized: float | None = None,
    volume: int | None = None,
    per_correct: float | None = None,
    extra_per_case: float | None = None,
    as_json: bool = typer.Option(False, "--json"),
):
    """Record cumulative USD amounts and forecast only after a qualifying Pilot."""
    svc = get_service()
    dispatch(
        "value",
        lambda: value(
            svc,
            launch.local(svc, run_id),
            billed=billed,
            other_cost=other_cost,
            data_cost=data_cost,
            evaluation_cost=evaluation_cost,
            review_cost=review_cost,
            serving_cost=serving_cost,
            period_start=period_start,
            period_end=period_end,
            baseline=baseline,
            realized=realized,
            volume=volume,
            per_correct=per_correct,
            extra_per_case=extra_per_case,
        ),
        as_json,
        views.investment,
    )


def run():
    app()
