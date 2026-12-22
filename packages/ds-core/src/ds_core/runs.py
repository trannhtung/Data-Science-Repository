"""Minimal file-based run tracking: one directory per pipeline run."""

import json
import platform
import shutil
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel

from ds_core.io import sha256_file

_TRACKED_PACKAGES = ("ds-core", "numpy", "pandas", "scikit-learn", "scipy")


def _git(root: Path, *args: str) -> str | None:
    git = shutil.which("git")
    if git is None:
        return None
    result = subprocess.run(  # noqa: S603 - fixed executable, no shell
        [git, "-C", str(root), *args], capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else None


def _versions() -> dict[str, str]:
    found = {"python": platform.python_version()}
    for package in _TRACKED_PACKAGES:
        try:
            found[package] = version(package)
        except PackageNotFoundError:
            continue
    return found


@dataclass(frozen=True)
class Run:
    """Directory holding everything needed to understand and repeat one run."""

    path: Path

    @classmethod
    def start(cls, project_root: Path, config: BaseModel, inputs: Iterable[Path]) -> "Run":
        """Create the run directory and record config, code version and input hashes."""
        now = datetime.now(UTC)
        path = project_root / "artifacts" / f"{now:%Y%m%dT%H%M%SZ}_{uuid4().hex[:6]}"
        path.mkdir(parents=True)
        run = cls(path)
        status = _git(project_root, "status", "--porcelain")
        run.save_json(
            "run.json",
            {
                "started_at": now.isoformat(),
                "git_commit": _git(project_root, "rev-parse", "HEAD"),
                # None means "unknown", which is not the same as "clean".
                "git_dirty": None if status is None else bool(status),
                "versions": _versions(),
                "inputs": {str(p.name): sha256_file(p) for p in inputs},
                "config": config.model_dump(mode="json"),
            },
        )
        return run

    def save_json(self, name: str, payload: Any) -> Path:
        """Save strict JSON; NaN raises instead of producing an invalid file."""
        return self.save_text(name, json.dumps(payload, indent=2, allow_nan=False) + "\n")

    def save_text(self, name: str, content: str) -> Path:
        target = self.path / name
        target.write_text(content, encoding="utf-8")
        return target
