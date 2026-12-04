# 03 — Layout construction and binding

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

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
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
