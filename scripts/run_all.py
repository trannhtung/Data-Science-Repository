"""Run fetch-data and run for all (or selected) templates and projects."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def find_runnables(root: Path) -> dict[str, Path]:
    """Map folder names to folders, for every template and project."""
    return {
        config.parent.name: config.parent
        for parent in ("templates", "projects")
        for config in sorted((root / parent).glob("*/config.yaml"))
    }


def execute(folder: Path) -> bool:
    """Run both pipeline commands inside ``folder``."""
    package = next(p for p in (folder / "src").iterdir() if (p / "__main__.py").is_file()).name
    for command in ("fetch-data", "run"):
        print(f"== {folder.relative_to(ROOT)}: {command}", flush=True)
        result = subprocess.run(  # noqa: S603 - package names come from this repository
            [sys.executable, "-m", package, command], cwd=folder, check=False
        )
        if result.returncode != 0:
            return False
    return True


def main() -> int:
    runnables = find_runnables(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="folder names; default: all")
    args = parser.parse_args()
    if unknown := sorted(set(args.names) - set(runnables)):
        print(f"Unknown: {unknown}, available: {sorted(runnables)}", file=sys.stderr)
        return 2
    failed = [n for n in (args.names or runnables) if not execute(runnables[n])]
    if failed:
        print(f"Failed: {failed}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
