"""Specialize — inspect local results and challenge a trained adapter."""

import json
import sys
from pathlib import Path

import typer

from model_training.backends.hf_jobs import TERMINAL_STAGES
from model_training.core.auth import redact_secrets
from model_training.eval import canonical, evaluate
from model_training.service import get_service

from .challenge import suite
from .replay import challenge_report, preflight, session
from .results import OUTCOMES, review
from .views import challenge_summary, say, show_case, summary

app = typer.Typer(
    invoke_without_command=True,
    add_completion=False,
    pretty_exceptions_enable=False,
    help="Explore exported training runs and test an adapter locally.",
)
ERRORS = (KeyError, OSError, ValueError, RuntimeError)


def terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def emit(command, data=None, error=None):
    typer.echo(
        json.dumps(
            {
                "schema_version": 1,
                "command": command,
                "ok": error is None,
                "data": data,
                "error": error,
            },
            ensure_ascii=False,
        )
    )


def execute(name, as_json, operation, display):
    try:
        data = operation()
    except ERRORS as exc:
        message = redact_secrets(str(exc))
        if as_json:
            emit(name, error={"code": "unavailable", "message": message})
        else:
            say(message, error=True)
        raise typer.Exit(5) from exc
    if as_json:
        emit(name, data)
    else:
        display(data)


def history():
    return [
        {
            "run_id": r.run_id,
            "preset": r.preset_id,
            "model": r.model_repo,
            "stage": r.stage,
            "exported": bool(r.report_path),
        }
        for r in get_service().list_runs()
    ]


def show_runs(items):
    if not items:
        say("No local runs. Start with uv run train test")
    for i, item in enumerate(items, 1):
        say(f"{i}  {item['preset']} · {item['stage']}   {item['run_id']}")


@app.command()
def runs(as_json: bool = typer.Option(False, "--json")):
    """List recent runs from the local registry."""
    execute("runs", as_json, history, show_runs)


@app.command()
def capabilities(as_json: bool = typer.Option(False, "--json")):
    """Show the shared task/model catalog, including evaluation-only models."""
    payload = get_service().finetune_catalog()
    if as_json:
        emit("capabilities", payload)
        return
    for task in payload["tasks"]:
        say(f"{task['key']}: {task['title']}")
        for offer in task["offers"]:
            say(
                f"  {offer['model']} · {offer['tier']} · {offer['capability']}"
                + (f" · {offer['reason']}" if offer["reason"] else "")
            )


@app.command()
def result(run_id: str, as_json: bool = typer.Option(False, "--json")):
    """Verify an exported run and summarize the paired scores."""

    def load():
        data = review(get_service(), run_id)
        data.pop("cases")
        return data

    execute("result", as_json, load, summary)


@app.command()
def cases(
    run_id: str,
    action: str = "",
    outcome: str = typer.Option("", "--filter"),
    as_json: bool = typer.Option(False, "--json"),
):
    """Filter paired flags by action or improved, regressed, both-right, both-wrong."""

    def load():
        if outcome and outcome not in OUTCOMES.values():
            raise ValueError("Choose improved, regressed, both-right or both-wrong.")
        items = review(get_service(), run_id)["cases"]
        return [
            c
            for c in items
            if (not action or c.get("action") == action)
            and (not outcome or c["outcome"] == outcome)
        ]

    def display(items):
        say(
            "\nOriginal flags only. References are expected answers."
            if items
            else "No matching cases."
        )
        for item in items:
            show_case(item)

    execute("cases", as_json, load, display)


def confirm(folder):
    say(preflight(folder))
    if not terminal():
        raise ValueError("Local inference needs a terminal for confirmation.")
    return typer.confirm("Load the base and adapter locally?", default=False)


def suggested_probe(data):
    """Change a single argument on the original Quick template when present."""
    for row in data["cases"]:
        if row.get("action") == "call" and "Look up account a1." in row["prompt"]:
            target = json.loads(row["reference"])
            if target.get("arguments") == {"id": "a1"}:
                target["arguments"]["id"] = "b947"
                return {
                    "prompt": row["prompt"].replace(
                        "Look up account a1.", "Look up account b947."
                    ),
                    "target": canonical(target),
                }
    return suite()[0]


def compare(data, prompt=None):
    folder = Path(data["folder"])
    probe = None
    if prompt is None:
        if data["recipe"] == "tool-router":
            first = suggested_probe(data)
            probe = first
            say("Suggested probe    " + first["prompt"])
            say("Expected    " + first["target"])
            prompt = (
                input("Enter to try it · B back · or type a full prompt > ").strip()
                or first["prompt"]
            )
            if prompt.lower() == "b":
                return
        else:
            prompt = input("Full task prompt (blank to return) > ").strip()
    if not prompt.strip() or not confirm(folder):
        return
    say("Loading model. Replays use the exported revision and generation settings.")
    with session(folder) as infer:
        while prompt.strip():
            reply = infer({"request": prompt})
            say(f"\nFresh replay · {reply['device']} · {reply['dtype']}")
            for name in ("base", "adapter"):
                say(name.upper())
                say(reply["outputs"][name]["request"])
            if probe and prompt == probe["prompt"]:
                check = [dict(id="request", split="eval", **probe)]
                marks = [
                    evaluate(check, reply["outputs"][name], "json")["request"]
                    for name in ("base", "adapter")
                ]
                say(
                    "Exact JSON   "
                    + {
                        (0, 0): "Both missed",
                        (1, 1): "Both passed",
                        (1, 0): "Only the base passed",
                        (0, 1): "Only the adapter passed",
                    }[tuple(marks)]
                )
            prompt = input("Another prompt (blank to finish) > ").strip()


