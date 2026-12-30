"""Agent-native CLI mirroring the localhost UI 1:1 (`uv run train ...`)."""

from __future__ import annotations

import json
import sys
import webbrowser
from pathlib import Path
from typing import Any, Optional

import typer

from model_training.core.config import (
    DEFAULT_UI_HOST,
    DEFAULT_UI_PORT,
    PREFILLED_HF_TOKEN_URL,
)
from model_training.core.models import BackendKind, MethodKind, MetricKind, PersistMode
from model_training.service import TrainingService, get_service

app = typer.Typer(
    name="train",
    help=(
        "Out-of-the-box open-source model training CLI.\n\n"
        "Mirrors the minimalist localhost UI (`uv run train ui`) 1:1 and supports "
        "non-interactive `--json` automation for Claude Code, Codex, Antigravity, and Cursor.\n\n"
        "Examples:\n"
        "  uv run train ui\n"
        "  uv run train test\n"
        "  uv run train smoke --json\n"
        "  uv run train recipes list --json\n"
        "  uv run train jobs plan --preset qwen-lora-quick --json\n"
        "  uv run train jobs run --preset nemotron-lora-crm --paid --plan-id PLAN_ID --idempotency-key run-1 --json"
    ),
    no_args_is_help=False,
    invoke_without_command=True,
    add_completion=False,
)

auth_app = typer.Typer(
    help=(
        "Manage Hugging Face access token authentication.\n\n"
        "Examples:\n"
        "  uv run train auth status --json\n"
        "  printf '%s' \"$HF_TOKEN\" | uv run train auth set --stdin\n"
        "  uv run train auth clear"
    ),
    no_args_is_help=True,
)
recipes_app = typer.Typer(
    help=(
        "Inspect pre-built open-source model recipes and job presets.\n\n"
        "Examples:\n"
        "  uv run train recipes list\n"
        "  uv run train recipes list --json\n"
        "  uv run train recipes show nemotron --json"
    ),
    no_args_is_help=True,
)
data_app = typer.Typer(
    help=(
        "Validate training datasets before spending GPU compute.\n\n"
        "Examples:\n"
        "  uv run train data validate --recipe nemotron\n"
        "  uv run train data validate --recipe llama --dataset my.jsonl --method dpo --json"
    ),
    no_args_is_help=True,
)
jobs_app = typer.Typer(
    help=(
        "Plan, launch, monitor, stream logs, cancel, and export training jobs.\n\n"
        "Examples:\n"
        "  uv run train jobs plan --preset qwen-lora-quick --json\n"
        "  uv run train jobs run --preset nemotron-lora-crm --paid --plan-id PLAN_ID --idempotency-key crm-v1 --json\n"
        "  uv run train jobs list --sync --json\n"
        "  uv run train jobs status <run_id> --json\n"
        "  uv run train jobs logs <run_id> --tail 50\n"
        "  uv run train jobs cancel <run_id> --yes\n"
        "  uv run train jobs export <run_id> --json"
    ),
    no_args_is_help=True,
)
eval_app = typer.Typer(
    help=(
        "Offline paired evaluation and local base-vs-adapter inference comparison.\n\n"
        "Examples:\n"
        "  uv run train eval score nemotron examples/after.json --baseline examples/before.json --json\n"
        "  uv run train eval task-select-baseline --pack recipes/sql-query --manifest-sha256 SHA256 --predictions selection.json --json\n"
        "  uv run train eval task-locked-score --pack recipes/sql-query --manifest-sha256 SHA256 --baseline before.json --candidate after.json --json\n"
        "  uv run train eval compare <run_id> --prompt \"Your task here\" --json"
    ),
    no_args_is_help=True,
)

app.add_typer(auth_app, name="auth")
app.add_typer(recipes_app, name="recipes")
app.add_typer(data_app, name="data")
app.add_typer(jobs_app, name="jobs")
app.add_typer(eval_app, name="eval")


def _emit(payload: Any, as_json: bool) -> None:
    if as_json:
        if hasattr(payload, "model_dump"):
            payload = payload.model_dump(mode="json")
        elif isinstance(payload, list):
            payload = [x.model_dump(mode="json") if hasattr(x, "model_dump") else x for x in payload]
        typer.echo(json.dumps(payload, indent=2))
        return
    if isinstance(payload, str):
        typer.echo(payload)


def _fail(message: str, *, hint: str | None = None, as_json: bool = False, code: int = 1) -> None:
    if as_json:
        typer.echo(json.dumps({"error": message, "hint": hint}, indent=2), err=True)
    else:
        typer.echo(f"Error: {message}", err=True)
        if hint:
            typer.echo(f"  {hint}", err=True)
    raise typer.Exit(code=code)


def _svc() -> TrainingService:
    return get_service()


def _lora_override(r: str | None, alpha: str | None, targets: list[str] | None) -> dict | None:
    """Parse the three all-or-nothing CLI options without echoing their contents."""
    import re

    from pydantic import ValidationError
    from model_training.catalog import LoraOverride

    if r is None and alpha is None and not targets:
        return None
    message = "Provide --lora-r, --lora-alpha, and at least one valid --lora-target together."
    if r is None or alpha is None or not targets or not re.fullmatch(r"[0-9]+", r) or not re.fullmatch(r"[0-9]+", alpha):
        raise ValueError(message)
    try:
        return LoraOverride(r=int(r), alpha=int(alpha), target_modules=targets).model_dump()
    except (ValidationError, ValueError):
        raise ValueError(message) from None


@app.callback()
def main_callback(ctx: typer.Context) -> None:
    """Run the interactive menu in a terminal, or show help in scripts."""
    if ctx.invoked_subcommand is None:
        from model_training.cli.menu import is_terminal
        if is_terminal():
            cmd_menu()
        else:
            typer.echo(ctx.get_help())


@app.command("menu")
def cmd_menu() -> None:
    """Open the numbered interactive launcher."""
    from model_training.cli.menu import run
    try:
        run(_svc(), lambda: cmd_ui(port=DEFAULT_UI_PORT, no_open=False))
    except (typer.Abort, KeyboardInterrupt, EOFError):
        typer.echo("\nMenu closed. Remote jobs continue until canceled.")
    except ValueError as exc:
        _fail(str(exc))


# ── UI & MCP Entrypoints ──────────────────────────────────────────────────


@app.command("demo")
def cmd_demo(as_json: bool = typer.Option(False, "--json")):
    """Recompute a recorded Qwen pilot offline. No token, weights or GPU needed."""
    from model_training.cli.quick import demo
    from model_training.recipes import RecipeRegistry
    try:
        demo(RecipeRegistry(), as_json, _emit)
    except (OSError, ValueError, KeyError) as exc:
        _fail(str(exc), as_json=as_json)


