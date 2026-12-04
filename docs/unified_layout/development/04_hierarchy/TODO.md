# 04 — Hierarchy and per-level mapping

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
03 approved. Resolve O04/O05.

## Objective
Make each level independently configurable and coordinate conventions explicit.

## Work to perform when selected
Inspect TreeView, bind_tree and existing hierarchy implementation. Use 12x8 fabric, four 6x4 segments, six 2x2 actual herds per segment. Distinguish parent-local IDs, global IDs, physical coordinates, origin, footprint and containment. Determine shared child map and possible parent-specific override semantics. Reuse nest equivalent; do not assume arbitrary hierarchy lowerable in AIR.

## Deliverables and tests
Spatial example with segment and herd map variants; parent/child queries, local/global coordinate checks and known convention; hierarchy diagram.

## Completion gate
Each supported level can change its own decomposition/map without implicit rewrite; documented coverage and unsupported cases. No new workload.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Trees** (`distlayout/tree.py`)
  - `Layout.inner` is a shared child layout. `Layout.overrides` `{piece: Layout}` gives a child specific to one parent piece, so **parent-specific overrides already exist**.
  - Depth is open (`test_three_levels`).
  - Each child is an ordinary `DistributedView` over its parent's piece, **in piece-local coordinates**.
- **`TreeView` queries**, all by leaf path. A path holds one coordinate per level, e.g. `((0, 1), (3,))`.
  - `primary_owner(index) → path`, `holders`, `paths()`.
  - `held_regions(path)`, in global coordinates.
  - `local_shape`, `local_index`, `global_index`.
  - `flatten()`, `validate()`, `classes()`.
  - `fit(capacity, element_bytes, depth)`, which reads `level`.
- **Flat composition:** `layouts.nest`. `test_a_uniform_tree_owns_what_nest_owns` ties trees to `nest`.
- **The running example already exists** as `docs/unified_layout/spatial_proto.spatial_tree(array=(12, 8), seg=(6, 4), herd=(2, 2), seg_map=None, herd_map=None)`.
  - The tree has two levels: segment, then herd. The `level` fields are `"segment"` and `"herd"`.
  - The 2×2 PEs of a herd are the leaf piece's region, not a third tree level.
  - Helpers: `placement_table` (origins and sizes), `air_placement`, `herd_body_inverse`, `linear`.
- **Tests**
  - `tests/test_tree.py`: 24 tests covering overrides, mixed trees, three levels, replicated paths, refusals and `fit`.
  - `docs/unified_layout/test_spatial_proto.py`:
    - oracle, footprints tiling exactly, ranks bijective and composing;
    - permuted placement keeps the cuts and moves only the footprints;
    - limit tests.
- **Evidence:**
  - `REPORT.md`;
  - `EXPERIMENTS.md` §1–2;
  - the explorer spatial tab;
  - `gen_artifacts.SEG` and `HERD`, which permute segment and herd maps independently.

### Actual gaps

- **No interior-node query.** Paths must reach a leaf; nothing returns a segment's region or origin (archived design review M3). Origins come only from the experimental `placement_table`.
- **A PE holding several pieces cannot have inner layouts** (`NotImplementedError`).
- **Trees with overrides cannot flatten.** That is by design, but it means they have no single view.
- **Unwritten coordinate conventions:**
  - the enumeration is row-major (last coordinate fastest), while the design record uses an x-fast illustration;
  - axis 0 is drawn as x in the tabs;
  - local versus global is consistent in the code but not documented as a contract (O16).
- **Open semantic questions:**
  - `Layout.level` has two meanings (O15);
  - the placement direction is physical → logical (O13);
  - holes and multi-PE footprints (O17, representation part);
  - hierarchy depth versus the L3 → L2 → L1 AIR scope (O19).
- **No tree-level planning or locality.** Planning across a tree does not exist (`docs/FEATURES.md` §4); that belongs to 07.

### Implementation boundaries

- **In this milestone:**
  - per-level control semantics and coordinate conventions;
  - interior-node queries (region, origin, footprint);
  - the `level` naming decision;
  - the placement-direction decision;
  - the representation of footprints and holes;
  - a spatial example with segment and herd map variants, and a hierarchy diagram.
- **Deferred to later milestones:**
  - legality checks of footprints (05);
  - locality and planning across levels (07);
  - AIR emission of trees (08).
- **Do not rebuild:** `Layout` trees, `overrides`, `TreeView`, `nest`, `flatten`, `fit`. Reuse `spatial_tree` as the reference example instead of writing a new one. Do not replace the six actual herds per segment with virtual groups.

### Dependencies

- **Milestones:** 03.
- **Decisions:**
  - O04 and O05 (representation);
  - O13, O15 and O16 (hierarchy part);
  - O17 (representation) and O19.
- **Environment:** none for the Python; AIR only for checking herd pins (`test_phase1.py`).

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
