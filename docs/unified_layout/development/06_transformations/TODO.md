# 06 — Layout transformations

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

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
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
