# 04 — Hierarchy and per-level mapping

**Status:** **Complete** (accepted by the user 2026-12-04, D30). Design review, architecture review, implementation record and acceptance below. Committed as "Milestone 04: hierarchy coordinates and interior queries".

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

## Design review (2026-12-04, at `eb40d08`; no code changed)

### Verified by probes (12×8 array, 2×2 segments of 6×4, 3×2 herds of 2×2)

- The `Layout` tree is the structure-preserving hierarchical form; `TreeView.flatten()` is its flat form. Owner of `x` is `(M0(D0(x)), M1(D1(x − origin0)), …)`.
- Per-level replacement works with `dataclasses.replace`: a new segment map keeps `inner` and `cut` as the same objects; a new herd map or herd cut leaves the segment view's layout equal.
- Named pieces, `BoundMap` and `Composed` work at every level; depth 3 (segment, herd, PE) binds and flattens.
- Levels are linked by geometry (a child is bound to its parent piece's size, zero-based, anonymous), not by map endpoints.
- A uniform tree's path concatenated is the flat grid coordinate, and `paths()` order is the flat grid's C order. Flat piece ids are a different coordinate system (cuts merged per axis).
- `overrides` and `children` are keyed by piece (the map's source); paths use destination coordinates. Under a permuted segment map an override stays with the physical block.
- Reconciliation corrections: `held_regions` of an interior path raises "stops above a leaf" (pinned by `test_path_must_reach_a_leaf`); a replicated parent piece may have inner layouts (one subtree, several paths), only a stacked one is refused.
- Inverting a logical → physical map gives a bindable map for a bare placement or one piece coordinate; an `OwnerMap` over 2-D pieces inverts to a 2-D `TableMap`, which `bind` refuses.
- A reserved row can be given to an explicit reserved worker row today (`Grid((2, 3))` over `UnevenBlock(1, sizes=(1, 4, 4))`).

### Proposal awaiting approval

| ID | Proposal (recommended) | Alternative |
|---|---|---|
| H1 | No new hierarchy type or spec-level `nest`; `Layout(inner=, overrides=)` is the hierarchical spec | a `nest(l1, l2, …)` builder |
| H2 | `held_regions`, `local_shape`, `local_index`, `global_index` accept a path to any worker; add `TreeView.subtree(path)` | new method names, leaf queries unchanged |
| H3 | O04 / O16: document and test the identity and coordinate contract; no linear-id API | `TreeView.linearize(path)` |
| H4 | `overrides` stay keyed by piece; documented | keys by destination coordinate |
| H5 | O15: `level` is the level's label; `fit` reads it as a capacity key (documentation only) | a second field |
| H6 | O13: stored map stays pieces → logical workers; logical → physical is a query | bind 2-D tables so any inverse can be stored |
| H7 | O17: footprints are piece regions (`Box`); reserved resources go to an explicit reserved worker; no unowned elements | partial coverage |
| H8 | O19: depth stays open; reference example has two levels, one test adds the PE level | fix depth at three |
| H9 | `nest` with a named source stays deferred | `nest(view, layout)` |
| H10 | No per-level replace helper in 04 (`dataclasses.replace`) | `Layout.replace_at(depth, …)` |
| H11 | `examples/hierarchy.py` and `tests/test_hierarchy.py` from library calls with arithmetic oracles; text diagram printed by the example | tests import `spatial_proto` |
| H12 | Stacked pieces with inner layouts stay refused; listed as unsupported | add the slot to the path |

### Architecture review (2026-12-04)

Approved with revisions: H1, H4, H5, H8–H12 accepted; H6 accepted with the clarification that the spatial reading (pieces are physical regions, workers logical groups) is an interpretation, and tiling follows from the decomposition only; H2, H3, H7 modified (interior semantics tested, not assumed; five coordinate systems documented; no universal linear id; reservation and physical legality not finalized). Scope: interior queries and `subtree` only; no new types, builders, role fields, depth limits or placement abstractions.

### Implementation record (2026-12-04, uncommitted, on `main` at `eb40d08`)

- `distlayout/tree.py`: `_leaf` replaced by `_walk` (any depth) and `_below`; `held_regions`, `local_shape`, `local_index`, `global_index` accept a path to a worker at any level; new `TreeView.subtree(path)`. Docstrings: coordinate systems 1–5, interior semantics, piece-keyed overrides, `level` as a label.
- Behaviour: a path stopping at an interior worker answers at that worker's level; `()` is refused for path queries ("at least one worker") and is the root for `subtree`; a worker with no piece holds `()` and no path continues through it ("holds no piece"); replicated workers share one piece and one subtree object; going below a leaf is refused.
- `tests/test_hierarchy.py` (new, 21 tests): arithmetic oracles on all 96 PEs at both levels; interior footprints tile and contain herds; subtree frames; interior answers independent of the level below; the four single-level changes (structure by `is`, semantics by oracle; a remapped parent moves its children's global regions, their segment-frame regions stay); override follows the piece; flat concatenation and C order; mixed-radix linear ids in C and F; flat versus per-level piece coordinates; piece versus worker coordinates; three levels; a random-tree metamorphic check; replication; empty worker; refusals; stacked parents; reserved-row representation; the example.
- `tests/test_tree.py`: `test_path_must_reach_a_leaf` becomes `test_path_may_stop_at_any_level_but_not_go_below_a_leaf`.
- `examples/hierarchy.py` (new): text diagrams of segment pieces, herd pieces, piece versus worker, segment remap, herd remap, herd recut, one override, one element in every coordinate system.
- `README.md` (section "Hierarchy and coordinates", `TreeView` row, tree bullets), `docs/FEATURES.md` (two rows in §4).
- Not changed: `Layout` fields, `bind_tree`, `flatten`, `nest`, `fit`, `classes`, `paths`, `primary_owner`, `holders`, maps, views, AIR, explorer, experiment files.
- Commands (`notch165`, Python 3.12.12): `python3 -m pytest -q`: 2566 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2650 passed, 274 skipped, 0 failed.

### 2026-12-04 — acceptance (D30)

- Accepted as built; no further implementation or API change requested. The changed exception behaviour (`ValueError` for an empty path, "holds no piece" for an idle worker mid-path) is accepted.
- **Already supported before 04, reused unchanged:** hierarchical layouts and binding (`Layout(inner=)`, `bind_tree`); independent per-level decomposition and mapping; per-piece `overrides`; arbitrary depth; uniform-tree `flatten`; `primary_owner`, `holders`, `paths`, `fit`, `classes`, `linearize`, `dataclasses.replace`.
- **Introduced by 04:** interior worker-path queries (`held_regions`, `local_shape`, `local_index`, `global_index` at any level); `TreeView.subtree(path)`; the explicit hierarchical coordinate contract (five systems, stated enumeration orders); systematic validation (`tests/test_hierarchy.py`) and a library example of independent per-level control (`examples/hierarchy.py`).
- Footprint queries are not evidence that a physical placement is legal or exclusive; the reserved row is a representation only.
- Final runs (`notch165`, Python 3.12.12): `python3 -m pytest -q`: 2566 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2650 passed, 274 skipped, 0 failed.
- **Deferred limitations:**
  - physical legality, exclusivity, capacity, holes and reservation semantics (05; O05, O17);
  - AIR herd-coordinate convention, orientation and backend depth limits (08; O13, O16, O19);
  - stacked parents with children (refused at build); flattening a tree with overrides;
  - `nest` with a named-source map (H9; no demonstrated need);
  - binding a 2-D `TableMap`, so a 2-D `OwnerMap` placement cannot be stored as its inverse;
  - interior paths and `subtree` in the explorer and `to_attr` (09); trees in AIR (08);
  - the remaining experiment oracles under `docs/unified_layout/` (O25; the spatial-hierarchy oracles are ported to `tests/`).

## Execution checklist
- [x] Inspect existing implementation and reconcile prior work.
- [x] Identify design decisions, supported cases, and smallest required change.
- [x] Review proposed public API/semantics before implementation, if changes are necessary.
- [x] Implement only approved scope and add focused examples/tests, if authorized.
- [x] Record actual results, limitations, changed files and evidence.
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
Code: `distlayout/tree.py` (`_walk`, `_below`, `subtree`, `TreeView` docstring). Tests: `tests/test_hierarchy.py`, `tests/test_tree.py`. Example: `examples/hierarchy.py`. Documentation: README "Hierarchy and coordinates", `docs/FEATURES.md` §4. Decision: D30. Commit: "Milestone 04: hierarchy coordinates and interior queries".
