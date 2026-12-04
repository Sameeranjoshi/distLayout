# 08 — AIR Python adapter and AIR-MLIR

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
04 and 05 approved; 07 for access-driven stencil. Resolve O09.

## Objective
Generate readable, valid AIR-MLIR using common layout queries and AIR Python.

## Work to perform when selected
Audit current backend and experimental emitter; avoid duplicate emitters. Stage A: hierarchy/placement. B: elementwise data ownership, windows and allocations. C: explicit compute assignment and output mapping. D: stencil communication realization using supported mechanisms. Verify actual binding APIs, attributes, memory spaces and target limitations. Treat shared-L2 halo and direct PE-to-PE communication distinctly. Do not assume all hierarchy forms or mappings are legal.

## Deliverables and tests
For each supported slice: example.py, query/spec output, generated example.mlir, regeneration command, verification/pass results, reference/execute results where available.

## Completion gate
Inspect actual emitted IR and separate verification, lowering and execution evidence; report missing environment explicitly. No new dialect by default.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Library backend** (`distlayout/backends/air.py`, imports `air.api` lazily)
  - Coordinates and windows: `herd_space`, `offsets`, `slice_key`, `local_region`, `schedule`, `for_each_piece`.
  - Local buffers: `alloc_local`, `load_local`, `store_local`, `local_shape`.
  - Regions and halos: `region_shape`, `size_classes`, `for_each_region`, `halo_load`, `store_owned`.
  - Whole kernel: `copy_kernel`.
  - Ghosts: `gather_runs`, `for_each_pe`, `ghost_footprint`, `ghost_load`, `ghost_gather_kernel`.
- **Owner-map inversion** (`distlayout/backends/schedule.py`): `solve`, `Schedule`, `is_placement`, `Text`.
- **Text output:** `viz.air_code` prints AIR text for the explorer.
- **Example:** `examples/eltwise_add_with_l2_dist.py` builds a module byte-identical to upstream `eltwise_add_with_l2`.
- **Experiments** (under `docs/unified_layout/`)
  - `phase1_kernel.py` (`build`, `module_text`, `variants`): a hand-written launch with one segment per logical segment and pinned herds. It bypasses `backends/air.py`.
  - `air_emit.py` (`build`): 24 pinned herds.
  - `probe.py`, `probe2.py`.
  - `mlir/*.mlir`: recorded output.
- **Tests**
  - Library: `tests/test_air_backend.py` (`IndexExpr` adapter; needs `MLIR_AIR_SRC`), `tests/test_air_regions.py`, `tests/test_air_schedule.py`, `tests/test_air_ghosts.py`, `tests/test_air_real.py` (real `air.api`), and the AIR cases in `tests/test_combinations.py`.
  - Experiments: `docs/unified_layout/test_phase1.py`, `test_explorer.py::test_artifacts_match_the_emitted_modules`.
- **Environment.** `docs/DEVELOPMENT.md` "AIR environment" applies: on CHPC the wheels fail on glibc 2.28, so use the local MLIR-AIR build at `$HOME/other/spatialAIR/mlir-air`, verified at `821dcbd7`, on a compute node. Current scope: the AIR level only (L3 → L2 → L1), no NPU lowering.

### Evidence levels (keep them separate in every report)

| Level | Today |
|---|---|
| Module construction with real `air.api` | yes (library tests, Phase 1, `air_emit.py`) |
| AIR verification | only through `air.api` construction and text checks; no recorded `air-opt` verify run |
| Placement-pass execution | recorded once at `883d33b` (`mlir/*placed.mlir`), not reverified |
| Lowering (`air-to-aie`, binary) | no |
| Hardware execution | no |

### Actual gaps

- **Not emitted:** compute assignment, layout trees, channels (halos come from L2; "shared-L2 halo" is not PE-to-PE communication).
- **Phase 1 sits outside the backend.** Two herd-coordinate conventions result: element offsets in `herd_space`, PE indices in Phase 1 (O16).
- **Refused with a reason:** owner maps with uneven tiles or halos.
- **AIR limits** (archived design review §8.4):
  - `air.segment` has no `at=`;
  - herds are 1-D or 2-D;
  - segment unroll is column-only;
  - `-air-flatten-segment` takes one herd per segment.
- **No golden-text tests.** Phase 1's masked comparison is the model to follow.
- **Stale module docstring.** `backends/air.py` still says "uniform layouts only", but uneven placements are emitted with one branch per size class (`docs/FEATURES.md` §1). Fix it when this milestone next touches the file.

### Implementation boundaries

- **In this milestone:** the TODO's stages A–D:
  - A: hierarchy and placement;
  - B: elementwise data windows and allocations;
  - C: compute assignment and output mapping;
  - D: stencil communication through supported mechanisms.

  Each stage comes with a readable `.mlir`, a regeneration command and separated evidence. Consolidate the Phase 1 emitter into the backend rather than adding a third emitter.
- **Deferred:**
  - new dialects (D11);
  - NPU lowering and execution (O22);
  - arbitrary hierarchies or mappings the target cannot place.
- **Do not rebuild:** `backends/air.py` primitives, `solve`, `copy_kernel`, `halo_load`, `ghost_load`.

### Dependencies

- **Milestones:** 04 and 05; 07 for the stencil.
- **Decisions:** O09, O16 (herd coordinates), O19 and O22.
- **Environment:** the MLIR-AIR Python environment; `air-opt` for pass evidence.

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
