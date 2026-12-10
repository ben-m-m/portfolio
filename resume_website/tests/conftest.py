import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import manage  # noqa: E402


@pytest.fixture
def site_dirs(tmp_path, monkeypatch):
    """An empty content/assets tree in tmp_path, with manage.py's path constants pointed at it.

    Templates stay the real ones; nothing is ever written to the real _site/.
    """
    content = tmp_path / "content"
    projects = content / "projects"
    assets = tmp_path / "assets"
    projects.mkdir(parents=True)
    assets.mkdir()
    (content / "site.yaml").write_text("name: Test\n", encoding="utf-8")
    monkeypatch.setattr(manage, "CONTENT", content)
    monkeypatch.setattr(manage, "PROJECTS_DIR", projects)
    monkeypatch.setattr(manage, "ASSETS", assets)
    monkeypatch.setattr(manage, "OUTPUT", tmp_path / "_site")
    return tmp_path

