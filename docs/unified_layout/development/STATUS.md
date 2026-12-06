# Development status

Milestone progress only. What the library implements is in [`docs/FEATURES.md`](../../FEATURES.md); do not repeat it here.

**Snapshot:** 2026-12-04, scaffold installed (previous snapshot: December 2–3 discussion).
**Current phase:** post-feasibility, design consolidation.
**Next authorized action:** none. Milestone 09 complete (D34 accepted); M08 remains paused.

| Item | Status | Evidence |
|---|---|---|
| Initial feasibility | Complete for regular examples | `883d33b`, `80f3227`, `e12061d`, `cf1714c`; [`../EXPERIMENTS.md`](../EXPERIMENTS.md) |
| Design review | Available, archived, not instructions | [`docs/archive/DESIGN_REVIEW.md`](../../archive/DESIGN_REVIEW.md) (`641928d`) |
| Documentation audit and repository preparation | Complete | `e213875`, `00affca`, `778838b`, `bd056c4`, `6e5a8f4`; [`docs/audit/REPOSITORY_PREPARATION.md`](../../audit/REPOSITORY_PREPARATION.md) |
| Scaffold installation | Complete | Installation commit; [`INSTALLATION_REPORT.md`](INSTALLATION_REPORT.md) |
| 00 baseline | **Complete** (2026-12-04) | [`00_baseline/TODO.md`](00_baseline/TODO.md), section "Completion record" |
| 01 domains/decomposition | **Complete** (2026-12-04; D16–D26) | [`01_domains_decomposition/TODO.md`](01_domains_decomposition/TODO.md), implementation record and acceptance; `tests/test_domains.py`; the milestone 01 commit |
| 02 maps | **Complete** (2026-12-04; D27–D28) | [`02_maps/TODO.md`](02_maps/TODO.md), implementation record and acceptance; `tests/test_maps.py`; the milestone 02 commit |
| 03 layout/binding | **Complete** (2026-12-04; D29) | [`03_layout_binding/TODO.md`](03_layout_binding/TODO.md), implementation record; `tests/test_layout_binding.py` |
| 04 hierarchy | **Complete** (2026-12-04; D30) | [`04_hierarchy/TODO.md`](04_hierarchy/TODO.md), implementation record and acceptance; `tests/test_hierarchy.py`; `examples/hierarchy.py`; the milestone 04 commit |
| 05 verification/constraints | **Complete within revised scope** (2026-12-05; D31); cross-layout compatibility moved to 07 | [`05_verification_constraints/TODO.md`](05_verification_constraints/TODO.md), implementation record and acceptance; `tests/test_spatial_legality.py`; `examples/spatial_legality.py`; the milestone 05 commit |
| 06 transformations | **Complete** (2026-12-05; D32), consolidation | [`06_transformations/TODO.md`](06_transformations/TODO.md), implementation record; `tests/test_transformations.py`; `examples/transformations.py` |
| 07 access/communication | **Complete** (2026-12-05; D33) | [`07_access_communication/TODO.md`](07_access_communication/TODO.md), implementation record and acceptance; `tests/test_access.py`; `examples/access.py`; the milestone 07 commit |
| 08 AIR Python | Paused after the upstream feasibility investigation | [`08_air_python/TODO.md`](08_air_python/TODO.md) |
| 09 explorer | **Complete** (2026-12-06; D34), revised scope: generic `viz.visualize` | [`09_explorer/TODO.md`](09_explorer/TODO.md), implementation record; `tests/test_visualize.py`; `examples/visualize.py` |
| 10 examples/stability | Not started; incremental with each milestone | [`10_examples_stability/TODO.md`](10_examples_stability/TODO.md) |
| 90 future research | Deferred; not authorized | [`90_future_research/TODO.md`](90_future_research/TODO.md) |

## Known residual items (not baseline blockers)

