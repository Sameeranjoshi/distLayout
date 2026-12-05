# 06 — Layout transformations

**Status:** Complete (2026-12-05; D32) as a consolidation milestone: existing transformation mechanisms with a stated contract; the overrides copy is the only new library behaviour.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
05 complete; individual transform contracts reviewed.

## Objective
Support a small set of compositional operations while preserving independent knobs.

## Work to perform when selected
Audit existing map permutations, refinement and region operations. Select only necessary replace/remap, permute and supported refine operations. Specify input/output domains, invariants, effects on IDs and whether references need updating. Avoid automatic rewriting of dependent layouts; report incompatibility.

## Deliverables and tests
Before/after mapping example, supported refinement example, unchanged constituent checks, legality and invariants tests.

## Completion gate
Transformations are understandable and tested; no claim of universal program correctness, no optimizer.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Library operations**
  - `layouts.refine(view, axis, k)`: rank split.
  - `layouts.nest(view, cut, map)`: refinement that flattens the levels.
  - `cyclic`, `block_cyclic`, `skew`.
  - `TreeView.flatten()`.
  - `irregular.renumber(owner)`: renumbering ids.
  - `as_placement`: normalizes a mapping to a plain placement.
  - `expr.substitute` and `substitute_all`: compose expressions.
  - `Box.shift` and `intersect`, and `IndexSet` set operations.
- **Replacing one map today** means building a new `Layout`, or calling `bind` again with another map. `Layout` is a frozen dataclass, so `dataclasses.replace` works. The other constituents are untouched.
- **Experiments already showing independent replacement**
  - `spatial_proto.spatial_tree(seg_map=…, herd_map=…)`.
  - `three_maps.views(data=, compute=, place=)`.
  - Phase 1 placement variants: `test_phase1.py::test_program_is_identical_up_to_placement`.
- **Tests**
  - `tests/test_owner_maps.py`: `refine`, `nest`.
  - `tests/test_tree.py::test_a_uniform_tree_owns_what_nest_owns`.
  - `tests/test_combinations.py`: metamorphic, e.g. refine twice equals refine once.
  - `test_spatial_proto.py`: `test_permuted_placement_keeps_the_cuts`, `test_permuted_placement_moves_footprints_only`.
  - `test_three_maps.py::test_each_mapping_changes_only_its_own_view`.

### Actual gaps

- **No named operations with stated invariants.** Remap, permute and refine have no contract covering input and output domains, effect on ids, or what is preserved.
- **Missing operations:** coarsen, translate, reshape.
- **`refine` and `nest` work only on bound views,** not on unbound layouts.
- **`nest` loses levels; a tree keeps them.** The relation between the two is tested but not specified.
- **No report of dependent layouts.** Nothing says when a change makes another layout incompatible.

### Implementation boundaries

- **In this milestone:** a small set of operations, each with a contract and tests:
  - replace or remap;
  - permute;
  - supported refinement.
- **Deferred:**
  - an optimizer and automatic rewriting of dependent layouts (D10);
  - redistribution (O23);
  - general reshape or flatten algebra unless a consumer needs it.
- **Do not rebuild:** `refine`, `nest`, `flatten`, `renumber`, expression substitution.

### Dependencies

- **Milestones:** 05.
- **Decisions:**
  - the composition order (O02, from 02);
  - per-level replacement (04).
- **Environment:** none.

## Execution checklist
- [x] Inspect existing implementation and reconcile prior work.
- [x] Identify design decisions, supported cases, and smallest required change.
- [x] Review proposed public API/semantics before implementation, if changes are necessary.
- [x] Implement only approved scope and add focused examples/tests, if authorized.
- [x] Record actual results, limitations, changed files and evidence.
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence

### Discovery (2026-12-05, read-only probes at `01de033`)

- Every requested scenario is expressible with existing mechanisms: `dataclasses.replace` on `Layout` (cut, map, level, inner, overrides), nested `replace` per level (checked at depth 3), per-piece overrides, `Composed.replace`, `compose` for permutations, an inner level or the flat `refine` for refinement, and a new `bind` / `bind_tree`.
- Incompatible replacements are reported at construction, `bind` or `bind_tree` (eleven cases); none is adjusted.
- `dataclasses.replace` fails with a confusing `TypeError` on `Decomposition`, `UnevenBlock`, `OwnerMap` and `Composed` (field names differ from `__init__` parameters); each is rebuilt directly, `Composed` has `replace(i, part)`.
- Defect: `Layout.overrides` was the caller's dict itself; editing that dict, or the dict of a `replace()` copy, changed the original layout.
- Design IDs T1–T9; review: approved with revisions (T2 subject to compatibility probes).

### Architecture review (2026-12-05)

Approved with revisions: consolidation (T1); fix the overrides aliasing if compatibility probes allow (T2); document replacement forms (T3); nested `replace`, no helper (T4); permutations are compositions, piece versus worker distinguished, a non-identity map in a test (T5); tree and flat refinement documented with their equivalence conditions, holders and coordinates verified (T6); piece-key semantics after a recut documented (T7); coarsen, translate, reshape deferred (T8); cross-layout work stays in 07 (T9). No new public operation APIs, transformation abstraction or layout types.

### Implementation record (2026-12-05, uncommitted, on `main` at `01de033`)

