# Experiment index

> **Status: Experimental evidence.** Completed feasibility work. None of it is library API or an active task list.

Reproduce from the repository root. Environments (`<air env>`, `<browser env>`) are in [`../DEVELOPMENT.md`](../DEVELOPMENT.md).

## 1. Hierarchical spatial layout: segment, herd and PE placement

- **Question:** can the existing primitives describe spatial placement on AIR?
- **Commit:** `883d33b`
- **Implemented:** the PE array bound as a domain; a segment → herd `Layout` tree; placement tables; an emitter with 4 segments × 6 pinned herds.
- **Demonstrated:** no new layout primitive needed for the regular case; all 96 PEs match an arithmetic oracle; `-air-place-herds-by-token` accepted the 24 pins and rejected a clashing one.
- **Not demonstrated:** execution; NPU placement or `air-to-aie`; non-affine or 2-D table permutations; holes.
- **Files:** [`REPORT.md`](REPORT.md), `spatial_proto.py`, `air_emit.py`, `probe.py`, `probe2.py`, `mlir/spatial.mlir`, `mlir/swap.mlir`, `mlir/*placed.mlir`
- **Tests:** `test_spatial_proto.py`
- **Run:** `python3 -m pytest -q docs/unified_layout/test_spatial_proto.py`; `<air env> docs/unified_layout/air_emit.py [swap]`. The placement pass run is **not reverified** (it needs `air-opt`).

## 2. Phase 1: independent data and placement mapping

This experiment has no separate report; this entry is its record.

- **Question:** can one kernel keep its data windows fixed while physical placement changes?
- **Commit:** `80f3227`
- **Implemented:** `C = 2*A + 1` on a 12 × 8 array, one element per core; data windows from one tree, herd pins (`at=`) from another; identity, swapped segments, rotated herds, both.
- **Demonstrated:** the emitted modules are identical once `x_loc` / `y_loc` are masked; the pins equal the layout.
- **Not demonstrated:** execution. The "result is correct" test replays the **layout's windows** in NumPy, not the emitted module. Data shape equals PE-array shape; it does not use `backends/air.py`.
- **Files:** `phase1_kernel.py`, `mlir/phase1_both.mlir`
- **Tests:** `test_phase1.py`
- **Run:** `<air env> -m pytest -q docs/unified_layout/test_phase1.py` (passed on 2026-12-03)

## 3. Three independent mappings

- **Question:** can data ownership, computation assignment and placement be configured independently over one worker grid?
- **Commit:** `e12061d`
- **Implemented:** three `bind`s over `Grid((4, 2))`, a join reporting local and remote accesses and hop distance, and a cross-check through `plan`.
- **Demonstrated:** yes for an 8 × 4 elementwise kernel; placement changes distance and never locality.
- **Not demonstrated:** any AIR emission of compute assignment; a named shared worker space; several workers per PE. Hop counts are a proxy.
- **Files:** [`THREE_MAPS.md`](THREE_MAPS.md) (see its erratum), `three_maps.py`
- **Tests:** `test_three_maps.py`
- **Run:** `python3 docs/unified_layout/three_maps.py`; `python3 -m pytest -q docs/unified_layout/test_three_maps.py`

## 4. Stencil access composition and communication planning

- **Question:** do the three mappings still compose when iterations read neighbours?
- **Commit:** `cf1714c`
- **Implemented:** a five-offset access list; shifted boxes through `plan`; counts of local and remote reads, unique halo elements, worker pairs and hops.
- **Demonstrated:** results equal NumPy for every combination tried; logical communication does not depend on placement.
- **Not demonstrated:** hierarchy (one worker per PE); AIR emission; a library access relation; timing.
- **Files:** [`STENCIL_EXPERIMENT.md`](STENCIL_EXPERIMENT.md), `stencil.py`
- **Tests:** `test_stencil.py` (needs numpy)
- **Run:** `python3 docs/unified_layout/stencil.py`; `python3 -m pytest -q docs/unified_layout/test_stencil.py`

## 5. Unified explorer

- **Question:** can the same mappings be shown interactively and stay equal to the Python?
- **Commits:** `e1f7933` to `cf1714c`
- **Implemented:** the "Spatial layout (AIR)" and "Data · compute · placement" tabs.
- **Demonstrated:** the page agrees with `bind_tree` on 10 layouts and with `stencil.report` on 72 configurations.
- **Not demonstrated:** the tabs have their own JavaScript mapping tables; they do not evaluate arbitrary expressions or reuse the data tab's port.
- **Files:** [`EXPLORER.md`](EXPLORER.md), `explorer_src/`, `gen_artifacts.py`
- **Tests:** `test_explorer.py`, `../../tests/test_explorer_page.py`
- **Run:** `<browser env> python3 -m pytest -q -rs docs/unified_layout/test_explorer.py`

## 6. AIR emission demonstrations (library, for reference)

These are not unified-layout experiments; they exercise library code.

- **Demonstrated:** `examples/eltwise_add_with_l2_dist.py` builds a module byte-identical to upstream's `eltwise_add_with_l2`; owner-map, halo and ghost-gather kernels build with real `air.api`.
- **Not demonstrated:** compilation to a binary or execution.
- **Tests:** `tests/test_air_real.py`, and the AIR cases in `tests/test_combinations.py`
- **Run:** `<air env> -m pytest -q tests/test_air_real.py`
