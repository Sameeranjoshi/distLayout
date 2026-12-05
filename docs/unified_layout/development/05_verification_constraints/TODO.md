# 05 — Verification and constraints

**Status:** **Complete within the revised scope** (accepted by the user 2026-12-05, D31). Committed as "Milestone 05: opt-in spatial placement checks". Not every original objective is done: cross-layout compatibility and access-dependent legality moved to 07 (see the acceptance section).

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

## Design review (2026-12-04, at `bcd07c6`; no code changed)

### Verified by read-only probes (12×8 array; 2×2 segments of 6×4; 3×2 herds of 2×2)

| Case | Status today |
|---|---|
| Distinct pieces overlapping, or outside the domain | prevented: `Block` / `UnevenBlock` partition the extent (refused at bind); `validate()` detects it for any rule |
| Hole: an element of the domain in no piece, or a piece with no worker | prevented (refused at bind); a hole is expressible only by leaving it out of the bound domain |
| Two workers holding one piece (replicated grid axis) | expressible, undetected: `validate()` passes; legal for data |
| Several pieces on one worker, union a box | expressible, accepted (`stacked`) |
| Several pieces on one worker, union not a box (e.g. `OwnerMap(Grid(2), {0: "(t0 + t1) mod 2"})`) | expressible, undetected |
| Idle worker (grid larger than the pieces) | expressible, visible by query (`held_regions == ()`), no check |
| Reserved PEs | expressible as an ordinary worker (M04 representation); not distinguished, and no hardware-independent check needs to distinguish it |
| Multi-PE footprints, even or uneven | expressible; each unstacked worker holds one box by construction |
| Spatial size bounds (herd ≤ k×k PEs, herds per segment) | no predicate; sizes available from `held_regions` |
| Memory capacity | detected by `fit()` (bytes per level; no halos) |
| Child outside its parent piece | prevented by construction (children bound to the piece) |
| Replicated parent level, or replicated child level | expressible, undetected: one PE has two herd paths |
| Stacked parent with children | refused (`NotImplementedError`) |
| "One worker per PE" (experiments) | `BoundMap.is_bijective()` (M02, enumeration); stricter than spatial legality; returns False for a replicated axis of extent 1 |

### Proposal awaiting approval (V1–V10)

Spatial legality is an opt-in predicate over a bound view or tree, assuming the H6 orientation (domain = physical resources, destination = logical groups). Rules: `exclusive` (no element has two holder paths; structural: every node's replicated axes have extent 1), `one_box` (each worker's held regions form one box), `occupied` (no idle worker, can be allowed). Diagnostics name the rule, the path to the node, its level and an example. Generic `validate()` unchanged. Holes and reservations: no new semantics. Capacity bounds, target limits, cross-layout compatibility and compute replication deferred. Details in the M05 design report (V1–V10).

### Architecture review (2026-12-05)

Approved with revisions: V1, V2, V7 (names `spatial.py`, `placement_problems`, `check_placement`, `PlacementProblem`), V8, V9 accepted; V3 accepted subject to verification on every map representation, the extent-one case included; V4 modified (rectangularity is a selectable constraint, rectangular stacking accepted, empty footprints never a problem); V5 modified (idle workers allowed by default); V6 modified (one-owner invariant kept; holes and reservation not resolved, O17 stays partial); V10 accepted with the clarification that cross-layout compatibility, part of the original objective, stays incomplete. Options `require_exclusive=True, require_rectangular=True, require_occupied=False`. No constraint language, policy object, exception hierarchy or change to constructors, maps, hierarchy, AIR, the explorer or experiments.

### Implementation record (2026-12-05, uncommitted, on `main` at `bcd07c6`)

