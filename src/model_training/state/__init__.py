"""Durable run registry (SQLite index + immutable receipt.json artifacts)."""

from .store import RunStore

__all__ = ["RunStore"]
