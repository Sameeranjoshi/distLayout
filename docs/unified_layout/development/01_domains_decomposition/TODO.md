# 01 — Domains and decomposition

**Status:** **Complete** (accepted by the user 2026-12-04, D26). Principles D16–D24, API D25 in [`../DECISIONS.md`](../DECISIONS.md); implementation record and acceptance at the end of this file. Committed as "Milestone 01: domains, enumeration order, piece-local queries".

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
- [x] Inspect existing implementation and reconcile prior work (design discussion, 2026-12-04).
- [x] Identify design decisions, supported cases, and smallest required change (D16–D24; proposal in the notes).
- [x] Review proposed public API/semantics before implementation, if changes are necessary (approved with modifications, D25).
- [x] Implement only approved scope and add focused examples/tests, if authorized.
- [x] Record actual results, limitations, changed files and evidence.
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence

### 2026-12-04 — design discussion (at `6d271f8`, no code changed)

The reconciliation above was confirmed against the code, with these corrections:

- Enumeration is implemented in **four** places (seven functions), all row-major mixed radix, last axis fastest: `mapping._unlinear` and `TableMap.linear` (`mapping.py:292`, `:276`); `view._rowmajor` / `_unrowmajor` (`view.py:334`, `:341`, piece offset ↔ flat slot, no bounds check: `_unrowmajor(7, (2, 3))` returns `(0, 1)`); `spatial_proto.linear` (experiment); the explorer's JavaScript `pidIx` / `peIx` / `unl` (`viz.py:561-564`, including a linear partition id). Same semantics, different input domains. `spatial_proto`'s `herd_rank_global` is row-major over the concatenated `(segment, herd)` coordinate, a hierarchical order for 04.
- `DataSource` equality and hashing fail with numpy handles (`ValueError`, `TypeError`): it cannot carry identity.
- Coverage holds by construction for `Block` and `UnevenBlock` only. `AxisRule.check` does not verify that a custom rule tiles its axis; coverage is checked only by `DistributedView.validate`, which needs a mapping.
- `UnevenBlock` checking is quadratic in the number of parts (`bounds` recomputes prefix sums): 8000 runs take 0.67 s.
- Partition ids are in rule order, so `Decomposition` equality depends on rule order. `Map.place` refers to that order; it stays.
- `Grid` refuses zero extents and rank 0; `Grid` equality includes axis names (`tests/test_tree.py:112` compares grids).

The user's preferred direction is recorded as D16–D24 in [`../DECISIONS.md`](../DECISIONS.md) (principles, agreed). Everything below is a **proposal** awaiting review.

#### Evaluation of the principles against the code

| Principle | Finding |
|---|---|
| D16 generic domain, reuse `Box` / `Grid` | `Grid` cannot be the generic domain without changing it: it refuses zero extents (D22) and rank 0 (the partition domain of `Decomposition()` has shape `()`). `Box` cannot carry identity without changing the equality of every piece and transfer. A small new value type is the least change. |
| D17 identity | Satisfied by value equality on `(shape, name)`; anonymous domains compare by shape, as today. |
| D18 zero-based, translations expressible | Already expressible: a piece's `Box` in parent coordinates is the translation (`tree.py:91-94`). No origin field and no translation type needed. |
| D19 `Grid` as a domain | **Conflict:** axis names take part in `Grid` equality today. Keep it (compatibility); names still never affect enumeration or placement. `Grid` keeps its role rule of at least one point per axis. |
| D20 piece-local queries | **Naming collision:** `DistributedView.local_index(index, pe)` exists. With one piece per PE the two agree; with stacked pieces the view adds a slot. Reusing the names follows "existing vocabulary"; the docstrings must state the difference. |
| D21 coverage | Every current decomposition is a product of axis rules, so it is either verified (each rule tiles its axis) or invalid. No "unverified" case exists yet; a tri-state result type would be unused. |
| D23 enumeration, linear partition ids | **Limit:** linear partition ids become a query. `TableMap` cannot use them for several cuts because `pes_of(pid)` does not know the part counts; that is `docs/FEATURES.md` §3 and belongs to 02. |
| D24 terminology | **Conflict:** library API names use `pe` for a logical grid point (`pieces_at(pe)`, `Transfer.src_pe`, `MaterializationPlan.pe`, `table()` text). Renaming breaks callers. Keep the names; fix the vocabulary in documentation and new docstrings. |

