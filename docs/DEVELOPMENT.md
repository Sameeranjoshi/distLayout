# Development guide

> **Status: Infrastructure documentation.** How to set up, test and regenerate. Commands were run on 2026-12-03 unless marked **not verified**.

## Environment

- Python 3.10 or newer (verified with 3.12). The library has no dependencies.
- Optional, each only for the tests that need it:

| Dependency | Needed for | Without it |
|---|---|---|
| `pytest` | all tests | — |
| `numpy` | experiments (stencil, Phase 1) | those test files skip |
| MLIR-AIR Python (`air.api`) | AIR tests, AIR examples, regenerating `docs/explorer.html` | tests skip; the generator refuses to overwrite the page |
| MLIR-AIR source checkout (`MLIR_AIR_SRC`) | the `IndexExpr` adapter tests | they skip |
| Node, the `playwright` npm package, a Chromium or Chrome binary | browser tests | they skip, and `-rs` shows why |

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[test]"
pip install numpy                      # only for the experiments
```

## Tests

Run from the repository root. A plain `pytest` runs only `tests/` (`testpaths` in `pyproject.toml`); the experiments must be named.

| Category | Command |
|---|---|
| Library | `python3 -m pytest -q` |
| Hierarchical layouts only | `python3 -m pytest -q tests/test_tree.py` |
| Experiments | `python3 -m pytest -q docs/unified_layout` |
| Tutorial (every chapter runs; the site build only with MkDocs installed) | `python3 -m pytest -q tutorial` |
| Explorer generation (no browser or AIR) | `python3 -m pytest -q tests/test_explorer_page.py` |
| AIR-dependent only | `<air env> -m pytest -q tests/test_air_real.py docs/unified_layout/test_phase1.py` |
| Browser only | `<browser env> python3 -m pytest -q -rs tests/test_viz.py::test_page_agrees_with_python tests/test_combinations.py::test_explorer_port_on_random_layouts docs/unified_layout/test_explorer.py` |
| Everything | `<browser env> <air env> -m pytest -q -rs tests docs/unified_layout` |

Baseline on 2026-12-03 with everything available: 1907 passed, 274 skipped, 0 failed. Most of those skips are the combination suite filtering out random layouts a given check does not apply to.

### Browser environment

```bash
export NODE_PATH=/path/to/node_modules        # a directory containing the playwright package
export CHROMIUM=/usr/bin/google-chrome        # optional: use this browser instead of Playwright's download
```

- With `CHROMIUM` unset, the tests use Playwright's own browser, and skip if it is not installed.
- With `CHROMIUM` set, a browser that cannot start is a failure.
- To get Playwright, install it outside the repository (`npm install --prefix <dir> playwright`) and point `NODE_PATH` at `<dir>/node_modules`. **Not verified here**: an existing copy was used.

### AIR environment

On CHPC (Rocky 8, glibc 2.28) the released wheels do not load. Use a local MLIR-AIR build, on a compute node:

```bash
export MLIR_AIR_SRC=$HOME/other/spatialAIR/mlir-air
export PYTHONPATH=$MLIR_AIR_SRC/build/python
$HOME/work/venv_work/bin/python3 -m pytest -q tests docs/unified_layout
```

Verified against that checkout at `821dcbd7`, which had uncommitted changes.

Elsewhere, **not verified here**: install a wheel from `https://github.com/Xilinx/mlir-air/releases/download/latest-air-wheels/` with `--no-deps`, then `numpy ml_dtypes filelock==3.13.1`. The release keeps about a month of nightlies; the first one verified was `94f274f`.

## Tutorial

```bash
pip install -e ".[tutorial]"                               # MkDocs, Material, mkdocstrings: only for the site
python3 tutorial/01_plate/run.py [figure dir]              # one chapter: prints and checks itself
python3 tutorial/build.py                                  # run all chapters, build tutorial/_build/site (git-ignored)
python3 tutorial/build.py --serve                          # live preview
```

`build.py` stages each chapter's `page.md`, `run.py`, captured output and figures into `tutorial/_build/docs`, then runs `mkdocs build --strict`. Pages include code and output from those files, never copies. It also writes the API reference pages (`tutorial/api_reference.py`): one page per topic, names grouped by `distlayout.API_GROUPS`, members limited to `distlayout.API_MEMBERS`; mkdocstrings fills in signatures and docstrings from the code. Material for MkDocs 9 announces end of life on 2027-05-05; its successor, Zensical, reads the same `mkdocs.yml`.

## Examples

```bash
python3 examples/demo.py                                   # five design cases; no AIR
<air env> examples/eltwise_add_with_l2_dist.py             # upstream eltwise add driven by a layout
python3 docs/unified_layout/spatial_proto.py               # experiment: placement tables
python3 docs/unified_layout/three_maps.py                  # experiment: three mappings
python3 docs/unified_layout/stencil.py                     # experiment: stencil (needs numpy)
<air env> docs/unified_layout/air_emit.py                  # experiment: 24 pinned herds
```

Nothing has been compiled for or run on an NPU.

## Generated and source files

| File | Kind | Made by |
|---|---|---|
| `docs/explorer.html` | **generated, committed** | `examples/gallery.py` (needs AIR) |
| `docs/unified_layout/explorer_src/*` | source of the two experimental tabs | by hand; the `ARTIFACTS` block in `spatial_tab.js` by `gen_artifacts.py` |
| `docs/unified_layout/mlir/*.mlir` | recorded AIR output, evidence | `air_emit.py`, Phase 1 and the AIR placement pass, captured once |
| `docs/unified_layout/explorer.html` | hand-written redirect | by hand |

After changing `viz.py`, a preset or anything in `explorer_src/`:

```bash
<air env> examples/gallery.py                              # rebuild the page
python3 -m pytest -q tests/test_explorer_page.py           # page and sources agree
```

Then run the browser tests, and look at the page. Write temporary output outside the repository, for example `python3 examples/gallery.py /tmp/explorer.html`.

## Pitfalls already hit

- **Printing:** `Text` (in `backends/schedule.py`) builds Python source for offsets; its `__eq__` returns a printed condition, so never compare two `Text` values with `==` in test logic. Use `str(...)`.
- **Constant expressions:** `-3` parses as `-(3)`. Treat any `Expr` with no variables as a constant (`o.vars()`), not only `Const`.
- **Operator precedence** in printed expressions: `a - (b + c)` must keep its parentheses; `_atom` decides this.
- **`air.api` gaps** (checked on `94f274f`): `pad_before` / `pad_after` raise `NotImplementedError`; herds beyond 2-D are rejected; a loop bound that depends on a tile coordinate is refused.
- **`gather_runs`** returns runs in local order: owned ids, then ghosts. `GhostPlan.local_csr` assumes the same order.
- **`ghost_load` replays the schedule**, it does not infer it, so it works for any owner table. Do not replace it with an owner-map formula.
- **The explorer's JavaScript duplicates the algebra.** A change to `build`, `plan` or the text functions in `viz.py` needs the matching change in Python; the browser test is the check.
- **`nest` splits pieces, not stacks.** The inner cut's part count must not depend on the piece size.
- **Owner-map tile order:** with several pieces per PE, the stack order is the loop-nest order (`Schedule.slot`), which equals `pieces_at` order only for some maps.
- **Combination tests:** when one fails, first decide whether the code or the oracle is wrong.
