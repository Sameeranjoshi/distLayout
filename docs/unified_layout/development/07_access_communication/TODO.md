# 07 — Access relations and logical communication

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
03 and 05 approved; 04 for hierarchy-specific queries. Resolve O07.

## Objective
Consolidate elementwise and stencil access/communication demos using existing request/planning machinery.

## Work to perform when selected
Review three_maps and stencil experiments. Separate read/write access semantics, boundary policy, input and output ownership. Reuse offsets/regions and existing plan APIs; distinguish local ownership, accessible storage and physical placement. Distinguish reference count, unique requested elements, and logical transfers. Define minimal interface; do not build general access analyzer.

## Deliverables and tests
Elementwise and five-point stencil Python examples; NumPy comparison, plan and ownership tests, documented boundary policy.

## Completion gate
Correct logical requirements for supported cases; explicit limitations. No routing, cost modeling, temporal scheduling or new workloads.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Requests and plans** (`distlayout/view.py`)
  - `DistributedView.plan(pe, request: Box) → MaterializationPlan(pe, request, transfers)`.
  - Each `Transfer(region, dst, src_pe, local)` has `.local`, `.remote` and `.is_local`.
  - The request is explicit; the docstring says that inferring it from accesses is "a later pass".
- **Irregular access** (`distlayout/irregular.py`)
  - `CSRPattern` describes the pattern.
  - `inspect(rows, pattern, x) → GhostSchedule` / `GhostPlan`: owned elements, ghosts, import and export lists, `local_csr`.
  - Executors `scatter`, `exchange`, `spmv`, `gather`; also `rectangle_fetch`.
- **Owner-computes halos on AIR** (`distlayout/backends/air.py`)
  - `halo_load`, `store_owned`, `region_shape(halo, boundary)`, `size_classes`, `for_each_region`, `copy_kernel(halo=)`.
  - Ghost movement: `ghost_load`, `ghost_gather_kernel`.
  - Halos are read from shared L2.
- **Explorer:** `viz.to_spec(halo=)` draws halo imports.
- **Experiments**
  - `three_maps.py`: `report`, `plan_join`, `run`.
  - `stencil.py`: `OFFSETS`, `reads`, `report`, `plan_report`, `run`, `reference`, `EXPERIMENTS`.
  - Reports: `THREE_MAPS.md` (see its erratum), `STENCIL_EXPERIMENT.md`.
  - The explorer maps tab.
- **Tests**
  - `tests/test_core.py`: `plan` tests.
  - `tests/test_owner_maps.py::test_halo_plan_over_cyclic`.
  - `tests/test_irregular.py`, `tests/test_air_regions.py`, `tests/test_air_ghosts.py`.
  - `docs/unified_layout/test_three_maps.py`.
  - `docs/unified_layout/test_stencil.py`: NumPy reference, `plan` agreement, hand counts, placement changing distance only.

### Actual gaps

- **No library access relation.** `docs/FEATURES.md` §6: "Requests inferred from a computation's accesses ❌". Three partial forms exist:
  - halo radius (backend, viz);
  - `CSRPattern` (irregular);
  - `OFFSETS` (experiment).
- **Writes and output ownership are not modelled.** The stencil counts reads only.
- **Inconsistent boundary policy.** The stencil uses zero padding; `plan` and the backend take `boundary=` modes.
- **Experiment-only counting.** Reference count, unique elements and hop distance are counted only in the experiments, and hops are a proxy.
- **No planning across a tree** (`docs/FEATURES.md` §4), and the level at which locality is judged is open (O18).
- **Not decided:** redistribution (O23); compute replication (O24).

### Implementation boundaries

- **In this milestone:**
  - a minimal access interface: identity and constant offsets, with an explicit boundary policy;
  - requests from compute × access through the existing `plan`;
  - read/write and output-ownership semantics;
  - elementwise and five-point stencil examples with NumPy references.
- **Deferred:**
  - routing, cost models, temporal scheduling, and a general access analyzer (D10);
  - AIR realization (08, stage D);
  - redistribution unless the user decides otherwise (O23).
- **Do not rebuild:** `plan`, `MaterializationPlan`, `inspect`/`GhostSchedule`, backend halo functions.

### Dependencies

- **Milestones:** 03 and 05; 04 for hierarchy-specific queries.
- **Decisions:** O07, O18, O23 and O24.
- **Environment:** `numpy` for the experiment tests.

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