@app.command("test")
def cmd_test() -> None:
    """Preview three Quick jobs, approve one paid run, and inspect verified evidence."""
    from model_training.cli.recommended import run
    from model_training.core.auth import redact_secrets
    try:
        run(_svc())
    except (typer.Abort, KeyboardInterrupt, EOFError):
        typer.echo("\nDetached. Remote jobs continue until canceled.")
    except ValueError as exc:
        _fail(
            str(exc),
            hint=(
                "uv run train demo --json\n  uv run train jobs plan --preset orchestrator-tool-router-quick --json"
                if "interactive terminal" in str(exc)
                else None
            ),
        )
    except Exception as exc:
        _fail(redact_secrets(str(exc)), hint="If submission was interrupted, check train jobs list --sync before retrying.")


@app.command("quick")
def cmd_quick(
    preset: str = "qwen-small-intent",
    dataset: Optional[Path] = None,
    seed: int = typer.Option(42, min=0, max=2147483647),
    budget: Optional[float] = typer.Option(None, min=0.01),
    paid: bool = typer.Option(False, "--paid", help="Ask for confirmation after showing the live quote."),
    connect: bool = typer.Option(False, "--connect", help="Prompt for a session-only token even if configured."),
):
    """Get a live quote or interactively train, wait, export and score a Quick preset."""
    from model_training.cli.quick import interactive
    from model_training.core.auth import redact_secrets
    try:
        interactive(_svc(), preset, dataset, seed, budget, paid, connect)
    except (typer.Abort, KeyboardInterrupt, EOFError):
        _fail("Interrupted. Remote jobs continue until canceled.")
    except Exception as exc:
        _fail(redact_secrets(str(exc)), hint="If submission was interrupted, check train jobs list --sync before retrying.")


@jobs_app.command("evidence")
def cmd_evidence(run_id: str, as_json: bool = typer.Option(False, "--json")):
    """Verify and summarize an exported adapter, including its Hub locations."""
    from model_training.cli.quick import show_delivery
    from model_training.guided import evidence
    try:
        report = evidence(_svc(), run_id)
    except (KeyError, ValueError, OSError) as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(report, True)
    else:
        show_delivery(report)


@app.command("ui")
def cmd_ui(
    port: int = typer.Option(DEFAULT_UI_PORT, "--port", help="Loopback port for the localhost UI."),
    no_open: bool = typer.Option(False, "--no-open", help="Do not automatically open the browser."),
) -> None:
    """Launch the minimalist localhost UI (bound strictly to 127.0.0.1).

    Examples:
      uv run train ui
      uv run train ui --port 8430 --no-open
    """
    import uvicorn

    from model_training.api.app import create_app

    url = f"http://{DEFAULT_UI_HOST}:{port}"
    typer.echo(f"Starting model-training localhost UI at {url}")
    if not no_open:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    uvicorn.run(create_app(_svc()), host=DEFAULT_UI_HOST, port=port, log_level="warning")


@app.command("mcp")
def cmd_mcp() -> None:
    """Start the local stdio MCP server for Claude Code, Codex, Antigravity, and Cursor.

    Examples:
      uv run train mcp
    """
    from model_training.mcp.server import run_mcp_server

    run_mcp_server(_svc())


