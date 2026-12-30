"""Local stdio MCP server exposing TrainingService to Claude Code, Codex, Antigravity, and Cursor."""

from .server import create_mcp_server, run_mcp_server

__all__ = ["create_mcp_server", "run_mcp_server"]
