# distLayout as a unified layout framework: investigation report

> **Status: Experimental evidence** (commit `883d33b`). A feasibility experiment, not the current or future public API. "Proposed" items in it are not active TODOs. Errata are at the end. Index: [`EXPERIMENTS.md`](EXPERIMENTS.md).

Files that go with this report are in this folder. The report body below is the investigation's final message, unchanged, except that every scratchpad path now points here:

| File | What it is |
|---|---|
| `spatial_proto.py` | the prototype (§9): placement tables from existing distlayout calls |
| `test_spatial_proto.py` | 15 correctness tests (`python -m pytest -q docs/unified_layout`, run from the repo root) |
| `air_emit.py` | builds the AIR module with 4 segments × 6 pinned herds (needs `air.api`; `python air_emit.py swap` for the swapped variant) |
| `probe.py`, `probe2.py` | the exploratory scripts behind §4–§5 and the limits in §3 |
| `mlir/` | outputs: `spatial.mlir` (emitted), `placed.mlir` (after `air-place-herds-by-token`), `swap.mlir`, `swap_placed.mlir` |

Not run as part of this folder: the LEGO transliteration used in §6 (it lived outside the repo), and NPU `air-place-herds` / `air-to-aie`.

---

## What happened

The last step was building a real AIR module from the layout, and it failed once. `air.api` won't build a kernel that writes no output, and my placeholder herd body had no store. That was a harness rule, not a layout problem. After adding a store, the module builds: 4 segments and 24 herds, every herd pinned from the layout. AIR's placement pass accepts all 24 positions. The investigation is now finished; the full report follows.

**Bottom line:** yes, distlayout can describe spatial placement with no new layout primitive, and it fits better than I expected. Bind the physical PE array as the "tensor". Segments and herds then become a two-level layout tree. Everything you asked for is either a direct call or one tiny helper for row-major rank (`linear`). The gaps are real but small, and listed in §6.

---

## 1. distlayout vocabulary (what's actually implemented)

| Concept | API | Location |
|---|---|---|
| Domain | `DataSource(handle, global_shape, origin=, extent=)`. The handle may be `None` | `view.py:29` |
| Regions | `Box(offset, size)`, half-open. `IndexSet`: sorted 1-D runs | `region.py` |
| Cuts | `Block(axis, parts)`, `UnevenBlock(axis, parts=\|sizes=, policy=)`, `Decomposition(*rules)` | `decomposition.py` |
| Mappings | `Grid(shape, names)`, `Map(grid, {k: g}, replicate=)`, `OwnerMap(grid, {g: expr})`, `TableMap(grid, table)`, `Replicate(grid)`, `as_placement` | `mapping.py` |
| Expressions | `t(k)`, `parse`, with `+ - *const floordiv mod`; `substitute_all`. Prints in MLIR affine syntax | `expr.py` |
| Composition | `cyclic`, `block_cyclic`, `skew`, `nest`, `refine` | `layouts.py` |
| Hierarchy | `Layout(cut, map, level, inner, overrides)`, `bind_tree` → `TreeView`. Supports `primary_owner`, `holders`, `paths`, `held_regions(path)`, `local_index`/`global_index(path)`, `flatten`, `classes`, `fit` | `tree.py` |
| Ownership queries | `DistributedView` supports `primary_owner`, `holders`, `pieces_at`, `held/owned_region(s)`, `local_shape`, `local_index`, `global_index`, `validate`, `to_attr` | `view.py` |
| Binding | `bind(src, decomp, map)`, metadata only | `view.py:349` |
| Communication | `plan(pe, request)` → `Transfer`s. `inspect` → ghost/import/export lists. Also `rectangle_fetch`, plus `scatter`/`exchange`/`spmv`/`gather` | `view.py`, `irregular.py` |
| AIR generation | `herd_space`, `load_local`/`store_local`, `for_each_piece`, `for_each_region`, `halo_load`, `ghost_load`, `copy_kernel`. `solve(view)` inverts an owner map into a loop nest and checks it by enumeration | `backends/air.py`, `backends/schedule.py` |

**Proposed, not implemented** (from `FEATURES.md` and `HANDOFF.md`):
- redistribution;
- AIR emission for owner maps that have uneven tiles or halos;
- `TableMap` over several cuts;
- AIR emission for trees with `overrides`;
- planning across a tree;
- a `#dist.layout` parser or dialect;
- layout inside a PE;
- collectives (on hold).

