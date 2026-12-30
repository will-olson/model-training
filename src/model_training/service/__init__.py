"""Shared application service layer used identically by CLI, FastAPI UI, and MCP."""

from .training_service import TrainingService, get_service

__all__ = ["TrainingService", "get_service"]
