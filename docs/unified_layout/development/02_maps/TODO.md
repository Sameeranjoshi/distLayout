# 02 — Generic maps

**Status:** **Complete** (accepted by the user 2026-12-04, D28). Design D27; implementation record and acceptance at the end of this file. Committed as "Milestone 02: generic maps, bound endpoints, composition".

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
- [x] Inspect existing implementation and reconcile prior work (2026-12-04, at `0dbb25d`).
- [x] Identify design decisions, supported cases, and smallest required change (proposal and choices M1–M12 in the notes).
- [x] Review proposed public API/semantics before implementation, if changes are necessary (approved with conditions, D27).
- [x] Implement only approved scope and add focused examples/tests, if authorized.
- [x] Record actual results, limitations, changed files and evidence.
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence

### 2026-12-04 — design session (at `0dbb25d`, no code changed)

#### Reconciliation confirmed, with corrections

The reconciliation above holds at `0dbb25d`. Additional facts found by reading the code and probing it with `python3`:

- **Every map is the same mathematical object.** All three types compute one *primary* coordinate per piece, `f: pieces → grid`, and widen it to a set of holders by letting the replicated grid axes range freely. The replication loop is written three times (`Mapping.pes_of`, `OwnerMap.pes_of`, `TableMap.pes_of`). So the existing semantics is "a total function, lifted to a relation only by whole-axis replication"; there are no partial maps (a piece without an owner, `test_limit_every_piece_needs_an_owner`) and no arbitrary many-to-many relations.
- **Cardinality per type.** `Mapping`: a bijection between pieces and the placed sub-grid (part count = grid extent per placed axis). `OwnerMap`: any total function; several pieces per point and empty points allowed. `TableMap`: any total function, pieces of one coordinate only.
- **The source is checked only at bind.** `OwnerMap.pes_of((9,))` on `Grid(4)` returns `(9,)`, outside the grid, without error; the range is checked by `check(num_parts)`, which `DistributedView.__init__` calls (`view.py:107`).
- **Equality is syntactic.** `Map(G, {0: 0})`, `OwnerMap(G, {0: "t0"})` and `TableMap(G, [0, 1, 2, 3])` are pairwise unequal although they are the same function; `OwnerMap(G, {0: "t0"}) != OwnerMap(G, {0: "t0 + 0"})`; grid axis names take part.
- **Composition already works at the expression level.** `substitute_all(deal, {0: perm})` with `perm = "3 - t0"`, `deal = "t0 floordiv 2"` gives `(3 - t0) floordiv 2`; the bound view agrees with enumeration, and `solve` inverts it. Only a named, endpoint-checked operation is missing.
- **Four places dispatch on `isinstance(mapping, TableMap)`:** `view.to_attr` (`view.py:325`), `viz._cuts_map` (`viz.py:326`), `layouts.nest` (`layouts.py:96`), `as_placement`. A new map *type* reaching a view would have to be handled there (relevant to choice M7).
- **Experiments:** `three_maps.pe_of` inverts the placement view by enumeration ("worker → PE"); `spatial_proto` replaces `seg_map` / `herd_map` without touching the cuts (independent replacement already works at the spec level). `test_limit_table_permutation_needs_one_piece_coordinate` passes no source and would keep passing under the proposal.
- **LEGO:** not integrated; `REPORT.md` §6 recommends keeping the core independent. Nothing here changes that.
- **Residual from 01:** `mapping._unlinear` and `TableMap.linear` are private enumeration copies pinned by tests (D26); this milestone replaces them with `Grid.delinearize` / `Grid.linearize`.

#### Proposed abstraction (awaiting review)

