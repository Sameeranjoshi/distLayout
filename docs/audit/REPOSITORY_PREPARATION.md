# Repository preparation report

> **Status: Infrastructure documentation.** A record of the preparation done on 2026-12-03, starting from commit `e213875`, before the new development scaffold is installed.

## Summary

- Superseded plans are in `docs/archive/`; experiment and prior-art documents carry status banners.
- The explorer page can be regenerated from sources, byte-identical to the page committed before this work.
- Browser tests now work with a chosen Chromium; all test categories pass with no failures.
- `AGENTS.md`, `CLAUDE.md`, a development guide and an experiment index are in place.
- No layout abstraction, public API or research feature was added. The only change under `distlayout/` is a corrected docstring in `mapping.py`.

## H1. Repository before and after

**Before** (`e213875`)

```text
README.md  HANDOFF.md
distlayout/  tests/  examples/
docs/
  FEATURES.md  Machine_Learning_Layouts.md  NESTED_LAYOUTS.md  RESEARCH_ROADMAP.md
  explorer.html                     generated, then edited by hand
  audit/DOCUMENTATION_AUDIT.md
  unified_layout/                   reports, DESIGN_REVIEW.md, roadmap PDF, code, tests, mlir/
```

**After**

```text
README.md  AGENTS.md  CLAUDE.md
distlayout/  tests/  examples/
docs/
  FEATURES.md  DEVELOPMENT.md  Machine_Learning_Layouts.md  NESTED_LAYOUTS.md
  explorer.html                     generated only
  archive/        README.md, HANDOFF.md, RESEARCH_ROADMAP.md, DESIGN_REVIEW.md, roadmap PDF
  audit/          DOCUMENTATION_AUDIT.md, REPOSITORY_PREPARATION.md
  unified_layout/ README.md, EXPERIMENTS.md, reports, code, tests, mlir/, explorer_src/
```

| Change | Files |
|---|---|
| Added | `AGENTS.md`, `CLAUDE.md`, `docs/DEVELOPMENT.md`, `docs/archive/README.md`, `docs/unified_layout/README.md`, `docs/unified_layout/EXPERIMENTS.md`, this report, `docs/unified_layout/explorer_src/` (5 files), `tests/browser.py`, `tests/test_explorer_page.py` |
| Moved | `HANDOFF.md`, `docs/RESEARCH_ROADMAP.md`, `docs/unified_layout/DESIGN_REVIEW.md`, `docs/unified_layout/distLayout_RESEARCH_ROADMAP_A4.pdf`, all into `docs/archive/` with the same names |
| Updated: documents | `README.md`, `docs/FEATURES.md`, `REPORT.md`, `THREE_MAPS.md`, `STENCIL_EXPERIMENT.md`, `EXPLORER.md`, `NESTED_LAYOUTS.md`, `Machine_Learning_Layouts.md`, the audit |
| Updated: code and config | `examples/gallery.py`, `gen_artifacts.py`, `tests/test_viz.py`, `tests/test_combinations.py`, `test_explorer.py`, `test_stencil.py`, `test_phase1.py`, `distlayout/mapping.py` (docstring), `.gitignore` (`.venv/`) |
| Kept where they were | All experiment code, reports and `mlir/`; `probe.py`, `probe2.py`; the two prior-art studies; `docs/unified_layout/explorer.html` (redirect) |

The experiments were not moved: they import each other by path, and `gallery.py` now reads `explorer_src/`.

## H2. Documentation reconciliation

| Original document | Classification | Action taken | Current location | Reason |
|---|---|---|---|---|
| `README.md` | Active documentation | Fixed the document table and test description; noted generated page, experimental tabs, unverified comparison sources | unchanged | Library guide |
| `docs/FEATURES.md` | Active documentation | Added section 9 for experiments; clarified the "storage vs compute layout" row | unchanged | Single status list |
| `HANDOFF.md` | Superseded planning (partly infrastructure) | Banner; archived. Invariants and conventions moved to `AGENTS.md`, pitfalls and environment to `DEVELOPMENT.md` | `docs/archive/` | Its task order is out of date |
| `docs/RESEARCH_ROADMAP.md` | Superseded planning; historical rationale | Banner only, body unchanged; archived | `docs/archive/` | A new roadmap is coming |
| Roadmap PDF | Superseded planning | Archived; status recorded in the archive index | `docs/archive/` | A PDF cannot take a banner |
| `DESIGN_REVIEW.md` | Historical design rationale | Banner; archived | `docs/archive/` | Its proposals and leanings are not decisions |
| `NESTED_LAYOUTS.md` | Historical design rationale | Banner: what was adopted and revised | unchanged | Referenced evidence on AIR rules |
| `Machine_Learning_Layouts.md` | Historical rationale; future ideas | Banner: idea 5 done, ideas 1–4 not | unchanged | Prior art |
| `REPORT.md` | Experimental evidence | Banner and errata | unchanged | Placed artifacts and the race in `air_emit.py` needed saying |
| `THREE_MAPS.md` | Experimental evidence | Banner and erratum | unchanged | "No worker → PE direction" was wrong |
| `STENCIL_EXPERIMENT.md` | Experimental evidence | Banner and a later note | unchanged | The library's halo support was not mentioned |
| `EXPLORER.md` | Infrastructure documentation | Banner; source-and-generated table | unchanged | The generation path changed |
| `mapping.py` docstring | Active documentation | Corrected | unchanged | `OwnerMap` already allows several pieces per PE |
| `DOCUMENTATION_AUDIT.md` | Historical record | Added "snapshot" note; body unchanged | unchanged | Its paths are as of `641928d` |

