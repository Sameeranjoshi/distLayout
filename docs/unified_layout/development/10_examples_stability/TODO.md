# 10 — Examples, documentation and stability

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
Produced incrementally; final gate after 08 and 09.

## Objective
Publish a small, coherent and reproducible user-facing baseline.

## Work to perform when selected
Consolidate educational progression: basic decomposition, independent maps, hierarchy, three layouts, elementwise AIR, stencil, stencil AIR when supported. Keep historical experiments separately. Review names and docstrings, compatibility, feature support matrix, installation instructions and test commands. Remove duplication only when replacement is proven.

## Deliverables and tests
Readable examples with expected outputs, visualizations where useful, actual generated IR and minimal tests; regression suite and known limitations.

## Completion gate
A new user can explain the abstraction, modify a single knob and inspect its consequences; artifacts reproducible and unsupported features honestly documented.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Examples:**
  - `examples/demo.py`: five design cases;
  - `examples/eltwise_add_with_l2_dist.py`;
  - `examples/gallery.py`;
  - the experiment scripts, which are runnable demos (`docs/DEVELOPMENT.md` "Examples").
- **Documentation:**
  - `README.md` (library guide);
  - `docs/FEATURES.md` (feature inventory);
  - `docs/DEVELOPMENT.md` (environment, commands, pitfalls);
  - `docs/unified_layout/EXPERIMENTS.md`.
  - The archived design review's §10 table maps eight educational examples to existing APIs. That table is background, not a plan.
- **Regression suite:**
  - `tests/` (library);
  - `tests/combos.py` and `tests/test_combinations.py` (seeded combination suite with independent oracles);
  - `docs/unified_layout/test_*.py`;
  - the baseline counts in `00_baseline/TODO.md`.

### Actual gaps

- **No library-level unified-layout examples.** The progression exists only as experiment scripts.
- **Experiment oracles are still under `docs/`** (O25).
- **Unverified install steps:** Playwright, and the MLIR-AIR wheel.
- **Soak mode is ❌** (`docs/FEATURES.md` §8).
- **The design record's role support matrix (§10) is unverified.** It should become rows in `docs/FEATURES.md` as milestones land, not a second list.

### Implementation boundaries

- **In this milestone:** incremental examples and tests produced with each milestone; at the end:
  - consolidation;
  - a names and docstrings review;
  - the support matrix in `docs/FEATURES.md`;
  - installation and test instructions.
- **Deferred:** new workloads (D10).
- **Do not rebuild:** the existing experiments. They stay as historical evidence; remove duplication only when a replacement is proven.

### Dependencies

- **Milestones:** everything before it; the final gate is after 08 and 09.
- **Decisions:** O21 (compatibility), O25.
- **Environment:** the full environment (AIR, browser) for the final gate.

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
