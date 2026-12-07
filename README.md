# distlayout

Distributed data layouts over **existing** tensors and buffers.

```
Data source + Decomposition + Mapping  --bind-->  DistributedView     (who owns what; no copy)
DistributedView + requested region     --plan-->  MaterializationPlan (what moves where)
DistributedView + herd coordinates     --air -->  air.alloc / air.ops.load / store
```

- **Decomposition**: what the pieces are. It knows nothing about processors.
- **Mapping**: which PE holds each piece, and which grid axes replicate.
- **Bind**: attaches the two to storage that already exists, such as an `air.alloc` L2 buffer. Bind is metadata only.

## v0 vocabulary

Everything is importable from `distlayout`, except the `backends` and `viz` modules. The names are grouped by what they do.

Which names does a user need? `distlayout.API_GROUPS` sorts every public name into one of three groups (a test checks that each name is in exactly one):

- **`call`**: you build a description or ask a question with these (`Domain`, `Block`, `Grid`, `Map`, `Layout`, `bind`, `access_plans`, ...).
- **`receive`**: you never construct these; a function returns them and you call their methods (`DistributedView`, `TreeView`, `MaterializationPlan`, `Transfer`, ...). `distlayout.API_RETURNED_BY` says which call gives you each one.
- **`plumbing`**: base classes for `isinstance` checks and extension (`Mapping`, `AxisRule`). Most users never name them.

### 1. Index spaces and cuts: what the pieces are

| Name | Module | Meaning |
|---|---|---|
| `Domain(shape, name=None)` | `region` | An integer coordinate space `[0, shape)`: a tensor's indices, an iteration space, a grid of workers or PEs. Equal when shape and name are; rank 0 has one point, a zero extent none |
| `linearize`, `delinearize` | `region` | Coordinate ↔ position in an explicit order: `"C"` (last axis fastest, the default), `"F"`, or any axis permutation |
| `Box` | `region` | A half-open hyper-rectangle (`intersect`, `contains`, `shift`, `indices`) |
| `IndexSet` | `region` | A set of ids as sorted runs (`union`, `intersect`, `difference`) |
| `Block(axis, parts)` | `decomposition` | Cut one axis into equal pieces; an indivisible cut is an error |
| `UnevenBlock(axis, parts=\|sizes=, policy=)` | `decomposition` | Cut one axis into unequal pieces; `policy` is `'balanced'` or `'tail'` |
| `Decomposition(*rules)` | `decomposition` | The cuts of all axes together; knows nothing about processors. Queries: `partition_of`, `region`, `local_index` / `global_index` (piece-local coordinates), `partition_domain` (piece ids as a `Domain`) |
| `AxisRule` | `decomposition` | The base of `Block` and `UnevenBlock`: cuts one axis into contiguous, ordered parts. `check` verifies that the parts tile the axis |

A decomposition answers its queries from a shape alone, with no mapping (`examples/domains.py` prints three cuts):

```python
A = Domain((8, 8), name="A")
d = Decomposition(Block(0, 2), Block(1, 2))         # 4x4 blocks
d.partition_of((5, 2), A.shape)                     # (1, 0)
d.local_index((5, 2), A.shape)                      # (1, 2): offset inside that piece
d.global_index((1, 0), (1, 2), A.shape)             # (5, 2)
d.partition_domain(A.shape).linearize((1, 0))       # 2, the linear piece id ("C" order)
Grid((2, 3)).linearize((1, 1), order="F")           # 3
```

### 2. Mapping: which PE holds each piece

| Name | Module | Meaning |
|---|---|---|
| `Grid(shape)` | `mapping` | A grid of logical workers (called PEs in parameter names); `coords(order)`, `linearize`, `delinearize` |
| `Map(grid, {component: grid_axis}, replicate=[axes])` | `mapping` | Piece coordinate to grid axis |
| `OwnerMap(grid, {axis: "expr"})` | `mapping` | Piece to PE as a quasi-affine expression, e.g. `"(t0 + t1) mod 4"` |
| `TableMap(grid, table)` | `mapping` | Piece to PE from an explicit table (one piece coordinate) |
| `Replicate(grid)` | `mapping` | Every PE holds the whole thing |
| `parse`, `t` | `expr` | Build or read expressions over piece coordinates `t0, t1, ...` |
| `IndexMap` | `mapping` | The one map abstraction behind all of the above: a total function `primary(piece)` to a grid point, widened by replicated axes |
| `m.on(source, destination=None)` → `BoundMap` | `composition` | The same rule between explicit `Domain`s; adds `preimage`, `inverse`, `is_bijective` |
| `compose(a, b, ...)` → `Composed` | `composition` | Apply `a`, then `b`; keeps its `parts` (`replace(i, m)`), checks each junction, binds like any map; `flat()` is the single equivalent owner map or table |

Maps are unbound rules; `bind` gives them the decomposition's piece ids as their source. Composition keeps each decision, so one can be replaced without touching the others (`examples/maps.py`):

```python
deal = OwnerMap(Grid(2), {0: "t0 floordiv 2"})               # slots -> workers
chain = compose(OwnerMap(Grid(4), {0: "3 - t0"}), deal)        # pieces -> slots -> workers
view = bind(buf, Decomposition(Block(0, 4)), chain)            # pieces -> workers 1, 1, 0, 0
chain.replace(0, OwnerMap(Grid(4), {0: "(t0 + 1) mod 4"}))     # new permutation, same deal: 0, 1, 1, 0

p = OwnerMap(Grid(4), {0: "3 - t0"}).on(Domain(4, "pieces"), Domain(4, "slots"))
c = compose(p, deal.on(Domain(4, "slots"), Domain(2, "workers")))
c.preimage((0,))        # ((2,), (3,))
c.inverse()             # ValueError: (0,) and (1,) both go to (1,)
```

Endpoints match when the shapes are equal and, if both are named, the names are too. An anonymous endpoint accepts a named one; a named one never accepts an anonymous one (name a map's side with `.on`, a cut's pieces with `Layout(..., pieces="name")`). Only the last part of a composition may replicate. `to_attr`, `nest`, the explorer and AIR read a composition in its flat form, so their output is flat. A table over pieces with several coordinates (`TableMap(...).on((2, 3))`) answers map queries and composes, but cannot be bound.

### 3. Binding: attach a layout to existing data

| Name | Module | Meaning |
|---|---|---|
| `DataSource(handle, global_shape, origin=, extent=)` | `view` | The existing buffer or tensor; no copy |
| `Layout(cut, map, pieces=None)` | `tree` | A reusable (cut, map) pair, tied to no data; `pieces` names the partition domain for a map with a named source |
| `bind(source, layout, global_shape=)` | `view` | Returns a `DistributedView`; metadata only. A hierarchical layout is refused (use `bind_tree`); `global_shape` is keyword-only here |
| `bind(source, decomposition, map, global_shape=None)` | `view` | The same without naming the pair; `view.layout` is `Layout(decomposition, map)` |