**Completed proposals** are listed with their implementation and tests in section 3 of the audit. In short:

- **In the library:** layout composition (`nest`), per-piece overrides, class counting, the basic `fit` check.
- **Experimental only, not library features:** compute assignment, the stencil's offset accesses, the explorer's compute tab, the Phase 1 placement kernel.
- **Still open:** redistribution, uneven or halo owner maps on AIR, a `#dist.layout` parser, soak mode, and everything proposed in the design review beyond M0.

**A correction to the audit:** it called the README's "about 1,600 cases in about 15 s" stale. That sentence is about the combination suite alone, which runs 1,956 cases (1,663 passing, 293 skipped without AIR or a browser) in about 20 s. The README now says so.

## H3. Preserved research evidence

[`../unified_layout/EXPERIMENTS.md`](../unified_layout/EXPERIMENTS.md) gives each one's question, commit, files, tests, results, limits and commands.

| Experiment | Kind | Commit |
|---|---|---|
| Hierarchical spatial layout (segment, herd, PE) | Experimental feasibility | `883d33b` |
| Phase 1: independent data and placement (now has a written record) | Experimental feasibility | `80f3227` |
| Three independent mappings | Experimental feasibility | `e12061d` |
| Stencil accesses and communication planning | Experimental feasibility | `cf1714c` |
| Unified explorer tabs | Experimental tooling | `e1f7933` to `cf1714c` |
| AIR emission demonstrations (eltwise, owner maps, halos, ghosts) | **Library functionality**, built but not executed | — |

## H4. Infrastructure stabilization

**Explorer generation**

- The two hand-added tabs now live in `docs/unified_layout/explorer_src/`. `examples/gallery.py` splices them into the data-layout page from `viz.render_explorer`. `viz.py` and its public functions are unchanged.
- Regeneration with AIR reproduced the previously committed page byte for byte.
- `gen_artifacts.py` now writes into the source file, not the generated page.
- **Behaviour change in the script:** without MLIR-AIR it now refuses to overwrite `docs/explorer.html`, because that would silently drop the MLIR tabs. Another output path still works.

**Regression test** (`tests/test_explorer_page.py`, no browser or AIR needed): regeneration must match the committed page in everything but the MLIR text, and the tabs and controls must be present. Checked by mutation: a hand edit to the page and a source change without regeneration both fail it.

**Browser tests**

- `tests/browser.py` is the one availability check. All browser tests honour `CHROMIUM`.
- No Node, Playwright or browser: skip, with the reason. `CHROMIUM` set but unable to start: failure.

**Other:** two experiment test files failed at collection on a clean install without `numpy`; they now skip.

## H5. Verification

**Environment:** compute node `notch165`; Python 3.12.12; pytest 9.1.1; numpy 2.5.3; Node 22.23.2; Playwright 1.66.0-alpha; Google Chrome 157; MLIR-AIR local build at `821dcbd7`, with uncommitted changes. No packages were installed into the working environment; a throwaway virtualenv in a scratch directory was used to check the install steps.

| Category | Before | After |
|---|---|---|
| A. Library (`pytest`) | 1806 passed, 301 skipped | 1825 passed, 301 skipped (19 new tests) |
| B. Hierarchy (`tests/test_tree.py`) | 30 passed | 30 passed |
| C. Experiments | 28 passed, 3 skipped | 28 passed, 3 skipped |
| D. AIR (`tests` + experiments) | 1884 passed, 278 skipped | 1903 passed, 278 skipped |
| E. Browser tests, Playwright's default Chromium (not installed) | **4 failed** | skip with the reason |
| F. Browser tests, `CHROMIUM` set | **2 failed** (the two in `tests/` ignored it) | 5 passed |
| G. Everything (AIR + browser) | **4 failed**, 1884 passed, 274 skipped (no `CHROMIUM`) | 1907 passed, 274 skipped, 0 failed (with `CHROMIUM`) |
| Examples and experiment scripts | all exit 0 | all exit 0 |

