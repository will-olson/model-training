"""Loopback-only FastAPI server powering the minimalist localhost UI."""

from .app import create_app

__all__ = ["create_app"]
