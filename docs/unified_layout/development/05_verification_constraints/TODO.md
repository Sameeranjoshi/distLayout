# 05 — Verification and constraints

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
03 and 04 reviewed. Resolve O06.

## Objective
Check component legality and cross-layout compatibility without optimization/search.

## Work to perform when selected
Inventory existing validation. Separate domain/decomposition checks, map checks, composed compatibility, resource legality and program/backend conditions. Define constraints as declarative predicates or existing equivalent; clarify diagnostics and whether checking requires a bound view. Check coverage, bounds, nonoverlap where required, compatible endpoints and hierarchy footprints. Record constraints that cannot yet be checked.

## Deliverables and tests
Valid and invalid examples with useful diagnostics; tests per component and composed cases; updated feature matrix.

## Completion gate
Reject incompatible configurations reliably without assuming all combinations are legal. No enumeration, pruning engine, SMT or tuning.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Checks at construction or binding**
  - Decompositions: `Block` refuses indivisible extents; `UnevenBlock` checks that its sizes sum to the extent; `Decomposition.check(shape)`.
  - `Mapping.check`: part count equals the grid extent, and every axis is placed or replicated.
  - `OwnerMap`: expressions use existing piece coordinates and land inside the grid; every axis has an expression or is replicated.
  - `TableMap`: entry count, and replicated coordinates equal to 0.
  - Domains and requests: `Grid.check(pe)`; a `DataSource` window must fit its shape.
- **Refusals with a reason**
  - `nest` refuses an inner cut whose part count depends on the piece.
  - `TreeView` refuses overrides naming unknown pieces, incomplete overrides, and several pieces with inner layouts.
  - `viz.to_spec` refuses what it cannot draw.
  - The AIR backend refuses uneven or halo owner maps and non-placements.
- **Whole-object checks by enumeration**
  - `DistributedView.validate()` checks:
    - cover, no overlap;
    - the primary owner holds each element;
    - replicas;
    - the local/global index round trip.
  - `TreeView.validate()` runs this on every node.
  - `TreeView.fit()` / `Fit` checks per-level capacity; halos are not counted yet.
- **Inversion with verification:** `backends/schedule.solve` returns a schedule only after verifying it by enumeration (AGENTS.md invariant), with guards when the map is not invertible. `is_placement` is in the same module.
- **Tests**
  - Refusal tests: `tests/test_core.py::test_rejects`, `tests/test_owner_maps.py::test_owner_map_rejects`, the refusal tests in `tests/test_tree.py`, and `tests/test_viz.py::test_to_spec_rejects_what_it_cannot_draw`.
  - `tests/test_combinations.py`: oracles.
  - Experiment checks: `test_spatial_proto.py::test_limit_every_piece_needs_an_owner`, `test_stencil.py::test_mappings_are_valid` and `test_three_maps.py::test_placement_is_one_worker_per_pe`.
- **Known target limits:** archived design review §8.4 and `docs/DEVELOPMENT.md` "`air.api` gaps":
  - herds are 1-D or 2-D;
  - `air.segment` has no `at=`;
  - padding raises `NotImplementedError`.

### Actual gaps

- **No placement-specific legality** (O17): exclusive and rectangular footprints, multi-PE footprints, holes and reserved tiles. A `TableMap` over several cuts could break rectangularity unnoticed (archived review §2.6, item 5).
- **No cross-layout compatibility check.** Nothing verifies, for example, that data and compute layouts share a worker grid.
- **Diagnostics are exception strings.** They do not identify the failing component in a structured way.
- **No declarative constraints.** `validate` is enumeration-only and meant for small shapes; there is no way to state a constraint as a value.
- **Not modelled:** compute replication semantics (O24), and target (AIR) legality as checkable predicates.

### Implementation boundaries

- **In this milestone:**
  - role-aware legality checks: domain and decomposition, map, composed compatibility, resources;
  - diagnostics that name the component;
  - valid and invalid examples;
  - recording constraints that cannot yet be checked;
  - the `docs/FEATURES.md` update.
- **Deferred to later milestones:**
  - enumeration, pruning, SMT and search (90; D10);
  - transformations (06);
  - backend refusal inside emission (08, which may reuse the same diagnostics);
  - access-dependent legality (07).
- **Do not rebuild:** the existing constructor checks, `validate`, `fit`, or `solve`'s verification.

### Dependencies

- **Milestones:** 03 and 04.
- **Decisions:** O06, O17 and O24 (if compute replication is in scope).
- **Environment:** none. AIR only for target-limit checks.

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
