from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from bloom.content import (
    ContentError,
    check_headings,
    h2_headings,
    list_items,
    load_content,
    sections,
    split_frontmatter,
)
from conftest import ROOT, make_content

import importlib.util

_spec = importlib.util.spec_from_file_location("content_check", ROOT / "scripts" / "content_check.py")
content_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(content_check)


def test_fixture_loads_cleanly(content_dir: Path):
    c = load_content(content_dir)
    assert c.errors == {} and c.dsa_errors == [] and len(c.dsa) == 6
    assert [p.slug for p in c.ordered] == ["alpha-app", "beta-app", "gamma-app", "omega-pay", "sigma-ai"]
    assert [p.slug for p in c.classic] == ["alpha-app", "beta-app", "gamma-app"]
    assert [p.slug for p in c.ultimate] == ["omega-pay", "sigma-ai"] and c.missing == ["zeta-live"]
    assert c.projects["omega-pay"].dependencies == ["fakeredis>=2.26,<3", "redis>=5.2,<7"]
    assert c.projects["alpha-app"].dependencies == []
    alpha = c.projects["alpha-app"]
    assert [s.slug for s in alpha.stages] == ["01-hello", "02-tidy", "03-git"]
    s1 = alpha.stages[0]
    assert s1.lesson.title == "Lesson Hello alpha" and s1.lesson.minutes == 5
    assert not s1.lesson.md.startswith("---")
    assert s1.quiz[0].answer == 1 and s1.hints["nudge"] == "Which file?"
    assert s1.test_path is not None and s1.weight == 3
    git = alpha.stages[2]
    assert git.graded is False and git.test_path is None
    assert git.done_when == ["The first thing works", "The second thing works", "The third thing works"]
    assert alpha.stages[1].is_quality and not s1.is_quality


def test_real_journey_loads():
    c = load_content(ROOT / "content", only=[])
    assert [t.key for t in c.journey.classic_tiers] == ["tier-1", "tier-2", "tier-3"]
    assert c.journey.ultimate_tier.key == "ultimate" and c.journey.ultimate_tier.ultimate
    assert c.journey.ultimate.name == "Midnight Bloom"
    assert [lv.key for lv in c.journey.ultimate.levels] == ["moonflower", "starlight", "supernova", "midnight-bloom"]
    assert c.journey.ultimate_order == ["petal-pay", "muse-ai", "spotlight"]
    assert c.journey.levels[0].at == 0


def test_markdown_helpers():
    md = "intro\n## A\none\n```\n## not\n```\n## B\ntwo\n- x\n- [ ] y\n  continued\n1. z\n"
    assert h2_headings(md) == ["A", "B"]
    assert sections(md)["A"].startswith("one")
    assert "## not" in sections(md)["A"]
    assert list_items(sections(md)["B"]) == ["x", "y continued", "z"]
    assert check_headings(md, ["A", "B"], "f") == []
    assert "out of order" in check_headings(md, ["B", "A"], "f")[0]
    assert 'missing the heading(s) "## C"' in check_headings(md, ["A", "C"], "f")[0]
    fm, body = split_frontmatter("---\ntitle: X\nminutes: 4\n---\n\n# Body\n")
    assert fm == {"title": "X", "minutes": 4} and body == "# Body\n"
    assert split_frontmatter("no frontmatter")[0] is None


def _errors(root: Path, slug: str) -> list[str]:
    return load_content(root).errors.get(slug, [])


def test_broken_project_is_left_out_with_clear_errors(tmp_path: Path):
    root = make_content(tmp_path / "c")
    s1 = root / "projects" / "alpha-app" / "stages" / "01-hello"
    (s1 / "lesson.md").write_text((s1 / "lesson.md").read_text(encoding="utf-8").replace("## The idea", "## Idea"), encoding="utf-8")
    (s1 / "quiz.yml").write_text("questions:\n  - q: What is this: a test?\n", encoding="utf-8")
    (s1 / "test_stage.py").unlink()
    c = load_content(root)
    assert "alpha-app" not in c.projects and "beta-app" in c.projects
    errs = "\n".join(c.errors["alpha-app"])
    assert 'stages/01-hello/lesson.md: missing the heading(s) "## The idea"' in errs
    assert "stages/01-hello/quiz.yml: not valid YAML" in errs and 'must be quoted' in errs
    assert "stages/01-hello/test_stage.py: missing, but the stage is graded: true" in errs


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda p: (p / "stages" / "03-git" / "test_stage.py").write_text("x = 1\n"), "present, but the stage is graded: false"),
        (lambda p: (p / "stages" / "99-extra").mkdir(), "99-extra are not listed in project.yml"),
        (lambda p: __import__("shutil").rmtree(p / "reference" / "02-tidy"), "reference/02-tidy/: missing or empty"),
        (lambda p: (p / "intro.md").write_text("## The story\nx\n"), 'intro.md: missing the heading(s)'),
        (lambda p: (p / "stages" / "01-hello" / "hints.yml").write_text("nudge: a\napproach: b\n"), '"almost" must be a non-empty'),
        (lambda p: (p / "stages" / "01-hello" / "brief.md").unlink(), "stages/01-hello/brief.md: file is missing."),
    ],
)
def test_specific_errors(tmp_path: Path, mutate, expected):
    root = make_content(tmp_path / "c")
    mutate(root / "projects" / "alpha-app")
    errs = "\n".join(_errors(root, "alpha-app"))
    assert expected in errs, errs


def test_project_yml_rules(tmp_path: Path):
    root = make_content(tmp_path / "c")
    yml = root / "projects" / "alpha-app" / "project.yml"
    meta = yaml.safe_load(yml.read_text(encoding="utf-8"))
    meta["slug"] = "alpha"
    meta["stages"][0]["weights"] = {"web": 5, "data": 3, "nope": 1}
    meta["stages"][1]["slug"] = "05-tidy"
    meta["color"] = "pink"
    yml.write_text(yaml.safe_dump(meta), encoding="utf-8")
    errs = "\n".join(_errors(root, "alpha-app"))
    assert "slug is 'alpha' but the folder is \"alpha-app\"" in errs
    assert 'weight key "nope" is not a skill' in errs
    assert "weights must add up to 2–6 (they add up to 8)" in errs
    assert "its slug must start with 02-" in errs
    assert "color must be a hex colour" in errs


def test_broken_journey_is_fatal(tmp_path: Path):
    root = make_content(tmp_path / "c", projects=[])
    (root / "journey.yml").write_text("app: {}\nlevels: []\n", encoding="utf-8")
    with pytest.raises(ContentError, match='missing "skills"'):
        load_content(root)


def test_content_check_script(tmp_path: Path, capsys):
    root = make_content(tmp_path / "c")
    assert content_check.main(["--content", str(root)]) == 0
    assert "Content check passed." in capsys.readouterr().out
    (root / "projects" / "beta-app" / "stages" / "02-clean" / "test_stage.py").write_text("def broken(:\n", encoding="utf-8")
    assert content_check.main(["--content", str(root), "beta-app"]) == 1
    out = capsys.readouterr().out
    assert "FAIL  beta-app" in out and "Python syntax error on line 1" in out
    assert content_check.main(["--content", str(root), "nope-app"]) == 1
    assert "content/projects/nope-app/: folder not found." in capsys.readouterr().out
