# 11 · The whole picture

!!! abstract "In this chapter you will"
    - rebuild every decision of the stencil in one script: plate, data, compute, output, placement and memory levels;
    - check that the four flat views name one worker domain, and ask what the stencil needs from them;
    - read one summary table that shows which decision changes which number;
    - see the whole example in one interactive figure, and what the library does **not** do yet.

## The idea

The first ten chapters each answered one question. This chapter puts the decisions side by side. The step is still

```text
B[i, j] = A[i, j] + A[i-1, j] + A[i+1, j] + A[i, j-1] + A[i, j+1]      (zero outside the plate)
```

on the 12×8 plate, with eight logical workers `Grid((4, 2))`. In every picture, **axis 0 runs top to bottom and axis 1 left to right**, as `visualize` draws it: the plate is 12 rows by 8 columns.

**Each decision is its own bound view.** Nothing in the library groups them into a "program". They meet only through the worker domain they all name, and the plans that relate them:

| Decision | Object | Chapter |
|---|---|---|
| the plate | `Domain((12, 8), name="A")`, and `B`, `iterations` alike | [1](../01_plate/index.md) |
| data: who holds `A` | `Decomposition(Block(0, 4), Block(1, 2))` (3×4 pieces), `Map(Grid((4, 2)), {0: 0, 1: 1})` | [2](../02_cuts/index.md), [3](../03_maps/index.md), [4](../04_bind/index.md) |
| compute: who runs each iteration | the same cut, `OwnerMap(Grid((4, 2)), {0: "(t0 + 1) mod 4", 1: "t1"})`: the next worker along axis 0 | [10](../10_access/index.md) |
| output: who owns `B` | `Decomposition(Block(0, 1), Block(1, 8))` (column strips: all 12 rows at one axis-1 index), `OwnerMap(Grid((4, 2)), {0: "t1 floordiv 2", 1: "t1 mod 2"})` | [10](../10_access/index.md) |
| placement: which PEs each worker uses | an 8×4 PE array, `Block(0, 4), Block(1, 2)`, `Map(Grid((4, 2)), {0: 0, 1: 1})`: 2×2 PEs per worker | [8](../08_placement/index.md) |
| what moves | `access_plans` with the five offsets, `output_plans` | [5](../05_plan/index.md), [10](../10_access/index.md) |
| memory levels | `Layout` level `"L2"` (`Block(0, 2), Block(1, 2)` on `Grid((2, 2))`) with inner level `"L1"` (`Block(0, 3), Block(1, 2)` on `Grid((3, 2))`), checked by `fit` | [7](../07_hierarchy/index.md) |

Chapters [6](../06_compose/index.md) and [9](../09_transform/index.md) are not rows of this table: they showed how to change one decision and keep the others (`compose`, `Composed.replace`, `dataclasses.replace`). The summary below does exactly that, one view per row.

```mermaid
flowchart LR
    A["data view<br/>A, blocks"] -- "access_plans<br/>(5 offsets)" --> C["compute view<br/>iterations, shifted"]
    C -- "output_plans" --> B["output view<br/>B, column strips"]
    P["placement view<br/>8×4 PEs"] -.-|"same workers (shared_workers)"| C
```

Follow worker `10` through all four views:

| View | Worker `10` |
|---|---|
| data | holds `A[3:6, 0:4)` |
| compute | runs iterations `[0:3, 0:4)`, the block of worker `00`'s data |
| output | owns `B[0:12, 2:3)`, one column strip |
| placement | sits on PEs `[2:4, 0:2)`, four of them |

So the element `(5, 2)` is held by `10`, computed by `20` and, as `B[5, 2]`, owned by `10` again. Each hop is a requirement the library can count.

These compute and output choices are **deliberately not the best ones**. They make every relation visible in the figure. The summary table below shows their cost against chapter 10's owner-computes baseline, and that is the point: the library does not choose layouts, it states what each choice implies.

## The code

The four views, each one line, each from its chapter:

```python
--8<-- "11_final/run.py:views"
```

One worker domain, and what the stencil needs:

```python
--8<-- "11_final/run.py:shared"
```

```python
--8<-- "11_final/run.py:plans"
```

The placement read as a placement, and the memory levels of the plate:

```python
--8<-- "11_final/run.py:placement"
```

```python
--8<-- "11_final/run.py:hierarchy"
```

The summary changes one view per row and asks the same questions again:

```python
--8<-- "11_final/run.py:summary"
```

| Line | Meaning |
|---|---|
| `bind(iterations, BLOCKS, OwnerMap(...))` | The compute assignment is a bound view of the iteration space, like any data layout. |
| `shared_workers(data, compute, output, place)` | All four maps send their pieces to one worker domain, `Domain((4, 2))`; otherwise `ValueError`. |
| `access_plans(data, compute, STENCIL)` | Per worker, per compute box, per offset: an ordinary `plan` on the data view. |
| `output_plans(output, compute)` | Per owner of `B`, per owned region: a `plan` on the compute view, so `src_pe` is who computed it. |
| `placement_problems(place, require_occupied=True)` | Exclusive, rectangular and occupied: `()` means none broken. |
| `tree.fit(capacity, element_bytes=4, depth=2)` | Per memory level, the fullest memory in bytes (f32, double-buffered), without halos. |

## Run it

```bash
python3 tutorial/11_final/run.py
```

=== "Output"

    ```text
    --8<-- "11_final/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "11_final/run.py"
    ```