## 2. The mathematics

Strip away the names and distlayout is four functions on integer boxes:

- **Cut** `π: D → T`. D = Π[0,nₐ) is the domain and T = Π[0,m_k) the piece ids. Each fibre `R(t)` is a box, so `π` is a product of 1-D interval partitions. `Block`: `π(i) = i // b`. `UnevenBlock`: prefix sums.
- **Map** `μ: T → G`, with an optional set of replica axes. `Map` is axis-wise identity (`g = t_k`), `OwnerMap` is quasi-affine, `TableMap` is a lookup.
- **Owner** `= μ(π(i))`. **Local index** `= (slot of π(i) at that PE, i − R(π(i)).offset)`. `validate()` checks that this round-trips.
- **Nest** is mixed radix: `μ(t) = (μ₁(t floordiv k), μ₂(t mod k))`. A tree keeps the levels apart, so the owner is a path `(μ₁(π₁(i)), μ₂(π₂(i − R₁.offset)), …)`.
- **`solve`** computes `μ⁻¹(p)` as a loop nest, using these recipes: bare coordinate, floordiv/mod pair, linear-mod-P pivot, or a guarded scan.

None of these four functions knows what an element is. That is the whole reason reuse works.

## 3. Reusable vs data-specific

| Domain-independent (reusable as is) | Data-specific |
|---|---|
| `Box`, `IndexSet`, all cut rules, `Grid`, `Map`/`OwnerMap`/`TableMap`, `expr`, `nest`/`refine`, `Layout`/`TreeView` ownership and index queries, `flatten`, `validate`, `solve` | `DataSource` partial windows, `plan`/`Transfer`, `fit` (element bytes, buffer depth), stacked local buffers `(slot, *tile)`, the CSR inspector and executor, the AIR DMA emitters, viz |

These are the assumptions that stop *spatial* reuse, each confirmed with a test that is expected to fail:

1. **Every element needs an owner.** A reserved memtile or shim row can't be left out (`ValueError`).
2. **Replication means data copies.** For exclusive PEs it has to be forbidden, and nothing enforces that today.
3. **`TableMap` takes only one piece coordinate.** An arbitrary 2-D permutation raises `NotImplementedError`.
4. **Expressions are quasi-affine.** Snake order needs `(t0 mod 2)*t1`, which raises `TypeError`.
5. **`Grid` has no rank API.** Row-major order exists only implicitly, as the order of `coords()`.
6. **`TreeView` has no region query for an interior node.** `held_regions` needs a full leaf path.
7. **The domain is a uniform box.** There are no tile kinds (compute, memory, shim) and no per-kind capacity.
8. **Direction.** distlayout maps element → owner. Placement maps logical → physical, so in this encoding the mapping is placement's *inverse*.

## 4. Case study: 12×8 PEs, 4 segments of 6×4, 6 herds of 2×2 each

I used axis 0 = x (12 columns) and axis 1 = y (8 rows).

```python
array = DataSource(None, (12, 8))                     # one element = one PE
herds = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), {0: 0, 1: 1}), level="herd")
segs  = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="segment", inner=herds)
tree  = bind_tree(array, segs)
```

Here are the global herd ranks across the array. Segments are separated by the double lines, and the global rank is `6·seg_rank + local_rank`:

```
 y\x   0-1  2-3  4-5 ║ 6-7  8-9 10-11
 0-1    0    2    4  ║ 12   14   16      S0 = (0,0) rank 0 │ S2 = (1,0) rank 2
 2-3    1    3    5  ║ 13   15   17
 ════════════════════╬═══════════════
 4-5    6    8   10  ║ 18   20   22      S1 = (0,1) rank 1 │ S3 = (1,1) rank 3
 6-7    7    9   11  ║ 19   21   23
```

