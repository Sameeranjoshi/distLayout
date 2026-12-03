# Spatial layout explorer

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

```bash
python docs/unified_layout/gen_artifacts.py      # needs air.api; refreshes the embedded AIR excerpts
python -m pytest -q docs/unified_layout          # test_explorer.py needs node + playwright (NODE_PATH, CHROMIUM)
```
