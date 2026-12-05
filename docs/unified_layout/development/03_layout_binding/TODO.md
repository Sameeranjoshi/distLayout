# 03 — Layout construction and binding

**Status:** **Complete** (accepted by the user 2026-12-04, D29). Design and implementation records and acceptance at the end of this file. Committed as "Milestone 03: layout construction and binding".

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
01 and 02 approved. Resolve O03.

## Objective
Preserve decomposition and map as independently inspectable constituents of a reusable layout.

## Work to perform when selected
Review Layout, bind and DistributedView. Prefer Layout(decomposition, mapping), reuse current constructor and bind semantics if possible. Define when compatibility is checked; clarify unbound vs bound endpoints, query semantics and storage of constituent objects. Demonstrate data, compute and spatial roles without a mandatory LayoutConfig.

## Deliverables and tests
Three independent layout examples; binding on compatible domains; change one map without changing other specs; incompatible binding diagnostics; existing API regression tests.

## Completion gate
Same common vocabulary across roles and no irreversible flattening; readable API and explicit role semantics.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **`tree.Layout`** (`distlayout/tree.py`): `Layout(cut, map, level=None, inner=None, overrides=None)`.
  - It is a frozen dataclass and already an unbound (decomposition, mapping) pair; the constituents are available as `.cut` and `.map`.
  - `Layout(cut, map)` with two arguments works today.
  - It is not hashable when `overrides` is set (a `dict` field; checked at installation). `TreeView.classes` compares layouts with `==`.
- **Binding**
  - `bind(source, decomposition, mapping, global_shape=None) → DistributedView`. Construction checks that the decomposition fits the shape and that the map accepts its part counts.
  - `bind_tree(source, layout, global_shape=None) → TreeView`.
  - `bind(source, layout)` raises `TypeError`: the mapping argument is missing.
- **Bound view** (`DistributedView`)
  - Keeps its constituents as `.source`, `.decomposition` and `.mapping`.
  - Queries: `primary_owner`, `holders`, `partitions`, `partition_of`, `partition_at`, `partition_region`, `pieces_at`, `held_region(s)`, `owned_region(s)`, `local_shape`, `max_local_shape`, `local_index`, `global_index`, `is_local`, `is_primary`, `is_uniform`, `stacked`, `source_region`, `plan`, `validate`, `table`, `to_attr`.
- **A third spelling:** `layouts.cyclic`, `block_cyclic` and `skew` return `(cut, map)` tuples.
- **Tests:**
  - `tests/test_core.py`;
  - `tests/test_tree.py` (single- and multi-level);
  - `tests/test_combinations.py`;
  - `docs/unified_layout/test_three_maps.py` (`test_each_mapping_changes_only_its_own_view`).
- **Experiments:**
  - `three_maps.views(data=, compute=, place=)` binds three roles over one `WORKERS` grid, shared by convention only:
    - the data tensor;
    - the iteration space;
    - the PE array.
  - `spatial_proto.spatial_tree` builds `Layout` trees.
  - `phase1_kernel` takes separate data and placement trees.
- **Archived background (not decisions):**
  - design review §5.1: designs A (convention), B (optional container) and C (typed wrappers);
  - problem P3: no named shared worker grid;
  - problem P10: two spellings of a layout.

### Actual gaps

- **Three spellings of one idea:**
  - `bind(source, cut, map)`;
  - `bind_tree(source, Layout)`;
  - `(cut, map)` tuples.

  `bind` does not accept a `Layout` (O10).
- **Roles are a convention only.** Nothing records that a view is data, compute or spatial, or that two views share a worker grid. D07 rules out a mandatory container; an optional grouping is allowed only for a demonstrated consumer.
- **Unstructured incompatibility diagnostics.** An incompatible binding raises `ValueError` with a message, not a structured diagnostic that names the failing component.
- **`Layout.level`** sits in the constructor with two meanings (O15, decided in 04). It affects the construction signature.
- **No compatibility policy.** There is no written policy for existing call forms and names (O21).

### Implementation boundaries

- **In this milestone:**
  - the construction and binding signatures (O03, O10);
  - the compatibility policy for them (O21);
  - three independent role examples (data, compute, spatial);
  - replacing one map without touching the other specifications;
  - incompatible-binding diagnostics;
  - regression tests for the existing call forms.
- **Deferred to later milestones:**
  - per-level semantics and the `level` split (04);
  - role-specific legality (05);
  - access relations (07);
  - serialization (09).
- **Do not rebuild:** `DistributedView` and its queries, `TreeView`, `bind_tree`. Do not flatten a tree irreversibly; `nest` and `flatten` already exist for that.

### Dependencies