| Quantity | How it's derived | Example: PE (7,5) |
|---|---|---|
| Segment footprint and origin | `tree.view.held_region(seg)` | `[6:12, 4:8)` |
| Segment rank | grid coordinate; linear rank needs `linear` (proposed, 4 lines) | (1,1) → 3 |
| Herd origin within its segment | `tree.children[pid].view.held_region(h).offset` | (0,0) |
| Herd absolute footprint | `tree.held_regions((seg, h))` | `[6:8, 4:6)` |
| Local and global herd rank | `linear` on the herd grid; `seg_rank·6 + local` | 0, 18 |
| Physical PE → (segment, herd) | `tree.primary_owner((7,5))` | `((1,1),(0,0))` |
| PE coordinate within its herd | `tree.local_index((7,5), path)` | (1,1) |
| Global PE coordinate | `tree.global_index((1,1), path)` | (7,5) |
| Closed-form inverse for a herd body | `solve(tree.flatten())` | `t0 = 3·sx + hx`, `t1 = 2·sy + hy`, with no loops |

`flatten()` produces `owner = [g0 = t0 floordiv 3, g1 = t1 floordiv 2, g2 = t0 mod 3, g3 = t1 mod 2]`. These are the same formulas AIR's `-air-flatten-segment` uses.

## 5. Decomposition separate from placement

Placement changes only by swapping the mapping; the cuts stay the same, and a test asserts the decompositions are equal:

- `OwnerMap(Grid((2,2)), {0: "1 - t0", 1: "t1"})` swaps the segment columns, so logical S0 moves to `[6:12, 0:4)`.
- `OwnerMap(Grid((3,2)), {0: "(t0 + 1) mod 3", 1: "t1"})` rotates the herd columns inside each segment.

**What can be expressed:** any quasi-affine bijection, which covers reversal, rotation, skew and axis swaps.

**What can't:** arbitrary tables in 2-D and snake order (gaps 3 and 4). Two cautions:
- In this encoding the map you write is physical → logical, so for a rotation you write the inverse permutation.
- `solve` loses its closed form for reversal and rotation. It falls back to 2 or 3 guarded trips, which are correct (checked by enumeration) but not a formula.

**How AIR consumes it.** I ran the steps marked ✅. The rest comes from reading the code.

- ✅ The DSL call `air.herd(..., at=(x_abs, y_abs))` sets absolute `x_loc`/`y_loc`. The prototype emits 4 segments × 6 pinned herds in one launch, which settles the "two segments in one launch" question `NESTED_LAYOUTS.md` left open. `air-opt --air-place-herds-by-token="fabric-x=12 fabric-y=8"` accepted all 24 pins. A deliberately clashing pin was rejected with *"explicit placement overlaps another concurrently live herd or the fabric"*. The swap variant produces the same 24 origins with the segments reassigned (`herd_s0_h0` lands at (6,0)).
- **Segments** have `x_loc`, `y_loc`, `x_size` and `y_size` attributes (`AIR.td:294-325`), and `air-place-herds` reads them as anchor and extent. The DSL has no `at=` for segments, so they would need the low-level ops. On the NPU, every separate segment becomes its own `aie.device`, and segment unroll in Y is rejected ("AIE only supports column-wise device slicing"). That is an `air-to-aie` limit, outside the AIR-level scope you set.
- `-air-flatten-segment` refuses this case: *"expected one herd in a segment to flatten"*. distlayout's `flatten` handles 6 herds.
- The two existing affine consumers have the same shape as distlayout's output:
  - `air.mpi.placement = {rank = affine_map, tile = affine_map}`, checked for bijectivity but limited to one herd;
  - `#air.partition<block, owner=affine_map, replicate>`.

## 5b. One framework, six categories

| Category | Shared math | Category-specific | Status |
|---|---|---|---|
| Data ownership | cut, map, nest, tree | replicas, buffers, halos, bytes | ✅ |
| Spatial resource decomposition | same | exclusivity, holes, tile kinds | ✅ for this case; gaps 1, 2, 7 |
| Execution placement | `OwnerMap`/`TableMap` | injectivity, inverse direction, adjacency | ⚠️ affine permutations only |
| Rank enumeration | grid order | order choice (row-major, snake, …) | ❌ no API |
| Compute partitioning | bind an iteration space | reductions, dependences | ⚠️ possible in principle, not shown |
| Communication planning | box intersection, inspector | transport, routes, cost | ⚠️ data only; no redistribution |

## 6. LEGO