A view keeps the layout it realizes in `view.layout`; `view.decomposition` and `view.mapping` are its `cut` and `map`, unchanged. A `Layout` checks at construction what needs no shape (a map's named source against `pieces`, the number of cut rules and, for `Block` / `UnevenBlock`, the part counts); the rest is checked at binding. Replace one decision with `dataclasses.replace(layout, map=...)`. `pieces` is honoured by Python binding only (`bind`, `bind_tree`, `TreeView.flatten`): `nest` still refuses a map with a named source, and `to_attr`, the explorer and AIR do not carry the name. Data, computation and spatial placement use the same two objects (`examples/layout_binding.py`):

```python
WORKERS = Domain((4, 2), "workers")
data = Layout(Decomposition(Block(0, 4), Block(1, 2)), Map(Grid((4, 2)), {0: 0, 1: 1}).on((4, 2), WORKERS))
compute = Layout(Decomposition(Block(0, 8)),
                 OwnerMap(Grid((4, 2)), {0: "t0 floordiv 2", 1: "t0 mod 2"}).on(8, WORKERS))
a = bind(DataSource(None, (8, 4)), data)
c = bind(Domain((8, 4), "iterations"), compute)
a.mapping.destination == c.mapping.destination      # True: one worker space
```

`DistributedView` queries:

| Group | Methods |
|---|---|
| Who owns | `primary_owner`, `holders`, `is_local` |
| What they hold | `held_region`, `owned_region`, `local_shape`, `max_local_shape` |
| Index conversion | `local_index`, `global_index`, `source_region` |
| Plans and checks | `plan(pe, request)`, `validate()`, `table()`, `to_attr()` |

`plan` returns a `MaterializationPlan` (a PE, a requested `Box`, and a tuple of `Transfer`s: what moves where).

### 4. Layout recipes

| Name | Module | Meaning |
|---|---|---|
| `cyclic`, `block_cyclic`, `skew` | `layouts` | Ready-made cut + owner map pairs |
| `nest` | `layouts` | Put one layout inside every piece of another |
| `refine` | `layouts` | Split one grid axis into two |

### 5. Hierarchies: a layout inside each piece

| Name | Module | Meaning |
|---|---|---|
| `Layout(cut, map, level=, inner=, overrides=, pieces=)` | `tree` | One level of the hierarchy; `inner` is the next level |
| `bind_tree(source, layout)` | `tree` | Returns a `TreeView`; `tree.layout` is `layout` itself, a node's `view.layout` its leaf layout (a copy without `inner` / `overrides`) |
| `TreeView` | `tree` | `primary_owner`, `holders`, `held_regions`, `local_shape`, `local_index`, `global_index` (a path may stop at any level), `subtree`, `classes`, `fit`, `flatten`, `validate` |
| `Fit` | `tree` | One memory level: the fullest memory on it, and what it would take to fit (from `TreeView.fit`) |
| `placement_problems(layout, require_exclusive=True, require_rectangular=True, require_occupied=False)` | `spatial` | A bound tree or view read as a placement (PE domain → logical workers): the selected rules it breaks, as `PlacementProblem(rule, path, level, detail)` records |
| `check_placement(layout, ...)` | `spatial` | The same, raising `ValueError` that lists every problem |
| `dataclasses.replace(layout, cut= / map= / inner= / overrides=)`, `Composed.replace(i, part)` | — | Change one decision, keep the others (see "Changing one decision") |
| `shared_workers(view, view, ...)` | `access` | The one logical worker domain that flat views (data, compute, output, placement) all name; `ValueError` otherwise |
| `access_plans(data, compute, offsets=None, boundary="clip")` | `access` | Per worker, one existing `plan` on `data` per compute box and constant offset (see "What a computation needs") |
| `output_plans(output, compute)` | `access` | Per output owner, one existing `plan` on `compute` per owned region: who computed the values it owns |

### 6. Irregular partitions (category 3)

| Name | Module | Meaning |
|---|---|---|
| `owner_array(owner)` | `irregular` | One owner per id, as a `Decomposition` + `TableMap` |
| `block_partition`, `random_partition`, `bfs_partition`, `renumber` | `irregular` | Make or reorder an owner array |
| `CSRPattern`, `grid_graph` | `irregular` | A sparse pattern, and a 5-point stencil mesh |
| `inspect`, `GhostSchedule` | `irregular` | Ghost sets and import/export lists per PE (`GhostSchedule` is `{pe: GhostPlan}` plus totals) |
| `exchange`, `spmv` | `irregular` | Deliver ghosts along the export lists; distributed `y = A @ x` |
| `scatter`, `gather`, `rectangle_fetch` | `irregular` | Move a global vector to PEs and back; fetch rectangles for a row band |

### 7. AIR backend and tools

| Name | Module | Meaning |
|---|---|---|
| `herd_space`, `alloc_local`, `load_local`, `store_local`, `local_shape` | `backends.air` | Herd shape, local buffer, and load / store through the layout |
| `offsets`, `slice_key`, `local_region` | `backends.air` | The windows a PE reads or writes |
| `for_each_pe`, `for_each_piece`, `for_each_region`, `schedule` | `backends.air` | Per-PE, per-piece and per-region loop nests for emission |
| `halo_load`, `store_owned`, `region_shape`, `size_classes` | `backends.air` | Uneven layouts and halos: one static branch per size class |
| `ghost_load`, `gather_runs`, `ghost_footprint`, `ghost_gather_kernel` | `backends.air` | Ghost gathers from the inspector's schedule |
| `copy_kernel` | `backends.air` | A complete `air.api` launch that scatters through the layout and gathers back |
| `solve` | `backends.schedule` | Invert an owner map into a closed form for "which pieces does PE x hold" |
| `render_explorer`, `to_spec` | `viz` | Build the interactive explorer page |
| `visualize` | `viz` | Draw any bound views (and supplied plans, problems, diagnostics) as one self-contained page |

### 8. Spatial layout: place segments and herds on PEs

These are **helpers in `docs/unified_layout/`, not library APIs.** They use only the calls above: the physical PE array is bound as a "tensor", and segments and herds are a two-level layout tree.

| Name | File | Meaning |
|---|---|---|
| `spatial_tree(array, seg, herd, seg_map, herd_map)` | `spatial_proto.py` | Segment → herd tree over a PE array; the maps place logical pieces on physical slots |
| `placement_table(tree)` | `spatial_proto.py` | Per (segment, herd): ranks, physical origin, footprint |
| `air_placement(tree)` | `spatial_proto.py` | The `x_loc` / `y_loc` numbers AIR's placement attributes need |
| `herd_body_inverse(tree)` | `spatial_proto.py` | Closed-form inverse for a herd body, from `solve` |
| `linear(grid, coord)` | `spatial_proto.py` | Row-major rank of a grid coordinate (**proposed**: `Grid` has no such method) |
| `build`, `module_text`, `variants` | `phase1_kernel.py` | Layout-driven AIR kernel for `C = 2*A + 1`; identity and permuted placements |
| `gen_artifacts.py` | `docs/unified_layout/` | Embeds the generated AIR excerpts into `docs/explorer.html` |
| **Spatial layout (AIR)** tab | `docs/explorer.html` | Step-by-step examples: PE array, herds, segments, placement, data, full AIR |
| `views`, `report`, `plan_join` | `three_maps.py` | Data, compute and placement as three `bind`s over one worker grid; local / remote reads |
| `OFFSETS`, `report`, `plan_report`, `run` | `stencil.py` | 5-point stencil: the access pattern as offsets, communication from `plan` with shifted boxes |
| **Data · compute · placement** tab | `docs/explorer.html` | The three mappings and their composition, elementwise and stencil |

### 9. Everything else in the repository

| Path | Meaning |
|---|---|
| `examples/demo.py` | The five design cases, printed (no AIR needed) |
| `examples/eltwise_add_with_l2_dist.py` | Upstream `eltwise_add_with_l2` with the layout supplying every L2↔L1 window |
| `examples/gallery.py` | Renders `docs/explorer.html` |
| `tutorial/` | A step-by-step tutorial on one running example (a stencil on a 12x8 plate): runnable chapter scripts and a MkDocs site, built with `python3 tutorial/build.py` |
| `tests/` | Unit tests per layer, random-layout combination tests, and real-AIR tests (skipped without AIR) |
| `docs/unified_layout/` | Unified-layout **experiments** (not library code); start at its [`README.md`](docs/unified_layout/README.md) |
| `docs/unified_layout/development/` | Unified-layout development workspace: decisions, roadmap, status, milestone tasks |
| `docs/FEATURES.md` | The feature list, kept current with each feature |
| `docs/NESTED_LAYOUTS.md`, `docs/Machine_Learning_Layouts.md` | Prior-art studies |
| `docs/DEVELOPMENT.md` | Environment, test and regeneration commands, pitfalls |
| `AGENTS.md` | Entry point for coding agents |
| `docs/audit/` | Documentation audit and repository preparation report |
| `docs/archive/` | Superseded plans and earlier design reviews |

Semantics that v0 enforces:
- **One primary owner per element.** Replicas hold copies, and `owned_region` is `None` on a replica.
- **Every grid axis is explicitly placed or replicated.**
- **Valid extents are exact.** Padding is a backend decision (`max_local_shape`); it never changes the logical tensor.
- **An indivisible `Block` is an error.** Use `UnevenBlock` to say where the remainder goes.

## Use

```python
from distlayout import Block, Decomposition, Grid, Map, bind
from distlayout.backends import air as air_backend

view = bind(l2_a, Decomposition(Block(0, n // tile_n)), Map(Grid(n // tile_n), {0: 0}))

with air.herd(air_backend.herd_space(view), shape=(2,)) as h:
    @h.body
    def _(tx):
        a = air_backend.alloc_local(view, dt, scope=h.private())
        air_backend.load_local(view, a, (tx,))   # == air.ops.load(a, l2_a[tx*tile_n : tx*tile_n + tile_n])
```

- `examples/demo.py` prints the five design cases. It needs no AIR.
- `examples/eltwise_add_with_l2_dist.py` is upstream's `eltwise_add_with_l2` with the layout supplying every L2↔L1 window.

## How it compares

This comparison is based on our reading of these projects, not on running them, so treat the entries for the other three as approximate. A later study ([`docs/NESTED_LAYOUTS.md`](docs/NESTED_LAYOUTS.md)) could not find public sources under the names PartTensor and Spensor.

| Capability | **distlayout** | **LEGO** | **PartTensor** | **Spensor** |
|---|---|---|---|---|
| Main purpose | ownership: who holds what, across PEs | layout inside one memory (index → address) | distributed sparse tensors in MLIR | spatial tensor ops on AMD NPU |
| Distribution across PEs | ✅ | ❌ | ✅ | ✅ |
| Layout *inside* a PE (tiling, swizzle) | ❌ | ✅ | ❌ | ⚠️ partial |
| Layout separate from the tensor | ✅ | ✅ | ⚠️ encoding on the tensor type | ❌ split is an op |
| Binds to an existing buffer (`memref.alloc`) | ✅ | ❌ | ❌ | ❌ |
| Block / uneven block | ✅ | ✅ (inside one memory) | ✅ rectangles | ⚠️ even splits only |
| Replication (primary vs replica) | ✅ | ❌ | ❌ | ⚠️ broadcast, no owner semantics |
| Cyclic / block-cyclic / skew (formula owners) | ✅ | ⚠️ as permutations, not ownership | ❌ | ❌ |
| Irregular owner arrays / graph partitions | ✅ | ❌ | ❌ only rectangles | ❌ |
| Sparse access → ghost / import lists (inspector) | ✅ | ❌ | ⚠️ slice movement | ❌ |
| Halo / ghost regions | ✅ | ❌ | ❌ | ❌ |
| Splitting below an MPI rank (`refine`) | ✅ | ❌ | ❌ | ❌ |
| Generates AIR code | ✅ (`air.api`) | ❌ | ❌ (lowers to MPI) | ✅ |
| Native MLIR dialect | ❌ text only | ✅ | ✅ | ✅ (xDSL) |
| Runs on hardware today | ❌ not yet | ✅ | ✅ | ✅ |
| Interactive visualizer | ✅ | ✅ | ❌ | ❌ |

✅ = yes, ❌ = no, ⚠️ = partly.

- **LEGO** decides *where an element sits inside one memory*; distlayout decides *which PE owns it*. They are complementary: LEGO could later supply the layout inside a PE.
- **PartTensor** covers distributed sparse tensors split into rectangles, lowered to MPI. distlayout covers the rectangle case (`rectangle_fetch`) and adds formula owners, owner arrays and ghost schedules.
- **Spensor** is the closest relative: spatial splits on AIR. It ties the split to its own tensor types and memory levels; distlayout keeps the layout separate, binds to existing buffers, and covers more layout kinds.

Where distlayout is behind: no native MLIR dialect yet, and nothing has run on hardware.

## Coverage

The overall feature list, with what's done and what isn't, is in [`docs/FEATURES.md`](docs/FEATURES.md).

## Owner maps (category 2)

A layout is a **structured cut** plus an **owner map** from piece coordinates `t0, t1, …` to grid coordinates:

```python
from distlayout import Block, Decomposition, Grid, OwnerMap, bind, cyclic, block_cyclic, skew, refine

bind(x, *cyclic(16, 4))                    # Block(0, 16) + g0 = t0 mod 4
bind(x, *block_cyclic(16, 2, 4))           # Block(0, 8)  + g0 = t0 mod 4
bind(a, *skew((8, 8), 4))                  # 1x1 pieces   + g0 = (t0 + t1) mod 4
bind(a, Decomposition(Block(0, 4), Block(1, 4)), OwnerMap(Grid(4), {0: "(t0 + 2*t1) mod 4"}))
refine(rank_view, axis=0, k=2)             # owner = [g0 = t0 floordiv 2, g1 = t0 mod 2]
```

- Expressions use MLIR's quasi-affine language and print in its syntax (`(t0 floordiv 2) mod 4`).
- Grid axes without an expression are replicated, and must be listed in `replicate=`.
- When a PE holds several pieces, every local buffer is a stack of tiles, `(slot, *tile)`. With tiles of different sizes it is flat.

### Layouts inside layouts

`nest(view, decomposition, mapping)` lays a whole layout out inside every piece of `view`, on a new grid:

```python
ranks = bind(x, Decomposition(Block(0, 4)), Map(Grid(4), {0: 0}))     # 4 ranks of 12 elements
nest(ranks, *cyclic(12, 3))                                           # each rank deals its 12 over 3 cores
nest(ranks, Decomposition(), Replicate(Grid(3)))                      # each rank copies its piece to 3 cores
nest(bind(y, *owner_array(owner)), Decomposition(UnevenBlock(0, parts=2)), Map(Grid(2), {0: 0}))
```

- The inner layout is written for one piece, in the piece's own coordinates. It must fit every piece.
- A PE of the result is `(outer PE, inner PE)`. Replication on either side stays replication.
- The result is an ordinary view, so `plan`, `inspect`, the explorer and the AIR backend need nothing new. `nest(ranks, *cyclic(12, 3))` is `g0 = t0 floordiv 12, g1 = (t0 mod 12) mod 3`.
- Nesting is associative, so three levels work the same way. `refine` is `nest` with one cut.

Limits:
- Each piece is split on its own. To cut across a PE's whole stack of pieces, write the owner map by hand: `{0: "t0 mod P", 1: "(t0 floordiv P) floordiv b"}`.
- An owner table nested with a cut on another axis is refused, since `TableMap` has one piece coordinate.
- The AIR emission of a nested map may use a guard per trip instead of a closed-form loop: correct, but not the shortest code.

#### A different inner layout per piece: layout trees

`nest` gives every piece the same inner layout. A `Layout` tree keeps the levels apart, so each piece can have its own, and a level can be tied to a memory (`"L2"` for a segment, `"L1"` for a herd):

```python
G4, G22 = Grid(4), Grid((2, 2))
QUARTERS = Decomposition(Block(0, 2), Block(1, 2))
ON_G22 = Map(G22, {0: 0, 1: 1})
tiles = Layout(QUARTERS, ON_G22, level="L1")
rows  = Layout(Decomposition(Block(0, 4)), Map(G4, {0: 0}), level="L1")

tree = bind_tree(matrix, Layout(QUARTERS, ON_G22, level="L2", inner=tiles, overrides={(1, 1): rows}))
tree.primary_owner((12, 12))                 # ((1, 1), (2,)): segment (1, 1), PE 2
tree.classes()                               # 2 distinct inner layouts: what a backend pays for
tree.fit({"L2": 512 * 1024, "L1": 64 * 1024}, element_bytes=4)   # bytes needed vs available, per level
```

- Each node is an ordinary view over its parent's piece, so any cut or mapping works at any node, at any depth. A worker is a path, one worker coordinate per level; a path may stop at any level.
- `inner` goes in every piece and `overrides` replaces it in the pieces it names; with no `inner`, `overrides` names them all. Overrides are keyed by piece, so they follow the region when the parent's map changes.
- `level` is a label: `fit` reads it as a capacity key; nothing else interprets it.
- `flatten()` turns a tree with one inner layout per level into the `nest` view, so the AIR backend takes it today. Trees with overrides are not emitted to AIR yet.
- Limits: a PE that holds several pieces cannot have inner layouts, and `fit` counts one tensor without halos.

#### Hierarchy and coordinates

`examples/hierarchy.py` binds the 12x8 PE array as a domain: four 6x4 segment pieces on a 2x2 grid of segment workers, and inside each, six 2x2 herd pieces on a 3x2 grid of herd workers. Each level changes on its own with `dataclasses.replace`; the other level is the same object:

```python
segments = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="segment")
herds    = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), {0: 0, 1: 1}), level="herd")
tree = bind_tree(DataSource(None, (12, 8)), replace(segments, inner=herds))

tree.primary_owner((9, 6))                 # ((1, 1), (1, 1)): segment worker, then herd worker
tree.held_regions(((1, 1),))               # (Box((6, 4), (6, 4)),)  an interior worker: the segment region
tree.local_index((9, 6), ((1, 1),))        # (3, 2)          segment-local
tree.local_index((9, 6), ((1, 1), (1, 1))) # (1, 0)          herd-local
tree.subtree(((1, 1),))                    # the herd tree of that segment, in its own zero-based frame

replace(tree.layout, map=OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"}))   # segment map only
replace(tree.layout, inner=replace(herds, map=...))                         # herd map only
replace(tree.layout, inner=Layout(other_cut, other_map))                    # herd cut only
replace(tree.layout, overrides={(1, 0): columns})                           # one parent piece only
```

Pieces are not workers. The segment map sends piece `(b0, b1)` to a worker coordinate; after the map `{0: "1 - t0", 1: "t1"}` the left half of the array belongs to worker `10`:

```
segment piece of each PE                   segment worker after the swap
 00 00 00 00 00 00 | 10 10 10 10 10 10      10 10 10 10 10 10 | 00 00 00 00 00 00
 ...                                        ...
--------------------------------------     --------------------------------------
 01 01 01 01 01 01 | 11 11 11 11 11 11      11 11 11 11 11 11 | 01 01 01 01 01 01
```

A remapped parent moves its children with it: in the segment's own frame every herd keeps its region, while its global region moves to the segment's new piece. Element `(9, 6)` with the segment swap and a herd rotation `{0: "(t0 + 1) mod 3", 1: "t1"}`:

```
  .  . :  .  . :  .  . |  +  + :  +  + :  +  +       '*' the element
  .  . :  .  . :  .  . |  +  + :  +  + :  +  +       'o' its herd
..............................................       '+' its segment
  .  . :  .  . :  .  . |  +  + :  o  * :  +  +
  .  . :  .  . :  .  . |  +  + :  o  o :  +  +       (lower half of the array)

root frame      global (9, 6)
segment level   piece (1, 1) -> worker (0, 1); segment-local (3, 2)
herd level      piece (1, 1) -> worker (2, 1); herd-local (1, 0)
path            ((0, 1), (2, 1))
flattened       piece (4, 3) -> worker (0, 1, 2, 1)
```

Five coordinate systems, never interchangeable even when the numbers agree:

| System | Example for `(9, 6)` | Where |
|---|---|---|
| Element coordinates of the tree's frame (root-global; a `subtree`'s piece) | `(9, 6)` | `primary_owner`, `held_regions`, `global_index` |
| Piece-local element coordinates | `(3, 2)` in its segment, `(1, 0)` in its herd | `local_index`, a child's frame |
| Piece coordinates of a level | segment `(1, 1)`, herd `(1, 1)` | `view.partition_of`, `children`, `overrides` |
| Worker coordinates of a level (a path) | `((0, 1), (2, 1))` | paths, `holders` |
| Flat coordinates (uniform trees) | piece `(4, 3)`, worker `(0, 1, 2, 1)` | `flatten()` |