- **Milestones:** 01 and 02.
- **Decisions:**
  - O03, O10 and O21;
  - O12 (map endpoints, from 02);
  - D03, D07 and D08 constrain the answer.
- **Environment:** none.

## Execution checklist
- [x] Inspect existing implementation and reconcile prior work. (2026-12-04, at `2e0a185`)
- [x] Identify design decisions, supported cases, and smallest required change. (2026-12-04, choices L1–L10 below)
- [x] Review proposed public API/semantics before implementation, if changes are necessary. (approved with revisions, D29)
- [x] Implement only approved scope and add focused examples/tests, if authorized.
- [x] Record actual results, limitations, changed files and evidence.
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence

### 2026-12-04 — design session (at `2e0a185`, no code changed)

Prerequisites confirmed: milestones 01 (`0dbb25d`) and 02 (`2e0a185`) are committed on `main`, the working tree was clean, and `Domain`, `linearize` / `delinearize`, `partition_domain`, `IndexMap`, `BoundMap`, `Composed` and `compose` are exported from `distlayout` with their tests (`tests/test_domains.py`, `tests/test_maps.py`).

#### Reconciliation confirmed, with corrections

The reconciliation above was written at `6e5a8f4`, before 01 and 02. It holds, with these corrections and additions found by reading the code and probing it with `python3`:

- **`Layout` is hashable without `overrides`** (its fields are frozen dataclasses: `Decomposition`, `Mapping`, `OwnerMap`, `TableMap`, `BoundMap`, `Composed`); with `overrides` it is not (`dict`). `TreeView.classes` and `viz.to_spec` (`viz.py:373`) compare layouts with `==`, never hash them.
- **`bind` keeps its constituents by identity:** `view.decomposition is cut` and `view.mapping is map`; a `Composed` map stays a `Composed` in the view (only `nest`, `to_attr`, the explorer and AIR read its flat form). Nothing is flattened at binding.
- **A `Domain` already binds as a source:** `bind(Domain((8, 4), "iterations"), cut, map)` works today, because `bind` takes any handle with a `.shape`; the domain becomes `view.source.handle` and its name is not checked or used.
- **Named destinations already bind:** `Map(G, ...).on((4, 2), Domain((4, 2), "workers"))` binds (anonymous source, R3) and `view.mapping.destination` is the named domain. Only a named *source* is refused.
- **Strict R4 at bind** (D28): `BoundMap.check(num_parts)` matches the map's source against the decomposition's anonymous `Domain(num_parts)`; a named source fails with the diagnostic that names milestone 03 (`composition.py`, `BoundMap.check`; pinned by `test_anonymous_bound_maps_bind_and_named_ones_wait_for_milestone_03`). `Composed.check` delegates to its first part, so a composition starting with a named source fails the same way.
- **`bind(source, layout)`** raises `TypeError: bind() missing 1 required positional argument: 'mapping'`.
- **Import order:** `tree.py` imports `bind` from `view.py`, so `view.bind` cannot import `Layout` at module level (circular import).
- **Incompatibility diagnostics** are the component's own `ValueError` text, e.g. `component 0 has 4 parts but grid axis 0 has 2 PEs (v0 needs one partition per PE)`, with no mention of binding, of which component failed or of the shape.
- **No caller passes `decomposition=` or `mapping=` to `bind` by keyword** in the repository (`global_shape=` is used, `examples/eltwise_add_with_l2_dist.py`). About 200 `bind(...)` call sites use the three-argument form, including the AIR backend.
- **Residual items owned here:** `view._rowmajor` / `view._unrowmajor` (private enumeration copies pinned to `linearize` / `delinearize`, D26); named source domains at bind (D28).

#### Proposed design (awaiting review; nothing here is accepted)

The existing `distlayout.Layout` stays the one layout type for flat and tree layouts (O10); no new class. Smallest public change, three items:

```python
# 1. bind takes a Layout (O03, O10); the three-argument form is unchanged
bind(source, layout, *, global_shape=None) -> DistributedView     # leaf layouts only
bind(source, decomposition, mapping, global_shape=None)           # as today

# 2. Layout names its piece domain (the explicit association D28 deferred to 03)
Layout(cut, map, level=None, inner=None, overrides=None, pieces=None)   # pieces: Optional[str]

# 3. A view keeps the layout it was bound from
view.layout            # the Layout object given to bind; Layout(cut, map) for the 3-argument form
                       # view.decomposition is view.layout.cut; view.mapping is view.layout.map
```

Semantics:

