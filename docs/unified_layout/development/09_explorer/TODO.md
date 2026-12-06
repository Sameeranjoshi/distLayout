# 09 — Explorer alignment

**Status:** **Complete** under the revised scope (generic visualization interface, D34 accepted), 2026-12-06. M08 remains paused. Initial reconciliation done at installation (2026-12-04, section below).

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

Revised-scope criteria (met 2026-12-06): a layout defined outside the explorer is drawn without changing it and checked against library queries in a browser (flat, custom rule and map, replicated, trees, several layers, relations); every user string embedded safely; sampling and collapsing presentation only; regeneration byte-stable with all tabs; works without AIR.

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
- [x] Inspect existing implementation and reconcile prior work (repository-wide discovery, 2026-12-05).
- [x] Identify design decisions, supported cases, and smallest required change (revised scope; final contract).
- [x] Review proposed public API/semantics before implementation (approved: Q1–Q9 and contract requirements 1–7).
- [x] Implement only approved scope and add focused examples/tests.
- [x] Record actual results, limitations, changed files and evidence (below).
- [x] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence

### Revised scope (user, 2026-12-05)

The original objective (independent controls, before/after transforms, AIR provenance for every tab) was narrowed to a generic interface: user-defined layouts → Python semantic exporter → versioned JSON document → the existing explorer renderer. Examples are clients of the interface, not part of the page. No layout builder for user layouts, no new frontend framework, no server, no AIR dependency. Legacy tabs and the playground are preserved, not migrated.

### Implementation record (2026-12-05, uncommitted on `main` at `0ce1de4`)

- **API:** `distlayout.viz.visualize(views, *, relations=(), problems=None, diagnostics=(), labels=None, title="distlayout", filename=None) -> str`.
- **Exporter** (`distlayout/viz_facts.py`, new): `document(...)` builds format `distlayout.viz/1` from library queries only (`partitions`, `partition_region`, `mapping.pes_of`, `partition_of`, `TreeView.children` / `paths`, `tree_pes`, `shared_workers`, `str(PlacementProblem)`, `to_attr`, `spec_code`). Layers: id, label, kind, shape, text (repr / attr / python / python_runnable), a node tree of pieces (id, global region, primary, explicit holders, child), a sampled raster (cell → piece, at most 48 × 64), `collapsed` above 4,096 pieces or workers. Relations: id, label, kind (read / output, from the plan structure), `at`, `source`, offsets, one entry per plan with worker, index (`[k, m]` or `[k]`), request or `None`, transfers (region, dst_offset, src, local). Validation of ids, endpoints (existence, flat views, `shared_workers`), plan workers, ranks, regions, offsets, labels, problems and diagnostics.
- **Renderer** (`distlayout/viz.py` `_PAGE`): the existing `draw` reused with small hooks (target elements, Python raster, piece and worker names, describe, element units, collapsed cards, axis labels, tree from the document with global regions, hover hooks, shared SVG export); a document mode (`docMode`, `docLayout`) that only looks facts up: layer cards, visibility, linked selection by worker or piece, search, placement problems, diagnostics, relation list with arrows and request outlines. `DOC` is embedded with `embed_json` (`<`, `>`, `&`, U+2028/2029 escaped); every user string is HTML-escaped. `render_explorer` puts `DOC=null`; `docs/explorer.html` regenerated (template change only).
- **Tests:** `tests/test_visualize.py` (17, the 17th added at acceptance for the large-tree summary): contract, generality acceptance in a browser (custom `Thirds` rule and `SnakeMap` map defined only in the test, replicated, composed, uneven, table, 3-D grid, 1-D, six random views, three trees), relations, validation, renderer limits, linking, problems, injection, sampling, runnable text, interactions, the example.
- **Example:** `examples/visualize.py` (one layout, data/compute/output with plans, a tree with problems).
- **Measurements:** in the milestone report; the page grows with pieces, workers and plan entries, not with the tensor's extent.
- **Limitations:** rank ≤ 2 tensors; replicated subtrees not drawn; trees not linked; request outlines on rank-2 tensors only; the payload is about 2.7× the earlier boxes-and-table probe (explicit ids and holders per piece); `access_plans` is roughly quadratic in workers (library, Q9, not changed); collapsed cards hide per-worker detail until selected; no public JSON import/export.

### Acceptance (2026-12-06)

- **Tree-panel safeguard (Q-C):** `viz_facts.TREE_LARGE = 256`; a tree layer with more leaf worker paths gets `tree_collapsed: true` and the page draws a labelled summary (paths, pieces per level) instead of the panel; `limits.tree` carries the threshold. Facts are unchanged. Repaint, before → after: 1,024 leaves 1,532 → 81 ms; 4,096 leaves 22,522 → 221 ms; 16,384 leaves timed out (30 s) → 49 ms; 256 leaves unchanged (134 ms, panel drawn).
- **Normal trees unchanged:** the rendered SVG of the three example pages (`one_layout`, `roles`, `hierarchy`) is identical before and after.
- **Without AIR:** `import air` fails; library suite with the browser 2757 passed, 299 skipped; all 17 `test_visualize.py` tests ran.
- **Mutations:** the sources differ from the pre-mutation backups only by the safeguard.
- **Legacy explorer:** `docs/explorer.html` regenerated; the regeneration and page tests pass.
- **Validation plan vs coverage** (recorded, not claimed beyond this):
  - generality acceptance in the browser uses six random flat views (seed 909) plus fixed custom, replicated, composed, uneven, table, 1-D, 3-D-grid and four trees; the legacy data-tab parity (presets plus random) is unchanged and separate;
  - tree hover paths are checked through the drawn cells' owner data, not by firing hover events;
  - a clipped (`None`) request is checked in the document, not in the browser's relation list;
  - collapsed cards (> 4,096) and the sampled raster are checked in the document; their drawing was measured in probes only; timing thresholds are not enforced by tests;
  - search is tested for a worker, a piece and a missing name, not for tree paths;
  - the 7 mutation checks were run before the safeguard and not repeated for it.