### Reading the summary

| Row | What changed | What it does to the numbers |
|---|---|---|
| owner computes | nothing: compute and output like the data | 368 local and 72 remote reads, 0 remote writes |
| shifted compute | only the compute view | reads become 24 local and 416 remote; all 96 values of `B` are written by a worker that does not own them |
| + column-strip output | only the output view | reads unchanged; remote writes drop to 84: some workers' columns now cross their own compute blocks |
| PEs cut in 4 pieces | only the placement | reads and writes unchanged; 4 placement problems, since four workers get no PE |

Read along a row: **a decision changes only the numbers that depend on it.** The placement never changes a read or a write, because locality is logical: whether two workers sit on neighbouring PEs decides how far a remote read travels, not whether it is remote. In every row, 440 reads land inside the plate, out of 480 positions (every iteration times five offsets); the other 40 fall outside the edge and are clipped.

The memory hierarchy is a separate tree over the plate, not over the workers above. An L2 memory holds a 6×4 quarter of `A` (192 bytes in f32, double-buffered); an L1 memory a 2×2 piece of it (32 bytes). Both fit their capacities easily on this toy plate, and there are 24 leaf paths, such as `((1, 0), (2, 1))`, which holds `[10:12, 2:4)`.

## The figure

One page with all four flat views as layers, the reads and writes as relations, and the placement problems. The fifth layer is the rejected placement of the summary's last row, with its four problems listed. Select a worker (click it, or search `(1,0)`) to see it in every linked layer; tick a relation to draw its arrows.

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank}

The hierarchy of the plate is a tree, which `visualize` draws on its own page (trees are not linked to flat layers):

<iframe class="figure" src="hierarchy.html"></iframe>

[Open the hierarchy full size](hierarchy.html){target=_blank}

## What the library refuses

The last section of the output lists five refusals. Each one marks an edge of what is implemented:

- **`boundary="wrap"`**: a periodic plate is refused. `access_plans` clips shifted boxes at the edge; wrapping would need each box split into its wrapped parts.
- **Replicated computation**: a compute view whose pieces have several holders would run each iteration more than once. It is refused, not deduplicated.
- **A `TreeView` in `access_plans`**: plans are made on flat views. The L2/L1 tree can be flattened explicitly with `tree.flatten()`, but planning across levels is not implemented.
- **A compute view on `Grid((2, 2))`**: `shared_workers` refuses views on different worker domains. Nothing is redistributed to make them agree.
- **`check_placement` on the rejected placement**: four workers hold no PE. `placement_problems` returns the same problems as records; `check_placement` raises them as one `ValueError`.

## Pitfalls

- **Remote is not wrong.** 416 remote reads is a cost, not an error. The library reports requirements; choosing a layout is yours.
- **A legal placement is not a legal AIR program.** `placement_problems` checks the rules you select (exclusive, rectangular, occupied). Device limits are not checked.
- **`fit` counts one tensor, without halos.** Pass a smaller capacity to leave room for `B`, the halo and anything else.
- **Logical counts are not messages.** Remote reads count elements. How they become DMAs, messages or routes is not decided by any of these functions.

## Where this goes next

The story touched several things that [`docs/FEATURES.md`](https://github.com/Sameeranjoshi/distLayout/blob/main/docs/FEATURES.md) lists as **not implemented** (❌, or ⏸ on hold):

| Not yet in the library | Where the story met it |
|---|---|
| storage layout vs compute layout of one tensor, `plan_redistribution`, `redistribute` | data and compute differ here; the plans say what to read, but there is no object for moving `A` into the compute layout |
| periodic boundary, affine or transposed accesses | the `boundary="wrap"` refusal |
| replicated computation and outputs | the replicated compute refusal |
| pending-reduction state, all-reduce | a diffusion loop that stops on a residual would need a sum over all workers |
| planning requests across a tree; worker compatibility of trees | the `TreeView` refusal; the L2/L1 tree stands apart from the flat views |
| spatial size bounds per level, target placement limits | placement problems stop at the selected generic rules |
| AIR for layout trees; compiling to an NPU binary; running on hardware | extension [E1](../e1_air/index.md) generates module text only |

The repository also holds **experiments**, under [`docs/unified_layout/`](https://github.com/Sameeranjoshi/distLayout/blob/main/docs/unified_layout/EXPERIMENTS.md): a segment → herd spatial placement on AIR, independent data and placement mappings, three mappings over one worker grid, and a stencil communication study. They are **experimental**: built from library calls, with no stable API, and not imported by the library or by this tutorial. Their index says what each one demonstrated and what it did not.

## Next

Two extensions continue the story: [E1](../e1_air/index.md) turns the data layout into an MLIR-AIR module, and [E2](../e2_irregular/index.md) treats the same plate as an irregular graph.

## References

- `README.md`, sections "What a computation needs: data, compute and output views together", "Reading a layout as a placement: spatial checks", "Hierarchy and coordinates" and "Your own layouts: `visualize`"
- `distlayout/access.py`: `shared_workers`, `access_plans`, `output_plans`
- `distlayout/spatial.py`: `placement_problems`, `check_placement`; `distlayout/tree.py`: `bind_tree`, `TreeView.fit`
- `distlayout/viz.py`: `visualize`
- `tests/test_access.py`, `tests/test_spatial_legality.py`, `tests/test_tree.py`, `tests/test_visualize.py`
- `examples/access.py`, `examples/visualize.py`