| Item | Belongs to |
|---|---|
| `UnevenBlock.bounds` is O(parts), so a view over k uneven parts costs O(k²) to build | future improvement, unscheduled (D26) |
| `nest` refuses a map with a named source (`bind_tree` and `flatten` accept it) | future; deferred by 04 (H9), no demonstrated need |
| `pieces` not carried by `to_attr`, the explorer or AIR | 09 (serialization, explorer), 08 |
| Experiment oracles still under `docs/unified_layout/`, not `tests/` (archived Q10); the spatial-hierarchy oracles moved in 04 | O25, the milestone that promotes the experiment |
| Spatial checks are hardware-independent only (exclusive, rectangular, occupied; D31): no target restrictions, spatial size bounds or capacity with halos | 08 |
| Cross-layout compatibility of layout trees (per level, with overrides) and hierarchical access planning; flat views done in 07 (D33) | future, unscheduled |
| Accesses beyond constant offsets with clip (affine, transposed, periodic, iteration domain ≠ data domain); replicated outputs; choosing a replica as source | future, unscheduled (D33) |
| Memory accessibility per hierarchy level (O18 partly resolved) | 08 |
| Silent rank truncation in `Box.contains_box`, `Box.intersect`, `Box.shift` and `DistributedView.source_region` (known correctness bugs; `plan` fixed in 07) | future, needs separate approval |
| Arbitrary holes inside a domain and target-aware reservation (O17); compute replication (O24; refused by `access_plans` / `output_plans`) | unresolved, unscheduled |
| Placement problems shown only in `visualize` documents, not in the legacy tabs | future, unscheduled |
| A stacked parent piece with children is refused; a tree with overrides does not flatten | future, unscheduled (D30 H12) |
| No coarsen, translate or reshape; a recut re-targets override keys silently (documented); `dataclasses.replace` fails on `Decomposition`, `UnevenBlock`, `OwnerMap`, `Composed` (rebuild them; `Composed.replace`) | future, unscheduled (D32 T3, T7, T8) |
| A 2-D `TableMap` does not bind, so a 2-D `OwnerMap` placement cannot be stored as its inverse | future, unscheduled |
| Interior (non-leaf) paths and `subtree` not queryable in the explorer (`visualize` draws leaf paths and the tree panel); not in `to_attr`; trees not emitted to AIR; AIR herd-coordinate convention and depth limits | future, 08 |
| No experimental AIR program has been executed; the placement-pass run behind `mlir/*placed.mlir` was not reverified (needs `air-opt`) | 08 |
| `access_plans` costs roughly O(workers²) through `plan` (6–7 s at 256 workers, five offsets) | future, unscheduled (M09 Q9) |
| `visualize` payload grows about 100 B per piece (50,000 pieces ≈ 4.8 MB); rank > 2 tensors, replicated subtrees, interior paths and linked trees not drawn | future, unscheduled (M09) |
| Playwright install and MLIR-AIR wheel install steps not verified (existing copies used) | 10 |

## Update log

### 2026-12-06 — milestone 09 accepted

- Commit / branch: the milestone 09 commit, on `main` after `0ce1de4`.
- Decisions: Q-A (D1–D6) accepted; Q-B explicit holders kept; Q-C tree-panel summary above 256 leaf paths added; Q-D D34 accepted. M08 remains paused.
- Commands run (`notch165`, Python 3.12.12): without AIR, with Chrome and Playwright, `python3 -m pytest -q` 2757 passed, 299 skipped; `python3 -m pytest -q docs/unified_layout` 30 passed, 1 skipped; with the local MLIR-AIR build (`tests docs/unified_layout`) 2839 passed, 274 skipped, 0 failed. `docs/explorer.html` regenerated.
- Evidence and coverage limits: `09_explorer/TODO.md`, section "Acceptance".
- Proposed next task (not authorized): none selected.

### 2026-12-05 — milestone 09 implementation

- Commit / branch: uncommitted, on `main` at `0ce1de4`.
- Selected task and approved decisions: `09_explorer`, revised scope (generic visualization interface); final contract with Q1–Q9 and requirements 1–7 (D34 proposed). M08 paused.
- Status: implemented; awaiting final review.
- Reused existing functionality: the explorer's `draw`, sampling, tree panel, arrows, outlines, SVG export and styles; `tree_pes`, `spec_code`, `to_attr`; library queries and `shared_workers`; the Playwright harness `tests/browser.py`.
- Changed files: `distlayout/viz_facts.py` (new), `distlayout/viz.py`, `docs/explorer.html` (regenerated), `tests/test_visualize.py` (new), `examples/visualize.py` (new), `README.md`, `docs/FEATURES.md`, `09_explorer/TODO.md`, `DECISIONS.md`, this file.
- Commands run (`notch165`, Python 3.12.12): `python3 -m pytest -q` 2751 passed, 304 skipped; `python3 -m pytest -q docs/unified_layout` 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright (`tests docs/unified_layout -rs`) 2838 passed, 274 skipped, 0 failed. `docs/explorer.html` regenerated with `examples/gallery.py` (template change only).
- Known limitations: the implementation record in `09_explorer/TODO.md`.
- Proposed next task (not authorized): final review of 09.

