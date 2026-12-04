# 00 — Baseline stabilization

**Status:** **Complete** (2026-12-04), from the repository preparation evidence recorded below. No further work is authorized under this milestone; residual items are assigned to later milestones.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
Scaffold installed; no other prerequisites.

## Objective
Establish a trustworthy starting point; reconcile earlier M0 work before changing anything.

## Work to perform when selected
Inspect `docs/archive/DESIGN_REVIEW.md`, existing tests, experimental commits, AIR environment and explorer generation. Run existing core and experimental tests where available. Verify reported generator defect, Chromium configuration and stale documentation; fix only confirmed baseline issues. Record exact commands, pass/fail/skip counts and environment.

## Deliverables and tests
Reproducible baseline report; generator regression check if needed; unchanged public APIs.

## Completion gate
Current status and blockers are documented, existing features preserved, and regeneration retains all tabs. No abstraction redesign.

## Execution checklist
- [x] Inspect existing implementation and reconcile prior work. (Repository preparation, `e213875`..`6e5a8f4`.)
- [x] Identify design decisions, supported cases, and smallest required change. (Preparation report H6–H7; questions now in `../DECISIONS.md` O10–O25.)
- [x] Review proposed public API/semantics before implementation, if changes are necessary. (None needed; no public API changed.)
- [x] Implement only approved scope and add focused examples/tests, if authorized. (Generator path, regression test, `CHROMIUM` handling, numpy skips.)
- [x] Record actual results, limitations, changed files and evidence. (Preparation report; below.)
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task. (At scaffold installation, 2026-12-04.)

## Completion record

Primary evidence: [`docs/audit/REPOSITORY_PREPARATION.md`](../../../audit/REPOSITORY_PREPARATION.md) (sections H2–H6) and commits `00affca`, `778838b`, `bd056c4`, `6e5a8f4`.

| Gate item | Done | Evidence |
|---|---|---|
| Documentation classified | yes | Preparation H2 (table of every document, classification and action); status banners on each document |
| Historical documents archived | yes | `bd056c4`: `HANDOFF.md`, `RESEARCH_ROADMAP.md`, `DESIGN_REVIEW.md`, roadmap PDF in [`docs/archive/`](../../../archive/README.md) |
| Stale documentation corrected | yes | Preparation H2: `THREE_MAPS.md` erratum (worker → PE direction exists), `mapping.py` docstring, README test description, `FEATURES.md` section 9 |
| Explorer regeneration retains all tabs | yes | `00affca`: the two experimental tabs live in `docs/unified_layout/explorer_src/` and `examples/gallery.py` splices them in; regeneration with AIR reproduced the committed page byte for byte (H4) |
| Explorer regression test | yes | `tests/test_explorer_page.py` (3 tests, no browser or AIR); mutation-checked: a hand edit and an unregenerated source change both fail it (H4) |
| `gen_artifacts.py` writes the source, not the page | yes | H4; without AIR the generator refuses to overwrite `docs/explorer.html` |
| Chromium configuration | yes | `tests/browser.py` is the single availability check; all browser tests honour `CHROMIUM`; missing tools skip with a reason, an unstartable `CHROMIUM` fails (H4) |
| Experiment tests without numpy | yes | `778838b`: they skip instead of failing at collection |
| Existing tests, exact counts | yes | H5, on `notch165`, Python 3.12.12, pytest 9.1.1, numpy 2.5.3, Node 22.23.2, Playwright 1.66.0-alpha, Chrome 157, MLIR-AIR local build `821dcbd7` (uncommitted changes): **1907 passed, 274 skipped, 0 failed** for `tests docs/unified_layout` with AIR and `CHROMIUM`. The 274 skips are combination-suite filters, not missing dependencies |
| Reproduction documented | yes | [`docs/DEVELOPMENT.md`](../../../DEVELOPMENT.md): environment, every test category, AIR and browser environments, regeneration, pitfalls |
| Public APIs preserved | yes | H5: the `distlayout/` diff since `e213875` is one docstring in `mapping.py`; `distlayout.__all__` unchanged |
| Agent entry points | yes | `AGENTS.md`, `CLAUDE.md` (`6e5a8f4`) |

**Recheck at installation (2026-12-04):** `python3 -m pytest -q tests docs/unified_layout` on `notch165`, Python 3.12.12, without the AIR or browser environment: 1853 passed, 304 skipped, 0 failed. This confirms nothing regressed; it does not replace the full run above.

### What the AIR evidence does and does not cover

| Level | Status |
|---|---|
| AIR module construction with real `air.api` | **Yes**: `tests/test_air_real.py` (6 tests), AIR cases of `tests/test_combinations.py`, `docs/unified_layout/test_phase1.py` (passed in the H5 run) |
| AIR verification (structural checks of the built module) | **Yes**, as far as those tests check the module text and `air.api` builds it; no separate `air-opt` verifier run is recorded |
| Placement-pass execution (`-air-place-herds-by-token`) | **Recorded once** at `883d33b` (`docs/unified_layout/mlir/*placed.mlir`); **not reverified** (needs `air-opt`) |
| Backend lowering (`air-to-aie`, NPU binary) | **No** |
| Hardware execution | **No** experimental or library AIR program has run on hardware |

### Residual items (not baseline blockers)

| Item | Why not a blocker | Assigned to |
|---|---|---|
| Experiment checks not moved into `tests/` (archived design review Q10) | They pass where they are; moving them belongs with the API they test | `../DECISIONS.md` O25 |
| No exclusivity or footprint-shape validation in the spatial helper | A missing feature, not a regression | 05 (representation in 04) |
| Placement-pass run not reverified; no execution | Environment and scope, not a defect | 08 |
| Playwright and MLIR-AIR wheel install steps unverified | Existing installs work; documented as not verified | 10 |
| `backends/air.py` module docstring still says "uniform layouts only", though uneven placements are emitted with one branch per size class | Documentation inconsistency in a production file; this session changed no source | 08 |