LEGO isn't usable as a pure-Python backend. `apply`, `inv` and its simplifier all run through its compiled MLIR dialect, and even `import lego` needs the built bindings. Its algebra is bijections on exact boxes. It has:
- no uneven cuts;
- no ownership and no many-to-one maps;
- no replication;
- no tables (an arbitrary permutation needs `GenP` with a user-written inverse, checked only by its optional Z3 pass);
- no inversion into loop nests.

**Where it overlaps:** its `TileBy`/`OrderBy` mixed radix duplicates `nest`/`flatten`. Our case is `OrderBy(Row(2,2), Row(3,2), Row(2,2)).TileBy([12,8])` → `seg·24 + herd·4 + pe`. That was confirmed on a transliteration of its lowering rules, not on LEGO itself.

**What's worth taking:**
- its divmod simplification rules, as ideas to reimplement in our own code. distlayout prints `(t0 floordiv 2) floordiv 3` unsimplified.
- `GenP` for bijective orders such as snake, reached through affine-map text. The fork's `tools/mpi_placement.py` already does exactly this.

**Recommendation:** keep the core independent of LEGO. Treat LEGO as an optional front end for rank orders.

## 7. Missing primitives, smallest first

1. `Grid.rank(coord)` / `Grid.coord(rank)`, with an order parameter.
2. `TreeView.region(path_prefix)` for the global box of any interior node.
3. An exclusivity validator (no replica axes, exactly one piece per PE) plus a logical→physical form that gets inverted.
4. `TableMap` over several cuts, which gives arbitrary permutations and snake order.
5. Reserved or unowned pieces (holes).
6. `solve` recipes for mixed-radix chains and for `c − t` / `(t + k) mod n`.
7. Tile kinds and per-kind capacities.
8. A placement emitter: herd `at=`, segment attributes, `air.mpi.placement`.

## 8. Proposed boundary (no restructuring)

The **core** (cuts, maps, `expr`, `nest`, tree, `solve`, `validate`) never asks what an element is. Each category adds three things on top: its invariants (as a validator), thin queries built from view and tree queries, and an emitter. If this survives review, the spatial side could become one future sibling module, `spatial.py`. The only misplaced core piece is `solve`, which lives under `backends/`; leave it there for now.

## 9. Prototype, tests and completion criteria

Files, now in this folder (they were in the session scratchpad when the report was written; nothing else in the repo changed):
- `spatial_proto.py`: about 100 lines, no new primitives, one proposed helper (`linear`).
- `test_spatial_proto.py`: **15 tests, all passing**. The oracles are plain `x // 6`-style arithmetic and never call distlayout.
- `air_emit.py`: emits the AIR module; its outputs `spatial.mlir`, `placed.mlir` and `swap.mlir` are in `mlir/`.

| Criterion | Result |
|---|---|
| Every quantity derived from existing APIs plus at most one helper | ✅ |
| Owner and local index match the oracle on all 96 PEs, for the identity layout and 3 permutations | ✅ |
| Herd footprints are disjoint and cover the array exactly | ✅ |
| Cuts unchanged when the placement is permuted | ✅ |
| Tree and `flatten` agree (metamorphic test) | ✅ |
| Closed-form inverse | ✅ for the identity, ⚠️ guarded trips for permutations |
| AIR accepts the emitted herd placement | ✅ via the fabric placement pass. Not run: NPU `air-place-herds` and `air-to-aie` |
| Current limits pinned by tests (table, snake, reserved row) | ✅ |

To graduate this into the repo: add gaps 1–3 with tests, plus a combination test over random array, segment and herd shapes and random affine bijections. Then add an AIR test that reads `x_loc`/`y_loc` back from the placed module and compares them with the layout.

The AIR and LEGO file and line references come from code reading that I didn't re-check line by line. I didn't find the earlier placement audit you mentioned, so this report doesn't build on it.

## Errata and later notes (2026-12-03)

- `mlir/placed.mlir` is byte-identical to `mlir/spatial.mlir`, and `mlir/swap_placed.mlir` to `mlir/swap.mlir`. The placement pass **accepted** the pins and changed nothing; "placed" does not mean the pass assigned positions.
- `air_emit.py` has every core store into one shared L2 buffer. It tests structure and placement, and is not a race-free program.
- The two test files that need `air.api` or `numpy` skip when it is missing.
