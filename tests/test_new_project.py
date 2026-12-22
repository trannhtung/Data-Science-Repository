import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("new_project", ROOT / "scripts/new_project.py")
assert spec is not None
assert spec.loader is not None
new_project = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new_project)

TEMPLATES = sorted(p.parent.name for p in (ROOT / "templates").glob("*/pyproject.toml"))


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    ignore = shutil.ignore_patterns("data", "artifacts", "__pycache__")
    shutil.copytree(ROOT / "templates", tmp_path / "templates", ignore=ignore)
    (tmp_path / "projects").mkdir()
    return tmp_path


@pytest.mark.parametrize("template", TEMPLATES)
def test_project_has_no_template_leftovers(repo: Path, template: str) -> None:
    target = new_project.create_project(repo, template, "my-new-project")
    assert (target / "src/my_new_project/__main__.py").is_file()
    for path in target.rglob("*"):
        assert "tpl" not in path.name
        if path.is_file():
            content = path.read_text()
            assert "tpl_" not in content
            assert "tpl-" not in content


def test_generated_project_runs(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = new_project.create_project(repo, "data-pipeline", "generated-orders")
    monkeypatch.syspath_prepend(str(target / "src"))
    data = importlib.import_module("generated_orders.data")
    pipeline = importlib.import_module("generated_orders.pipeline")
    data.fetch_data(target / "config.yaml")
    assert (pipeline.run(target / "config.yaml") / "metrics.json").is_file()
    assert "generated_orders" in sys.modules


@pytest.mark.parametrize("name", ["Bad-Name", "with space", "../evil", "1abc", "pandas", "class"])
def test_invalid_names_are_rejected(repo: Path, name: str) -> None:
    with pytest.raises(ValueError, match=r"Name|name"):
        new_project.create_project(repo, "tabular-ml", name)
    assert not list((repo / "projects").iterdir())


def test_existing_project_is_never_overwritten(repo: Path) -> None:
    new_project.create_project(repo, "ab-test", "checkout-test")
    with pytest.raises(ValueError, match="in use"):
        new_project.create_project(repo, "tabular-ml", "checkout-test")