### 2026-12-05 — milestone 07 accepted

- Commit / branch: the milestone 07 commit on `main` (not pushed).
- Selected task and approved decisions: `07_access_communication`; D33.
- Status: complete; documentation clarifications from the final review made.
- Changed files: `distlayout/access.py` (new), `distlayout/view.py` (rank check in `plan`, private `_shared_pieces`), `distlayout/spatial.py` (uses the helper), `distlayout/__init__.py`, `tests/test_access.py` (new), `examples/access.py` (new), `README.md`, `docs/FEATURES.md`, `07_access_communication/TODO.md`, `DECISIONS.md`, `ROADMAP.md`, `DESIGN_RECORD.md` (dated note), this file.
- Commands run (`notch165`, Python 3.12.12), at implementation review: `python3 -m pytest -q` 2738 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout` 28 passed, 3 skipped; full run with the local MLIR-AIR build, Chrome and Playwright (`tests docs/unified_layout -rs`) 2822 passed, 274 skipped, 0 failed, every skip a `test_combinations` "not a placement", "1-D, unreplicated layouts only" or "not emittable" case. Mutation checks on the new code: 6 mutations, each caught (1 to 87 of 118 tests). Final run after the documentation updates: unchanged (2738 passed, 301 skipped; 28 passed, 3 skipped; 2822 passed, 274 skipped, 0 failed, all skips in `test_combinations`).
- Known limitations: the limitations and known bugs in the acceptance section of `07_access_communication/TODO.md`.
- Proposed next task (not authorized): review and summary of the committed milestone 07; then 08 discovery when selected.

### 2026-12-05 — milestone 06 accepted

- Commit / branch: the milestone 06 commit on `main` (not pushed).
- Selected task and approved decisions: `06_transformations`; D32.
- Status: complete as a consolidation milestone; documentation corrections from the final review made (permutation equivalence, refinement conditions, overrides wording, leaf versus non-leaf `inner` replacement).
- Changed files: as in the implementation entry below, plus the acceptance in TODO, DECISIONS and this file.
- Commands run (`notch165`, Python 3.12.12): library 2620 passed, 301 skipped; experiments 28 passed, 3 skipped; full run with AIR and browser 2704 passed, 274 skipped.
- Known limitations: the limitations list of `06_transformations/TODO.md`; full `Layout` immutability unsupported.
- Proposed next task (not authorized): milestone 07 discovery (data, compute and spatial layout interaction), no new abstraction assumed.

### 2026-12-05 — milestone 06 implementation

- Commit / branch: uncommitted, on `main` at `01de033`.
- Selected task and approved decisions: `06_transformations`; T1–T9 as revised (D32 proposed).
- Status: implemented as a consolidation milestone; awaiting final review.
- Changed files: `distlayout/tree.py` (overrides copied at construction, docstring), `tests/test_transformations.py` (new), `examples/transformations.py` (new), `README.md`, `docs/FEATURES.md`, `06_transformations/TODO.md`, `DECISIONS.md`, this file.
- Commands run (`notch165`, Python 3.12.12): library 2619 passed, 301 skipped; experiments 28 passed, 3 skipped; full run with AIR and browser 2703 passed, 274 skipped.
- Known limitations: the limitations list in the implementation record of `06_transformations/TODO.md`.
- Proposed next task (not authorized): final review of 06 (done; see the entry above).

### 2026-12-05 — milestone 05 accepted

- Commit / branch: the milestone 05 commit on `main` (not pushed).
- Selected task and approved decisions: `05_verification_constraints`; D31.
- Status: complete within the revised scope; the original objective's cross-layout compatibility moved to 07.
- Changed files: as in the implementation entry below, plus the cost wording and the acceptance in TODO, DECISIONS and this file.
- Commands run (`notch165`, Python 3.12.12): see the acceptance section of `05_verification_constraints/TODO.md`.
- Known limitations: the "not done" list in that acceptance section.
- Proposed next task (not authorized): milestone 06 inventory of existing replacement capabilities; no new replacement API assumed.

### 2026-12-05 — milestone 05 implementation

- Commit / branch: uncommitted, on `main` at `bcd07c6`.
- Selected task and approved decisions: `05_verification_constraints`; V1–V10 as revised by the architecture review (D31 proposed).
- Status: implemented; awaiting final architecture review. Completion gate met for spatial placement constraints only; cross-layout compatibility is not done.
- Reused existing functionality: `TreeView` (children, levels), `DistributedView.pieces_at` / `held_regions` / `partition_region` / `mapping.pes_of`, `Box`; `validate`, `fit`, `is_bijective` unchanged.
- Changed files and rationale: see the implementation record in `05_verification_constraints/TODO.md`.
- Commands run (`notch165`, Python 3.12.12): `python3 -m pytest -q`: 2590 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2674 passed, 274 skipped, 0 failed.
- Examples: `examples/spatial_legality.py`.
- Known limitations: cross-layout compatibility (07); spatial size bounds and target legality (08); holes and reservation (O17 partial); compute replication (O24); the explorer does not show placement problems.
- Proposed next task (not authorized): the final review, then a commit.

### 2026-12-04 — milestone 05 design review

- Commit / branch: uncommitted, on `main` at `bcd07c6`.
- Selected task: `05_verification_constraints`, design review only. Approved decisions: none yet.
- Status: in progress; proposal V1–V10 awaiting review.
- Reused existing functionality: everything; no code changed.
- Changed files: `05_verification_constraints/TODO.md` (status, checklist, design review section), this file.
- Commands run (`notch165`): read-only probes of `bind`, `bind_tree`, `validate`, `holders`, `held_regions`, `fit`, `is_bijective` on replicated, stacked, idle, reserved, uneven and hierarchical cases.
- Known limitations and decisions still open: V1–V10; O05, O06, O17, O24.
- Proposed next task (not authorized): implement the approved 05 scope.

### 2026-12-04 — milestone 04 accepted

- Commit / branch: the milestone 04 commit on `main` (not pushed).
- Selected task and approved decisions: `04_hierarchy`; D30.
- Status: complete.
- Changed files: as in the implementation entry below, plus the acceptance in TODO, DECISIONS and this file.
- Commands run (`notch165`, Python 3.12.12): see the acceptance section of `04_hierarchy/TODO.md`.
- Known limitations: the deferred list in the acceptance section of `04_hierarchy/TODO.md`.
- Proposed next task (not authorized): milestone 05 investigation of existing validation and placement functionality; no legality mechanism yet.

### 2026-12-04 — milestone 04 implementation

- Commit / branch: uncommitted, on `main` at `eb40d08`.
- Selected task and approved decisions: `04_hierarchy`; H1–H12 as revised by the architecture review (D30 proposed).
- Status: implemented; awaiting final architecture review.
- Reused existing functionality: `Layout` trees, `overrides`, `bind_tree`, `TreeView` ownership queries, `flatten`, `fit`, `classes`, `linearize`, `dataclasses.replace`.
- Changed files and rationale: see the implementation record in `04_hierarchy/TODO.md`.
- Commands run (`notch165`, Python 3.12.12): `python3 -m pytest -q`: 2566 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2650 passed, 274 skipped, 0 failed.
- Examples: `examples/hierarchy.py`.
- Known limitations: stacked parents with children; overrides do not flatten; no physical legality or reservation semantics (05); AIR coordinate conventions (08); the explorer does not use interior paths.
- Proposed next task (not authorized): the final review, then a commit.

### 2026-12-04 — milestone 04 design review

- Commit / branch: uncommitted, on `main` at `eb40d08`.
- Selected task: `04_hierarchy`, design review only. Approved decisions: none yet.
- Status: in progress; proposal H1–H12 awaiting review.
- Reused existing functionality: everything; no code changed.
- Changed files: `04_hierarchy/TODO.md` (status, checklist, design review section), this file.
- Commands run (`notch165`): read-only probes of `Layout`, `bind_tree`, `TreeView`, `nest`, `flatten`, `BoundMap.inverse`; `python3 -m pytest -q tests/test_tree.py tests/test_layout_binding.py docs/unified_layout/test_spatial_proto.py`: 130 passed.
- Known limitations and decisions still open: H1–H12; O04, O13, O15, O16 (hierarchy), O17 (representation), O19.
- Proposed next task (not authorized): implement the approved 04 scope.

### 2026-12-04 — milestone 03 accepted

- Commit / branch: the milestone 03 commit on `main` (not pushed).
- Selected task and approved decisions: `03_layout_binding`; D29.
- Status: complete.
- Changed files: as in the implementation entry below, plus the flatten and `nest` regression tests, the `TreeView` / README documentation, and this acceptance in TODO, DECISIONS, STATUS and `docs/FEATURES.md`.
- Commands run (`notch165`, Python 3.12.12): `python3 -m pytest -q`: 2545 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2629 passed, 274 skipped, 0 failed.
- Known limitations: `nest` with a named source; `pieces` not in `to_attr`, the explorer or AIR.
- Proposed next task (not authorized): roadmap review and milestone 04 design questions.

### 2026-12-04 — milestone 03 implementation

- Commit / branch: uncommitted, on `main` at `2e0a185`.
- Selected task and approved decisions: `03_layout_binding`; D29.
- Status: implemented; awaiting architectural review.
- Reused existing functionality: `Layout`, `bind_tree`, rules R1–R5 (`composition._match`), `dataclasses.replace`, `Composed.replace`, `linearize` / `delinearize`.
- Changed files and rationale: see the implementation record in `03_layout_binding/TODO.md`.
- Commands run: `notch165`, Python 3.12.12. `python3 -m pytest -q`: 2543 passed, 301 skipped. `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped. With the local MLIR-AIR build, Chrome and Playwright: 2627 passed, 274 skipped, 0 failed.
- Examples: `examples/layout_binding.py`.
- Known limitations: `pieces` is not shown by `to_attr`, the explorer or AIR.
- Proposed next task (not authorized): the user's review, then a commit.