Not needed: a translation type, a partition object or id class, a coverage report type, a `typing.Protocol` or base class shared by `Grid` and `Domain`, any change to `DataSource`.

#### Proposed public API (approved with modifications 2026-12-04, D25; as built, see the implementation record)

```python
# distlayout/region.py
linearize(coord, shape, order="C") -> int        # IndexError outside shape
delinearize(k, shape, order="C") -> Index         # IndexError outside [0, size)
#   order: "C" (last axis fastest, today's order), "F" (first axis fastest),
#          or a permutation of axes listed from slowest to fastest; "C" == (0, 1, ..., n-1).

@dataclass(frozen=True)
class Domain:                                     # an integer coordinate space [0, shape)
    shape: Index                                  # extents >= 0; rank 0 allowed
    name: Optional[str] = None                    # None = anonymous
    rank, size, box, contains(coord), check(coord),
    coords(order="C"), linearize(coord, order="C"), delinearize(k, order="C")

# distlayout/mapping.py: Grid gains
Grid.coords(order="C")            # new optional argument; default unchanged
Grid.linearize(coord, order="C");  Grid.delinearize(k, order="C")

# distlayout/decomposition.py: Decomposition gains
local_index(index, shape) -> Index               # offset inside the piece holding index
global_index(pid, local, shape) -> Index         # inverse; IndexError if local is outside the piece
partition_domain(shape) -> Domain                # anonymous Domain(num_parts(shape))
# AxisRule.check(extent) verifies the coverage contract (below); Block / UnevenBlock check it in O(parts).
```

**Identity relations.** Geometric equality: `a.box == b.box`. Shape compatibility: `a.shape == b.shape`; a decomposition applies when `cut.check(a.shape)` passes. Domain identity: `a == b`, i.e. same shape and same name. `Domain((8, 8), "A") != Domain((8, 8))` and `!= Domain((8, 8), "B")`; `Domain((8, 8)) == Domain((8, 8))`. Whether an anonymous domain may stand in for a named one at a map endpoint is 02's decision.

**Coverage contract (per axis rule, extent n, parts 0..k-1).** `bounds(p) = [s_p, e_p)` with `s_0 = 0`, `e_p = s_{p+1}`, `e_{k-1} = n`, `e_p >= s_p` (empty parts allowed), and `part_of(i)` is the unique non-empty part containing `i`. `check` proves the tiling from the bounds and checks `part_of` at each non-empty part's first and last element. A product of tilings tiles the box, so `Decomposition.check` passing means "covers, no overlap". A failure is a `ValueError` naming the rule, the part and the expected bound.

**Empty partitions.** Allowed in decompositions and domains (`Block` on extent 0, `"tail"` trailing parts, `sizes` with zeros). `local_index` never lands in an empty piece; `global_index` on one always raises. Roles add constraints: `Grid` keeps at least one point per axis; data/compute/spatial legality is 05.

#### Before and after

```python
d, S = Decomposition(Block(0, 2), Block(1, 2)), (8, 8)
# before                                               # after
pid = d.partition_of((5, 2), S)                        pid = d.partition_of((5, 2), S)        # (1, 0)
off = d.region(pid, S).offset
loc = tuple(i - o for i, o in zip((5, 2), off))        loc = d.local_index((5, 2), S)         # (1, 2)
                                                       d.global_index(pid, loc, S)            # (5, 2)
k = pid[0] * 2 + pid[1]          # by hand             k = d.partition_domain(S).linearize(pid)  # 2
TableMap(Grid((2, 3)), [(1, 1)]).linear()[0]           Grid((2, 3)).linearize((1, 1))         # 4
                                                       Grid((2, 3)).linearize((1, 1), order="F")  # 3
DataSource(None, S)              # an iteration space  Domain(S, name="iterations")
```