@app.command("try")
def try_request(run_id: str, prompt_file: Path | None = None):
    """Replay a full prompt on the pinned base and adapter. Requires confirmation."""
    if not terminal():
        raise typer.BadParameter("Use an interactive terminal.")
    execute(
        "try",
        False,
        lambda: compare(
            review(get_service(), run_id),
            prompt_file.read_text() if prompt_file else None,
        ),
        lambda _: None,
    )


def preview(data):
    if data["recipe"] != "tool-router" or data["metric"] != "json":
        raise ValueError("router-v1 requires a JSON tool-router export.")
    return suite()


def show_preview(rows):
    say("router-v1 · 24 development probes · no tools execute")
    for row in rows:
        say(f"{row['id']}   {row['prompt'].split('refusal uses action. ')[-1]}")
    say("Local execution saves prompts and outputs privately beside the export.")


def challenge_local(data):
    rows = preview(data)
    show_preview(rows)
    folder = Path(data["folder"])
    if not confirm(folder):
        return
    say("Selecting a prompt on 4 separate cases, then running 72 generations.")
    with session(folder) as infer:
        reply = infer({row["id"]: row["prompt"] for row in rows}, control=True)
    challenge_summary(*challenge_report(folder, rows, reply))


@app.command()
def challenge(
    run_id: str,
    suite_name: str = typer.Option("router-v1", "--suite"),
    show: bool = typer.Option(False, "--preview"),
    local: bool = False,
    as_json: bool = typer.Option(False, "--json"),
):
    """Preview a fixed development suite or confirm a local comparison."""
    if suite_name != "router-v1" or show == local or (local and as_json):
        raise typer.BadParameter("Choose --preview [--json] or --local for router-v1.")

    def load():
        data = review(get_service(), run_id)
        return challenge_local(data) if local else preview(data)

    execute(
        "challenge", as_json, load, lambda rows: show_preview(rows) if show else None
    )


def inspect_cases(data):
    say("\nOriginal flags only. No historical generation text.")
    items = sorted(data["cases"], key=lambda c: c["outcome"] != "regressed")
    for i, item in enumerate(items, 1):
        show_case(item)
        if i % 5 == 0 and i < len(items) and input("Enter more · B back > ").strip():
            break


def open_run(item):
    key = item["run_id"]
    if item["stage"] != "COMPLETED":
        say(f"{item['stage']} · uv run train jobs status {key}")
        say(f"uv run train jobs logs {key} --follow")
        return
    data = review(get_service(), key)
    while True:
        summary(data)
        say("\n1  Inspect cases     2  Try a full request")
        if data["recipe"] == "tool-router":
            say("3  Preview challenge and optionally run locally")
        say("A  Files and revision    B  Back    Q  Quit")
        choice = input("Review > ").strip().lower()
        if choice == "q":
            raise typer.Exit()
        if choice in ("b", ""):
            return
        if choice == "1":
            inspect_cases(data)
        elif choice == "2":
            compare(data)
        elif choice == "3" and data["recipe"] == "tool-router":
            challenge_local(data)
        elif choice == "a":
            for k in ("folder", "adapter_url", "revision", "receipt"):
                say(f"{k}   {data[k]}")
        else:
            say("Choose an item from the menu.")


@app.callback()
def home(ctx: typer.Context):
    if ctx.invoked_subcommand:
        return
    if not terminal():
        say(
            "Use uv run specialize runs --json or open an interactive terminal.",
            error=True,
        )
        raise typer.Exit(2)
    while True:
        items = history()
        active = [r for r in items if r["stage"] not in TERMINAL_STAGES]
        exports = [r for r in items if r["stage"] == "COMPLETED" and r["exported"]]
        default = (active or exports or items or [None])[0]
        say("\nSPECIALIZE    /    Local adapter review\n")
        if not default:
            show_runs(items)
            return
        say(f"{default['preset'] or default['model']} · {default['stage']}")
        say(default["run_id"])
        say("Enter  Review    R  All runs")
        say("?  Help          Q  Quit")
        key = input("Choose > ").strip().lower()
        if key == "q":
            return
        if key == "?":
            say(
                "Review reads verified local exports. Replay requires confirmation. "
                "Use uv run train test for a new job."
            )
            continue
        if key == "r" or (not key and len(active) > 1):
            show_runs(items)
            num = input("Run number · Enter back > ").strip()
            if not num.isdecimal() or not 1 <= int(num) <= len(items):
                continue
            default = items[int(num) - 1]
        elif key:
            continue
        try:
            open_run(default)
        except typer.Exit:
            raise
        except ERRORS as exc:
            say(exc, error=True)


def run():
    app()