- `distlayout/spatial.py` (new; 156 lines, 89 of code): `PlacementProblem(rule, path, level, detail)` (frozen); `placement_problems(layout, *, require_exclusive=True, require_rectangular=True, require_occupied=False)`; `check_placement` (same options, `ValueError` listing every problem); stable rule ids `"exclusive"`, `"rectangular"`, `"occupied"`. Exported from `distlayout`.
- Semantics:
  - input: a bound `TreeView`, or a `DistributedView` checked as a one-level tree; anything else `TypeError`;
  - `exclusive`: per node, every nonempty piece has one holder, counted from the view's own holder relation (`pieces_at`, built from `pes_of`); a problem names the node (`()` the root); with disjoint pieces and contained children this is "every PE has at most one worker path";
  - `rectangular`: per worker, its nonempty pieces' hull volume equals their summed volume; idle or empty-only workers are never a rectangularity problem; boxes reported in the root frame;
  - `occupied`: per worker, at least one element held;
  - order: root first, then each piece's subtree in piece order; a shared subtree once, under the primary holder of its piece (a representative path);
  - cost: no physical element is enumerated; each distinct node costs O(workers + piece-to-worker holder associations), replicas included, plus one holder lookup per piece with a subtree.
- Exclusivity verification: for `Map`, `OwnerMap`, `TableMap`, `BoundMap` and `Composed` the holder count per piece equals the product of the replicated axes' extents (`IndexMap.pes_of` is the only holder implementation; `BoundMap` and `Composed` forward `replicate`, and `Composed` refuses replication before its last part). The check does not rely on this: it counts the view's holders. No representation was found where the structural reading and the effective holders differ.
- `tests/test_spatial_legality.py` (new, 24 tests): every case of the design table; exclusivity on all five map forms with the structural reading, the oracle and the check agreeing; extent-one replication; rectangular and non-rectangular stacking with the constraint on and off; empty footprints; idle workers by default and required; all eight option combinations on one layout breaking all three rules; replicated parent (one root problem) and replicated child (one problem per segment node); a problem at one level reported at that node only; shared-subtree representative path; interior workers; the reserved-row tree; every spatially invalid example passes `validate()`; flat view equals its one-level tree; `is_bijective` equivalence only without replicated axes; 60 random trees (parent and child maps, overrides, uneven parents) against a PE-enumeration oracle (30 with doubly held PEs, 15 non-box, 19 empty, 13 clean); record, raising form, refusal, the example. Mutations (holder threshold, empty boxes counted, child origin dropped) each fail tests.
- `examples/spatial_legality.py` (new): six text-diagram cases with the constraint choices that change each result.
- `README.md` (vocabulary rows, section "Reading a layout as a placement: spatial checks"), `docs/FEATURES.md` (§4: spatial checks ✅; spatial size bounds and target limits ❌; cross-layout compatibility ❌).
- Not changed: constructors, `bind`, maps, `validate`, `fit`, `classes`, `is_bijective`, tree semantics, AIR, explorer, experiments.
- Commands (`notch165`, Python 3.12.12): new tests failed first (import error), then 24 passed. `python3 -m pytest -q`: 2590 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2674 passed, 274 skipped, 0 failed.
- Not done: cross-layout compatibility (07); spatial size bounds and target legality (08); holes inside a domain and reservation semantics (O17); compute replication (O24).

### 2026-12-05 — acceptance (D31)

- Accepted as built; no further API change. The cost statement was corrected to count holder associations (docstring, README, this record); no algorithmic change.
- Final runs (`notch165`, Python 3.12.12): `python3 -m pytest -q`: 2590 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2674 passed, 274 skipped, 0 failed.
- **Revised scope complete; original objective not complete.** Not done, with destination:
  - cross-layout compatibility (data and compute layouts on one worker grid) and access-dependent legality → 07;
  - target-specific spatial restrictions (herd rank, segment placement, uneven herds in AIR, size bounds, counts, memtile/shim rows, orientation) and capacity with halos → 08;
  - arbitrary holes inside a domain and target-aware reservation → O17, unresolved;
  - compute replication → O24, unresolved;
  - placement problems in the explorer → 09.
- O05, O06 and O17 are not fully resolved (see D31).

## Execution checklist
- [x] Inspect existing implementation and reconcile prior work.
- [x] Identify design decisions, supported cases, and smallest required change.
- [x] Review proposed public API/semantics before implementation, if changes are necessary.
- [x] Implement only approved scope and add focused examples/tests, if authorized.
- [x] Record actual results, limitations, changed files and evidence.
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
Code: `distlayout/spatial.py`. Tests: `tests/test_spatial_legality.py`. Example: `examples/spatial_legality.py`. Documentation: README "Reading a layout as a placement: spatial checks", `docs/FEATURES.md` §4. Decision: D31. Commit: "Milestone 05: opt-in spatial placement checks".
