# CLAUDE.md

See [AGENTS.md](AGENTS.md) for the canonical operating manual, CLI `--json` workflows, safety rules, and repository map.

## Claude Code Conventions

- Prefer running `uv run train <resource> <verb> --json` directly, or attach the bundled stdio MCP server via:
  ```bash
  claude mcp add model-training -- uv run train mcp
  ```
- Never read `.env` or print `HF_TOKEN` into conversation context. Use `uv run train auth status --json` to inspect token validity and gated model access.
- Before any paid GPU job (`--paid` or `submit_job(paid=True)`), present the `plan_job` quote (flavor, timeout, estimated max USD) and get explicit confirmation.
- Always pass a deterministic `--idempotency-key` so tool retries cannot create duplicate paid HF Jobs.
- For reusable workflows across sessions, symlink or copy `skills/model-training/SKILL.md` into `.claude/skills/model-training/SKILL.md`.