A **map** is a total function `f: S → Y` from a source domain `S` (normally a decomposition's partition domain, or a grid) to a destination grid `Y`, plus a set `R` of replicated destination axes. Its relation is `M(s) = { y ∈ Y : y_g = f(s)_g for every g ∉ R }`; the primary is `f(s)` with zeros on `R`. Not supported, by design: partial maps, arbitrary many-to-many relations, a symbolic solver.

```python
# distlayout/mapping.py (proposal)
class IndexMap(ABC):                      # name: choice M2
    grid: Grid                            # destination grid; replicate: Tuple[int, ...]
    source: Optional[Domain]              # declared source, or None: taken from the decomposition at bind
    def primary(self, s) -> Coord         # the only abstract method: f(s)
    destination -> Domain                 # Domain(grid.shape, grid.name)
    pes_of(s), is_primary(coord)          # unchanged contracts, implemented once
    check(num_parts=None)                 # also checks num_parts == source.shape when both exist
    on(source) -> same map with source    # name open
    preimage(coord) -> Tuple[Coord, ...]  # every source point held at coord (replicas included), C order
    is_bijective() -> bool                # by enumeration over source; no replication
    inverse() -> IndexMap                 # ValueError naming a collision, an unreached point or replication

class Mapping(IndexMap), OwnerMap(IndexMap), TableMap(IndexMap)   # gain source=None
Grid(shape, names=None, name=None)                                 # domain name, distinct from axis names
TableMap(grid, table, replicate=(), source=None)   # with source: table indexed by source.linearize(pid) ("C")
compose(a, b, *more) -> IndexMap                   # apply a, then b: compose(a, b)(s) = b(a(s))
```

Compose: affine with affine gives an `OwnerMap` by substitution (so `as_placement` still recognises `Map`∘`Map` and AIR still takes it); a table on either side gives a `TableMap` tabulated over `a.source`; a replicating `a` is `NotImplementedError` (relational composition). Endpoints: `a.destination` must match `b.source` when declared, otherwise `b.check(a.grid.shape)` must pass. Inverse: an affine map for a bare placement, a `TableMap` otherwise.

#### Choices for review

| ID | Question | Recommended | Alternatives |
|---|---|---|---|
| M1 (O11) | Protocol or type | Abstract base class with one abstract method, shared code implemented once; duck-typed maps still bind | `typing.Protocol` + free functions; one new implementation type |
| M2 | Name of the abstraction | `IndexMap` | `MapBase`; no public name |
| M3 (O12) | Source endpoint | Optional `source=` on constructors, plus `on(source)` | Source argument to every query; a `BoundMap` wrapper |
| M4 (O12) | Destination identity | `Grid(name=)`, `destination` property | No names on destinations |
| M5 (D17) | Anonymous vs named endpoint | Anonymous matches by shape; two names must be equal | Strict: anonymous never matches a named endpoint |
| M6 | Composition order | `compose(a, b)` applies `a` first; variadic | Mathematical order `b ∘ a` |
| M7 | Composition result | Flat `OwnerMap` / `TableMap`; parts kept by the caller (and by `Layout` in 03) | A `Composed(a, b)` map keeping its parts (needs the four `isinstance` sites) |
| M8 | Replication in composition | Refuse a replicating first map; keep the second map's replication | Relational composition |
| M9 | Inverse representation | Affine for bare placements, table otherwise | Always a table; closed forms from `solve`'s pivots (deferred) |
| M10 | `preimage` and replicas | Includes replicas, as `pieces_at` | Primary only; a flag |
| M11 | Multi-coordinate `TableMap` | Via `source=`; `nest` keeps its refusal in 02 | Also lift the `nest` refusal |
| M12 | Semantic comparison | No public API; tests compare by enumeration | `equivalent(a, b)` by enumeration |

Unchanged in all options: `Map` (function) and `Mapping` (class) names, `bind`, `DistributedView`, `Layout`, `nest`, `refine`, `solve`, AIR, explorer. Multi-coordinate tables through the explorer and AIR must be checked or refused with `NotImplementedError`.

#### Planned files and tests (if approved)

`distlayout/mapping.py`, `distlayout/__init__.py`; `tests/test_maps.py` (identity, permutation, cyclic across the three types; endpoint errors; order, identity and associativity laws of `compose`; `preimage` equal to `pieces_at` over the seeded combinations; `inverse` round trips; snake order on 2×3 pieces); `examples/maps.py` (replace the permutation, keep the cut and the assignment); `README.md`, `docs/FEATURES.md`.

### 2026-12-04 — focused review of M3, M5, M7 (no code changed)

Requested by the user; analysis sent to the design reviewer as a prompt. Implementer's recommendations, not decisions: M3 an explicit bound map (`m.on(source, destination)`), existing constructors untouched; M5 endpoint unification (shapes must agree, two names must agree, a name specializes an anonymous endpoint and is never dropped); M7 a structure-preserving `Composed` with `flat()` as its normal form. Evidence from probes at `0dbb25d`: `solve` already scans rather than inverts `3 - t0` and `(3 - t0) floordiv 2` (`scanned=(0,)`), so flattening adds no new AIR limit; an `OwnerMap` with bare swapped coordinates is recognised by `as_placement`; `nest` on a flattened composition substitutes again (`(3 - (t0 floordiv 2)) floordiv 2`).

### 2026-12-04 — implementation record (on `main` at `0dbb25d`, committed as the milestone 02 commit)

Decisions: D27 (M3 bound map, M5 rules R1–R3, R5 and strict R4, M7 `Composed` with `flat()`, mixed-composition rules; the other choices as proposed; M4 dropped).

#### API as built

```python
# distlayout/mapping.py
class IndexMap(ABC):                       # Mapping, OwnerMap, TableMap inherit it; constructors and equality unchanged
    primary(pid) -> Coord                  # abstract: the owning point (0 on replicated axes)
    pes_of(pid), is_primary(coord)         # shared, written once (were three copies)
    on(source, destination=None) -> BoundMap
_flat(m, num_parts=None)                   # private: the flat form for consumers; as_placement uses it

# distlayout/composition.py (new)
BoundMap(map, source, destination)         # rule + explicit Domains; checked once; IndexError outside the source
    check(num_parts)                       # bind: R1 and strict R4 against the anonymous partition domain
    flat(), exprs(), preimage(c), is_bijective(), inverse()
Composed(*parts)                           # parts kept as given; nested compositions merged; domains = junctions
    source = domains[0] (None if the first part is unbound), destination = domains[-1]
    replace(i, m), flat(num_parts=None), exprs(), preimage, is_bijective, inverse
compose(first, second, *more) -> Composed  # apply left to right
```

#### Semantics

- Endpoint rules R1–R5 as in D27, applied in `compose` (each junction), `.on` on a bound map (names only narrow; `destination=None` keeps the declared one) and `bind` (the provided domain is the anonymous partition domain, so a named source is refused with a pointer to milestone 03).
- An unbound part checks the whole previous grid (`b.check(a.grid.shape)`): it is a total function on its source.
- Only the last part may replicate (`NotImplementedError` otherwise).
- `flat()`: quasi-affine parts substitute into one `OwnerMap` (`Map`∘`Map` is recognised by `as_placement`); with a table, tabulation over the source (`num_parts` when the first part is unbound) into a `TableMap`.
- `inverse()`: `ValueError` naming a collision, an unreached point or replicated axes; a bare placement inverts to a placement `Mapping`, anything else to a `TableMap`; endpoints swapped.
- Reverse queries enumerate the source (cost: number of source points); `ValueError` without a known source.
- A `TableMap` over several piece coordinates: `TableMap(...).on((2, 3))`, looked up in "C" order. Map queries and composition only; binding raises `NotImplementedError`, as a raw `TableMap` on such pieces always did.

#### Compatibility edits (the only ones outside `mapping.py` and the new module)

| File | Edit |
|---|---|
| `distlayout/view.py` | `to_attr` reads `_flat(mapping)` (output flat) |
| `distlayout/viz.py` | `_cuts_map` reads `_flat(mapping)` (explorer draws flat) |
| `distlayout/layouts.py` | `nest` reads `_flat` of both maps (result flat; docstring says so) |
| `distlayout/mapping.py` | `as_placement` reads `_flat`; `_unlinear` removed and `TableMap.linear` uses `Grid.linearize` (D26 residual) |

Unchanged: `bind`, `DistributedView` construction and queries, `tree.py`, `solve`, `backends/air.py`, the explorer JavaScript, the experiments, `Grid`.

#### Files

`distlayout/composition.py` (new), `distlayout/mapping.py`, `distlayout/__init__.py` (exports `IndexMap`, `BoundMap`, `Composed`, `compose`), the three edits above; `tests/test_maps.py` (new, 145 tests), `tests/test_air_real.py` (composed placement and owner map build the same module as their flat forms), `tests/test_domains.py` (no longer imports the removed `_unlinear`); `examples/maps.py` (new); `README.md`, `docs/FEATURES.md`; this TODO, `../DECISIONS.md`, `../STATUS.md`.

#### Verification (notch165, Python 3.12.12)

| Command | Result |
|---|---|
| `python3 -m pytest -q` | 2460 passed, 301 skipped (milestone 01: 2315 passed, 301 skipped) |
| `python3 -m pytest -q docs/unified_layout` | 28 passed, 3 skipped |
| local MLIR-AIR build + `CHROMIUM=/usr/bin/google-chrome` + Playwright (scratchpad install): `python3 -m pytest -q -rs tests docs/unified_layout` | 2544 passed, 274 skipped (all not-applicable combination cases), 0 failed |
| `python3 examples/maps.py` | prints the replacement table and endpoint errors (checked by `test_example_runs`) |

AIR evidence level: module construction and `build(target="npu2")` only; nothing executed.

#### Limits

- `nest`, `to_attr`, the explorer and AIR see the flat form; a view's `mapping` keeps the parts.
- A named source cannot bind until 03 names partition domains (strict R4).
- No closed-form inverse beyond placements; no composition after a replicated map; no semantic equality.
- `view._rowmajor` / `_unrowmajor` remain (03).

#### Completion criteria

One mathematical abstraction (`IndexMap`) with separate instance choices and documented limits: met. Deliverables: identity, permutation and the nonbijective cyclic case; valid and invalid endpoints; composition order, associativity and identity; reverse queries; an independently replaceable map example: met. Accepted (D28).

### 2026-12-04 — acceptance (D28)

- The four deviations (M1, M2, M6, M8–M12 as proposed; M4 dropped; map-level multi-coordinate tables; placement-or-table inverses) are approved.
- Strict R4 at `bind` stays a `ValueError`; the diagnostic now reads "explicitly named source domains cannot yet be associated with anonymous decomposition partition domains through ordinary bind; explicit association belongs to milestone 03".
- Final compatibility check, `tests/test_maps.py::test_anonymous_bound_maps_bind_and_named_ones_wait_for_milestone_03`: an unbound map binds; an anonymous `BoundMap` binds with the same pieces at every point; a named-source `BoundMap` is refused with that diagnostic, alone and as the first part of a composition. The test was tightened to match the diagnostic and to cover the composition; no other test was needed (unbound maps bind throughout the suite).
- Residual for 03: explicit association of named domains at binding; `view._rowmajor` / `_unrowmajor`.
- Rerun before the commit: `python3 -m pytest -q` 2460 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout` 28 passed, 3 skipped; with AIR, Chrome and Playwright 2544 passed, 274 skipped, 0 failed.