- **Binding a layout:** `bind(source, layout)` is `bind(source, layout.cut, layout.map)` plus the piece name. A layout with `inner` or `overrides` is refused with a `ValueError` that points at `bind_tree` (binding would drop the levels). `bind_tree` keeps accepting leaf layouts, and passes `pieces` to every node it binds.
- **Piece domain:** at bind the decomposition provides `Domain(num_parts(shape), layout.pieces)`, matched against the map's declared source with the existing rules R1–R5 (`composition._match`): an unbound map accepts it (R3, nothing is mutated); a named source needs the same name (R2); a named source with `pieces=None` is refused (strict R4, the hint now says `pass pieces="<name>" to Layout`). `pieces` is a name, not a `Domain`: the shape comes from the decomposition and the bound shape, so it is not declared twice.
- **When compatibility is checked:** shape-free endpoint checks (piece name against the map's source name, R2/R4, and piece rank against the source rank) at `Layout` construction; everything that needs a shape (decomposition fits the source, part counts against the map) at `bind`, as today.
- **Diagnostics:** incompatible binding stays a `ValueError`, raised `from` the component's error, with a prefix naming the failing component and the shape, e.g. `bind: the map does not accept the pieces of Decomposition(...) on shape (8, 4): ...`. The original text is kept.
- **Replacing one constituent:** `dataclasses.replace(layout, map=new_map)`; `Composed.replace(i, part)` for one part of a composed map. No new method.
- **Roles:** no role field and no container (D06, D07). Data, compute and spatial layouts are ordinary `Layout` values; a shared worker space is checked by naming the maps' destinations (`.on(..., Domain(shape, "workers"))`) and comparing `view.mapping.destination`.
- **Unchanged:** `Layout.level` (04), `Decomposition`, maps and `BoundMap` public API, `DistributedView` queries, `TreeView`, `nest`, `refine`, the `(cut, map)` tuples of `cyclic` / `block_cyclic` / `skew` (bridged by `Layout(*cyclic(8, 4))`), AIR, the explorer, the experiments.

#### Choices for review

| ID | Question | Recommended | Alternatives |
|---|---|---|---|
| L1 (O03, O10) | How `bind` takes a layout | Overload the second positional argument; keep the parameter names `decomposition`, `mapping` (now optional), `global_shape` | `layout.bind(source)` method; a `bind_layout` function; `bind_tree` as the only layout entry point (returns a `TreeView` for flat layouts) |
| L2 (D28) | Where named pieces are associated | `Layout(..., pieces="name")` | `Decomposition(*rules, pieces=)` so `partition_domain` returns a named domain; lenient: pairing in a `Layout` counts as association; `bind(source, layout, pieces=)` |
| L3 | When compatibility is checked | Shape-free endpoint checks at construction, the rest at bind | Everything at bind (today; a `Layout` is never checked alone); also map-specific structural checks at construction (duplicates `check`) |
| L4 | What the view keeps | `view.layout`, the object given to `bind` (keeps `level` and `pieces`) | Rebuild `Layout(decomposition, mapping)` on demand (drops `level`, needs `pieces` stored elsewhere) |
| L5 | `bind` on a tree layout | `ValueError` pointing at `bind_tree` | Return a `TreeView` (return type depends on the value); bind the root and ignore `inner` (silent loss) |
| L6 | Diagnostics | Prefixed, chained `ValueError` naming component and shape | A `LayoutBindError(ValueError)` with a `component` field (structured; belongs with 05's diagnostics) |
| L7 | Shared worker space across roles | Named map destinations, compared by the user; optional `view.destination` property (uniform for unbound maps) | Optional thin grouping (archived design B; needs a demonstrated consumer, D07); `role=` tag on `Layout` (no semantics before 05) |
| L8 | `DataSource.domain` (deferred to 03 by D25.9) | Not added: nothing consumes a source-domain name before 07; `bind(Domain(...), layout)` already works, and a layout requires only shape compatibility of its source | `DataSource.domain` property; a name requirement on the layout's source |
| L9 | Where the `Layout` class lives | Move it to `view.py` next to `bind`; `distlayout.tree.Layout` re-exported (same object) | Keep it in `tree.py` and import it lazily inside `bind` |
| L10 (O21) | Compatibility policy | Every name in `distlayout.__all__` and every call form in README, examples and tests keeps working with the same results; error types kept, messages may improve; no deprecation in 03; new parameters keyword or last | Deprecate `bind(source, cut, map)` (about 200 call sites, the AIR backend among them) |

#### Compatibility risks (if approved as recommended)

- `bind(source, cut)` without a map still raises `TypeError`, with a new message.
- `repr(Layout(...))` gains `pieces=None` (a new dataclass field); no test or generated output reads it (the explorer builds its own text).
- `Layout(cut, map_with_named_source)` without `pieces` now fails at construction instead of at `bind`; such a layout could never bind.
- The R4 diagnostic text changes; `test_anonymous_bound_maps_bind_and_named_ones_wait_for_milestone_03` is updated to the new behaviour (named sources bind with `pieces=`, still refused without).
- `Layout.__module__` becomes `distlayout.view` under L9; `distlayout.tree.Layout` and `distlayout.Layout` stay the same object.

#### Planned files and tests (if approved)

- `distlayout/view.py`: `Layout` (L9), `bind` overload, `DistributedView(..., layout=None)` and `.layout`, the named piece-domain match, prefixed diagnostics; replace `_rowmajor` / `_unrowmajor` with `linearize` / `delinearize` (residual).
- `distlayout/tree.py`: re-export `Layout`; `bind_tree` passes `pieces` per node; module docstring.
- `distlayout/composition.py`: a private helper so `BoundMap.check` / `Composed.check` match a provided (possibly named) piece domain; public `check(num_parts)` unchanged; new R4 hint.
- `distlayout/__init__.py` docstring; `README.md`; `docs/FEATURES.md`.
- `tests/test_layout_binding.py` (new): both spellings give the same pieces per point over the seeded combinations (`tests/combos.py`); one layout bound to two tensors and two shapes; `replace` of the map keeps the cut object; R1–R5 at construction and bind with `pieces`; diagnostics name the component; `bind` refuses tree layouts; `bind_tree` with `pieces`; `view.layout` identity; the three role examples.
- `tests/test_maps.py`: the milestone 03 test above.
- `examples/layout_binding.py` (new): the three role examples.
- Not touched: `decomposition.py`, `mapping.py`, `layouts.py`, `viz.py`, `backends/`, the explorer, `docs/unified_layout/*.py` experiments. O25 is not triggered: no experiment becomes library API.

### 2026-12-04 — implementation record (on `main` at `2e0a185`, uncommitted)

The proposal above is history; D29 is what was built (it differs in L3 and L9, and has no `view.destination`).

**API as built**

```python
bind(source, layout, *, global_shape=None)                      # leaf layouts only
bind(source, decomposition, mapping, global_shape=None)         # unchanged behaviour
Layout(cut, map, level=None, inner=None, overrides=None, pieces=None)
view.layout                                                     # always a leaf Layout
```

**Semantics beyond the decision text (for review)**

- Static checks at construction apply to a map with a declared source (`BoundMap`, or `Composed` whose first part has one): name, number of cut rules, and part counts when every rule is exactly `Block` or `UnevenBlock`. An unbound map declares no endpoint, so its part counts against its grid are still checked at binding.
- `bind_tree`: a node with `inner` / `overrides` gets a view whose `layout` is a leaf copy; `TreeView.layout` keeps the exact tree instance. Leaf nodes keep the exact instance.
- `TreeView.flatten` passes an inner map with a named source to `nest` in flat form; `nest` itself is unchanged and still refuses a named source given directly.
- Endpoint errors now carry the rule id (R1, R2, R4); `BoundMap.check` says "map source" instead of "bind:".

**Files:** `distlayout/view.py` (`bind`, `view.layout`, diagnostics, row-major copies replaced), `tree.py` (`pieces`, static checks, `bind_tree`, `flatten`), `composition.py` (private `_check_pieces`, messages), `__init__.py` docstring; `tests/test_layout_binding.py` (new, 83 cases), `tests/test_maps.py`, `tests/test_domains.py` (pins to the removed helpers dropped); `examples/layout_binding.py` (new); `README.md`, `docs/FEATURES.md`.

**Verification** (`notch165`, Python 3.12.12): the new tests failed first (82 failed, 1 passed), then 83 passed. `python3 -m pytest -q`: 2543 passed, 301 skipped. `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped. With the local MLIR-AIR build, Chrome and an existing Playwright copy: 2627 passed, 274 skipped, 0 failed.

**Limits:** `to_attr`, the explorer (including its code text) and AIR do not show or carry `pieces`; a named-source layout was not tried through AIR or the explorer. Placement direction (O13) and `level` (O15) are untouched.

### 2026-12-04 — acceptance (D29)

- Q1–Q4 accepted as built; no API change requested.
- Added `test_flatten_with_named_sources_matches_the_tree` (owners and holders of `flatten()` equal the tree's on every element, with replication; endpoint names stay on the tree) and `test_nest_still_refuses_a_named_source` (pins the deferred limitation). The flatten test fails if `flatten` passes the named map to `nest` unflattened (checked by mutation).
- Documented: `TreeView.layout` versus a node's `view.layout`; `flatten` output is flat; `pieces` is Python binding only.
- Final runs (`notch165`, Python 3.12.12): `python3 -m pytest -q`: 2545 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2629 passed, 274 skipped, 0 failed.
- Deferred: `nest` with a named-source map; `pieces` in `to_attr`, the explorer and AIR.