#### Files (proposal; superseded where the implementation record differs)

| File | Change |
|---|---|
| `distlayout/region.py` | `linearize`, `delinearize`, `Domain` |
| `distlayout/mapping.py` | `Grid.coords(order)`, `Grid.linearize` / `delinearize`; `TableMap` uses them; `_unlinear` removed (private) |
| `distlayout/view.py` | `_rowmajor` / `_unrowmajor` replaced by `linearize` / `delinearize` |
| `distlayout/decomposition.py` | `local_index`, `global_index`, `partition_domain`; coverage contract in `AxisRule.check`; O(parts) `check` for `Block`, `UnevenBlock` |
| `distlayout/__init__.py` | export `Domain`, `linearize`, `delinearize` |
| `tests/test_domains.py` (new) | tests below |
| `examples/domains.py` (new) | regular block, strips, uneven partition |
| `docs/FEATURES.md`, `README.md`, `AGENTS.md` | feature rows; a short section; the worker/PE vocabulary row |
| this TODO, `../STATUS.md`, `../DECISIONS.md` | record the result |

Not changed: `DataSource`, `bind`, `Layout`, maps, AIR backend, explorer (its JavaScript keeps its own copy), experiments (`spatial_proto.linear` stays; library tests do not import experiment code).

#### Compatibility (O21)

Additive only: no public name, signature default or output changes. Row-major stays the default (it is documented for `TableMap` integer entries and `owner_array`). `pe` parameter names stay. `Grid` equality unchanged. The only behaviour change: a custom `AxisRule` whose bounds do not tile its axis now fails `check` instead of producing a silently wrong view; no such rule exists in the repository.

#### Tests (to write with the change)

- Enumeration, over random shapes (with zero extents and rank 0) and orders `"C"`, `"F"`, random permutations: `delinearize(linearize(c)) == c`; `[linearize(c) for c in coords(order)] == range(size)`; `"C"` equals `itertools.product` order; `"F"` equals `"C"` on reversed axes; out-of-range input raises `IndexError`, a bad order `ValueError`.
- `Grid.linearize` agrees with `TableMap.linear` on random tables; integer table entries round-trip.
- `Domain`: equality matrix (anonymous/named, same/different shape and name), hashable, zero extents accepted where `Grid` refuses them.
- Decomposition queries, over random `Block` / `UnevenBlock` (balanced, tail, sizes with zeros) on random shapes: membership, `global_index(partition_of(i), local_index(i)) == i`, every piece-local point round-trips, `partition_domain` enumerates `partitions()` in order; enumeration coverage agrees with `check`.
- Independence from mapping: on random non-stacked views from `tests/combos.py`, `view.local_index(i, pe) == cut.local_index(i, shape)`.
- Coverage: stand-in rules with an overlap, a gap, a short last part, and a `part_of` that disagrees with `bounds` each fail `check` with a message naming the part.
- Golden examples: 8×8 with 4×4 blocks, strips, uneven 8 over 3.

#### Completion criteria

`python3 -m pytest -q` and `python3 -m pytest -q docs/unified_layout` pass with no new skips; `docs/FEATURES.md` updated in the same commit; the matrix below in this file; D-entries and `STATUS.md` updated; no map, binding or AIR change.

#### Supported / deferred matrix (proposal; the implemented matrix is in the implementation record)

| Case | 01 |
|---|---|
| Regular, strips, uneven (balanced, tail, sizes), empty parts, partial axes | supported, verified |
| Piece-local coordinates, linear partition ids, explicit enumeration order | supported (proposed) |
| Irregular 1-D partitions (`owner_array`) | supported as today |
| Granularity-aligned cuts, non-rectangular multi-dimensional partitions, overlap/halo as a decomposition | deferred |
| Domain identity at map endpoints, `TableMap` over several cuts | 02 |
| `DataSource` ↔ `Domain`, `bind` signatures | 03 |
| Hierarchical (level-major) enumeration, parent-relative coordinates beyond `Box` offsets | 04 |
| Role legality (empty workers, holes) | 05 |

