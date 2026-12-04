# Scaffold installation report

> **Status: Infrastructure documentation.** The record of installing `distlayout_development_scaffold.zip` on 2026-12-04, at commit `6e5a8f4`. Documentation only: no file under `distlayout/`, `tests/` or `examples/` changed, and the ZIP itself is not committed.

## 1. Installed tree

```text
docs/unified_layout/development/
    README.md  DESIGN_RECORD.md  DECISIONS.md  ROADMAP.md  STATUS.md
    AGENT_WORKFLOW.md  CLAUDE_BOOTSTRAP.md  INSTALLATION_REPORT.md (new)
    00_baseline/TODO.md
    01_domains_decomposition/TODO.md
    02_maps/TODO.md
    03_layout_binding/TODO.md
    04_hierarchy/TODO.md
    05_verification_constraints/TODO.md
    06_transformations/TODO.md
    07_access_communication/TODO.md
    08_air_python/TODO.md
    09_explorer/TODO.md
    10_examples_stability/TODO.md
    90_future_research/TODO.md
```

All 19 supplied files are present; all twelve task directories are kept. The directory holds no Python or test files, so `pytest docs/unified_layout` collects nothing new.

## 2. Changes to the supplied scaffold

| File | Change |
|---|---|
| `README.md` | Rewritten as the entry point: status banner, authority table, file list; `../DESIGN_REVIEW.md` → `docs/archive/DESIGN_REVIEW.md` |
| `DESIGN_RECORD.md` | Body preserved. Added a dated installation note; design review path updated in the §2 table |
| `DECISIONS.md` | Original table and O01–O09 preserved. D15 marked agreed, with a dated entry. O01–O09 mapped to milestones. Added O10–O25 (questions from the preparation report and the archived review), none answered, plus a cross-reference table |
| `ROADMAP.md` | Original table preserved. Added a table mapping archived M0–M9 to local milestones and their status |
| `STATUS.md` | Updated: 00 complete, 01–10 reconciled and not started, residual items, update log entry. Feature status left to `docs/FEATURES.md` |
| `AGENT_WORKFLOW.md` | Made an addition to root `AGENTS.md`: the short session prompt, a reading order, and steps for testing (via `docs/DEVELOPMENT.md`), AIR evidence levels, `FEATURES.md` updates, and committing or pushing only when asked |
| `CLAUDE_BOOTSTRAP.md` | Marked as a completed record; paths and the commit rule aligned with `AGENTS.md` |
| `00_baseline/TODO.md` | Marked complete, with a completion record, AIR evidence levels and residual items |
| `01`–`10` `TODO.md` | Added a "Reconciliation with the repository" section: existing infrastructure, actual gaps, implementation boundaries, dependencies. The 01 section also lists questions for the design discussion |
| `90_future_research/TODO.md` | Added background pointers; it stays deferred |
| All `TODO.md` | The reading line now starts at root `AGENTS.md` and `docs/FEATURES.md`, with links |

Outside the workspace:
- `AGENTS.md`: the authority list now points at the workspace; reading order and the short prompt.
- `docs/unified_layout/README.md`: "not installed yet" replaced by a link.
- `README.md`: one row in the documents table.

## 3. Baseline milestone

**00 is complete.** The evidence is the preparation work, `00affca` to `6e5a8f4`, detailed in [`00_baseline/TODO.md`](00_baseline/TODO.md):
- documents classified and archived;
- explorer regeneration byte-identical, with a mutation-checked regression test;
- `CHROMIUM` honoured;
- reproduction commands in `docs/DEVELOPMENT.md`;
- public API unchanged;
- **1907 passed, 274 skipped, 0 failed** with AIR and `CHROMIUM` (preparation report, H5).

A recheck at installation without AIR or browser gave 1853 passed, 304 skipped, 0 failed.

AIR evidence covers module construction with real `air.api` only. The placement-pass run is recorded once and not reverified. There is no lowering and no hardware execution.

## 4. Remaining baseline blockers

**None.** These residual items are assigned to later milestones:

| Item | Milestone |
|---|---|
| Experiment oracles still under `docs/` | O25 |
| No spatial exclusivity or footprint checks | 05 |
| Placement pass not reverified; nothing executed | 08 |
| Install steps for Playwright and the AIR wheel unverified | 10 |
| Stale "uniform layouts only" docstring in `backends/air.py` (a production file, left unchanged) | 08 |

## 5. Existing infrastructure by milestone

| Milestone | Main reuse points (details in each TODO) |
|---|---|
| 01 | `DataSource`, `Box`, `IndexSet`, `Block`, `UnevenBlock`, `Decomposition`, `owner_array` |
| 02 | `Grid`, `Mapping` / `Map`, `OwnerMap`, `TableMap` (a duck-typed common protocol), `expr`, `as_placement`, `solve`, `nest`, `refine` |
| 03 | `tree.Layout(cut, map, …)`, `bind`, `bind_tree`, `DistributedView` queries; `three_maps.views` |
| 04 | `Layout.inner` / `overrides` (any depth, per-parent overrides exist), `TreeView`, `spatial_proto.spatial_tree` (the 12×8 running example) |
| 05 | Constructor checks, `validate`, `fit`, `solve` verification, refusals in `nest`, `TreeView`, `to_spec` and the backend |
| 06 | `refine`, `nest`, `flatten`, `renumber`, expression substitution; map replacement in `spatial_tree` and `three_maps` |
| 07 | `plan` / `MaterializationPlan`, `inspect` / `GhostSchedule`, backend `halo_load`; `stencil.py`, `three_maps.py` |
| 08 | `backends/air.py`, `backends/schedule.py`, `eltwise_add_with_l2_dist.py`; `phase1_kernel.py`, `air_emit.py`, `mlir/` |
| 09 | `viz.py` (`to_spec`, JS port), `gallery.py`, `explorer_src/`, `gen_artifacts.py`, `test_explorer_page.py` |
| 10 | `examples/`, `README.md`, `FEATURES.md`, `DEVELOPMENT.md`, `EXPERIMENTS.md`, combination suite |

Several features in the design record already exist under other names:
- `tree.Layout` is already a reusable (decomposition, mapping) pair.
- Per-parent child overrides exist.
- The three map classes share a protocol without a base class.
- `pieces_at`, `held_regions` and `solve` provide preimage and inverse.
- `DataSource(None, shape)` already serves as a domain.

## 6. Outstanding design questions

Listed in [`DECISIONS.md`](DECISIONS.md), each with the milestone that resolves it:

| Question | ID | Milestone |
|---|---|---|
| Original questions | O01–O09 | 01–09 |
| One `Layout` for flat and hierarchical construction | O10 | 03 |
| Protocol or common type | O11 | 02 |
| Explicit map endpoints | O12 | 02 |
| Placement direction | O13 | 04 |
| Workers versus PEs | O14 | 01 |
| `level` as memory or role | O15 | 04 |
| Coordinate conventions | O16 | 01, 04, 08 |
| Holes and partial occupancy | O17 | 04, 05 |
| Hierarchical locality | O18 | 07 |
| Hierarchy depth | O19 | 04, 08 |
| Serialization | O20 | 09 |
| Backward compatibility | O21 | 03 onward |
| Execution criteria | O22 | 08 |
| Redistribution | O23 | 07 or 90 |
| Compute replication | O24 | 05, 07 |
| Moving oracles into `tests/` | O25 | — |

## 7. Readiness for milestone 01

**Ready for a design discussion, not for implementation.** The prerequisite (00) is complete. The TODO lists the code to read, the existing functions, the gaps and four concrete questions. The next session needs decisions on O01, O14 and the enumeration part of O16, and a compatibility stance (O21), before any public API change.

## 8. Recommended first design discussion

**Domain and decomposition semantics (01):**

1. Should `Domain` be a new type, an alias of `DataSource`, or a named `Box`? How does `DataSource(None, shape)` continue to work?
2. Domain identity: by name, by shape, or both? This drives the endpoint checks in 02 and 03.
3. Should piece-local coordinates become a decomposition query?
4. Should there be a public, row-major `coord ↔ linear` enumeration to replace the three private copies?

Bring concrete before/after examples using the existing `Block`, `UnevenBlock` and `owner_array` cases. Then stop for approval.