### 2026-12-04 — milestone 03 design

- Commit / branch: uncommitted, on `main` at `2e0a185`.
- Selected task: `03_layout_binding`, design review only. Approved decisions: none yet.
- Status: in progress; API proposed, awaiting review.
- Prerequisites checked: milestones 01 (`0dbb25d`) and 02 (`2e0a185`) committed; their APIs exported and tested.
- Reused existing functionality: everything; no code changed.
- Changed files: `03_layout_binding/TODO.md` (status, checklist, reconciliation corrections, proposal, choices L1–L10), this file.
- Commands run: read-only probes of `Layout`, `bind`, `bind_tree`, `BoundMap` and `DistributedView` with `python3`; no test run (no code change).
- Known limitations and decisions still open: L1–L10 in the TODO; O03, O10 and O21 until approved; O15 stays with 04.
- Proposed next task (not authorized): implement the approved 03 API.

### 2026-12-04 — milestone 02 accepted

- Commit / branch: the milestone 02 commit on `main` (not pushed).
- Selected task and approved decisions: `02_maps`; D27, D28.
- Status: complete.
- Changed files: as in the implementation entry below, plus the bind diagnostic (`distlayout/composition.py`), the tightened test, and this acceptance in TODO, DECISIONS, STATUS and `docs/FEATURES.md`.
- Commands run (rerun before the commit, `notch165`, Python 3.12.12): `python3 -m pytest -q`: 2460 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped; with the local MLIR-AIR build, Chrome and Playwright: 2544 passed, 274 skipped, 0 failed.
- Known limitations: flat output of `nest`, `to_attr`, explorer and AIR; named sources do not bind (03); multi-coordinate tables are map-level only.
- Proposed next task (not authorized): the user selects; `03_layout_binding` is next in the roadmap.