#### Implementation choices (all eleven accepted as recommended, D25)

1. Names `linearize` / `delinearize` (not `rank`, which means dimensionality), or `linear_index` / `coord_of`.
2. `order` as `"C"` / `"F"` / permutation slowest→fastest; axis names not accepted.
3. `Domain` in `region.py`; fields `shape` and `name` only (no axis names, no origin).
4. `Domain` allows rank 0 and zero extents.
5. `Decomposition.local_index` returns the offset only (pid from `partition_of`), not `(pid, offset)`.
6. `partition_domain` as the name of the derived partition-id domain; anonymous until 02.
7. `Decomposition` methods keep taking a shape (`X.shape`), not a `Domain`.
8. No tri-state coverage type until a non-product partition needs "unverified".
9. `DataSource.domain` deferred to 03; a domain name on `Grid` deferred to 02.
10. Keep `Grid` equality with axis names; keep `pe` parameter names; vocabulary in docs only.
11. Fix the quadratic `UnevenBlock` check in `check` only; per-piece `bounds` cost is a separate item.

### 2026-12-04 — implementation record (milestone 01)

Approved scope: D16–D25. Built on `main` from `6d271f8`; committed as one milestone commit.

#### What was built

| File | Change |
|---|---|
| `distlayout/region.py` | `linearize`, `delinearize` (orders `"C"`, `"F"`, axis permutation; `ValueError` for a bad shape, order or rank, `IndexError` out of range, `TypeError` for non-integers); `Domain(shape, name=None)`, frozen, with `rank`, `size`, `box`, `contains`, `check`, `coords(order)`, `linearize`, `delinearize`; private `_coords`, `_axes` |
| `distlayout/mapping.py` | `Grid` only: `coords(order="C")` (default unchanged), `linearize`, `delinearize`. No map changed |
| `distlayout/decomposition.py` | coverage contract on `AxisRule`; `AxisRule.check` verifies the tiling and, for an overridden `part_of`, part boundaries; `Block.check` and `UnevenBlock.check` structural, O(parts); `Decomposition.local_index`, `global_index`, `partition_domain` |
| `distlayout/__init__.py` | exports `Domain`, `linearize`, `delinearize` |
| `tests/test_domains.py` (new) | 490 tests |
| `examples/domains.py` (new) | regular blocks, strips, uneven partition (with an empty piece), identity |
| `README.md`, `docs/FEATURES.md`, `AGENTS.md` | vocabulary rows, a short example, five feature rows, worker / PE / domain vocabulary |

**Deviation from the proposal's file list, required by "do not modify maps or binding":** `mapping._unlinear`, `TableMap.linear` and `view._rowmajor` / `_unrowmajor` were not replaced. `test_default_order_is_unchanged` pins all four to the public functions; replacing them is for 02 (maps) and 03 (binding). The experiment's `spatial_proto.linear` and the explorer's JavaScript are unchanged.

#### Semantics as built

- **Rank 0:** `Domain(())` has one point `()`, `linearize((), ()) == 0`, `delinearize(0, ()) == ()`; any other index is an `IndexError`. `Decomposition().partition_domain(shape) == Domain(())`.
- **Empty domains:** `Domain((3, 0))` has `size == 0` and no coordinates; `check`, `linearize` and `delinearize` always raise `IndexError`, `contains` is `False`. `Grid` still refuses zero extents and rank 0 (its role rule).
- **Identity:** `Domain((8, 8)) == Domain((8, 8))`; `Domain((8, 8), "A")` equals only `Domain((8, 8), "A")`; `.box` and `.shape` give geometric equality and shape compatibility. Hashable; immutable.
- **Coverage:** `Decomposition.check` passing means every rule tiles its axis, so the pieces cover the domain without overlap. For a custom rule that overrides `part_of`, consistency inside a part is its contract and not verified; `DistributedView.validate` still checks every element (tested).
- **Piece-local vs view-local:** equal whenever a PE holds one piece; with stacked tiles the view adds the slot in front (tested on 120 random views).
- **Cost:** `UnevenBlock.check` with 8000 parts went from 0.67 s to 0.0001 s; 100 000 parts take 0.0006 s. Per-piece `bounds` is still O(parts), so binding a view with many uneven parts is still quadratic (a separate item, decision 11).

