# Development status

Milestone progress only. What the library implements is in [`docs/FEATURES.md`](../../FEATURES.md); do not repeat it here.

**Snapshot:** 2026-12-04, scaffold installed (previous snapshot: December 2–3 discussion).
**Current phase:** post-feasibility, design consolidation.
**Next authorized action:** none. Milestone 01 is complete; the user selects the next milestone (02 is not authorized).

| Item | Status | Evidence |
|---|---|---|
| Initial feasibility | Complete for regular examples | `883d33b`, `80f3227`, `e12061d`, `cf1714c`; [`../EXPERIMENTS.md`](../EXPERIMENTS.md) |
| Design review | Available, archived, not instructions | [`docs/archive/DESIGN_REVIEW.md`](../../archive/DESIGN_REVIEW.md) (`641928d`) |
| Documentation audit and repository preparation | Complete | `e213875`, `00affca`, `778838b`, `bd056c4`, `6e5a8f4`; [`docs/audit/REPOSITORY_PREPARATION.md`](../../audit/REPOSITORY_PREPARATION.md) |
| Scaffold installation | Complete | Installation commit; [`INSTALLATION_REPORT.md`](INSTALLATION_REPORT.md) |
| 00 baseline | **Complete** (2026-12-04) | [`00_baseline/TODO.md`](00_baseline/TODO.md), section "Completion record" |
| 01 domains/decomposition | **Complete** (2026-12-04; D16–D26) | [`01_domains_decomposition/TODO.md`](01_domains_decomposition/TODO.md), implementation record and acceptance; `tests/test_domains.py`; the milestone 01 commit |
| 02 maps | Not started; reconciled | [`02_maps/TODO.md`](02_maps/TODO.md) |
| 03 layout/binding | Not started; reconciled | [`03_layout_binding/TODO.md`](03_layout_binding/TODO.md) |
| 04 hierarchy | Not started; reconciled | [`04_hierarchy/TODO.md`](04_hierarchy/TODO.md) |
| 05 verification/constraints | Not started; reconciled | [`05_verification_constraints/TODO.md`](05_verification_constraints/TODO.md) |
| 06 transformations | Not started; reconciled | [`06_transformations/TODO.md`](06_transformations/TODO.md) |
| 07 access/communication | Not started; reconciled | [`07_access_communication/TODO.md`](07_access_communication/TODO.md) |
| 08 AIR Python | Not started; reconciled | [`08_air_python/TODO.md`](08_air_python/TODO.md) |
| 09 explorer | Not started; reconciled (regeneration baseline done in 00) | [`09_explorer/TODO.md`](09_explorer/TODO.md) |
| 10 examples/stability | Not started; incremental with each milestone | [`10_examples_stability/TODO.md`](10_examples_stability/TODO.md) |
| 90 future research | Deferred; not authorized | [`90_future_research/TODO.md`](90_future_research/TODO.md) |

## Known residual items (not baseline blockers)

| Item | Belongs to |
|---|---|
| Private enumeration copies in `mapping.py` / `view.py`, pinned by tests to `linearize` / `delinearize` | 02 (maps), 03 (binding) |
| `UnevenBlock.bounds` is O(parts), so a view over k uneven parts costs O(k²) to build | future improvement, unscheduled (D26) |
| Experiment oracles still under `docs/unified_layout/`, not `tests/` (archived Q10) | O25, the milestone that promotes the experiment |
| No exclusivity or footprint-shape validation for spatial layouts | 05 (representation in 04) |
| No experimental AIR program has been executed; the placement-pass run behind `mlir/*placed.mlir` was not reverified (needs `air-opt`) | 08 |
| Playwright install and MLIR-AIR wheel install steps not verified (existing copies used) | 10 |

## Update log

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
