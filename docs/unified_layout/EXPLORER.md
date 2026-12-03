# Unified layout explorer

`explorer.html` is a self-contained page (no network, no build step, works on GitHub Pages). Open it in a browser.
It is a research demonstrator next to `../explorer.html`; it replaces nothing.

Program: `C[i, j] = 2 * A[i, j] + 1`, one element per PE (the Phase 1 kernel). Three connected views:
data layout, logical execution layout (launch → segment → herd → PE), physical layout. Click a segment,
herd or PE in any view and the same instance lights up in all three; the inspector lists identity, parent,
local coordinates, global rank, physical origin and footprint, and owned data.

## Presets

1. **Identity**: data, logical and physical views line up.
2. **Reverse segments**: the compare panel shows computation, data decomposition and logical ranks unchanged, 24 of 24 herd origins moved.
3. **Larger data 24×16**: each PE owns a 2×2 block. Illustrative: no AIR kernel for it yet.
4. **Stencil**: segments reversed and herds rotated. Logical neighbour edges stay 38; the summed Manhattan distance between herd origins goes from 76 to 100 and 12 edges join non-touching footprints. This is a layout-only proxy, not measured performance.

## Reused from `../explorer.html`

Colour variables and dark mode, card, tab, button and code-panel styles, the three-step picture idea (cuts on the data, owner colours, per-PE detail), SVG rendering with a viewBox, and the habit of testing the page's JavaScript against Python in a headless browser. The mapping code is new: the old page cuts one tensor over one PE grid, while this one needs the segment/herd tree and a placement map.

## Implemented, duplicated, illustrative

| Part | Status |
|---|---|
| Block cuts at segment and herd level, ranks, inspector, comparison | implemented in JS; **duplicates** `Block`, `OwnerMap` and the tree queries |
| Agreement with Python | `test_explorer.py`: segment/herd origins, ranks and data regions for 10 layouts equal `bind_tree` results |
| "distLayout spec" tab | **executable**: the test runs the text the page shows |
| "AIR artifact" tab | **pre-generated** by `gen_artifacts.py` from `phase1_kernel.py`; only for 12×8, 6×4, 2×2 with identity / reverse-x segments and identity / rotate-x herds |
| Data larger than the PE array | **illustrative** (labelled on the page) |
| Stencil numbers | **proxy** (labelled) |
| "Not built yet" tab | **future** capabilities, no code shown |

Placements offered: identity, reverse x / y / both, transpose (square grids), rotate x by one. These are the quasi-affine bijections the current `OwnerMap` supports; arbitrary tables and snake orders are not offered.

## Observations while building it

- The data tree and the placement tree are the same function with different maps; only the placement tree ever changes. That made the invariants (data regions, ranks) literally equal arrays in the page.
- Direction matters: `OwnerMap` maps physical block → logical id, so a placement is its inverse. Reversal and transposition are self-inverse; rotation is not, and the page inverts by enumeration. A UI must say which direction a user is typing.
- Ranks are only defined by an enumeration order. The page uses row-major over (x, y), as `Grid.coords()` does, and says so; `Grid.rank` already means dimensionality in the library.
- A stencil proxy separates placements instantly, while the compute and data views stay identical. That is the argument for treating placement as its own mapping.
- The segment's own placement is derived (herds fill it); AIR's DSL cannot pin a segment, so only herd pins are emitted.

## Recommendations

1. Add `Grid.linearize/delinearize` and `TreeView.region(prefix)` to the library, so the page and the helper stop re-deriving ranks and footprints.
2. Generate the page's fixtures from Python at build time instead of duplicating the mapping in JavaScript (or run the library in the browser).
3. Extend the Phase 1 kernel to blocks per PE, so preset 3 gets a real artifact.
4. Add a validity panel (exclusivity, containment) once the validators exist.
5. Compute assignment as a separate map, so data ownership and work split can differ; the page currently reuses the data layout for both.

Screenshots: `screenshots/`. Reproduce:

```bash
python docs/unified_layout/gen_artifacts.py      # needs air.api; refreshes the embedded AIR excerpts
python -m pytest -q docs/unified_layout          # test_explorer.py needs node + playwright (NODE_PATH, CHROMIUM)
```
