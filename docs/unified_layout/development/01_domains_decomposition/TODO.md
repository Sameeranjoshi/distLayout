# 01 — Domains and decomposition

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
00 baseline reviewed. Resolve O01.

## Objective
Define domain identity, shape, bounds and partition semantics using existing primitives.

## Work to perform when selected
Inventory DataSource, Grid, Block and region representations. Compare current and proposed examples; decide naming and compatibility before code. Specify membership, partition IDs, region geometry, local indices, uneven blocks and coverage. Preserve current sparse/unstructured support. Implement only approved gaps.

## Deliverables and tests
Basic regular block, strips, uneven partition examples; tests for membership, coverage, nonoverlap where required, boundary and local indices.

## Completion gate
One readable vocabulary and stable query contracts, with supported/deferred feature matrix. No new mapping or AIR implementation.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Domains** (`distlayout/view.py`, `distlayout/region.py`)
  - `DataSource(handle, global_shape, origin=None, extent=None)`: a global shape plus a source window (`window`, `is_global`); `handle` may be `None`. `bind` also accepts any handle with `.shape`, or a handle plus `global_shape=`.
  - The experiments already use it for non-data domains: `DataSource(None, (12, 8))` for the PE array (`spatial_proto.spatial_tree`), `DataSource(None, SHAPE)` for iteration spaces (`three_maps.views`).
  - `Box(offset, size)`: `full`, `from_bounds`, `volume`, `contains`, `contains_box`, `intersect`, `shift`, `indices` (row-major). `Box.rank` is dimensionality.
  - `IndexSet`: sorted 1-D runs with `from_ids`, `from_boxes`, `ids`, `union`, `intersect`, `difference`, `boxes`.
- **Decomposition** (`distlayout/decomposition.py`). It is already a reusable, unbound specification: the shape is passed to each query.
  - `AxisRule` with `num_parts`, `bounds`, `part_of`, `sizes`, `is_uniform`, `check`.
  - `Block(axis, parts)`: equal parts; an indivisible extent is an error.
  - `UnevenBlock(axis, parts=… | sizes=…, policy="balanced" | "tail")`.
  - `Decomposition(*rules)`: `num_parts`, `partitions`, `region(pid, shape)`, `partition_of(index, shape)`, `is_uniform`, `check`.
  - A partition id is a tuple with one part index per rule, in rule order. An axis with no rule stays whole. A product of interval partitions covers the domain without overlap by construction.
- **Local coordinates.** These exist on bound views only, because a PE may stack several pieces: `DistributedView.local_index`, `global_index`, `local_shape`, `max_local_shape`. On trees, `TreeView.local_index` and `global_index` take a leaf path.
- **Irregular partitions** (`distlayout/irregular.py`)
  - `owner_array(owner)` returns a `Decomposition` of `UnevenBlock` runs plus a `TableMap`.
  - Partitioners: `block_partition`, `random_partition`, `bfs_partition`, `renumber`.
  - `CSRPattern`, `grid_graph`.
- **Constructor helpers.** `layouts.cyclic`, `block_cyclic` and `skew` return `(Decomposition, OwnerMap)` tuples.
- **Tests**
  - `tests/test_core.py`: block, uneven policies, 2-D, partial source window, `test_rejects`.
  - `tests/test_combinations.py`: seeded random layouts with independent oracles.
  - `tests/test_irregular.py`.
  - `docs/unified_layout/test_spatial_proto.py`: oracle checks on the PE-array domain.
- **Examples:** `examples/demo.py` and the README walkthrough.
- **Experiments:** `spatial_proto.py` (PE array as a domain), `three_maps.py` (`SHAPE`, `BLOCKS`), `stencil.py` (`DOMAIN = Box.full(SHAPE)`).
- **Reusable as is:** membership (`partition_of`), partition ids, region geometry, uneven blocks, partial windows, irregular 1-D partitions, coverage and non-overlap checks (`DistributedView.validate`, by enumeration).

### Actual gaps

- **No storage-independent domain.** `DataSource` couples a handle, a shape and a window, and its name suggests storage (O01; archived design review Q6, problem P11). Nothing gives a domain an identity: two domains with the same shape cannot be told apart, which matters for endpoint checks in 02 and 03.
- **No decomposition-level local coordinates.** Piece-relative coordinates are only `index - region.offset`; there is no named query.
- **No public enumeration API.** Linearizing grid points or partitions is done in three private places: `mapping._unlinear`, `TableMap.linear()` and `spatial_proto.linear` (O16).
- **Unsupported cuts:**
  - granularity-aligned cuts (`docs/FEATURES.md` §1);
  - non-rectangular multi-dimensional partitions;
  - `TableMap` over several cuts (§3).
- **Coverage is only checked on a bound view, by enumeration.** For product rules this is structural, but it is not stated as a contract.
- **Vocabulary conflicts** (AGENTS.md table): `rank` means dimensionality, `PE` means a logical grid point, and `DataSource` is used for iteration spaces and PE arrays.

### Implementation boundaries

- **In this milestone:**
  - the domain vocabulary and naming (O01, O14);
  - query contracts for decompositions: membership, partition ids, regions, local coordinates, coverage;
  - the enumeration convention (the enumeration part of O16);
  - a supported/deferred matrix for decompositions;
  - examples for a regular block, strips and an uneven partition.
- **Deferred to later milestones:**
  - map endpoints and cardinality (02);
  - `Layout` and `bind` signatures (03);
  - hierarchy coordinates (04);
  - legality diagnostics beyond the decomposition (05);
  - access relations (07).
- **Do not rebuild:** `Box`, `IndexSet`, `AxisRule`, `Block`, `UnevenBlock`, `Decomposition`, `DataSource` windows, `owner_array`. Preserve sparse and unstructured support.

### Dependencies

- **Milestone:** 00 (complete).
- **Decisions:**
  - O01: domain identity and the `DataSource` relationship;
  - O14: worker and PE naming;
  - O16: enumeration order only; the hierarchy and herd parts belong to 04 and 08;
  - O21: compatibility policy.
- **Environment:** none beyond `pytest`. `numpy` only for the experiment tests. AIR is not needed.

### Questions for the design discussion

1. Should `Domain` be a new type, an alias of `DataSource`, or a role of `Box` plus a name? What happens to `DataSource(None, shape)`?
2. Is a domain identified by its name, its shape, or both? When are two domains compatible?
3. Should piece-local coordinates be a decomposition query, or stay on bound views?
4. Should a public enumeration (`coord ↔ linear`) exist, and which order: row-major, as today?

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
