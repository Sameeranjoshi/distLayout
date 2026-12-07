"""Build the tutorial site.

    python3 tutorial/build.py            run every chapter, stage the pages, build the site
    python3 tutorial/build.py --stage    run and stage only (no MkDocs needed)
    python3 tutorial/build.py --serve    stage, then live preview with ``mkdocs serve``

Each chapter folder holds ``run.py`` and ``page.md``. For every chapter this
script runs ``run.py <stage dir>``, which prints the chapter's output and
writes its figures into the stage directory; the output is saved as
``output.txt`` next to a copy of ``run.py`` and the page. Pages include code
and output from those files (``pymdownx.snippets``), so nothing shown on a
page is copied by hand. It also writes the API reference pages (``api_reference.py``), which
mkdocstrings fills from the code. Then MkDocs builds ``tutorial/_build/site``.

Open ``tutorial/_build/site/index.html`` in a browser; it works without a server.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))        # the repository, for distlayout (used by api.py)
sys.path.insert(0, str(HERE))
REPO = HERE.parent
BUILD = HERE / "_build"
STAGE = BUILD / "docs"
from api import api_section  # noqa: E402
from api_reference import write_pages  # noqa: E402

CHAPTER = re.compile(r"^(\d\d|e\d)_[a-z_]+$")


def chapters():
    """Chapter folders in reading order: 01 ... 11, then e1, e2."""
    found = []
    for path in sorted(HERE.iterdir()):
        if path.is_dir() and CHAPTER.match(path.name) and (path / "run.py").exists():
            found.append(path)
    numbered = []
    extensions = []
    for path in found:
        if path.name.startswith("e"):
            extensions.append(path)
        else:
            numbered.append(path)
    return numbered + extensions


def run_chapter(chapter: Path, stage: Path) -> str:
    """Run one chapter's script, writing its figures into ``stage``; return its output."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO) + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run([sys.executable, str(chapter / "run.py"), str(stage)], cwd=REPO, env=env,
                            capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"{chapter.name}/run.py failed:\n{result.stdout}\n{result.stderr}")
    return result.stdout


def stage_all(verbose: bool = True) -> None:
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    shutil.copy(HERE / "index.md", STAGE / "index.md")
    shutil.copytree(HERE / "assets", STAGE / "assets")
    write_pages(STAGE / "api")
    for chapter in chapters():
        stage = STAGE / chapter.name
        stage.mkdir()
        output = run_chapter(chapter, stage)
        (stage / "output.txt").write_text(output, encoding="utf-8")
        shutil.copy(chapter / "run.py", stage / "run.py")
        page = (chapter / "page.md").read_text(encoding="utf-8")
        (stage / "index.md").write_text(page.rstrip() + "\n" + api_section(chapter.name), encoding="utf-8")
        for extra in sorted(chapter.iterdir()):
            if extra.suffix in (".txt", ".svg", ".png") and extra.name != "output.txt":
                shutil.copy(extra, stage / extra.name)
        if verbose:
            print(f"  ran {chapter.name}/run.py")


def mkdocs(command: str) -> None:
    try:
        import mkdocs  # noqa: F401
    except ImportError:
        raise SystemExit("MkDocs is not installed: pip install -e \".[tutorial]\" "
                         "(or: pip install mkdocs-material \"mkdocstrings[python]\")")
    args = [sys.executable, "-m", "mkdocs", command, "-f", str(HERE / "mkdocs.yml")]
    env = dict(os.environ, NO_MKDOCS_2_WARNING="1")       # Material 9 prints an end-of-life banner
    if command == "build":
        args.append("--strict")
    subprocess.run(args, cwd=HERE, env=env, check=True)


def main(argv) -> None:
    stage_all()
    if "--stage" in argv:
        print(f"staged pages in {STAGE}")
        return
    if "--serve" in argv:
        mkdocs("serve")
        return
    mkdocs("build")
    print(f"open {BUILD / 'site' / 'index.html'}")


if __name__ == "__main__":
    main(sys.argv[1:])
