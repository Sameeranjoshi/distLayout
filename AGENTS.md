# Agent guide

Entry point for any coding agent. Keep it short.

## What this repository is

`distlayout` is a Python library that describes how a tensor (or sparse graph) is cut into pieces and mapped over a logical grid, then derives ownership, local indexing, transfers and MLIR-AIR code. Separately, `docs/unified_layout/` holds **experiments** that reuse it for computation assignment and spatial placement.

## Where things are

| Path | Content |
|---|---|
| `distlayout/` | the library; `distlayout/backends/` is AIR emission |
| `tests/` | library tests |
| `examples/` | examples and the explorer generator |
| `tutorial/` | step-by-step tutorial: one runnable `run.py` and `page.md` per chapter, MkDocs site (`tutorial/build.py`) |
| `docs/unified_layout/` | experimental code, reports and tests (not library code) |
| `docs/unified_layout/development/` | development workspace: design record, decisions, roadmap, status, milestone TODOs |
| `docs/DEVELOPMENT.md` | environment, test and regeneration commands, pitfalls |
| `docs/audit/` | documentation audit and repository preparation report |
| `docs/archive/` | superseded plans |

## Which document to believe

1. **What exists:** the code and its tests, then `docs/FEATURES.md`, the only implementation-status list. Update it in the same commit as any library feature.
2. **Library API:** `README.md` and module docstrings.
3. **Unified-layout development:** the workspace [`docs/unified_layout/development/`](docs/unified_layout/development/README.md).
   - `DESIGN_RECORD.md` preserves the architectural rationale.
   - `DECISIONS.md` records accepted decisions and unresolved questions.
   - `ROADMAP.md` sets the milestone order.
   - `STATUS.md` tracks milestone progress, never features.
   - Each numbered `TODO.md` defines the scope of its task once the user selects it. Work only on the selected one.
4. **Experiment results:** `docs/unified_layout/EXPERIMENTS.md` and the reports it indexes. They are evidence, not a specification or an API.
5. **Not instructions:** `docs/archive/` (historical context), prior-art studies, and any "proposed", "next" or TODO text in experiment reports. Do not implement them unless the user or a selected milestone TODO asks.

Each document with a status banner means what the banner says. When two disagree, the higher item wins.

## Reading order

This file → `docs/FEATURES.md` → the module you will change and its tests. For unified-layout work: `docs/unified_layout/development/README.md`, the files it lists, then only the selected milestone `TODO.md` and the code and experiments it names. A session prompt can be as short as "Read AGENTS.md and the unified-layout development workspace. Work only on `01_domains_decomposition/TODO.md`."; the protocol is in `development/AGENT_WORKFLOW.md`.

## Reusable code or experiment?

Importable from `distlayout` and tested in `tests/` means library. Anything under `docs/unified_layout/` is experimental, even when it has tests. Do not import experiment code from the library.

## Library invariants

- One primary owner per element. Replicas hold copies; `owned_region` is `None` on a replica.
- Every grid axis is placed or replicated. Nothing is implicit.
- Valid extents are exact. Padding is a backend decision and never changes the logical tensor.
- Owner maps invert or are refused with a reason; `solve` never returns an unverified schedule.
- Preserve backward compatibility unless the user decides otherwise.

## Conventions

- Tests are the specification: add a test before or with a feature. Prefer a combination or metamorphic test over many single cases.
- Keep the core free of AIR imports; backend code imports `air` lazily.
- Refuse unsupported input with `NotImplementedError` and say what would be needed. Silent degradation is a bug.
- Do not use the word "fake" in code or tests (use "virtual" or "stand-in").
- Own names and implementation: learn from other tools, do not copy them.
- `docs/explorer.html` is generated: edit the sources, never the page.
- Commits: one logical change, a small title and short bullets. Commit or push only when asked.
- No secrets in the repository.

## Words with more than one meaning

| Word | Meanings in this repository |
|---|---|
| placement | in the library, a `Map` sending each piece to one grid point; in the experiments, logical worker → physical PE |
| worker / PE | preferred terms: a **worker** is a logical grid point, a **PE** a physical tile. Existing library names (`pe` parameters, `Transfer.src_pe`, `MaterializationPlan.pe`) keep their historical meaning, a logical grid point; new APIs say `coord` or worker. Segment and herd are AIR interpretations |
| domain | `Domain(shape, name)`: an integer coordinate space (data, iterations, workers or PEs); not storage, which is `DataSource` |
| rank | `Grid.rank` / `Box.rank` / `Domain.rank` are dimensionality; elsewhere an MPI rank or a linear id (the library calls that a linear index: `linearize`) |
| level | `Layout.level` names a memory (`"L2"`, `"L1"`); the experiments put `"segment"` / `"herd"` there |
| storage vs compute layout | one tensor redistributed between two layouts (not implemented); this is not compute assignment |
| herd coordinate | an element offset in `backends/air.py`; a PE index in the Phase 1 experiment |

## Quick check

```bash
python3 -m pytest -q                          # library
python3 -m pytest -q docs/unified_layout      # experiments
```