### 2026-12-04 — milestone 02 implementation

- Commit / branch: uncommitted, on `main` at `0dbb25d`.
- Selected task and approved decisions: `02_maps`; D27.
- Status: implemented; awaiting review.
- Reused existing functionality: `Domain`, `Grid.linearize` / `delinearize`, `substitute_all`, `as_placement`, the existing `bind`, `solve` and AIR backend; `tests/combos.py`.
- Changed files and rationale: see the implementation record in `02_maps/TODO.md` (new `distlayout/composition.py`; minimal compatibility edits in `mapping.py`, `view.py`, `viz.py`, `layouts.py`).
- Commands run: on `notch165`, Python 3.12.12. `python3 -m pytest -q`: 2460 passed, 301 skipped. `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped. With the local MLIR-AIR build, Chrome and Playwright: 2544 passed, 274 skipped, 0 failed.
- Examples: `examples/maps.py`.
- Known limitations and decisions still open: flat output of `nest`, `to_attr`, explorer and AIR; named sources do not bind until 03; tables over several piece coordinates are map-level only.
- Proposed next task (not authorized): the user's review, then a commit; milestone 03 only when selected.

### 2026-12-04 — milestone 02 design

- Commit / branch: uncommitted, on `main` at `0dbb25d`.
- Selected task: `02_maps`, design only. Approved decisions: none yet.
- Status: in progress; abstraction and API proposed, awaiting review.
- Reused existing functionality: everything; no code changed.
- Changed files: `02_maps/TODO.md` (status, checklist, reconciliation corrections, proposal, choices M1–M12), this file.
- Commands run: read-only probes of the current map API with `python3`; no test run (no code change).
- Known limitations and decisions still open: M1–M12 in the TODO; O02, O11, O12 and the map side of O13 until approved.
- Proposed next task (not authorized): implement the approved 02 API.

### 2026-12-04 — milestone 01 accepted

- Commit / branch: the milestone 01 commit on `main` (not pushed).
- Selected task and approved decisions: `01_domains_decomposition`; D16–D26.
- Status: complete.
- Changed files: as in the implementation entry below, plus this acceptance in TODO, DECISIONS, STATUS and `docs/FEATURES.md`.
- Commands run: `python3 -m pytest -q`: 2315 passed, 301 skipped; `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped (no AIR or browser in this final run; the full AIR + browser run is in the implementation entry).
- Known limitations: the two residual items above.
- Proposed next task (not authorized): the user selects; `02_maps` is next in the roadmap.

