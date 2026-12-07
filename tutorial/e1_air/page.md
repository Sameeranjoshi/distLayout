# E1 · Generating AIR

!!! info "Needs"
    Chapters [4](../04_bind/index.md) (bound views) and [5](../05_plan/index.md) (halo requests), and, for the live path, the MLIR-AIR Python package (`from air import api`). Without it, section 4 of the script prints **recorded output** of a live run and says so; sections 1 to 3 always run.

    **Nothing in this chapter was compiled for, or run on, an NPU.** The module is built as MLIR text and inspected; that is all.

!!! abstract "In this chapter you will"
    - see which facts the AIR backend reads from the plate's data layout: herd shape, windows, size classes;
    - watch an owner map be inverted into "I am worker `(tx, ty)`, my piece is …";
    - read the MLIR-AIR module that `copy_kernel(data, halo=1)` builds, and find chapter 5's halo box in its DMAs;
    - see what distlayout and `air.api` refuse.

## The idea

So far every answer was a Python value: a region, a plan, a count. A compiler needs the same answers as **code that runs on a worker**. MLIR-AIR describes a kernel in three memory levels: L3 (host memory), L2 (a shared on-chip buffer) and L1 (each core's own memory). A *herd* is a grid of cores that all run the same body, each knowing only its own coordinates `(tx, ty)`.

**The backend is a translator, not a new IR.** `distlayout.backends.air` emits the ordinary `air.api` calls a hand-written kernel would contain (`air.alloc`, `air.ops.load`, `air.ops.store`), with every window computed from the layout instead of typed by hand:

```mermaid
flowchart LR
    L3A["L3: A"] -- "one copy" --> L2["L2: A<br/>bound to the data layout"]
    L2 -- "halo_load:<br/>own block + 1 cell" --> L1["L1 tile per core<br/>5×6"]
    L1 -- "store_owned:<br/>own 3×4 block" --> L2b["L2: C"]
    L2b -- "one copy" --> L3C["L3: C"]
```

`copy_kernel(view, halo=1)` builds exactly this round trip. Running it would have to give `C == A`, which checks every window end to end. Here we only build it.

### Three facts the backend needs

1. **The herd shape.** One herd point per worker: `herd_space(data)` is `[range(0, 12, 3), range(0, 8, 4)]`, four points on axis 0 and two on axis 1, the upstream idiom where a coordinate counts tiles.
2. **Each worker's window.** Worker `10` owns `[3:6, 0:4)`. With a halo of radius 1 it loads `[2:7, 0:5)`, chapter 5's request box, clipped at the plate's edge. The L1 tile must hold the largest such window: `region_shape(data, halo=1)` is `(5, 6)`, a 3×4 block plus one cell per side.
3. **Static sizes.** A DMA in AIR has a size fixed at compile time. Workers on the plate's edge load smaller windows (4×5 instead of 5×5 on axis 0), so the backend groups workers into **size classes**: 3 on axis 0 (first, interior, last) and 2 on axis 1. That gives 6 branches, each with static sizes.

### Owner maps are inverted

A layout says "piece `t` goes to worker `owner(t)`". A herd body runs *on* a worker, so it needs the inverse: "I am worker `(tx, ty)`; my piece is `t(tx, ty)`". For the shifted compute layout of chapter 10, `solve` finds the closed form `((tx - 1) % 4, ty)`. Every schedule is checked by enumeration against the view before it is used, so a wrong inversion cannot be emitted.

## The code

The two views, without any AIR objects:

```python
--8<-- "e1_air/run.py:views"
```

What the backend reads from the data view (no AIR needed):

```python
--8<-- "e1_air/run.py:windows"
```

The inverted owner map:

```python
--8<-- "e1_air/run.py:solve"
```

The module, live or recorded (`build_section` calls `copy_kernel(...).build(target="npu2")` and picks out the lines below):

```python
--8<-- "e1_air/run.py:build"
```

| Line | Meaning |
|---|---|
| `DataSource(None, (12, 8))` | A stand-in for the L2 buffer. Inside a hand-written kernel you bind the real `air.alloc` instead (see `examples/eltwise_add_with_l2_dist.py`). |
| `air_backend.offsets(data, (1, 0))` | With plain integers the backend's formulas give numbers; with `air.api` index values they give one affine expression. |
| `size_classes(data, halo=1)` | Per axis, the runs of workers whose windows have one size. |
| `solve(compute)` | The owner map's inverse as a loop nest plus a recipe per piece coordinate. |
| `copy_kernel(data, halo=1)` | A complete L3 → L2 → L1 → L2 → L3 launch over the layout. |

## Run it

```bash
python3 tutorial/e1_air/run.py
# with the local MLIR-AIR build (see docs/DEVELOPMENT.md), on a machine where it loads:
MLIR_AIR_SRC=<mlir-air checkout> PYTHONPATH=$MLIR_AIR_SRC/build/python python3 tutorial/e1_air/run.py
```

=== "Output"

    ```text
    --8<-- "e1_air/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "e1_air/run.py"
    ```

=== "Recorded section 4"

    ```text
    --8<-- "e1_air/recorded_output.txt"
    ```

The recorded file was written by `python3 tutorial/e1_air/run.py --record` with MLIR-AIR present; its first line names the MLIR-AIR commit. Section 4 is checked by the same asserts in both paths, so the recorded text cannot drift from what the page says about it.

### Reading the module

**The herd is 2×2, not 4×2.** `air.api` chooses a physical herd shape for the target and strip-mines the logical grid onto it. On `npu2` our 4×2 workers become 2×2 cores (`in (%arg12=%c2, %arg13=%c2_2)`), and each core runs two workers in turn: the `scf.for` loop over 2, with the worker's axis-0 index `#map = s0 * 2 + s1` (core coordinate times 2 plus the loop index). With `cores=(4, 2)` the herd is 4×2 and the loop disappears. This is chapter 8's distinction again: **workers are logical, cores are physical.**

**The L1 tile** is `memref<5x6xf32, 2 : i32>`, memory space 2 being L1: the `(5, 6)` of `region_shape`.

**The six loads** are the six size classes. Each reads `dst[offsets] [sizes] [strides], src[offsets] [sizes] [strides]`. Take the third:

```text
%alloc_5[0, 1] [5, 5] [6, 1], %arg14[%8, 0] [5, 5] [8, 1]
```

It is the interior class on axis 0 and the first on axis 1. It copies a 5×5 window from L2 (`%arg14`, row stride 8) starting at `(%8, 0)`, where `%8` is `#map2 = s0 * 6 + s1 * 3 - 1`: the worker's axis-0 index times 3, minus the halo. For worker `10` that is `1 · 3 - 1 = 2`, so the window is `[2:7, 0:5)`, **exactly chapter 5's halo request**. It lands at `(0, 1)` in the tile, because the cells at axis-1 index −1, left of the plate, do not exist.

**The zero fills.** Before each load, cells outside the plate are zeroed on the core (`boundary="zero"`, the default). All 6 classes fill, because on axis 1 every tile touches the first or the last column of the plate.

**The six stores** write back only the owned 3×4 block, never the halo, so neighbouring workers never write the same cell.

**The owner map** of the compute view reaches the DMA offset as `(((s0 * 2 + s1 - 1) mod 4) * 3)`: worker index minus one, modulo 4, times the block height. That is `solve`'s inverse, in MLIR.

## The figure

The data view the backend reads, with the halo of radius 1 drawn as a relation (nine shifted copies of each block, so their union is each worker's halo box). Select worker `(1,0)` to see its window `[2:7, 0:5)`.

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank}

## What the library refuses

Two refusals come from distlayout, before any AIR is involved (section 3):

- **`offsets` on an owner map.** `offsets` and `slice_key` give *one* window per worker, which only a placement map (`Map`) guarantees. An owner map may give a worker several pieces, so the backend sends it through `for_each_piece` and the inverted schedule instead. It refuses by map type, even for this shifted map, where every worker happens to hold one piece.
- **An uneven owner map.** With `UnevenBlock(0, parts=5)` under an owner map, pieces differ in size inside one worker's loop, so there is no single region formula. Emitting it would need size-class branches inside the piece loop, which do not exist yet.

Two come from `air.api` itself (section 4):

- **A 3-D grid.** distlayout binds `Grid((4, 2, 2))` happily, but `air.api` herds are 1-D or 2-D.
- **`boundary="pad"`**, which would let the DMA zero-fill instead of the core: this `air.api` does not accept DMA padding yet.

## Pitfalls

- **Built is not run.** A module that builds has passed `air.api`'s checks. It has not been lowered to AIE, compiled, or executed.
- **Logical grid ≠ physical herd.** Do not read `(tx, ty)` in the module as a worker coordinate without the strip-mining loop: the worker is `(tx * 2 + s, ty)` here.
- **Halo cells come from L2, not from neighbours.** `halo_load` reads the shared L2 copy. There is no core-to-core exchange in this module.
- **Owner maps take another path.** Use `load_local` / `for_each_piece` for owner maps, `offsets` / `slice_key` only for placement maps.

## Next

[E2](../e2_irregular/index.md) drops the rectangles altogether and treats the plate as a graph.

## References

- `README.md`, sections "7. AIR backend and tools", "Uneven layouts and halos to AIR" and "Owner maps to AIR"
- `distlayout/backends/air.py`: `herd_space`, `offsets`, `region_shape`, `size_classes`, `halo_load`, `store_owned`, `copy_kernel`
- `distlayout/backends/schedule.py`: `solve`, `Schedule`
- `tests/test_air_backend.py`, `tests/test_air_regions.py`, `tests/test_air_schedule.py`, `tests/test_air_real.py`
- `examples/eltwise_add_with_l2_dist.py`
- `docs/DEVELOPMENT.md` (how to load MLIR-AIR)