- A leaf path concatenated is the flat worker coordinate, and `paths()` follows the flat grid's C order, so a linear worker id is mixed radix in C order (`11` here). The design record's x-fast ids are `linearize(coord, shape, "F")` per level (`6 * 2 + 5 = 17`). State the order whenever a linear id is used; neither is an AIR or hardware convention.
- An interior path answers at its own level, whatever the levels below do. Replicated workers share one piece and one subtree. A worker with no piece holds `()`, and no path continues through it.
- The footprints tile the array because the decomposition does. That is not a check of exclusive ownership, capacity or placement legality (see the next section). A reserved row can be given to an explicit reserved worker (`tests/test_hierarchy.py`), as a representation only.

#### Reading a layout as a placement: spatial checks

A layout is a placement when its domain is physical resources (PEs) and its map's grid is logical workers. The same objects are also legal data layouts, where a replicated piece is a copy and two pieces on one worker are a stack. So spatial constraints are opt-in, chosen by the caller, and never change a layout:

```
generic layout validity        constructors, bind, validate()
        |
selected spatial constraints   placement_problems / check_placement
        |
target-specific legality       AIR limits (milestone 08; not checked)
```

```python
from distlayout import placement_problems, check_placement

view = bind(pe_array, Layout(cut, Map(Grid((2, 2, 2)), {0: 0, 1: 1}, replicate=[2]), level="segment"))
view.validate()                         # fine: a legal data layout, every piece has a copy
placement_problems(view)
# (PlacementProblem(rule='exclusive', path=(), level='segment',
#                   detail='4 of 4 pieces have several holders; piece (0, 0) is held by (0, 0, 0), (0, 0, 1)'),)
placement_problems(diagonal_stack, require_rectangular=False)   # () : the same layout, another constraint choice
check_placement(tree, require_occupied=True)                    # ValueError listing every problem
```