### 2026-12-04 — milestone 01 implementation

- Commit / branch: uncommitted, on `main` at `6d271f8`.
- Selected task and approved decisions: `01_domains_decomposition`; D16–D25.
- Status: implemented; awaiting review.
- Reused existing functionality: `Box`, `Grid`, `Decomposition`, `AxisRule`, the combination generator in `tests/combos.py`.
- Changed files and rationale: `distlayout/region.py`, `mapping.py` (`Grid` only), `decomposition.py`, `__init__.py`; `tests/test_domains.py`, `examples/domains.py`; `README.md`, `docs/FEATURES.md`, `AGENTS.md`; this workspace's TODO, DECISIONS and STATUS.
- Commands run: on `notch165`, Python 3.12.12. `python3 -m pytest -q`: 2315 passed, 301 skipped. `python3 -m pytest -q docs/unified_layout`: 28 passed, 3 skipped. With the local MLIR-AIR build, Chrome and Playwright: 2397 passed, 274 skipped (all not-applicable cases), 0 failed.
- Examples: `examples/domains.py`.
- Known limitations and decisions still open: private enumeration copies in `mapping.py` / `view.py` kept (02 / 03); binding many uneven parts is still quadratic through `bounds`; identity is not yet used by any check (02).
- Proposed next task (not authorized): the user's review, then a commit; milestone 02 only when selected.

### 2026-12-04 — milestone 01 design

- Commit / branch: uncommitted, on `main` at `6d271f8`.
- Selected task: `01_domains_decomposition`, design only. Approved decisions: principles D16–D24.
- Status: in progress; API proposed, awaiting review.
- Reused existing functionality: everything; no code changed.
- Changed files: `01_domains_decomposition/TODO.md` (status, checklist, notes and proposal), `DECISIONS.md` (D16–D24 and entry), this file.
- Commands run: read-only probes of the current API with `python3`; no test run (no code change).
- Known limitations and decisions still open: the eleven implementation choices in the TODO; O01, O14 and O16 (enumeration) until implemented.
- Proposed next task (not authorized): implement the approved 01 API.

### 2026-12-04 — scaffold installation

- Commit / branch: installation commit on `main`.
- Selected task: install and reconcile the scaffold (documentation only).
- Status: complete. 00 baseline marked complete from preparation evidence.
- Reused existing functionality: everything; no code changed.
- Changed files: `docs/unified_layout/development/**`, `AGENTS.md`, `docs/unified_layout/README.md`, `README.md` (one row).
- Commands run: `python3 -m pytest -q tests docs/unified_layout` on `notch165`, Python 3.12.12, without the AIR or browser environment: 1853 passed, 304 skipped, 0 failed. The full run with AIR and `CHROMIUM` (1907 passed, 274 skipped, 0 failed) is the preparation report's, not repeated.
- Known limitations and open decisions: [`DECISIONS.md`](DECISIONS.md) O01–O25.
- Proposed next task (not authorized): 01 design discussion.

## Update template (after every selected stage)

- Date / commit / branch:
- Selected task and approved decisions:
- Status: planned / in progress / blocked / complete / deferred:
- Reused existing functionality:
- Changed files and rationale:
- Commands run; pass/fail/skip counts and environment:
- Examples and generated artifacts (paths):
- Known limitations and decisions still open:
- Proposed next task (not automatically authorized):