Exact commands are in [`../DEVELOPMENT.md`](../DEVELOPMENT.md).

**The 274 skips with everything available** are combination-suite filters, not missing dependencies: random layouts that are not placements (123), not emittable (113, mostly uneven or looped owner maps AIR emission refuses), or outside a check's 1-D, unreplicated scope (38).

**Also checked:** relative Markdown links resolve; the `distlayout/` diff since `e213875` is the one docstring; a clean install with `pip install -e ".[test]"` passes the library tests.

**Not verified**

- Installing Playwright, and installing an MLIR-AIR wheel (existing copies were used).
- The AIR placement-pass run behind `mlir/*placed.mlir` (needs `air-opt`).
- A visual inspection of the page. It is byte-identical to the previous one and passes the browser tests.
- Anything compiled for or run on an NPU.

## H6. Readiness for scaffold installation

**Ready.** `docs/unified_layout/development/` does not exist and nothing occupies that path.

**Do at installation**

1. In `AGENTS.md` ("Which document to believe", item 3) and `docs/unified_layout/README.md`, replace "not installed yet" with a link.
2. Make the scaffold's `CLAUDE_BOOTSTRAP.md` and `AGENT_WORKFLOW.md` add to root `AGENTS.md`, not restate or contradict it. Check conventions such as commit and push rules.
3. Keep `STATUS.md` to milestone progress; `docs/FEATURES.md` stays the feature inventory.
4. Keep test files out of `development/`, or know that `pytest docs/unified_layout` will collect them.

**Conflicts between the stated direction and the code** (facts to design around, not changed here)

| Stated direction | What exists |
|---|---|
| Construct with `Layout(decomposition, mapping)` | `distlayout.Layout` already exists as the **tree** node `Layout(cut, map, level, inner, overrides)`. The two-argument call works, but `bind(source, layout)` raises `TypeError`; flat layouts use `bind(source, cut, map)`, trees `bind_tree` |
| One generic `Map` abstraction | `Map` is a function returning a `Mapping` (axis placement). `OwnerMap` and `TableMap` are separate classes with no shared base |
| Domains independent of data | Iteration spaces and PE arrays are written `DataSource(None, shape)` |
| Control at every hierarchy level | Trees allow any depth, but a PE holding several pieces cannot have inner layouts, and trees are not emitted to AIR |
| Serialization | `to_attr` writes text; there is no parser |
| Explorer reflects the same semantics | The data tab ports the algebra to JavaScript; the two experimental tabs use their own mapping tables |

**Documents the scaffold should reference:** `docs/FEATURES.md`, `README.md`, `AGENTS.md`, `docs/DEVELOPMENT.md`, `docs/unified_layout/EXPERIMENTS.md`; for background, `docs/archive/DESIGN_REVIEW.md` (vocabulary, open questions) and the audit (term conflicts, forgotten ideas).

**Baseline tasks complete, with evidence**

- Baseline reproduced, including the AIR tests of the experiments (H5; `test_air_real.py` and `test_phase1.py`: 26 passed).
- Explorer regeneration safe (design review P1).
- Browser tests honour `CHROMIUM`.
- Stale claims corrected; documents classified.

**Baseline tasks incomplete**

- The rest of the design review's M0 list is done except moving experiment checks into `tests/` (its Q10), which was not attempted.
- No exclusivity or shape validation in the spatial helper.
- No execution of any experimental AIR program.

## H7. Remaining architectural questions

1. How does a new `Layout(decomposition, mapping)` relate to the existing tree `Layout`: the same class, or a rename with a compatibility path?
2. Is the one generic `Map` a common protocol over `Mapping`, `OwnerMap` and `TableMap`, or a new type?
3. Which direction is a placement mapping written: physical → logical (today) or logical → physical?
4. What names logical workers and physical PEs? "PE" currently means both, and "placement" has two meanings.
5. Is `Layout.level` a memory name, a hierarchy name, or two fields?
6. Herd coordinates: element offsets (`backends/air.py`) or PE indices (Phase 1)?
7. Is hierarchy depth open (the code) or fixed at two (the L3 → L2 → L1 scope)?
8. May a spatial layout leave PEs unowned? Today every element of a domain must have an owner.
9. At which memory level is "local" judged? The backend reads halos from shared L2.
10. Do the older research criteria that need execution still apply under an AIR-level-only scope?
11. Is redistribution, the November first task, still wanted, and where does it sit?
