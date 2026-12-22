"""Create a project from a template: copy the folder and rename the package."""

import argparse
import importlib.util
import keyword
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_IGNORED = shutil.ignore_patterns("data", "artifacts", "__pycache__", ".*_cache", ".venv")


def _names_in_use(root: Path) -> set[str]:
    return {p.name for parent in root.glob("*/*/src/") for p in parent.iterdir() if p.is_dir()}


def create_project(root: Path, template: str, name: str) -> Path:
    """Copy ``templates/<template>`` to ``projects/<name>`` and return the new path."""
    source, target = root / "templates" / template, root / "projects" / name
    available = sorted(p.parent.name for p in (root / "templates").glob("*/pyproject.toml"))
    if template not in available:
        raise ValueError(f"Unknown template {template!r}, available: {', '.join(available)}")
    if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", name):
        raise ValueError("Name must be kebab-case, e.g. customer-churn")
    package = name.replace("-", "_")
    if keyword.iskeyword(package) or package in _names_in_use(root):
        raise ValueError(f"Package name {package!r} is reserved or already in use")
    if importlib.util.find_spec(package) is not None:
        raise ValueError(f"Package name {package!r} would shadow an installed package")
    if target.exists():
        raise ValueError(f"{target} already exists")

    old_dist = f"tpl-{template}"
    old_package = old_dist.replace("-", "_")
    shutil.copytree(source, target, ignore=_IGNORED)
    try:
        (target / "src" / old_package).rename(target / "src" / package)
        for path in target.rglob("*"):
            if path.is_file():
                text = path.read_text(encoding="utf-8")
                text = text.replace(old_dist, name).replace(old_package, package)
                path.write_text(text, encoding="utf-8")
    except Exception:
        shutil.rmtree(target)  # created above, so nothing of the user's is lost
        raise
    return target


def format_project(target: Path) -> bool:
    """Reformat the copy: import order and line breaks depend on the package name."""
    commands = (["check", "--fix-only", "--quiet"], ["format", "--quiet"], ["check", "--quiet"])
    codes = [
        subprocess.run(  # noqa: S603 - fixed commands, path created by this script
            [sys.executable, "-m", "ruff", *command, str(target)], cwd=ROOT, check=False
        ).returncode
        for command in commands
    ]
    return not any(codes)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--name", required=True, help="kebab-case, e.g. customer-churn")
    args = parser.parse_args()
    try:
        target = create_project(ROOT, args.template, args.name)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if not format_project(target):
        print(
            "Warning: `make lint` will report the findings above, please fix them", file=sys.stderr
        )
    package = args.name.replace("-", "_")
    print(f"Created {target.relative_to(ROOT)}. Next steps:")
    print("  uv sync --all-packages")
    print(f"  cd {target.relative_to(ROOT)}")
    print(f"  uv run python -m {package} fetch-data")
    print(f"  uv run python -m {package} run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