| Rule (`require_...` default) | Problem when | `path` names |
|---|---|---|
| `exclusive` (on) | a nonempty piece has several holders at some node, so some PE has two worker paths | the node: `()` the root, else the worker whose subtree it is |
| `rectangular` (on) | a worker's nonempty pieces do not form one box (stacking corner to corner); side-by-side stacking is fine | the worker; boxes in the root frame |
| `occupied` (off) | a worker holds no PE (idle, or only empty pieces) | the worker |

- Exclusivity reads each view's own holder relation, so it holds for every map form (`Map`, `OwnerMap`, `TableMap`, `BoundMap`, `Composed`); a replicated axis of extent 1 holds no copy and is fine. No PE is enumerated: each distinct node costs its workers plus its piece-to-worker holder associations (replicas included).
- A shared subtree (under replicated workers) is checked once and reported under the primary holder of its piece: a representative path, not every affected path.
- The defaults are the current exclusive, rectangular convention, not laws of spatial layouts. Holes stay outside the bound domain or on an explicit worker; there is no reservation semantics. Passing the checks is not AIR legality.
- Example: [`examples/spatial_legality.py`](examples/spatial_legality.py) draws each case. Tests: `tests/test_spatial_legality.py`.

#### Changing one decision

There is no transformation API: every decision is its own object, so a change builds a new layout around the unchanged objects, and a new `bind` / `bind_tree` gives its view. **Representation is independent; validity is not.** A replaced decision must still fit the others (piece counts, endpoint names, child sizes); when it does not, construction or binding raises, and nothing is adjusted to make it fit.

