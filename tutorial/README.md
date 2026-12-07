# Tutorial

One heat-diffusion step on a 12x8 plate, from coordinates to placement, built up over eleven chapters and two extensions. Each chapter is a folder with:

- `run.py`: the chapter's code. It prints what the page shows, checks every printed number with `assert`, and, given a directory, writes the chapter's figures there.
- `page.md`: the chapter's page. It includes code and output from `run.py` and its captured output, never copies.

```bash
python3 tutorial/04_bind/run.py                 # run one chapter
python3 tutorial/04_bind/run.py /tmp/figs       # ... and write its figures

pip install -e ".[tutorial]"                    # MkDocs, Material, mkdocstrings (only for the site)
python3 tutorial/build.py                       # build tutorial/_build/site; open its index.html
python3 tutorial/build.py --serve               # live preview at http://127.0.0.1:8000
python3 -m pytest -q tutorial                   # every chapter runs and passes its checks
```

`index.md` is the start page, `mkdocs.yml` the site configuration and navigation, `figures.py` a small SVG helper for chapters that have no bound view to draw. `_build/` is generated and git-ignored.

Chapter E1 needs the MLIR-AIR Python package for its live path (see `docs/DEVELOPMENT.md`); without it, it prints recorded output and says so.
