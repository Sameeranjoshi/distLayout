# Spatial layout explorer

The spatial explorer is the **Spatial layout (AIR)** tab of `../explorer.html`, written inline in that file (no frame), so it works on any host. `explorer.html` in this folder only redirects to that tab. The original **Data layout** tab is unchanged.

Program: `C[i, j] = 2 * A[i, j] + 1`, one element per PE (the Phase 1 kernel). Three views: ① data, ② logical (segments × herds), ③ physical PEs. Colour stands for logical identity and the number is the global herd rank. Clicking a herd highlights it in all three views. Changing the placement moves only view ③.

Presets: identity, reverse segments, reverse segments + rotate herds, larger data 24×16. The 24×16 preset is illustrative, because no AIR kernel exists for it.

Code tabs:
- **python** is the `bind_tree` spec. It is executable: the test runs it.
- **AIR** is the pre-generated Phase 1 excerpt (`gen_artifacts.py`), available for the 12×8 presets only.

The page re-implements the mapping in JavaScript. `test_explorer.py` checks it against `bind_tree` for 10 layouts.

```bash
python docs/unified_layout/gen_artifacts.py      # needs air.api; refreshes the embedded AIR excerpts
python -m pytest -q docs/unified_layout          # test_explorer.py needs node + playwright (NODE_PATH, CHROMIUM)
```
