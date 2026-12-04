# 02 — Generic maps

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
01 reviewed. Resolve O02 and relevant O05.

## Objective
Expose independent map instances with explicit source/destination semantics.

## Work to perform when selected
Audit existing Map, OwnerMap, permutation and LEGO integration. Determine supported cardinality and domain constraints; distinguish reverse/preimage from true inverse. Define composition order, compatibility checks and how maps can be replaced without changing decompositions. Propose API alternatives before modifying public interfaces.

## Deliverables and tests
Identity, permutation and existing nonbijective case if supported; valid/invalid endpoint tests; composition and reverse-query tests; independently replaceable map example.

## Completion gate
One mathematical abstraction with separate instance choices and documented limits. No speculative solver or arbitrary relation engine.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Map types** (`distlayout/mapping.py`)
  - `Grid(shape, names=None)`: `rank` (dimensionality), `size`, `coords()` (row-major), `check(pe)`, `axis_name`.
  - `Mapping(grid, place, replicate)`, built with the function `Map(grid, place, replicate)`; `Replicate(grid)` replicates everywhere. Piece component `k` goes to grid axis `g`, one piece per point. Part count must equal the grid extent, and every grid axis is placed or replicated.
  - `OwnerMap(grid, {g: expr}, replicate)`: quasi-affine expressions in the piece coordinates. Several pieces may share a PE, and a PE may hold none.
  - `TableMap(grid, table, replicate)`: piece `k` (row-major) goes to a listed PE. Pieces must have one coordinate; otherwise it raises `NotImplementedError`. `linear()` gives the table as linear PE indices.
  - `as_placement(mapping, num_parts)` recognizes an `OwnerMap` or `TableMap` that is a plain placement.
- **Implicit shared protocol.** All three types have `grid`, `replicate`, `check(num_parts)`, `pes_of(pid) → (primary, holders)`, `is_primary(pe)` and `exprs()`. `TableMap.exprs()` raises. `DistributedView` relies on this duck typing; there is no base class.
- **Expressions** (`distlayout/expr.py`): `t(k)`, `parse`, `Expr` (`Var`, `Const`, `Add`, `Mul`, `FloorDiv`, `Mod`), `substitute`, `substitute_all`. Substitution composes quasi-affine maps at the expression level.
- **Reverse and inverse queries**
  - Preimage by enumeration, on a bound view: `DistributedView.pieces_at(pe)`, `held_regions`, `owned_regions`.
  - Closed-form inverse: `backends/schedule.solve(view) → Schedule`. It returns loop nests with guards when the map is not invertible, and verifies them by enumeration. `is_placement` is also there.
- **Composition and constructors** (`distlayout/layouts.py`)
  - `nest(view, cut, map)` composes and flattens; the result's grid is outer × inner.
  - `refine(view, axis, k)` splits a rank.
  - `cyclic`, `block_cyclic` and `skew` build common layouts.
- **Tests**
  - `tests/test_owner_maps.py`: parse/print/eval, cyclic, skew, tile split, empty PEs, rejects, `nest`, `refine`.
  - `tests/test_core.py`: transposed placement, replication.
  - `tests/test_irregular.py`: `TableMap`.
  - `tests/test_air_schedule.py`: `solve`.
  - `tests/test_combinations.py`: metamorphic spellings.
- **Experiments**
  - `three_maps.py`: `DATA`, `COMPUTE` and `PLACE` are dictionaries of maps over `WORKERS = Grid((4, 2))`.
  - `spatial_proto.spatial_tree(seg_map=, herd_map=)`.
  - `gen_artifacts.py`: `SEG` and `HERD` permutation `OwnerMap`s.
  - Limits recorded in `test_spatial_proto.py`: a table permutation needs one piece coordinate, and snake order is not quasi-affine.
- **LEGO:** not integrated. `REPORT.md` §6 finds it unusable as pure Python and recommends keeping the core independent, with LEGO at most an optional front end for rank orders.
- **Equality:** `OwnerMap` instances with equal expressions compare equal (checked at installation). `Mapping` is a frozen dataclass.

### Actual gaps

- **No declared common abstraction.** The shared protocol exists only by duck typing (O11). Naming is inconsistent: `Map` is a function and `Mapping` is the class.
- **Implicit endpoints.** The source is the piece-id space of whatever decomposition the map is bound with; the destination is always a `Grid` (O12). A map to a physical region or a memory exists only by treating it as a grid.
- **No standalone `compose(a, b)`.** Maps compose only inside `nest` or by hand substitution, and the composition order is not documented as a contract.
- **Permutation is not a separate map.** A permutation of partition ids cannot be kept apart from the assignment; it is folded into one owner expression.
- **Preimage versus inverse is not named on maps.** It is available on bound views (enumeration) and through `solve` (closed form or guarded), but not on an unbound map.
- **Arbitrary multi-dimensional permutations** are not expressible: `TableMap` takes one coordinate, and some orders are not quasi-affine.

### Implementation boundaries

- **In this milestone:**
  - the map contract: endpoints, supported cardinalities (`Mapping` one-to-one with replicas; `OwnerMap` many-to-one; empty PEs), function versus relation;
  - the protocol-or-type decision;
  - composition order;
  - preimage-versus-inverse naming;
  - examples of independently replaceable maps.
- **Deferred to later milestones:**
  - how layouts hold maps and how binding works (03);
  - the final placement-direction decision (O13, which needs 04);
  - placement legality (05);
  - remap and permute as named transformations (06).
- **Do not rebuild:** `Mapping`, `OwnerMap`, `TableMap`, `expr`, `solve`, `as_placement`, `nest`, `refine`. Do not add a solver or a general relation engine.

### Dependencies

- **Milestones:** 01 (domain identity, for endpoints).
- **Decisions:**
  - O02, O11 and O12;
  - O13, map side;
  - O16, the enumeration used by tables;
  - O21.
- **Environment:** none. AIR only for checking that `solve` still feeds the backend (`tests/test_air_real.py`).

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
