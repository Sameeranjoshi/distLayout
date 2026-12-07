"""The tutorial stays true: every chapter runs, passes its own checks and writes its figures.

    python3 -m pytest -q tutorial

The site build itself is checked only when MkDocs is installed (``pip install -e ".[tutorial]"``).
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build  # noqa: E402

CHAPTERS = build.chapters()


def test_every_chapter_in_the_nav_exists():
    nav = (HERE / "mkdocs.yml").read_text()
    names = [chapter.name for chapter in CHAPTERS]
    for name in names:
        assert f"{name}/index.md" in nav, f"{name} is missing from mkdocs.yml nav"
        assert (HERE / name / "page.md").exists(), f"{name} has no page.md"
    assert len(names) == 13


@pytest.mark.parametrize("chapter", CHAPTERS, ids=[c.name for c in CHAPTERS])
def test_chapter_runs_and_checks_itself(chapter, tmp_path):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(HERE.parent)
    result = subprocess.run([sys.executable, str(chapter / "run.py"), str(tmp_path)], cwd=HERE.parent, env=env,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "All checks passed." in result.stdout
    figures = list(tmp_path.glob("*.svg")) + list(tmp_path.glob("*.html"))
    assert figures, f"{chapter.name} wrote no figure"


@pytest.mark.parametrize("chapter", CHAPTERS, ids=[c.name for c in CHAPTERS])
def test_page_includes_only_existing_sections(chapter):
    """Every ``--8<-- "NN_name/run.py:section"`` on a page names a section the script marks."""
    page = (chapter / "page.md").read_text()
    script = (chapter / "run.py").read_text()
    marker = f'--8<-- "{chapter.name}/run.py:'
    start = page.find(marker)
    while start != -1:
        end = page.index('"', start + len(marker))
        section = page[start + len(marker):end]
        assert f"# --8<-- [start:{section}]" in script, f"{chapter.name}: no section {section!r} in run.py"
        start = page.find(marker, end)


@pytest.mark.skipif(importlib.util.find_spec("material") is None, reason="needs mkdocs-material")
def test_site_builds_strictly():
    result = subprocess.run([sys.executable, str(HERE / "build.py")], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (HERE / "_build" / "site" / "index.html").exists()


def test_every_chapter_has_an_api_section():
    """Each chapter names library objects that exist, and the section lists their members."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from api import CHAPTER_API, api_section, lines_for

    chapter_names = [p.name for p in Path(__file__).resolve().parent.iterdir()
                     if p.is_dir() and (p / "run.py").exists()]
    for name in chapter_names:
        assert name in CHAPTER_API, f"{name} has no API section"
        assert "API at a glance" in api_section(name)
        for obj in CHAPTER_API[name]:
            assert lines_for(obj), f"{name}: {obj} lists nothing"


def test_api_reference_lists_every_public_name_once():
    import distlayout
    from api_reference import TOPICS, listed_names

    names = listed_names()
    assert sorted(names) == sorted(distlayout.__all__)
    assert len(names) == len(set(names))
    nav = (HERE / "mkdocs.yml").read_text()
    for slug, _, _, _ in TOPICS:
        assert f"api/{slug}.md" in nav, f"api/{slug}.md is missing from mkdocs.yml nav"