```python
moved   = replace(FABRIC, map=FLIP)                                   # one map
uneven  = replace(FABRIC, inner=replace(HERDS, cut=Decomposition(UnevenBlock(0, sizes=(1, 2, 3)), Block(1, 2))))
chain2  = replace(chain, map=chain.map.replace(0, P2))                # one step of a composed map
one     = replace(FABRIC, overrides={**(FABRIC.overrides or {}), (1, 0): replace(HERDS, map=HERD_ROT)})
deep    = replace(t, inner=replace(t.inner, inner=replace(t.inner.inner, map=M)))   # third level, every parent
refined = replace(SEGMENTS, inner=Layout(Decomposition(Block(0, 3)), Map(Grid(3), {0: 0})))
```

| Change | Form | Same objects (`is`) | Changes in meaning | Ids affected | Still required, checked at | Update by hand |
|---|---|---|---|---|---|---|
| decomposition | `replace(L, cut=D)` | map, level, inner, pieces; override children | regions; the map now places the new pieces; children rebound to new piece sizes | piece ids redefined; paths and flat ids follow | the map accepts the new piece count: construction (bound map, `Block` / `UnevenBlock` rules) or `bind`; children fit: `bind_tree`; override keys exist: `bind_tree` | override keys (a key keeps naming *that id*, now perhaps another region); a map whose count changed |
| map | `replace(L, map=M)` | cut, level, inner, pieces; override children | which worker holds each piece; children move with their piece | worker coordinates, paths, flat worker coordinates and linear ids; piece ids and regions unchanged | endpoint names R1–R5: construction; piece count: `bind`; a stacking map under children: `bind_tree` (refused) | nothing: overrides follow pieces |
| one step of a composed map | `replace(L, map=L.map.replace(i, P))` | the other parts | that step | as for a map | adjacent endpoints, replication only in the last part: construction; table length: `bind` | — |
| one level, every parent | nested `replace` down to the level | every other level's cut and map | that level only; other levels' regions unchanged | that level's coordinates in every path | as above, at that level | — |
| one parent's child | `replace(L, overrides={**(L.overrides or {}), piece: child})` | `inner`, the other children | that piece's subtree | that subtree's paths | the key is a piece, the child fits it: `bind_tree` | — |
| permute pieces | `compose(P, M)`: piece → P → M → worker | `M`, the cut | assignment | worker coordinates | `M` accepts `P`'s grid: construction; `P` accepts the pieces: construction if `P` is bound (`.on`), otherwise `bind` | — |
| permute workers | `compose(M, Q)`: piece → M → Q → worker | `M`, the cut | assignment | worker coordinates | `Q` accepts `M`'s grid: construction | — |
| refine, levels kept | `replace(L, inner=Layout(Decomposition(Block(a, k)), Map(Grid(k), {0: 0})))` with `L` a leaf | `L`'s cut and map | one more level (on a non-leaf `L` the same call replaces the default child, overrides untouched; it never inserts a level) | adds one path step | the child fits every piece, the parent does not stack pieces: `bind_tree` | — |
| refine, flat | `refine(view, a, k)` / `nest(view, cut, map)` (unchanged) | the source | a new flat view | flat worker coordinates | `nest`: same piece count everywhere; inner map has no named source (H9) | — |