#### Supported / deferred matrix (as built)

| Case | Status |
|---|---|
| Regular blocks, strips, uneven (balanced, tail, explicit sizes), axes left whole | supported; coverage verified by construction |
| Empty pieces and empty domains, rank-0 domains | supported, defined and tested |
| Custom `AxisRule` | tiling verified; `part_of` checked at part boundaries, interior consistency is the rule's contract |
| Piece-local coordinates, linear piece ids (`partition_domain`) | supported, mapping-independent |
| Enumeration in C, F or any axis order (`linearize`, `delinearize`, `coords(order)`) | supported; default unchanged |
| Domain identity (shape + name) | supported as a value; not yet used by any check |
| Irregular 1-D partitions (`owner_array`) | supported as before |
| Private enumeration copies in maps and views | kept, pinned by tests (accepted, D26); replaced in 02 / 03 |
| Linear-time binding with many uneven parts (per-piece `bounds` is O(parts)) | deferred: documented future improvement (D26) |
| Granularity-aligned cuts, non-rectangular multi-dimensional partitions, overlap or halo as a decomposition | deferred |
| Domain identity at map endpoints, `TableMap` over several cuts, a name on `Grid` | 02 |
| `DataSource` ↔ `Domain`, `bind` signatures | 03 |
| Hierarchical (level-major) enumeration | 04 |
| Role legality (empty workers, holes) | 05 |

#### Verification

On `notch165`, Python 3.12.12:

| Command | Result |
|---|---|
| `python3 -m pytest -q tests/test_domains.py` | 490 passed |
| `python3 -m pytest -q` (no AIR, no browser) | 2315 passed, 301 skipped (before: 1825 passed, 301 skipped) |
| `python3 -m pytest -q docs/unified_layout` | 28 passed, 3 skipped (unchanged) |
| local MLIR-AIR build + `CHROMIUM=/usr/bin/google-chrome` + Playwright: `python3 -m pytest -q -rs tests docs/unified_layout` | 2397 passed, 274 skipped, 0 failed (preparation baseline: 1907 passed, 274 skipped) |
| `python3 examples/domains.py` | runs; also run by `test_example_runs` |

All 274 remaining skips are layouts a test case does not apply to (not emittable, not a placement, 1-D only). No AIR or browser test was skipped. `docs/explorer.html` was not regenerated or changed.

#### Completion gate

- One readable vocabulary: `Domain`, piece / partition id, piece-local, linear index, worker / PE (AGENTS.md, README, docstrings). **Met.**
- Stable query contracts: membership, partition ids, regions, piece-local coordinates, coverage, enumeration order, documented and tested. **Met.**
- Supported / deferred matrix: above. **Met.**
- No new mapping or AIR implementation: maps, binding, AIR emission and the explorer unchanged. **Met.**
- Deliverables: regular block, strips and uneven examples; tests for membership, coverage, non-overlap, boundaries and local indices. **Met.**

### 2026-12-04 — acceptance

- The user accepted milestone 01 and confirmed decisions 1–14 (D26).
- Accepted as they stand: the private enumeration copies in `mapping.py` / `view.py`, pinned by `test_default_order_is_unchanged`, until 02 / 03; the coverage contract (tiling verified, overridden `part_of` checked at part boundaries, interior consistency a contract).
- Deferred, kept as a documented future improvement: `UnevenBlock.bounds` recomputes prefix sums, so building a view over k uneven parts costs O(k²). Recorded in `docs/FEATURES.md` §1 and `../STATUS.md` residual items.
- Code readability pass before the commit: nested generator expressions in the new code replaced by indented loops (no behaviour change; same test counts).
- Final verification before the commit: `python3 -m pytest -q` 2315 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout` 28 passed, 3 skipped.
