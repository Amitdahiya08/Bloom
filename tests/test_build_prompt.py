from __future__ import annotations

from pathlib import Path

from bloom.build_prompt import build_stage_prompt, workspace_files
from bloom.content import load_content


def test_workspace_files_skips_noise(tmp_path: Path):
    (tmp_path / ".venv" / "lib").mkdir(parents=True)
    (tmp_path / ".venv" / "lib" / "x.py").write_text("", encoding="utf-8")
    (tmp_path / "diary" / "__pycache__").mkdir(parents=True)
    (tmp_path / "diary" / "__pycache__" / "v.pyc").write_text("", encoding="utf-8")
    (tmp_path / "diary" / "views.py").write_text("", encoding="utf-8")
    (tmp_path / "manage.py").write_text("", encoding="utf-8")
    (tmp_path / "db.sqlite3").write_text("", encoding="utf-8")
    assert workspace_files(tmp_path) == ["diary/views.py", "manage.py"]
    assert workspace_files(tmp_path / "missing") == []
    for i in range(200):
        (tmp_path / f"f{i:03}.txt").write_text("", encoding="utf-8")
    assert len(workspace_files(tmp_path)) == 150


def test_prompt_contents(content_dir: Path, tmp_path: Path):
    c = load_content(content_dir)
    p = c.projects["alpha-app"]
    (tmp_path / "alpha").mkdir()
    (tmp_path / "alpha" / "views.py").write_text("", encoding="utf-8")
    text = build_stage_prompt(p, p.stages[1], [p.stages[0]], tmp_path)
    assert 'building "Alpha Garden"' in text and '"Tidy alpha"' in text
    assert "Django app is `alpha`" in text and "`/alpha/`" in text
    assert "Python 3.13, Django 5.2, Django REST Framework 3.16, SQLite" in text
    assert "uv run python manage.py makemigrations" in text
    assert "alpha/views.py" in text
    assert "Once upon a time there was Alpha Garden." in text  # the story
    assert "### Hello alpha" in text and "Build the Hello alpha piece." in text  # passed stage, short
    assert "### Done when" in text  # this stage's full brief, headings nested
    assert "Never give me a whole file or the complete solution" in text
    assert "Save with Git" not in text  # nothing about later stages
    assert "stage 2 of" not in text.lower()