- **Permutations are compositions.** `compose(P, M)` is M∘P (permute pieces, then map) and `compose(M, Q)` is Q∘M (map, then permute workers); neither touches the cut. They are different decisions and give the same assignment exactly when M∘P = Q∘M. With the same permutation as P and Q that holds when it commutes with `M`: always for the identity `M`, also for some other maps (a transpose commutes with flipping both axes), not for flipping one axis (the example's FLIP and TRANSPOSE). A permutation is bijective over its declared domain (`P.on(Domain(shape)).is_bijective()`); a remapping that sends two pieces to one worker is a valid layout but not a permutation.
- **Overrides are keyed by piece id.** A remap keeps each piece's region and moves its worker, and the override goes with the piece. A recut keeps the key and redefines what it names: with `Block(0, 2)` on 12 elements piece `(1,)` is `[6:12)`, with `UnevenBlock(0, sizes=(4, 8))` it is `[4:12)`, and the same override applies there. Nothing migrates keys.
- **Tree refinement and flat refinement agree** (owners, holders, regions and local coordinates, the path concatenated into the flat worker coordinate) for the layouts that both forms accept: the decomposition and map endpoints are compatible and the layout binds; the refinement is valid in every parent piece (it binds in each piece, and for `refine` the same piece count everywhere); no parent worker holds several pieces; no overrides; and, for a direct `nest`, no named-source inner map. Tested on random layouts with replicated parents and on named parent endpoints. This is not a general equivalence: a stacked parent refines only flat (`refine`), a tree with overrides has no flat form (`flatten` refuses), and `nest` refuses a named-source inner map (H9).
- **The original is untouched.** `replace` builds a new `Layout`; old layouts and their bound views keep answering as before. A `Layout` owns its `overrides` container: it copies the dict when built, so neither the caller's dict nor a `replace` copy aliases it. The child `Layout` objects in it are shared, the dict itself stays mutable (writing into `layout.overrides` is not supported, but not prevented), and the other constituents are not copied: full immutability is neither enforced nor claimed.
- `dataclasses.replace` works on every layout value. Name the stored field: `replace(d, rules=(...))` on a `Decomposition`, `sizes_=` on an `UnevenBlock` built from sizes, `exprs_=` on an `OwnerMap`. A composed map uses `Composed.replace(i, part)`.
- No coarsen, translate or reshape; no automatic rewriting of dependent layouts. Example: [`examples/transformations.py`](examples/transformations.py). Tests: `tests/test_transformations.py`.

#### What a computation needs: data, compute and output views together

Data ownership, compute assignment and output ownership are three ordinary bound views on one logical worker domain; placement is a fourth (physical domain → logical workers). Nothing groups them. Their requirements are existing plans (`DistributedView.plan`); milestone 07 adds the functions that ask for them and check what they assume:

```python
data, compute, output = bind(A, DATA), bind(iterations, COMPUTE), bind(B, OUTPUT)
shared_workers(data, compute, output, place)        # the common worker domain, or ValueError
reads  = access_plans(data, compute, [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)])
reads[w][k][m]      # data.plan(w, request): compute box compute.held_regions(w)[k], offset m, clipped; None if outside
writes = output_plans(output, compute)
writes[o][k]        # compute.plan(o, output.owned_regions(o)[k]): local = o computed it, else src_pe did
```

- **Compatibility is not locality.** `shared_workers` checks only that every view's map names one worker domain (its destination; a plain map's is the anonymous `Domain(grid.shape)`): the endpoint rules applied both ways, so equal shapes and both anonymous or both named alike; a named and an anonymous domain are refused ("name the worker domain of every view, or of none"). This strict symmetric rule is for comparing peer layouts only; the directional endpoint rules R1–R5 used by `compose`, `.on` and `bind` are unchanged. `access_plans` and `output_plans` check it themselves. A remote part of a plan is a requirement, never an error. Logical locality (held by the executing worker of the given flat views) does not establish physical memory accessibility, transfer legality or cost.
- **Reads** are `i + offset` for constant offsets, on equal iteration and data shapes. `offsets=None` means one identity offset; an empty offset sequence is not supported (`ValueError`). The result keeps each plan's compute box and offset by position: `reads[w][k][m]` belongs to `compute.held_regions(w)[k]` and `offsets[m]`. `boundary="clip"` decides the requested regions only: a position outside the domain requests nothing and is not a reference. It does not decide boundary values; the value the program uses there (zero padding in the stencil) is the program's. A replica of the data reads its own copy; a remote part comes from the primary owner, as `plan` always does.
- **Outputs** are written at the iteration's own index (identity correspondence), and only unreplicated outputs are supported. `output_plans` asks the compute view, so `MaterializationPlan` and `src_pe` keep their meaning: `src_pe` is the worker that computed the values.
- **Counts** for the 8x4 five-point stencil with 2x2 blocks and owner computes: 160 access positions (32 iterations × 5 offsets), 136 in-domain references, 24 clipped positions; 96 local and 40 remote references; 40 unique remote elements; 20 (owner, reader) pairs. Computing on the next worker instead: 12 local, 124 remote, 60 unique, 22 pairs. Unique elements and pairs are counted from the plans (the example enumerates); for 1-D index spaces `inspect` gives the same numbers. Remote references, unique remote elements and (owner, reader) pairs are logical requirements, not runtime transfer or message counts, which are not determined.
- **Independent replacement.** A new placement gives identical plans (only footprints, `place.held_regions(w)`, change). A new data, compute or output layout changes only the requirements that depend on it; nothing else is rewritten, and a layout on another worker domain is refused, not redistributed.
- **Refused:** `TreeView` inputs: direct hierarchical compatibility checks and hierarchical planning are not supported (flatten a uniform tree explicitly with `tree.flatten()`; its worker coordinate is the concatenated path, and flattening currently loses named endpoint identities, so the result compares as anonymous); computation held by several workers (a replicated axis of extent > 1; open decision O24); replicated outputs; boundaries other than `"clip"`; offsets of another rank; iteration shape ≠ data shape. Not provided: affine accesses, planning across a tree, per-level memory accessibility, choosing a replica as source, routing, redistribution.
- `plan` refuses a request whose rank differs from the tensor's (it used to return wrong transfers). **Known bugs, not fixed:** `Box.contains_box`, `Box.intersect`, `Box.shift` (a too-long delta) and `DistributedView.source_region` silently truncate mismatched ranks; the access functions check offset lengths themselves.
- Example: [`examples/access.py`](examples/access.py). Tests: `tests/test_access.py`.

#### How it compares

Hierarchical data partitioning in other systems, from [`docs/NESTED_LAYOUTS.md`](docs/NESTED_LAYOUTS.md) (the sources are listed there; entries are our reading, so treat them as approximate).

| System | Tree of levels | Levels tied to memory | Different inner layout per piece | Uneven outer pieces | Static capacity check | Owner | Local index | Inverse / gather | Generates code for |
|---|---|---|---|---|---|---|---|---|---|
| **distlayout** | ✅ | ⚠️ level names, read by `fit` | ✅ `overrides` | ✅ | ✅ no halos yet | ✅ | ✅ | ✅ | ⚠️ AIR for uniform trees |
| Sequoia | ✅ | ✅ | ❌ | ✅ | ❌ | ⚠️ implicit | ⚠️ implicit | ❌ | Cell, cluster |
| Legion | ✅ | ❌ | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | Realm tasks |
| Chapel | ⚠️ two deep | ✅ | ❌ | ⚠️ | ❌ | ✅ | ✅ | ❌ | CPU, GPU |
| DISTAL | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ | ⚠️ | Legion |
| HTA | ✅ | ✅ | ✅ MATLAB form only | ✅ | ❌ | ✅ | ✅ | ⚠️ | MATLAB, C++ MPI |
| CuTe | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | CUDA |
| LEGO | ⚠️ | ❌ | ⚠️ opaque function | ✅ | ❌ | ✅ | ✅ | ✅ | C, CUDA |
| Fireiron | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | CUDA |
| Exo | ❌ | ✅ | — | — | ❌ | — | — | — | C for accelerators |
| Triton | ⚠️ | ✅ | ❌ | ⚠️ | ⚠️ at launch | ✅ | ✅ | ✅ | PTX |
| Shardy / GSPMD | ❌ flat | ❌ | ❌ | ⚠️ padding | ❌ | ✅ | ✅ | ❌ | XLA |
| Timeloop / CoSA | ✅ | ✅ | ❌ | ❌ | ✅ in a search | — | — | — | cost model only |
| MLIR-AIR | ✅ launch / segment / herd | ✅ | ⚠️ one segment per class | ⚠️ | ⚠️ | — | — | — | AIE |

✅ = yes, ❌ = no, ⚠️ = partly, — = doesn't apply.

- **Legion** and **HTA** are the only ones that let sibling pieces be split differently, and neither has a layout algebra with an inverse. The algebras (**CuTe**, **LEGO**, **Shardy**) are uniform. `overrides` is how distlayout has both: a uniform default, and exceptions you can see and count.
- **Sequoia** is the model for levels tied to memories, and **Timeloop / CoSA** for the capacity check. None of the programming models checks that a piece fits its level; `fit` does.
- Where distlayout is behind: trees have no AIR emission yet, and `fit` ignores halos.