- **T2 compatibility probes** (`MappingProxyType` versus a copied plain dict):

  | Behaviour | dict before | `MappingProxyType` | copied dict (chosen) |
  |---|---|---|---|
  | `dataclasses.replace` | ✅ | ✅ | ✅ |
  | `dataclasses.asdict` / `astuple` | ✅ | ❌ `cannot pickle 'mappingproxy'` | ✅ |
  | `copy.copy` | ✅ | ✅ | ✅ |
  | `copy.deepcopy` | ✅ | ❌ | ✅ |
  | `pickle` round trip | ✅ | ❌ | ✅ |
  | equality with an equal layout | ✅ | ✅ | ✅ |
  | `hash` | ❌ (dict) | ❌ | ❌ (unchanged) |
  | repr | `overrides={...}` | `mappingproxy({...})` | `overrides={...}` |
  | tree, `flatten`, explorer (`viz.py` reads `node.layout.inner` and children, not overrides) | ✅ | ✅ | ✅ |

  The read-only proxy breaks deepcopy, pickling and `asdict`, so it was not adopted. The fix is a copy into a new plain dict in `Layout.__post_init__`: the caller's dict and the dict of a `replace()` copy no longer reach the layout. Not claimed: read-only overrides (writing into `layout.overrides` in place still works and is documented as unsupported), deep immutability of other constituents, hashability.
- **Library:** `distlayout/tree.py`, `Layout.__post_init__` copies `overrides` (6 lines) and the docstring states piece-key semantics after a recut and the copy (5 lines). No other library change; no new names.
- **Tests:** `tests/test_transformations.py`, 29 tests at review (30 after acceptance, below): one field replaced keeps every other (`is`; the overrides container is copied, its children are the same objects); depth-3 nested replace; piece permutation on 150 random views; piece versus worker permutation with a non-identity map (all 4 pieces differ); permutation versus remapping (`is_bijective`); a composed map inside a tree; override under remap and recut; eleven incompatible replacements, each at its stage with the original still binding; a same-count recut needing no other change; tree versus flat refinement on 200 random views (owners, holder sets, held regions, local coordinates, flat grid; replicated parents included); stacked parent refines only flat; originals and old views unchanged after five replacements; overrides copy; dict compatibility (copy, deepcopy, pickle, `asdict`, equality, repr); the example.
- **Mutation checks:** without the copy 5 tests fail; `nest` with floordiv and mod swapped, 3 fail; `Composed` applying parts in reverse, 3 fail.
- **Example and docs:** `examples/transformations.py` (seven sections with diagrams on the 12x8 example); README "Changing one decision" (contract table, permutation, override, refinement-equivalence and preservation notes) and a vocabulary row; FEATURES §4 rows.
- **Tests run** (`notch165`, Python 3.12.12): `python3 -m pytest -q` 2619 passed, 301 skipped; `docs/unified_layout` 28 passed, 3 skipped; full run with the local MLIR-AIR build, Chrome and Playwright 2703 passed, 274 skipped, 0 failed.
- **Existed before 06 (reused unchanged):** `dataclasses.replace` on `Layout`, `Composed.replace`, `compose`, endpoint checks, per-level inner and per-piece overrides, `refine`, `nest`, `flatten`, rebinding. **Introduced by 06:** the operation contract, the overrides copy, the example, and the tests above.
- **Limitations:** no coarsen, translate, reshape (T8); no per-level helper (T4); `dataclasses.replace` still fails on `Decomposition`, `UnevenBlock`, `OwnerMap`, `Composed` (T3, documented); a recut silently re-targets override keys that still exist (T7, documented); stacked parents refine only flat and trees with overrides do not flatten (H12); `nest` refuses a named-source inner map (H9); no dependent-layout reporting across layouts (07); no transformation history.

### Acceptance (2026-12-05)

Accepted with documentation corrections, made before the commit:

- **T2 deviation accepted:** the plain-dict copy instead of `MappingProxyType` (justified by the probes). Wording: a `Layout` owns its overrides container; construction and `replace` no longer introduce external dict aliasing; child layouts stay shared; the dict stays mutable; full immutability is neither enforced nor claimed. Future architectural deviations are returned before an alternative is implemented.
- **Permutation statement corrected** (README, example, test comment): `compose(P, M)` = M∘P and `compose(M, Q)` = Q∘M are the same assignment exactly when M∘P = Q∘M; with the same permutation as P and Q, when it commutes with M. The identity is sufficient, not necessary. The test now also checks a non-identity commuting pair (a transpose and flipping both axes); FLIP / TRANSPOSE stays the non-commuting example.
- **Refinement contract qualified** (README, FEATURES, example): equivalence (owners, holders, regions, local coordinates under the concatenated worker coordinate) is stated for layouts both forms accept: compatible endpoints, a refinement valid in every parent piece, no stacked parents, no overrides, no named-source inner map for a direct `nest`. Not a general equivalence. `replace(L, inner=child)` adds a level only when `L` is a leaf; on a non-leaf it replaces the default child (test `test_replacing_inner_adds_a_level_only_on_a_leaf`).
- **Tests after the corrections** (`notch165`, Python 3.12.12): library 2620 passed, 301 skipped; experiments 28 passed, 3 skipped; full run with MLIR-AIR, Chrome and Playwright 2704 passed, 274 skipped, 0 failed.
- **Recorded:** 06 consolidates existing functionality; the defensive overrides copy is the only substantive new library behaviour; full immutability unsupported; cross-layout compatibility → 07; redistribution (O23), automatic dependent rewriting and optimization (D10) deferred. No open decision resolved.
