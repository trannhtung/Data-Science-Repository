"""Configuration schema."""

from ds_core import StrictModel
from pydantic import Field


class Config(StrictModel):
    seed: int = 42
    incoming_dir: str
    output_dir: str
    max_reject_share: float = Field(default=0.05, ge=0, le=1)
    currencies: tuple[str, ...] = Field(min_length=1)
