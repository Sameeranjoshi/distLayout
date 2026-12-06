# Dependency-ordered roadmap

Feasibility is complete for the current research scope. The next phase is baseline stabilization, design, consolidation and integration. Stages may overlap only after prerequisites are agreed; correctness and review gates matter more than dates.

| Stage | Prerequisites | Deliverable | Gate |
|---|---|---|---|
| 00 baseline | Scaffold approved | Reproducible inventory, tests, explorer generation | Known baseline and blockers; no design rewrite |
| 01 domains/decomposition | 00 | Clear domain and partition semantics | Examples + compatibility review |
| 02 maps | 01 | Explicit endpoints, independently selectable mappings | Map contracts and representative tests |
| 03 layout/binding | 01, 02 | Compositional specs and bound queries | Data/compute/spatial use common vocabulary |
| 04 hierarchy | 03 | Per-level control and coordinate semantics | 12×8 example, query and placement checks |
| 05 verification/constraints | 03, 04 | Role-aware legality and diagnostics | Valid/invalid examples, no search |
| 06 transformations | 05 | Small useful operations with invariants | Independent replaceability and tests |
| 07 access/communication | 03, 05 | Elementwise and stencil composition | Reference results and logical plans |
| 08 AIR Python | 04, 05; 07 for stencil | Actual readable generated AIR-MLIR | IR verification, pass/execution status separated |
| 09 explorer | 03; relevant stages for advanced views | Consistent generation, linked independent controls | Representative Python/JS parity and UI checks |
| 10 examples/stability | Throughout; final gates 08, 09 | Educational examples, docs, support matrix, regressions | Reproducible baseline and documented limitations |
| 90 future | Explicit separate research approval | Research agenda only | Not an implementation task now |

Minimum early vertical slice: a small block decomposition + independent map + bound view, a mapping replacement, a clear legal/illegal case, and a readable query example. Next vertical slices reuse the existing hierarchy, elementwise and stencil experiments. Integrate AIR early enough to catch abstraction mismatches; do not wait until every conceivable feature is implemented. Examples and tests are produced with each stage, not postponed until stage 10.

**Sequencing (2026-12-06):** 09 was completed before 08, under a revised scope (D34) independent of AIR; 08 remains paused after its upstream feasibility investigation.

The milestone numbering here is local to this workspace and does not automatically correspond to M0–M9 in the earlier design review. Reconcile overlaps and track prior milestone evidence, especially baseline stabilization.

## Reconciliation with the archived design review (added 2026-12-04)

Progress is tracked in [`STATUS.md`](STATUS.md), not here. The archived review ([`docs/archive/DESIGN_REVIEW.md`](../../archive/DESIGN_REVIEW.md), section 11) proposed milestones M0–M9. They are **not** active instructions; this table only says where their content would be considered, so evidence is not lost.

| Archived milestone | Content | Status | Considered in |
|---|---|---|---|
| M0 Stabilize | Explorer tabs into the generator, regenerate-and-compare test, `CHROMIUM`, `THREE_MAPS.md` correction, stale docs | Done except moving experiment checks into `tests/` | 00 (complete); the oracle move is O25 |
| M1 Conventions | Concepts document, `Grid.linear` / `Grid.coord` | Not done | 01 (vocabulary, enumeration: O14, O16) |
| M2 One spelling of layout | `bind(source, Layout(...))`; `DataSource` name; `level` split | Not done | 03 (O10, O21); 01 (O01); 04 (O15) |
| M3 Placement semantics | Placement validity, interior-node region query, forward form | Not done | 04 (O13, O17 representation); 05 (legality) |
| M4 Access relation | `Access`, requests from compute × access | Done differently in 07 (D33): functions `access_plans` / `output_plans` over existing plans, constant offsets only; no `Access` class | 07 |
| M5 Shared worker space | Optional container (only if chosen) | No container; 07 checks a shared worker domain with `shared_workers` (D33) | 03, 07 |
| M6 AIR consolidation | Phase 1 through `backends/air.py`, one herd-coordinate convention | Not done | 08 (O16, O09) |
| M7 Readable AIR-MLIR | Golden-text tests | Not done | 08 |
| M8 Explorer alignment | Tabs consume Python specs, one JS port | Done differently in 09 (D34): `viz.visualize` draws Python-resolved facts; legacy tabs keep their JS models | 09 (complete) |
| M9 Docs and examples | Educational scripts with tests | Not done | 10 |
