# 09 — Explorer alignment

**Status:** Planned; not started. Initial reconciliation done at installation (2026-12-04, section below); not authorized until the user selects it.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
00 regeneration baseline; 03 core semantics; relevant stages for advanced views. Resolve O08.

## Objective
Make the explorer a faithful companion to the real Python representation.

## Work to perform when selected
Inspect existing explorer and generator, preserve features. Design independent decomposition/map controls, linked data/compute/spatial views, hierarchy queries, diagnostics, selected access requirements and before/after transforms as supported. Reuse to_spec or versioned export where suitable; test shared semantics rather than maintain untested duplicate JS. Display real emitted AIR-MLIR artifacts with provenance, clearly label illustrative code.

## Deliverables and tests
Regenerable explorer, representative Python/JS parity tests, browser checks, clear Python/spec/IR examples; documented generation command.

## Completion gate
No tabs lost on regeneration; interactions respect actual supported semantics; no server or browser compiler needed.

## Reconciliation with the repository (2026-12-04)

Written at scaffold installation from the code at `6e5a8f4`. Confirm it against the current checkout before relying on it.

### Existing infrastructure

- **Generator** (`distlayout/viz.py`): `to_spec` (views and trees), `spec_code`, `air_code`, `tree_pes`, `render_explorer`, `render_html`. It includes a JavaScript port of the algebra: cuts, owner expressions, halo, trees.
- **Page build** (`examples/gallery.py`): presets and `add_experiment_tabs`, which splices in `docs/unified_layout/explorer_src/` (`spatial_tab.js`, `maps_tab.js`, `tabs.css`, `tabs_nav.html`, `tabs_views.html`).
- **Experimental artifacts:** `docs/unified_layout/gen_artifacts.py` writes the `ARTIFACTS` block into `spatial_tab.js`.
- **Outputs**
  - `docs/explorer.html`: generated; never edit it.
  - `docs/unified_layout/explorer.html`: a redirect.
  - `docs/unified_layout/EXPLORER.md`.
- **Tests**
  - `tests/test_explorer_page.py`: regeneration equals the committed page; every tab and control is present; the committed page carries real MLIR.
  - `tests/test_viz.py`, including the browser test `test_page_agrees_with_python`.
  - `tests/test_combinations.py::test_explorer_port_on_random_layouts`.
  - `docs/unified_layout/test_explorer.py`.
  - `tests/browser.py`: the availability check, honours `CHROMIUM`.
- **Baseline (00):** regeneration is byte-identical, with all tabs kept. Commands are in `docs/DEVELOPMENT.md` ("Generated and source files").

### Actual gaps

- **Three JavaScript mapping implementations.** The data-tab port is one. The spatial tab's `compute()` and the maps tab's `model()` are the other two, with hard-coded mapping tables. They do not reuse the port, so they cannot show arbitrary expressions.
- **No Python-exported spec for the three-role or spatial models.** There is no shared versioned schema, and `to_attr` text has no parser (O20).
- **Duplicated stencil views.** The data tab's halo and the maps tab's stencil show the same idea twice.
- **Provenance labelling.** The explorer must keep emitted AIR-MLIR distinct from illustrative text, such as `viz.air_code` output built without AIR.

### Implementation boundaries

- **In this milestone:**
  - make the tabs consume Python-exported specs;
  - independent decomposition and map controls;
  - linked views, hierarchy queries, diagnostics and before/after transforms, once those semantics exist;
  - parity tests;
  - provenance labels.
- **Deferred:** new semantics; they come from 01–07, not from the page. No server or in-browser compiler.
- **Do not rebuild:** the generator path, `to_spec`, the JS port, the regeneration test.

### Dependencies

- **Milestones:** 00 (done) and 03; later stages for advanced views.
- **Decisions:** O08 and O20.
- **Environment:**
  - the browser environment (`NODE_PATH`, optionally `CHROMIUM`);
  - MLIR-AIR to regenerate `docs/explorer.html`, since without it the generator refuses to overwrite the page.

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
