# 07 — Access relations and logical communication

**Status:** Complete (2026-12-05; D33). Discovery, revised design, implementation and acceptance are recorded under "Notes and evidence".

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
- [x] Inspect existing implementation and reconcile prior work.
- [x] Identify design decisions, supported cases, and smallest required change.
- [x] Review proposed public API/semantics before implementation, if changes are necessary.
- [x] Implement only approved scope and add focused examples/tests, if authorized.
- [x] Record actual results, limitations, changed files and evidence.
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence

### Discovery (2026-12-05, read-only probes at `9441dc0`)

- Existing and reused: `DistributedView.plan` / `MaterializationPlan` / `Transfer`; compute assignment as an ordinary `bind` of the iteration domain; footprints through `placement.held_regions(worker)` (flat) and `TreeView.held_regions(path)` (M04); the 1-D `inspect` (compute rows × `CSRPattern` × data). The data × compute join was written four times (two experiments, `examples/layout_binding.py`, the explorer text); linearized, `inspect` gives the experiment's unique elements and pairs exactly (40/20, 60/22, 48/20, 56/14).
- Gaps shown by probes: no check that two views use one worker domain (a compute layout on `Grid((2, 2))` or a differently named domain joined silently; a data tree with 2x2 herds looked up in a 3x2-herd fabric returned a footprint); `plan` accepted a request of another rank and returned wrong transfers; offsets and clipping existed only in the experiments; writes and output ownership were undefined, and `plan` cannot express a write to a replicated output.
- Revised design (after the first review): writes as plans on the compute view requested by output owners (no reversed `src_pe`); the symmetric peer rule as `_match` in both directions; flat views only; double execution arises only from a replicated axis of extent > 1 (custom overlapping or gapped cuts are refused at `bind`), detected by the M05 effective-holder count; documented `[w][k][m]` indexing.

### Architecture review (2026-12-05)

Approved with constraints (X1–X12 as revised): three functions over existing bound views; strict symmetric worker compatibility; existing `plan` semantics for reads and outputs; constant offsets, identity default, equal shapes, `boundary="clip"`; identity, unreplicated outputs; replicated computation refused (O24); flat views and explicit flattening only; the `plan` rank check; no spatial-layer dependency for the holder count (a private shared helper allowed); the missing-footprint check stays a recipe.

### Implementation record (2026-12-05, on `main` at `9441dc0`)

- **New public functions** (`distlayout/access.py`, exported):
  - `shared_workers(first, second, *more) -> Domain`: flat views only (`TypeError` for a `TreeView` or any other object); worker domain = map destination (`_destination`); view k against view 0 with `_match` in both directions; `ValueError` names the views and rule (R1, R2, R4) and adds "name the worker domain of every view, or of none". The strict rule is for peer comparison only; the directional rules elsewhere are unchanged.
  - `access_plans(data, compute, offsets=None, *, boundary="clip")`: checks flat views, `shared_workers`, `boundary == "clip"` (`NotImplementedError` otherwise), equal shapes, offset lengths before any `Box.shift`, at least one offset (`offsets=None` is one identity offset; an empty sequence is refused), execution once (`NotImplementedError`, O24). `result[w][k][m] = data.plan(w, box_k.shift(offset_m) ∩ domain)` or `None` when nothing remains; every grid worker a key, C order; idle workers map to `()`.
  - `output_plans(output, compute)`: same checks plus unreplicated output; `result[o][k] = compute.plan(o, output.owned_regions(o)[k])` (empty owned regions keep a plan without transfers); `local` = computed by `o`, otherwise `src_pe` computed it.
- **Bug fix:** `DistributedView.plan` raises `ValueError` when `request.rank != len(shape)` (previously a rank-1 request on an 8x4 view gave two duplicate local transfers, a rank-3 request one local transfer of the wrong volume).
- **Refactor:** the effective-holder count moved from `spatial._shared_piece` into a private `view._shared_pieces`, used by spatial (same behaviour) and access.
- **Tests:** `tests/test_access.py`, 118 tests: an element oracle (per iteration: `compute.holders`, `data.holders`, `primary_owner`; never `plan`) for reads (3 data × 4 compute × {elementwise, stencil}) and writes (4 output × 4 compute); the `[w][k][m]` request association; worker (1, 0) by hand; `inspect` on linearized views and a 1-D cyclic case; NumPy execution that reads only along planned transfers from worker stores and writes only along output plans, read back from `output.primary_owner` (3 data × 4 compute × 4 output, both programs), with wrong-source and wrong-producer variants failing (`KeyError`); 40 random seeds; a 12-case compatibility catalog (named, anonymous, mismatched, composed, grid axis names); trees refused, explicit flatten, names lost by flatten; replicated data allowed, replicated compute and outputs refused, extent-one replication; 36 assignment pairs (block, cyclic, uneven with an empty piece, collapsed with idle workers, table, composed); placement independence; independent replacement; the missing-footprint recipe; unsupported forms; the `plan` rank regression (rank 1 and rank 3); the example.
- **Mutation checks** (each restored): offset sign negated 80 of 118 fail; execute-once check removed 1; output plans on the output view 57; rank check removed 1; one-direction `_match` 2; every request dropped 87.
- **Example and docs:** `examples/access.py` (ownership versus assignment, the reads of one worker, counts, output ownership, one layout changed, placement, limits); README section "What a computation needs" and three vocabulary rows; FEATURES §1, §4, §6 rows.
- **Counts for the 8x4 five-point stencil** (blocks, owner computes): 160 access positions, 136 in-domain references, 24 clipped positions; 96 local and 40 remote references; 40 unique remote elements; 20 owner→reader pairs (shifted compute: 12, 124, 60, 22). These are logical requirements, not runtime transfer or message counts.
- **Existed before 07:** ownership and holder queries, requests and `plan`, compute assignment by `bind`, hierarchy queries and `flatten`, footprints, `inspect`. **Introduced by 07:** the three functions, the request indexing and checks, output planning through the compute view, the rank fix, the tests and example.

### Acceptance (2026-12-05)

- Accepted without architectural change. Documentation clarified before the commit: `offsets=None` versus an empty sequence; the result indexing; clipping decides requested regions, not boundary values; remote references, unique elements and pairs are not runtime message counts; outputs are identity and unreplicated only; direct hierarchical compatibility and planning unsupported; explicit flattening loses named endpoints; logical locality is not physical memory accessibility; the strict peer rule applies to cross-layout comparison only.
- **Tests after the documentation updates** (`notch165`, Python 3.12.12): library 2738 passed, 301 skipped; experiments 28 passed, 3 skipped; full run with MLIR-AIR, Chrome and Playwright 2822 passed, 274 skipped, 0 failed (all skips in `test_combinations`).
- **Limitations:** flat views only (no tree compatibility, per level or with overrides; no planning across trees; `flatten()` loses named endpoints); constant offsets, equal shapes, `"clip"` only (no affine or transposed access, no periodic boundary); remote parts from the primary owner only; replicated computation (O24) and replicated outputs refused; unique elements and pairs counted by enumeration in tests and the example (1-D: `inspect`); runtime transfers, messages, routing, cost, memory accessibility and redistribution (O23) not determined; the missing-footprint check is a recipe; evidence covers the listed map kinds and 40 random seeds, not arbitrary custom maps or hierarchies.
- **Known correctness bugs outside the 07 fix (not changed):** `Box.contains_box`, `Box.intersect`, `Box.shift` (a too-long delta) and `DistributedView.source_region` silently truncate mismatched ranks.
