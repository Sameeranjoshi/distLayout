# Spatial layout explorer

> **Status: Infrastructure documentation** for two experimental tabs. They are not library features. Index: [`EXPERIMENTS.md`](EXPERIMENTS.md).

The page now has three tabs: **Data layout** (unchanged), **Spatial layout (AIR)** (below), and **Data · compute · placement** (`explorer.html#maps`, see `STENCIL_EXPERIMENT.md`). The third tab shows the three mappings for the elementwise kernel and the 5-point stencil, in seven guided examples.

The spatial explorer is the **Spatial layout (AIR)** tab of `../explorer.html`, written inline in that file (no frame), so it works on any host. `explorer.html` in this folder only redirects to that tab. The original **Data layout** tab is unchanged.

Examples, one idea at a time, in the same grouped style as the Data layout tab:

1. **Hardware**: a 4×4 PE array, nothing grouped.
2. **Grouping PEs**: herds (cut the array with `Block`), then segments (one more level).
3. **Placement**: logical = physical, swap herds, rotate herds, swap segments. The logical picture stays and the physical one moves.
4. **Adding data**: the tensor is cut by the same logical herds, so data stays with its herd when the herd moves, including the case with more data than PEs.
5. **Full AIR example**: the Phase 1 kernel `C = 2*A + 1` on 12×8 PEs, with the generated AIR.

Each example shows only the pictures it needs (physical; logical → physical; data → logical → physical), a one-line explanation, and the Python that builds it. Clicking a herd shows where it runs and what data it owns.

The page re-implements the mapping in JavaScript. `test_explorer.py` checks it against `bind_tree` for 10 layouts, runs every example's Python, and checks each `# ->` comment against the real result.

## Source and generated files

`docs/explorer.html` is **generated**. Do not edit it.

| Source | Provides |
|---|---|
| `distlayout/viz.py`, presets in `examples/gallery.py` | the Data layout tab |
| `docs/unified_layout/explorer_src/` (`tabs.css`, `tabs_nav.html`, `tabs_views.html`, `spatial_tab.js`, `maps_tab.js`) | the two experimental tabs, spliced in by `gallery.py` |
| `docs/unified_layout/gen_artifacts.py` | rewrites the AIR excerpts inside `explorer_src/spatial_tab.js` |

```bash
python docs/unified_layout/gen_artifacts.py      # only if the Phase 1 AIR changed; needs air.api
python examples/gallery.py                       # rebuilds docs/explorer.html; needs air.api
```

Environment and test commands: [`../DEVELOPMENT.md`](../DEVELOPMENT.md).