@app.command("smoke")
def cmd_smoke(
    out: Optional[Path] = typer.Option(None, "--out", help="Fresh output directory for smoke artifacts."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Run the free offline CPU miniature Qwen3 LoRA smoke test (no token required).

    Examples:
      uv run train smoke
      uv run train smoke --out runs/tiny --json
    """
    try:
        res = _svc().run_smoke(out)
    except Exception as exc:
        _fail(str(exc), hint="Use a fresh output folder: uv run train smoke --out runs/smoke-1", as_json=as_json)
    if as_json:
        _emit(res, True)
    else:
        typer.echo(f"CPU smoke passed ({res.get('updates', 0)} updates)")
        typer.echo(f"output_dir: {res.get('output_dir')}")
        typer.echo(f"loss: {res.get('initial_loss')} -> {res.get('final_loss')}")


# ── Auth Commands ─────────────────────────────────────────────────────────


@auth_app.command("status")
def cmd_auth_status(
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Verify Hugging Face authentication, Jobs API reachability, and gated-model access.

    Examples:
      uv run train auth status
      uv run train auth status --json
    """
    status = _svc().auth_status()
    if as_json:
        _emit(status, True)
        return
    if not status.authenticated:
        typer.echo("authenticated: false")
        typer.echo(f"create_token_url: {PREFILLED_HF_TOKEN_URL}")
        typer.echo("next: uv run train menu (session only), or pipe a token to train auth set --stdin --persist env")
        return
    typer.echo("authenticated: true")
    typer.echo(f"username: {status.username}")
    typer.echo(f"source: {status.source}")
    typer.echo(f"token: {status.token_masked}")
    typer.echo(f"jobs_available: {status.jobs_available} ({status.hardware_count} flavors)")
    for mc in status.model_access:
        badge = "ok" if mc.accessible else "blocked"
        extra = f" -> accept terms at {mc.consent_url}" if mc.consent_url else ""
        typer.echo(f"  model {mc.key} ({mc.repo}): {badge}{extra}")
    for w in status.warnings:
        typer.echo(f"warning: {w}", err=True)


@auth_app.command("set")
def cmd_auth_set(
    token: Optional[str] = typer.Option(None, "--token", hidden=True),
    stdin: bool = typer.Option(False, "--stdin", help="Read token securely from stdin."),
    persist: PersistMode = typer.Option("memory", "--persist", help="Storage mode: memory (session only), env, or hf."),
    no_verify: bool = typer.Option(False, "--no-verify", help="Skip live Hub verification."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Configure and verify a token; saving it for later requires --persist env or hf.

    Examples:
      printf '%s' "$HF_TOKEN" | uv run train auth set --stdin --persist env
      uv run train auth set --stdin --persist hf --json
    """
    if token is not None:
        typer.echo("Warning: --token may expose credentials in shell history and process lists; prefer --stdin.", err=True)
    if token is not None and stdin:
        _fail("Choose either --token or --stdin.", as_json=as_json)
    raw = token
    if stdin:
        raw = sys.stdin.read().strip()
    elif raw is None:
        if not sys.stdin.isatty():
            raw = sys.stdin.read().strip()
        else:
            raw = typer.prompt("Hugging Face token", hide_input=True).strip()
    if not raw:
        _fail(
            "No token provided.",
            hint="Pipe your token via stdin: printf '%s' \"$HF_TOKEN\" | uv run train auth set --stdin",
            as_json=as_json,
        )
    try:
        status = _svc().auth_set(raw, persist=persist, verify=not no_verify)
    except Exception as exc:
        from model_training.core.auth import redact_secrets
        _fail(redact_secrets(str(exc).replace(raw, "[redacted]")), hint=f"Create a fine-grained token at {PREFILLED_HF_TOKEN_URL}", as_json=as_json)
    if as_json:
        _emit(status, True)
    else:
        typer.echo(f"connected: {status.username} (source: {status.source}, jobs: {status.jobs_available})")
    if persist == "memory":
        typer.echo("Session-only token is not available after this command exits. Use --persist env to save it.", err=True)


@auth_app.command("clear")
def cmd_auth_clear(
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Remove stored HF_TOKEN from local .env and current session.

    Examples:
      uv run train auth clear
    """
    status = _svc().auth_clear()
    if as_json:
        _emit(status, True)
    else:
        typer.echo("Local HF_TOKEN cleared.")


# ── Recipes Commands ──────────────────────────────────────────────────────


@recipes_app.command("list")
def cmd_recipes_list(
    trainable_only: bool = typer.Option(False, "--trainable-only", help="Only show GPU-trainable recipes."),
    model: Optional[str] = typer.Option(None, "--model", help="Filter by model ID or Hub repository."),
    workflow: Optional[str] = typer.Option(None, "--workflow", help="Filter by workflow recipe key or name."),
    size: Optional[str] = typer.Option(None, "--size", help="Filter by explicitly declared preset tier."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """List all pre-built model recipes and their job presets.

    Examples:
      uv run train recipes list
      uv run train recipes list --trainable-only --json
    """
    from model_training.guided import filtered_recipes
    items = filtered_recipes(_svc(), trainable_only=trainable_only, model=model, workflow=workflow, size=size)
    if as_json:
        _emit(items, True)
        return
    for spec in items:
        gated = " [gated]" if spec.gated else ""
        typer.echo(f"{spec.key:10} {spec.name:22} {spec.repo} ({spec.domain}, {spec.mode}){gated}")
        for p in spec.presets:
            typer.echo(f"           preset: {p.id:20} {p.kind}/{p.method} ({p.backend}) · {p.flavor} · <=${p.budget_usd:g}")


@recipes_app.command("show")
def cmd_recipes_show(
    key: str = typer.Argument(..., help="Recipe key (e.g., qwen, nemotron, llama, liquid)."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Show full specification and presets for one recipe.

    Examples:
      uv run train recipes show nemotron
      uv run train recipes show llama --json
    """
    try:
        spec = _svc().get_recipe(key)
    except KeyError as exc:
        _fail(str(exc), hint="Run: uv run train recipes list", as_json=as_json)
    if as_json:
        _emit(spec, True)
        return
    typer.echo(f"{spec.name} ({spec.key})")
    typer.echo(f"repo: {spec.repo}")
    typer.echo(f"domain: {spec.domain} | metric: {spec.metric} | mode: {spec.mode} | gated: {spec.gated}")
    typer.echo(f"task: {spec.task} -> {spec.goal}")
    typer.echo(f"note: {spec.note}")
    for p in spec.presets:
        typer.echo(f"  - {p.id}: {p.name} ({p.kind}/{p.method}, {p.backend}, {p.flavor}, {p.minutes}m, <=${p.budget_usd:g})")


# ── Data Validation Commands ──────────────────────────────────────────────


@data_app.command("validate")
def cmd_data_validate(
    recipe: str = typer.Option(..., "--recipe", "-r", help="Recipe key to validate against."),
    dataset: Optional[Path] = typer.Option(None, "--dataset", "-d", help="Optional custom JSONL or CSV path."),
    metric: Optional[MetricKind] = typer.Option(None, "--metric", help="Override metric grader."),
    method: MethodKind = typer.Option("lora", "--method", help="Training method (lora, dpo, qlora)."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Validate dataset schema, splits, duplicates, reference targets, and secret patterns.

    Examples:
      uv run train data validate --recipe nemotron
      uv run train data validate --recipe llama --dataset my.jsonl --method dpo --json
    """
    try:
        res = _svc().validate_dataset(recipe, dataset_path=dataset, metric=metric, method=method)
    except KeyError as exc:
        _fail(str(exc), hint="Run: uv run train recipes list", as_json=as_json)
    if as_json:
        _emit(res, True)
        if not res.valid:
            raise typer.Exit(code=1)
        return
    if not res.valid:
        _fail("; ".join(res.errors), as_json=False)
    typer.echo(f"valid: true ({res.train_rows} train, {res.eval_rows} eval)")
    typer.echo(f"metric: {res.metric} | method: {res.method}")
    typer.echo(f"dataset: {res.dataset}")
    typer.echo(f"sha256: {res.data_sha256}")


# ── Jobs Lifecycle Commands ───────────────────────────────────────────────


@jobs_app.command("plan")
def cmd_jobs_plan(
    trackio_project: Optional[str] = typer.Option(None, "--trackio-project"),
    slug: Optional[str] = typer.Option(None, "--slug"),
    sha: Optional[str] = typer.Option(None, "--sha"),
    model_id: Optional[str] = typer.Option(None, "--model"),
    template_override: Optional[str] = typer.Option(None, "--template-override", help="Use task or native chat formatting."),
    lora_r: Optional[str] = typer.Option(None, "--lora-r", help="Explicit LoRA rank; requires alpha and targets."),
    lora_alpha: Optional[str] = typer.Option(None, "--lora-alpha", help="Explicit LoRA alpha; requires rank and targets."),
    lora_targets: Optional[list[str]] = typer.Option(None, "--lora-target", help="Target module name; repeat for each target."),
    seed: int = typer.Option(42, "--seed", min=0, max=2147483647),
    recipe: Optional[str] = typer.Option(None, "--recipe", "-r", help="Recipe key (qwen, nemotron, llama, liquid)."),
    preset: Optional[str] = typer.Option(None, "--preset", "-p", help="Pre-built preset ID (e.g., qwen-lora-quick)."),
    dataset: Optional[Path] = typer.Option(None, "--dataset", "-d", help="Custom JSONL or CSV dataset."),
    metric: Optional[MetricKind] = typer.Option(None, "--metric", help="Override metric grader."),
    method: Optional[MethodKind] = typer.Option(None, "--method", help="Override method (lora, dpo, qlora)."),
    backend: Optional[BackendKind] = typer.Option(None, "--backend", help="Worker backend (peft, trl)."),
    flavor: Optional[str] = typer.Option(None, "--flavor", help="HF Jobs hardware flavor (e.g., l4x1, a100-large)."),
    epochs: Optional[int] = typer.Option(None, "--epochs", min=1, max=5, help="Number of epochs (1..5)."),
    minutes: Optional[int] = typer.Option(None, "--minutes", min=5, max=720, help="Job timeout in minutes."),
    budget: Optional[float] = typer.Option(None, "--budget", help="USD admission budget threshold."),
    through: Optional[int] = typer.Option(None, "--through", min=0, max=7, help="Course pipeline unit cap (0..7)."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Preview a training job plan and live cost quote without spending compute.

    Examples:
      uv run train jobs plan --preset nemotron-lora-crm
      uv run train jobs plan --recipe llama --method dpo --budget 5 --json
      uv run train jobs plan --preset qwen-small-doc-to-json-pilot --lora-r 16 --lora-alpha 32 --lora-target q_proj --lora-target v_proj --json
    """
    try:
        plan = _svc().plan_job(
            sha=sha, slug=slug, trackio_project=trackio_project,
            recipe_key=recipe, model_id=model_id, seed=seed,
            template_override=template_override, lora_override=_lora_override(lora_r, lora_alpha, lora_targets),
            preset_id=preset,
            dataset_path=dataset,
            metric=metric,
            method=method,
            backend=backend,
            flavor=flavor,
            epochs=epochs,
            minutes=minutes,
            budget_usd=budget,
            through=through,
        )
    except Exception as exc:
        _fail(str(exc), hint="Inspect available recipes and presets: uv run train recipes list", as_json=as_json)

    if as_json:
        _emit(plan, True)
        return
    typer.echo(f"plan: {plan.recipe} ({plan.preset_id or 'custom'}) · {plan.kind}/{plan.method} ({plan.backend})")
    typer.echo(f"model: {plan.model_repo}")
    typer.echo(f"hardware: {plan.flavor} · timeout: {plan.minutes}m · budget: ${plan.budget_usd:g}")
    rate_label = "live" if plan.quote.live else "offline-est"
    typer.echo(f"estimated_max_usd: ${plan.quote.estimated_max_usd} ({rate_label}, within_budget={plan.quote.within_budget})")
    typer.echo(f"rows: {plan.train_rows} train, {plan.eval_rows} eval · metric: {plan.metric}")
    for w in plan.warnings:
        typer.echo(f"warning: {w}")
    typer.echo(f"paid_command: {plan.paid_cli_command}")


@jobs_app.command("run")
def cmd_jobs_run(
    plan_id: Optional[str] = typer.Option(None, "--plan-id"),
    model_id: Optional[str] = typer.Option(None, "--model"),
    template_override: Optional[str] = typer.Option(None, "--template-override", help="Use task or native chat formatting."),
    lora_r: Optional[str] = typer.Option(None, "--lora-r", help="Explicit LoRA rank; requires alpha and targets."),
    lora_alpha: Optional[str] = typer.Option(None, "--lora-alpha", help="Explicit LoRA alpha; requires rank and targets."),
    lora_targets: Optional[list[str]] = typer.Option(None, "--lora-target", help="Target module name; repeat for each target."),
    seed: int = typer.Option(42, "--seed", min=0, max=2147483647),
    recipe: Optional[str] = typer.Option(None, "--recipe", "-r", help="Recipe key (qwen, nemotron, llama, liquid)."),
    preset: Optional[str] = typer.Option(None, "--preset", "-p", help="Pre-built preset ID."),
    dataset: Optional[Path] = typer.Option(None, "--dataset", "-d", help="Custom JSONL or CSV dataset."),
    metric: Optional[MetricKind] = typer.Option(None, "--metric", help="Override metric grader."),
    method: Optional[MethodKind] = typer.Option(None, "--method", help="Override method (lora, dpo, qlora)."),
    backend: Optional[BackendKind] = typer.Option(None, "--backend", help="Worker backend (peft, trl)."),
    flavor: Optional[str] = typer.Option(None, "--flavor", help="HF Jobs hardware flavor."),
    epochs: Optional[int] = typer.Option(None, "--epochs", min=1, max=5, help="Number of epochs."),
    minutes: Optional[int] = typer.Option(None, "--minutes", min=5, max=720, help="Job timeout in minutes."),
    budget: Optional[float] = typer.Option(None, "--budget", help="USD admission budget threshold."),
    through: Optional[int] = typer.Option(None, "--through", min=0, max=7, help="Course unit cap (0..7)."),
    paid: bool = typer.Option(False, "--paid", help="Explicitly authorize paid HF Jobs compute."),
    idempotency_key: Optional[str] = typer.Option(None, "--idempotency-key", help="Deduplicate retries with a stable key."),
    trackio_project: Optional[str] = typer.Option(None, "--trackio-project", help="Optional Trackio project name."),
    slug: Optional[str] = typer.Option(None, "--slug", help="Custom private Space slug (course runs)."),
    sha: Optional[str] = typer.Option(None, "--sha", help="Pinned 40-char upstream course commit SHA."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Launch a training job on Hugging Face Jobs (requires --paid).

    Examples:
      uv run train jobs run --preset qwen-lora-quick --paid --plan-id PLAN_ID --idempotency-key run-1 --json
      uv run train jobs run --recipe nemotron --method dpo --budget 8 --paid --plan-id PLAN_ID --idempotency-key crm-dpo-1
    """
    if not paid:
        try:
            plan = _svc().plan_job(
                sha=sha, slug=slug, trackio_project=trackio_project,
                recipe_key=recipe, model_id=model_id, seed=seed,
                template_override=template_override, lora_override=_lora_override(lora_r, lora_alpha, lora_targets),
                preset_id=preset,
                dataset_path=dataset,
                metric=metric,
                method=method,
                backend=backend,
                flavor=flavor,
                epochs=epochs,
                minutes=minutes,
                budget_usd=budget,
                through=through,
            )
        except Exception as exc:
            _fail(str(exc), as_json=as_json)
        if as_json:
            _emit({"preview_only": True, "plan": plan.model_dump(mode="json")}, True)
        else:
            typer.echo("Preview only (no compute requested). Add --paid to submit:")
            typer.echo(f"  {plan.paid_cli_command}")
        return

    try:
        rec = _svc().submit_job(
            plan_id=plan_id,
            recipe_key=recipe, model_id=model_id, seed=seed,
            template_override=template_override, lora_override=_lora_override(lora_r, lora_alpha, lora_targets),
            preset_id=preset,
            dataset_path=dataset,
            metric=metric,
            method=method,
            backend=backend,
            flavor=flavor,
            epochs=epochs,
            minutes=minutes,
            budget_usd=budget,
            through=through,
            paid=True,
            idempotency_key=idempotency_key,
            trackio_project=trackio_project,
            slug=slug,
            sha=sha,
        )
    except Exception as exc:
        _fail(str(exc), as_json=as_json)

    if as_json:
        _emit(rec, True)
        return
    typer.echo(f"submitted {rec.run_id}")
    typer.echo(f"stage: {rec.stage}")
    typer.echo(f"job_id: {rec.job_id}")
    if rec.job_url:
        typer.echo(f"job_url: {rec.job_url}")
    if rec.output_url:
        typer.echo(f"output_url: {rec.output_url}")
    typer.echo(f"receipt: {rec.receipt_path}")
    typer.echo(f"next: uv run train jobs status {rec.run_id}")


@jobs_app.command("list")
def cmd_jobs_list(
    sync: bool = typer.Option(False, "--sync", help="Refresh active job stages from Hugging Face Jobs."),
    status: Optional[str] = typer.Option(None, "--status", help="Filter by stage (e.g., COMPLETED, RUNNING)."),
    recipe: Optional[str] = typer.Option(None, "--recipe", help="Filter by recipe key."),
    limit: int = typer.Option(50, "--limit", min=1, max=500, help="Maximum runs to display."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """List local and synced training runs.

    Examples:
      uv run train jobs list
      uv run train jobs list --sync --json
    """
    runs = _svc().list_runs(sync=sync, status=status, recipe=recipe, limit=limit)
    if as_json:
        _emit(runs, True)
        return
    if not runs:
        typer.echo("No runs recorded yet. Try `uv run train jobs plan --preset qwen-lora-quick`.")
        return
    for r in runs:
        typer.echo(f"{r.run_id:24} {r.stage:12} {r.recipe:10} {r.method:6} {r.flavor:10} {r.job_id or '-'}")


@jobs_app.command("status")
def cmd_jobs_status(
    run_id: str = typer.Argument(..., help="Run ID, prefix, job ID, or path to receipt.json."),
    no_refresh: bool = typer.Option(False, "--no-refresh", help="Read cached local state without hitting HF API."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Check the live status of a training run.

    Examples:
      uv run train jobs status mt-nemotron-abc12 --json
    """
    try:
        rec = _svc().get_run(run_id, refresh=not no_refresh)
    except Exception as exc:
        _fail(str(exc), hint="List runs with: uv run train jobs list", as_json=as_json)
    if as_json:
        _emit(rec, True)
        return
    typer.echo(f"run_id: {rec.run_id}")
    typer.echo(f"stage: {rec.stage}")
    typer.echo(f"job_id: {rec.job_id}")
    if rec.job_url:
        typer.echo(f"job_url: {rec.job_url}")
    if rec.output_url:
        typer.echo(f"output_url: {rec.output_url}")


@jobs_app.command("logs")
def cmd_jobs_logs(
    run_id: str = typer.Argument(..., help="Run ID, prefix, or job ID."),
    tail: Optional[int] = typer.Option(None, "--tail", help="Show only the last N log lines."),
    follow: bool = typer.Option(False, "--follow", "-f", help="Stream logs continuously."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON array of log lines (non-follow mode)."),
) -> None:
    """Fetch or stream redacted logs for a Hugging Face training job.

    Examples:
      uv run train jobs logs mt-qwen-abc12 --tail 100
      uv run train jobs logs mt-qwen-abc12 --follow
    """
    try:
        if follow:
            for line in _svc().stream_logs(run_id):
                typer.echo(line)
            return
        lines = _svc().get_logs(run_id, tail=tail)
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit({"run_id": run_id, "lines": lines}, True)
    else:
        for line in lines:
            typer.echo(line)


@jobs_app.command("wait")
def cmd_jobs_wait(
    run_id: str = typer.Argument(..., help="Run ID to wait on."),
    poll: int = typer.Option(30, "--poll", min=5, max=300, help="Polling interval in seconds."),
    as_json: bool = typer.Option(False, "--json", help="Emit final run record as JSON."),
) -> None:
    """Block until a training job reaches a terminal state (ideal for agents and CI).

    Examples:
      uv run train jobs wait mt-qwen-abc12 --poll 20 --json
    """
    try:
        rec = _svc().wait_for_run(run_id, poll_seconds=poll)
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(rec, True)
    else:
        typer.echo(f"{rec.run_id}: {rec.stage}")
    if rec.stage.upper() != "COMPLETED":
        raise typer.Exit(code=2)


@jobs_app.command("cancel")
def cmd_jobs_cancel(
    run_id: str = typer.Argument(..., help="Run ID to cancel."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip interactive confirmation."),
    as_json: bool = typer.Option(False, "--json", help="Emit updated run record as JSON."),
) -> None:
    """Cancel a running Hugging Face Job immediately.

    Examples:
      uv run train jobs cancel mt-qwen-abc12 --yes --json
    """
    if not yes:
        if not sys.stdin.isatty():
            _fail(
                "Confirmation required in non-interactive mode.",
                hint=f"Re-run with: uv run train jobs cancel {run_id} --yes",
                as_json=as_json,
            )
        if not typer.confirm(f"Cancel remote HF Job for run '{run_id}'?"):
            raise typer.Exit(code=0)
    try:
        rec = _svc().cancel_run(run_id)
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(rec, True)
    else:
        typer.echo(f"{rec.run_id} · provider status {rec.stage} (job_id: {rec.job_id})")


@jobs_app.command("export")
def cmd_jobs_export(
    run_id: str = typer.Argument(..., help="Completed Run ID or receipt.json path."),
    as_json: bool = typer.Option(False, "--json", help="Emit updated run record as JSON."),
) -> None:
    """Download and SHA-verify adapter weights and report.json for a completed run.

    Examples:
      uv run train jobs export mt-nemotron-abc12 --json
    """
    try:
        rec = _svc().export_run(run_id)
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(rec, True)
    else:
        typer.echo(f"exported {rec.run_id}")
        typer.echo(f"adapter: {rec.adapter_path}")
        typer.echo(f"report: {rec.report_path}")


# ── Evaluation Commands ───────────────────────────────────────────────────


@eval_app.command("task-select-baseline")
def task_select_baseline(
    pack: Path = typer.Option(..., "--pack", help="Seven-task pack directory."),
    manifest_sha256: str = typer.Option(..., "--manifest-sha256", help="Separately frozen manifest SHA-256."),
    predictions: Path = typer.Option(..., "--predictions", help="JSON mapping baseline names to selection predictions."),
    as_json: bool = typer.Option(False, "--json", help="Output is always JSON."),
) -> None:
    """Rank supplied baselines on selection rows only; provenance is unverified.

    Example: uv run train eval task-select-baseline --pack recipes/sql-query --manifest-sha256 SHA256 --predictions selection.json --json
    """
    from model_training.eval.task_commands import select_baseline
    try:
        result = select_baseline(pack, manifest_sha256, predictions)
    except Exception as exc:
        _fail(str(exc) if isinstance(exc, ValueError) else "Cannot read or evaluate task selection files.", as_json=as_json)
    _emit(result, True)


@eval_app.command("task-locked-score")
def task_locked_score(
    pack: Path = typer.Option(..., "--pack", help="Seven-task pack directory."),
    manifest_sha256: str = typer.Option(..., "--manifest-sha256", help="Separately frozen manifest SHA-256."),
    baseline: Path = typer.Option(..., "--baseline", help="JSON mapping locked IDs to baseline predictions."),
    candidate: Path = typer.Option(..., "--candidate", help="JSON mapping locked IDs to candidate predictions."),
    baseline_selection: Optional[Path] = typer.Option(None, "--baseline-selection", help="Selection report from task-select-baseline."),
    as_json: bool = typer.Option(False, "--json", help="Output is always JSON."),
) -> None:
    """Score paired locked predictions and apply the pilot pass rule when selection evidence is supplied.

    Example: uv run train eval task-locked-score --pack recipes/sql-query --manifest-sha256 SHA256 --baseline before.json --candidate after.json --json
    """
    from model_training.eval.task_commands import score_locked
    try:
        result = score_locked(pack, manifest_sha256, baseline, candidate, baseline_selection)
    except Exception as exc:
        _fail(str(exc) if isinstance(exc, ValueError) else "Cannot read or evaluate locked task files.", as_json=as_json)
    _emit(result, True)


@eval_app.command("heldout-select-baseline")
def heldout_select_baseline(
    manifest: Path = typer.Option(..., "--manifest", help="Frozen JSON manifest of input hashes."),
    test: Path = typer.Option(..., "--test", help="Separate eval-only test set."),
    train: Path = typer.Option(..., "--train", help="Training and selection dataset."),
    test_groups: Path = typer.Option(..., "--test-groups", help="Test ID-to-family/groups JSON."),
    train_groups: Path = typer.Option(..., "--train-groups", help="Training/selection ID-to-family/groups JSON."),
    predictions: Path = typer.Option(..., "--predictions", help="JSON mapping candidate names to selection predictions."),
    as_json: bool = typer.Option(False, "--json", help="Output is always JSON."),
) -> None:
    """Rank supplied baselines on selection rows; prediction provenance is unverified."""
    from model_training.eval.portfolio import prepare
    from model_training.eval.portfolio_commands import select
    try:
        prepared = prepare(manifest, test, train, test_groups, train_groups)
        result = select(prepared, predictions)
    except Exception as exc:
        _fail(str(exc) if isinstance(exc, ValueError) else "Baseline selection failed", as_json=as_json)
    _emit(result, True)


@eval_app.command("heldout-score")
def heldout_score(
    manifest: Path = typer.Option(..., "--manifest", help="Frozen JSON manifest of metric and input SHA-256 hashes."),
    test: Path = typer.Option(..., "--test", help="Separate eval-only JSONL or CSV test set."),
    train: Path = typer.Option(..., "--train", help="Original training and selection dataset."),
    test_groups: Path = typer.Option(..., "--test-groups", help="Test ID-to-family/groups JSON sidecar."),
    train_groups: Path = typer.Option(..., "--train-groups", help="Training/selection ID-to-family/groups JSON sidecar."),
    baseline: Path = typer.Option(..., "--baseline", help="JSON ID-to-prediction mapping."),
    candidate: Path = typer.Option(..., "--candidate", help="JSON ID-to-prediction mapping."),
    adapter: Optional[Path] = typer.Option(None, "--adapter", help="Optionally check adapter report and artifact integrity."),
    baseline_selection: Optional[Path] = typer.Option(None, "--baseline-selection", help="Unverified selection report JSON."),
    as_json: bool = typer.Option(False, "--json", help="Output is always JSON."),
) -> None:
    """Score paired predictions; selection reports and prediction provenance are unverified."""
    from model_training.eval.portfolio import adapter_config, prepare, score_files
    try:
        prepared = prepare(manifest, test, train, test_groups, train_groups)
        if adapter:
            adapter_config(prepared, adapter)
        if baseline_selection is None:
            result = score_files(prepared, baseline, candidate)
        else:
            from model_training.eval.portfolio_commands import score
            result = score(prepared, baseline, candidate, baseline_selection)
    except Exception as exc:
        _fail(str(exc) if isinstance(exc, ValueError) else "Held-out evaluation failed", as_json=as_json)
    _emit(result, True)


@eval_app.command("heldout-run")
def heldout_run(
    manifest: Path = typer.Option(..., "--manifest", help="Frozen JSON manifest of metric and input SHA-256 hashes."),
    test: Path = typer.Option(..., "--test", help="Separate eval-only JSONL or CSV test set."),
    train: Path = typer.Option(..., "--train", help="Original training and selection dataset."),
    test_groups: Path = typer.Option(..., "--test-groups", help="Test ID-to-family/groups JSON sidecar."),
    train_groups: Path = typer.Option(..., "--train-groups", help="Training/selection ID-to-family/groups JSON sidecar."),
    adapter: Path = typer.Option(..., "--adapter", help="Local exported adapter directory."),
    python: Optional[Path] = typer.Option(None, "--python", help="Python with local inference dependencies."),
    baseline_selection: Optional[Path] = typer.Option(None, "--baseline-selection", help="Unverified selection report JSON."),
    as_json: bool = typer.Option(False, "--json", help="Output is always JSON."),
) -> None:
    """Run offline pinned-base and adapter inference; selection reports are unverified."""
    from model_training.eval.portfolio import generate, prepare
    try:
        prepared = prepare(manifest, test, train, test_groups, train_groups)
        if baseline_selection is None:
            result = generate(prepared, adapter, python=python)
        else:
            from model_training.eval.portfolio_commands import run
            result = run(prepared, adapter, python, baseline_selection)
    except Exception as exc:
        _fail(str(exc) if isinstance(exc, ValueError) else "Held-out evaluation failed", as_json=as_json)
    _emit(result, True)


@eval_app.command("heldout-code")
def heldout_code(
    manifest: Path = typer.Option(..., "--manifest", help="Frozen JSON manifest of input SHA-256 hashes."),
    test: Path = typer.Option(..., "--test", help="Separate eval-only api-snippets JSONL or CSV."),
    train: Path = typer.Option(..., "--train", help="Original training and selection dataset."),
    test_groups: Path = typer.Option(..., "--test-groups", help="Test ID-to-family/groups JSON sidecar."),
    train_groups: Path = typer.Option(..., "--train-groups", help="Training/selection ID-to-family/groups JSON sidecar."),
    baseline: Path = typer.Option(..., "--baseline", help="JSON ID-to-generated-code mapping."),
    candidate: Path = typer.Option(..., "--candidate", help="JSON ID-to-generated-code mapping."),
    image: str = typer.Option(..., "--image", help="Trusted local Docker image pinned by SHA-256 digest."),
    as_json: bool = typer.Option(False, "--json", help="Output is always JSON."),
) -> None:
    """Explicitly run paired untrusted code in isolated containers; results are advisory."""
    from model_training.eval.portfolio import _json, _read, prepare
    from model_training.eval.portfolio_code import compare_predictions
    try:
        prepared = prepare(manifest, test, train, test_groups, train_groups)
        result = compare_predictions(prepared, _json(_read(baseline)), _json(_read(candidate)), image=image)
    except Exception as exc:
        _fail(str(exc) if isinstance(exc, ValueError) else "Isolated code evaluation failed", as_json=as_json)
    _emit(result, True)


@eval_app.command("heldout-code-run")
def heldout_code_run(
    manifest: Path = typer.Option(..., "--manifest", help="Frozen JSON manifest of input SHA-256 hashes."),
    test: Path = typer.Option(..., "--test", help="Separate eval-only api-snippets JSONL or CSV."),
    train: Path = typer.Option(..., "--train", help="Original training and selection dataset."),
    test_groups: Path = typer.Option(..., "--test-groups", help="Test ID-to-family/groups JSON sidecar."),
    train_groups: Path = typer.Option(..., "--train-groups", help="Training/selection ID-to-family/groups JSON sidecar."),
    adapter: Path = typer.Option(..., "--adapter", help="Local exported adapter directory."),
    image: str = typer.Option(..., "--image", help="Trusted local Docker image pinned by SHA-256 digest."),
    python: Optional[Path] = typer.Option(None, "--python", help="Python with local inference dependencies."),
    as_json: bool = typer.Option(False, "--json", help="Output is always JSON."),
) -> None:
    """Run offline pinned-model inference, then explicitly test code in isolated containers."""
    from model_training.eval.portfolio import infer, prepare
    from model_training.eval.portfolio_code import compare_predictions
    try:
        prepared = prepare(manifest, test, train, test_groups, train_groups)
        predictions, metadata = infer(prepared, adapter, python=python)
        result = compare_predictions(prepared, predictions["baseline"], predictions["candidate"],
                                     image=image, metadata=metadata)
    except Exception as exc:
        _fail(str(exc) if isinstance(exc, ValueError) else "Isolated code evaluation failed", as_json=as_json)
    _emit(result, True)


@eval_app.command("score")
def cmd_eval_score(
    recipe: str = typer.Argument(..., help="Recipe key (qwen, nemotron, llama, liquid, inkling)."),
    predictions: Path = typer.Argument(..., help="JSON file mapping eval row IDs to prediction strings."),
    baseline: Optional[Path] = typer.Option(None, "--baseline", help="Optional baseline predictions JSON for paired bootstrap."),
    dataset: Optional[Path] = typer.Option(None, "--dataset", help="Optional custom dataset path."),
    metric: Optional[MetricKind] = typer.Option(None, "--metric", help="Override metric grader."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON (always JSON for score)."),
) -> None:
    """Score predictions offline against a recipe's reference grader and paired bootstrap.

    Examples:
      uv run train eval score nemotron examples/after.json --baseline examples/before.json
      uv run train eval score inkling recipes/inkling/oracle.json --json
    """
    try:
        result = _svc().score_predictions(
            recipe,
            predictions,
            baseline_path=baseline,
            dataset_path=dataset,
            metric=metric,
        )
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    _emit(result, True)


@eval_app.command("compare")
def cmd_eval_compare(
    target: str = typer.Argument(..., help="Exported run ID or local adapter folder path."),
    prompt: str = typer.Option(..., "--prompt", help="Task prompt to compare base vs. adapter."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Run local side-by-side inference comparing the pinned base model and fine-tuned adapter.

    Examples:
      uv run train eval compare mt-nemotron-abc12 --prompt "Log follow-up for Alder 1"
    """
    try:
        result = _svc().compare_adapter(target, prompt)
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(result, True)
    else:
        typer.echo("Baseline:\n" + str(result.get("baseline", "")))
        typer.echo("\nAdapter:\n" + str(result.get("adapter", "")))


experiments_app = typer.Typer(no_args_is_help=True, help="Plan, resume and compare controlled experiments.")
app.add_typer(experiments_app, name="experiments")


@experiments_app.command("sweep")
def experiment_sweep(config: Path, paid: bool = typer.Option(False, "--paid"),
                     approval: Optional[str] = typer.Option(None, "--approval"),
                     as_json: bool = typer.Option(False, "--json", help="Output is always JSON.")):
    """Preview a YAML sweep. Repeat with approval and --paid to run or resume it."""
    import yaml

    from model_training.experiments import Experiment, sweep
    try:
        _emit(sweep(_svc(), Experiment.model_validate(yaml.safe_load(config.read_text())),
                    paid=paid, approval=approval), True)
    except Exception as exc:
        _fail(str(exc), as_json=True)


@experiments_app.command("compare")
def experiment_compare(runs: list[str]):
    """Rank comparable exported runs or paired report files."""
    from model_training.experiments import compare
    try:
        _emit(compare(_svc(), runs), True)
    except Exception as exc:
        _fail(str(exc), as_json=True)


@jobs_app.command("local")
def local_train(recipe: str, revision: str, model: Optional[str] = None,
                dataset: Optional[Path] = None, backend: BackendKind = "peft",
                method: MethodKind = "lora", epochs: int = typer.Option(2, min=1, max=5),
                python: Optional[Path] = None, seed: int = typer.Option(42, min=0, max=2147483647)):
    """Train on local CPU or GPU using a pinned Hub revision. Never submits remote jobs."""
    from model_training.backends.local import train_local
    try:
        _emit(train_local(_svc(), recipe, model, revision, dataset, backend, method, epochs, python, seed=seed), True)
    except Exception as exc:
        _fail(str(exc), as_json=True)


@data_app.command("profile")
def data_profile(recipe: str, dataset: Optional[Path] = None, method: MethodKind = "lora",
                 tokenizer: Optional[Path] = None):
    """Profile a dataset. Optionally check PEFT token limits with a tokenizer.json file."""
    from model_training.eval.validator import profile_rows
    try:
        svc = _svc()
        path = svc.registry.dataset_path(recipe, method, dataset)
        spec = svc.registry.get(recipe)
        _emit(profile_rows(path, spec.metric, method, tokenizer, max(128, spec.generation_limit)), True)
    except Exception as exc:
        _fail(str(exc), as_json=True)


@experiments_app.command("replan")
def replan_command(run_id: str, dataset: Optional[Path] = None, model: Optional[str] = None,
                   epochs: Optional[int] = None):
    """Reproduce a plan or preview a fork with a new model, epoch count or dataset."""
    from model_training.experiments import replan
    try:
        _emit(replan(_svc(), run_id, dataset, model, epochs), True)
    except Exception as exc:
        _fail(str(exc), as_json=True)


@eval_app.command("metric")
def metric_command(recipe: str, predictions: Path, metric: str, dataset: Optional[Path] = None):
    """Score macro_f1 for classes or field_f1 for structured JSON predictions."""
    from model_training.eval import load_rows
    from model_training.eval.metrics import score
    svc = _svc()
    try:
        rows = load_rows(svc.registry.dataset_path(recipe, explicit=dataset), svc.registry.get(recipe).metric)
        _emit(score(rows, json.loads(predictions.read_text()), metric), True)
    except Exception as exc:
        _fail(str(exc), as_json=True)


@data_app.command("fetch")
def fetch_dataset(repository: str, filename: str, revision: str):
    """Cache a pinned Hub dataset file and return its local path for --dataset."""
    import re
    from huggingface_hub import hf_hub_download
    if not re.fullmatch("[a-f0-9]{40}", revision):
        _fail("Expected full dataset commit SHA", as_json=True)
    token, _ = _svc().auth.resolve_token()
    path = hf_hub_download(repository, filename, revision=revision, repo_type="dataset", token=token or False)
    _emit(dict(dataset=path, revision=revision, repository=repository), True)


@app.command("catalog")
def catalog_command():
    """Print available models, tasks and compatible strategies as JSON."""
    _emit(_svc().capabilities(), True)


@app.command("finetune")
def finetune_catalog_command(
    task: str | None = typer.Option(None, "--task", help="Filter by task key."),
    capability: str | None = typer.Option(None, "--capability", help="train, evaluate, or import."),
    as_json: bool = typer.Option(False, "--json"),
):
    """Print the seven-task FineTune catalog with model capabilities."""
    payload = _svc().finetune_catalog()
    if task or capability:
        tasks = []
        for item in payload["tasks"]:
            if task and item["key"] != task:
                continue
            offers = [
                o for o in item["offers"]
                if not capability or o["capability"] == capability
            ]
            if offers:
                tasks.append({**item, "offers": offers})
        payload = {**payload, "tasks": tasks}
    if as_json:
        _emit(payload, True)
        return
    for item in payload["tasks"]:
        typer.echo(f"{item['key']}: {item['title']}")
        for offer in item["offers"]:
            typer.echo(
                f"  {offer['model']} · {offer['tier']} · {offer['capability']}"
                + (f" · {offer['reason']}" if offer["reason"] else "")
            )


stanford_app = typer.Typer(
    help=(
        "Import Stanford lectures, build gold cards, check datasets and review locked cards.\n\n"
        "Examples:\n"
        "  uv run train stanford import --json\n"
        "  uv run train stanford build --json\n"
        "  uv run train stanford check --json\n"
        "  uv run train stanford review --json"
    ),
    no_args_is_help=True,
)
app.add_typer(stanford_app, name="stanford")


@stanford_app.command("import")
def stanford_import(
    source: Optional[Path] = typer.Option(None, "--source", help="Optional local learning-pack or data/ask directory."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """Import the pinned lecture corpus into gitignored data/stanford/."""
    import json as jsonlib
    import shutil
    import tempfile

    from model_training.stanford.corpus import DEFAULT_OUTPUT, PINNED_SHA256, RAW, import_corpus, validate_import
    from model_training.stanford.corrections import resolved_corrections

    try:
        if DEFAULT_OUTPUT.exists():
            payload = {"imported": False, "already_present": True, **validate_import(DEFAULT_OUTPUT)}
        else:
            if source is None:
                tmp = Path(tempfile.mkdtemp(prefix="stanford-src-"))
                try:
                    from urllib.request import urlopen
                    for name in PINNED_SHA256:
                        with urlopen(f"{RAW}/{name}", timeout=60) as response:
                            (tmp / name).write_bytes(response.read())
                    chunks = [jsonlib.loads(line) for line in (tmp / "chunks.jsonl").read_text().splitlines()]
                    manifest = import_corpus(tmp, expected_sha256=PINNED_SHA256, corrections=resolved_corrections(chunks))
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
            else:
                directory = source / "data" / "ask" if (source / "data" / "ask").is_dir() else source
                chunks = [jsonlib.loads(line) for line in (directory / "chunks.jsonl").read_text().splitlines()]
                manifest = import_corpus(source, expected_sha256=PINNED_SHA256, corrections=resolved_corrections(chunks))
            payload = {"imported": True, **manifest}
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(payload, True)
        return
    typer.echo(json.dumps(payload, indent=2))


@stanford_app.command("build")
def stanford_build(as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout.")) -> None:
    """Draft lecture cards and write lecture-check and lecture-advisor datasets."""
    from model_training.stanford.corpus import DEFAULT_OUTPUT
    from model_training.stanford.draft import build_cards
    from model_training.stanford.workspace import write_datasets

    try:
        if not DEFAULT_OUTPUT.exists():
            raise FileNotFoundError("Import the lecture corpus first: uv run train stanford import --json")
        drafted = build_cards()
        payload = {"drafted": drafted, "datasets": write_datasets()}
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(payload, True)
        return
    typer.echo(json.dumps(payload, indent=2))


@stanford_app.command("check")
def stanford_check(as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout.")) -> None:
    """Run quote, split and grounded-metric checks on the drafted cards."""
    from model_training.stanford.workspace import check_cards

    try:
        payload = check_cards()
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(payload, True)
        return
    typer.echo(json.dumps(payload, indent=2))


@stanford_app.command("review")
def stanford_review(
    card_id: Optional[str] = typer.Option(None, "--card", help="Locked card ID to review."),
    decision: Optional[str] = typer.Option(None, "--decision", help="approve, edit or reject."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON to stdout."),
) -> None:
    """List locked cards or record a local review decision."""
    from model_training.stanford.workspace import apply_review, review_list

    try:
        if card_id and decision:
            payload = apply_review(card_id, decision, {})
        else:
            payload = review_list()
            payload["count"] = len(payload["cards"])
    except Exception as exc:
        _fail(str(exc), as_json=as_json)
    if as_json:
        _emit(payload, True)
        return
    typer.echo(json.dumps(payload, indent=2)[:4000])


def run() -> None:
    app()


if __name__ == "__main__":
    run()
