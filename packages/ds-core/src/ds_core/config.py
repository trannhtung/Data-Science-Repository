"""Typed YAML configuration."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from ds_core.errors import DsError


class StrictModel(BaseModel):
    """Immutable model that rejects unknown keys, so typos in YAML fail loudly."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def load_config[T: BaseModel](path: Path, model: type[T]) -> T:
    """Load ``path`` and validate it against ``model``."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise DsError(f"Config not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise DsError(f"Invalid YAML in {path}: {exc}") from exc
    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        raise DsError(f"Invalid config {path}:\n{exc}") from exc