### Uneven layouts and halos to AIR

`air.api` transfers need static sizes, so PEs whose regions differ in size get one branch each. PEs whose regions have the same size form a **size class**, and within a class the offset is affine. Examples:
- uneven 99 over 4: PEs 0–2 vs PE 3;
- halo: first / interior / last PE.

```python
with air.herd(air_backend.herd_space(view)) as h:
    @h.body
    def _(tx):
        a = air.alloc(list(air_backend.region_shape(view, halo=1)), f32, scope=h.private())
        air_backend.halo_load(view, a, (tx,), halo=1, src=l2_in)      # own block + 1 cell per side
        ...                                                          # stencil on a
        air_backend.store_owned(view, a, (tx,), halo=1, dst=l2_out)   # writes the owned cells only
```

For block 48 over 4 with halo 1, this emits three `scf.if` branches:
- **first PE:** zero the tile, load `l2[0:13]` into `a[1:14]`;
- **interior PEs:** load `l2[tx*12 - 1 : tx*12 + 13]`;
- **last PE:** zero the tile, load `l2[35:48]` into `a[0:13]`.

Halo cells are read from the shared L2 buffer, the segment-wide view of the tensor, not exchanged PE to PE. Boundary options:
- `boundary="zero"` (default): the core zero-fills edge tiles.
- `"pad"`: the memtile DMA does the zero-fill; needs an `air.api` with DMA padding, which the Oct-2026 wheel lacks.
- `"clip"`: edge tiles are smaller, with no ghost cells outside the tensor.

`load_local` / `store_local` use the same classes for uneven layouts automatically.

### Owner maps to AIR

The herd body runs *on* a PE, so the backend inverts the owner map: "I am PE `tx`; my s-th piece is `t(tx, s)`". `distlayout.backends.schedule.solve` does this in closed form for:
- bare coordinates;
- `floordiv`/`mod` pairs (refine);
- `(linear) mod P` where some coefficient is invertible mod P (modular inverse).

When pieces don't divide evenly over PEs, every PE runs the same number of trips, which AIR requires, and the surplus trip is skipped by `air.ops.branch(t < n)`.

Each schedule is checked by enumeration against the layout before anything is emitted.

```python
with air.herd(air_backend.herd_space(view)) as h:
    @h.body
    def _(tx):
        a = air.alloc(tile, f32, scope=h.private())           # one tile, reused
        def per_piece(slot, key):                             # key: this piece's window of l2
            air.ops.load(a, l2_in[key]); ...; air.ops.store(a, l2_out[key])
        air_backend.for_each_piece(view, (tx,), per_piece)    # air.sequential loops over my pieces
```

For block-cyclic 256/16 over 4 PEs this emits `scf.for` with `affine_map<()[s0, s1] -> ((s0 mod 4) * 16 + s1 * 64)>`. `air_backend.copy_kernel(view)` builds a complete L3 → L2 → layout → L2 → L3 kernel for any emittable layout; running it must return its input.

## Irregular partitions (category 3)

The usual decomposition, as in PETSc, Tpetra, Zoltan and PARTI/CHAOS, keeps three things apart:
- the **partition**: an owner array over an index space;
- the **sparsity**: a CSR pattern, where a graph is its adjacency matrix;
- the **communication**: derived from the two by an inspector.

```python
from distlayout import bind, owner_array, grid_graph, bfs_partition, inspect, renumber

pattern = grid_graph(8, 8, perm)            # 5-point stencil on a mesh (perm: a scrambled numbering)
owner = bfs_partition(pattern, 4)           # or METIS / Scotch / your own owner[i]
rows = bind(y, *owner_array(owner))         # pieces = runs of equal owner, TableMap: run -> PE
sched = inspect(rows, pattern)              # x laid out like the rows (or pass x=)
sched[(2,)].ghosts, sched[(2,)].imports     # IndexSet{...}, {src PE: IndexSet{...}}
sched[(2,)].local_csr(pattern)              # columns renumbered: owned first, then ghosts
perm2, owner2 = renumber(owner)             # contiguous ids per PE: the table becomes a placement
```

Behaviour:
- `owner_array` reuses the existing pieces: an `UnevenBlock` of runs plus a `TableMap`. So views, `plan`, local numbering and `validate` all work unchanged.
- Ghost owners are found per run, not per id.

On a scrambled 8×8 mesh over 4 PEs:

| Partition | Cut edges | Ghost volume |
|---|---|---|
| Blocks of ids | 166 | 123 |
| BFS graph growing | 56 | 41 |

With rows and x partitioned alike, each PE stores 16 owned + 8 to 12 ghost x entries instead of all 64. That's de-replication.

**Executor.** `y = gather(rows, spmv(sched, pattern, values, scatter(x_view, x)))` computes `A @ x` the distributed way:
1. ghosts travel only along the export lists;
2. each PE multiplies with its local CSR.

The tests check the result against a dense product for block, random, BFS, renumbered and replicated layouts.

**AIR.** `ghost_load(sched, x_local, coords, l2_x)` fills each PE's local x (owned, then ghosts, in local-CSR order) from the L2 copy:
- one `air.ops.branch` per PE, since every PE's list differs;
- one static DMA per contiguous run of ids.

`ghost_gather_kernel(sched, n)` is a complete, checkable kernel: `Y[p] == x[local_ids(p)]`. On the scrambled mesh, renumbering cuts the gather from 84 DMAs to 39, with each PE's owned part becoming one 16-element DMA. The rest are single-element ghost runs, the real cost of irregular data on a DMA machine.

### PartTensor-style rectangle partitions

A sparse matrix cut into disjoint, non-uniform rectangles, one per PE, is `Decomposition(UnevenBlock(0, sizes=...), UnevenBlock(1, sizes=...))` with a `Map`.

`rectangle_fetch(view, pattern)` gives, for each PE:
- how many nonzeros of its row band are local;
- which foreign rectangle slices it must fetch, one `(owner, Box, nnz)` per owner.

That's the decision a PartTensor `get_slice` makes. It's checked against brute force on random rectangle layouts. The explorer preset *PartTensor-style rectangles* shows a 10 × 7 example. AIR emission of these slices is not implemented: the layout is uneven in 2-D.

## Visualize

```bash
python3 examples/gallery.py          # writes docs/explorer.html, open it in a browser
```

`docs/explorer.html` is generated, and rebuilding it needs MLIR-AIR (without it, give another output path). The page has three tabs; the **Spatial layout (AIR)** and **Data · compute · placement** tabs show [experiments](docs/unified_layout/README.md), not library features. The rest of this section describes the Data layout tab.

`docs/explorer.html` is one self-contained page with no network or dependencies:

- **Presets:** Block, Block + replicate, Uneven, Replicate, 2-D block, Transposed mapping, 2-D halo, Cyclic, Block-cyclic, Skew, Tile split, Rank split k=1 / k=4, Refine 1-D, Irregular: block of ids / BFS partition / renumbered (with a ④ graph view of the mesh), PartTensor-style rectangles, a **4. Nested** group (`nest` and layout trees, one tree that is too big for L1), eltwise_add.
- **Builder,** in the library's two steps. *① Decomposition layout*: per tensor axis whole / block / uneven, with a piece count; uneven axes also take explicit **sizes** (`3, 7`) or a **balanced / tail** policy. *③ Mapping layout*: per grid axis an owner expression such as `t0`, `t0 mod 4` or `(t0 + t1) mod 4` (blank = replicated). Also halo radius, bytes per element and PE memory, with errors explained inline (e.g. "sizes 3, 6 sum to 9, axis has 10").
- **Picture, in three steps:** *① Decomposition layout*: an outline of the tensor drawn on the tensor's own grid, so its cuts line up with the tensor and can be laid on it mentally. *② Tensor*: the same cuts over the elements, colored by owner PE; hover an element for its formula. *③ Mapping layout*: each PE card names the piece(s) it got, with a memory-fit bar and red arrows for halo or ghost imports. Code tabs (Python, `#dist.layout`, `air.api`, MLIR) sit in a full-width panel below.
- **Code tabs:** Python spec · `#dist.layout` · `air.api` herd body · MLIR (the real module, when rendered with MLIR-AIR installed).
- **Trees:** the left panel picks the inner layout for each outer piece, and ④ draws the tree from tensor to leaf PEs. The status line reports `fit` per level.
- **Pin as A** to compare bytes/PE with the current layout. In *Rank split*, pin at 8 × 1, then set the grid to 8 × 4.
- **Export SVG** of the picture.

For your own views, use `distlayout.viz.render_html(view, halo=1, mlir=text)` or `render_explorer([(name, view, opts), ...])`. The page runs a JavaScript port of the v0 layout rules so the builder updates live. `tests/test_viz.py` checks in a headless browser that it agrees with the Python library on every preset.

### Your own layouts: `visualize`

```python
from distlayout.viz import visualize

visualize(view)                                              # one DistributedView or TreeView
visualize({"data": data, "compute": compute, "out": out},   # several independent views, by stable id
          relations=[{"id": "reads", "plans": access_plans(data, compute, offsets),
                      "at": "compute", "source": "data", "offsets": offsets},
                     {"id": "writes", "plans": output_plans(out, compute), "at": "out", "source": "compute"}],
          problems={"data": placement_problems(data)},
          diagnostics=[("out", error)],                     # exceptions or strings, shown as given
          labels={"data": "A"}, title="my layout", filename="layout.html")
```

`visualize` returns one self-contained HTML page (no server, network or AIR) and writes it to `filename` if given. Python resolves every fact with the library's own queries: the pieces and their regions, each piece's primary owner and all holders, tree paths with global regions, and plan entries as `access_plans` / `output_plans` return them (`src_pe`, `local`, compute box and offset indices, `None` for a request clipped to nothing). The page only looks these facts up, so a cut rule or map the explorer has never seen is drawn without changing it; `python3 examples/visualize.py` writes three examples.

- **Layers** have stable ids (the dict keys; one view is `"view"`) and free display labels; each can be hidden. Flat layers that `shared_workers` accepts together are linked: selecting a worker (click, or search `(1,0)` or a piece `P(1,0)`) highlights what it holds in every linked layer. A tree is not linked (not supported, which the page says, rather than incompatible).
- **Relations** name their endpoints: `at` is the layer whose workers request (`plan.pe`), `source` the layer the plans are made on (its holders are `src_pe`, its tensor holds the regions). Read and output plans are told apart by their structure. Arrows (holder to requesting worker, summed over remote parts) and the selected worker's request outlines are drawn on the source layer.
- **Text:** Python that rebuilds the layout is shown, marked runnable, only where the generator is exact (global source, `Block` / `UnevenBlock` rules, a placement map); otherwise the view's description and `#dist.layout` text.
- **Large layouts:** documents are region based, so the tensor's extent does not matter; cost grows with pieces, workers and plan entries. The picture shows at most 48 × 64 sampled elements (labelled), above 4,096 pieces or workers the worker cards are collapsed (labelled), and a tree with more than 256 leaf worker paths shows a labelled summary (pieces per level) instead of its tree panel. Sampling and collapsing never drop a fact from the document.
- **Renderer limits,** reported as diagnostics instead of a drawing: tensors of rank above 2, and a replicated piece with a subtree. Interior (non-leaf) tree paths are not selectable, and request outlines are drawn on rank-2 tensors only. Invalid layer ids, relation endpoints, plans or metadata raise `ValueError` / `TypeError`. User text is embedded so it cannot end the page's script.

The document format is `distlayout.viz/1` (`distlayout/viz_facts.py`); it is internal for now (no JSON import or export API). `tests/test_visualize.py` checks, in a headless browser, that every drawn owner, holder, worker card, plan line and message equals the library's answer, for layouts defined only in the test.

**Scaling (measured, no guarantee):** about 100 bytes per piece (a 50,000-piece layer is about 4.8 MB); repaint stays bounded by the sampled picture and collapsed cards. Building the plans themselves is the slow part: `access_plans` grows roughly with workers² (about 7.5 s at 256 workers with five offsets).

## Tests

**Combination suite** (`tests/test_combinations.py`, with the generator and oracles in `tests/combos.py`). Seeded random layouts are checked against brute-force enumeration through every layer. The layouts vary:
- 1-D / 2-D tensors;
- whole, block and uneven cuts (balanced, tail, explicit sizes);
- placement, owner-map, table and replicate mappings;
- replication, `refine` once or twice, and `nest`.

The checks:
- core invariants;
- plans for random requests;
- the generated-Python round trip;
- owner-map inversion;
- piece loops and size-class windows with random halos and every boundary mode;
- the explorer's JavaScript port;
- real `air.api` builds.

Metamorphic tests check that two spellings of one layout own the same elements: refine twice vs once, any 1-D layout as an owner array, the cyclic family, transposed placements. Irregular tests cross 6 row layouts × 6 x layouts on random sparse patterns, checking the inspector against brute force, SpMV against the dense product, and the AIR gather by replay. The suite has about 1,950 cases and runs in about 20 s; without AIR and a browser, about 300 of them skip. Commands for every test category are in [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).

### Unit tests

```bash
python3 -m pytest -q
```

- **Core tests** need no dependencies.
- **AIR-adapter tests** build herd coordinates with upstream's real `IndexExpr` (`python/air/api/_index.py`, plain Python). They look for a checkout in `$MLIR_AIR_SRC` or `~/xilinx/mlir-air`.
- **`tests/test_air_real.py`** runs against real MLIR-AIR and is skipped when it isn't installed. It checks:
  - `examples/eltwise_add_with_l2_dist.py` builds an MLIR module **byte-identical** to upstream's handwritten `eltwise_add_with_l2`, at three sizes.
  - Replication and a 2-D block layout build valid modules.

The prebuilt wheel works with no compiler build:

```bash
pip install --no-deps mlir_air-0.0.1.2026100604+94f274f-cp313-cp313-linux_x86_64.whl numpy ml_dtypes filelock==3.13.1
```

(from `https://github.com/Xilinx/mlir-air/releases/download/latest-air-wheels/`; the `[aie]` extra, i.e. mlir_aie and llvm-aie, is only needed to compile for the NPU.)

## Status and limits

Checked against real `air.api` up to the emitted MLIR, but not yet compiled or run on an NPU. That needs the `[aie]` extra and hardware/XRT. See [`docs/FEATURES.md`](docs/FEATURES.md) for what comes next.
