# E2 · An irregular mesh

!!! info "Needs"
    Chapters [3](../03_maps/index.md) (maps, `TableMap`) and [5](../05_plan/index.md) (what has to move). No AIR.

!!! abstract "In this chapter you will"
    - treat the 12×8 plate as a **graph** of 96 nodes and the stencil as a sparse matrix;
    - describe any partition of the nodes with an **owner array**, and compare four of them, chapter 4's blocks included;
    - let the **inspector** derive each worker's ghosts, imports, exports and local matrix;
    - run the stencil the distributed way and check it against the plate computed directly.

## The idea

Until now every piece was a rectangle. That is what makes the earlier chapters cheap: a box has four numbers, and a plan is a few box intersections. Many real meshes have no rectangles at all: triangles around a wing, cells of a river network. Their partitions come from a graph partitioner such as METIS, and look like the coloured regions in the figure below.

**The trick is to forget the rectangle.** Number the 96 nodes of the plate, `grid_graph(12, 8)` numbers node `(i, j)` as `i·8 + j`, the C order of chapter 1, so `(5, 2)` is node 42. The stencil becomes a sparse matrix `S`, one row per node, with a 1 for the node and for each neighbour inside the plate:

```text
row 42 of S:  columns 34, 41, 42, 43, 50
              = (4, 2), (5, 1), (5, 2), (5, 3), (6, 2)      one step along axis 0 is ±8, along axis 1 ±1
```

Then `B = S @ A`: the zero boundary is simply the missing entries of the edge rows. The library keeps three things apart, as PETSc, Zoltan and the inspector–executor tradition do:

| Thing | Object | Says |
|---|---|---|
| partition | an **owner array**, `owner[n]` = linear worker id of node `n` | who owns each node |
| sparsity | a `CSRPattern` | which nodes each row touches |
| communication | `inspect(rows, pattern)` | derived from the two: ghosts, imports, exports per worker |

`owner_array(owner, grid=Grid((4, 2)))` turns the owner array into the pieces you already know: an `UnevenBlock` whose pieces are **runs of equal owner** along the ids, and a `TableMap` from run to worker. So `bind`, `plan`, `validate` and local numbering work unchanged. A worker's **ghosts** are the nodes its rows touch but it does not own: chapter 5's halo, computed per node instead of per box.

### Four partitions

Chapter 4's blocks are one owner array among many: worker `(i // 3, j // 4)`, linear id `(i // 3)·2 + j // 4`. The library adds three partitioners, all balanced to 12 nodes per worker:

| Partition | Idea | Pieces (runs) | Ghosts | Messages | Ghosts of worker `10` |
|---|---|---|---|---|---|
| chapter 4 blocks | the structured layout | 24 | 72 | 20 | 11 |
| `block_partition` | consecutive ids: strips of one and a half rows | 8 | 112 | 14 | 16 |
| `random_partition` | ignores the graph | 87 | 266 | 56 | 35 |
| `bfs_partition` | grows each part breadth-first through the graph | 32 | 68 | 26 | 12 |

(Messages are (sender, receiver) worker pairs; the numbers are from the output below.)

What this shows:

- **A partition that ignores the graph is expensive.** The random one needs 266 ghost values, almost three times the 96 nodes, and its 56 messages mean every worker imports from all seven others.
- **Contiguous ids are not compact regions.** `block_partition` gives each worker one run, so its table is a plain placement, but strips of a row and a half have long borders: 112 ghosts.
- **Graph growing rivals the rectangles.** BFS needs 68 ghosts against the blocks' 72, but more messages (26 against 20) and a less even load: one worker needs 13. On a mesh without rectangles it is the only one of the four that still works well.
- **The blocks agree with the earlier chapters.** For the blocks, worker `10` needs 11 ghosts from `00`, `11` and `20`, the same three sources and 11 remote references that chapter 10 found with offsets, and the whole plate needs 72 ghost values, the 72 remote reads of chapter 10's owner-computes baseline.

## The code

The graph, and the four owner arrays:

```python
--8<-- "e2_irregular/run.py:graph"
```

```python
--8<-- "e2_irregular/run.py:partitions"
```

Each owner array is bound and inspected; the table is printed from the schedules:

```python
--8<-- "e2_irregular/run.py:compare"
```

One worker's schedule in detail:

```python
--8<-- "e2_irregular/run.py:inspect"
```

The executor, checked against the plate computed with plain loops (`stencil_reference` in the full script):

```python
--8<-- "e2_irregular/run.py:spmv"
```

```python
--8<-- "e2_irregular/run.py:renumber"
```

| Line | Meaning |
|---|---|
| `bind(DataSource(None, (96,)), *owner_array(owner, grid=WORKERS))` | A 1-D view over the node ids; `TableMap` sends each run to a worker of `Grid((4, 2))`. |
| `inspect(rows, pattern)` | Per worker: rows, owned ids, ghosts, imports by source, exports by destination. |
| `plan.local_csr(pattern)` | The worker's rows with columns renumbered: owned ids first, then ghosts. |
| `scatter(rows, a)` | Each worker's local copy of its own entries of `A`. |
| `exchange(sched, x_local)` | Ghost values, sent along the **export** lists, each sender reading only its own local array. |
| `spmv(sched, pattern, ones, x_local)` | Exchange, then a purely local multiply per worker. |
| `gather(rows, ...)` | The global vector back from the owners. |
| `renumber(owner)` | A permutation making each worker's ids contiguous. |

## Run it

```bash
python3 tutorial/e2_irregular/run.py
```

=== "Output"

    ```text
    --8<-- "e2_irregular/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "e2_irregular/run.py"
    ```

### Reading worker 10's schedule

Worker `10` owns `[3:6, 0:4)`, the ids `24–27`, `32–35` and `40–43`: three runs of four, one per row of its block. That is why chapter 4's blocks give 24 pieces as an owner array: a rectangle is 3 runs in this numbering.

Its 11 ghosts arrive from three workers: `16–19` (row 2, from `00`), `28, 36, 44` (column 4, from `11`) and `48–51` (row 6, from `20`). Its exports mirror its neighbours' imports. The local matrix has 12 rows and 23 columns, 12 owned then 11 ghosts, and node 42's row becomes `(6, 9, 10, 11, 21)`: node 50, a ghost, is local column 21.

The distributed `B` equals the directly computed plate for **all four** partitions, and each exchange delivers exactly as many values as there are ghosts. The partition changes the cost, never the result.

**Renumbering** permutes the ids so that each worker's nodes are consecutive. The BFS partition drops from 32 pieces to 8, one run per worker, while its 68 ghosts stay: the partition is the same, only the names changed. Contiguous runs are what a DMA engine wants, which is why the AIR ghost gather (`ghost_gather_kernel`) cares.

## The figure

Each node shows its owner; `g` marks the ghosts of worker `10`, coloured by the worker that owns them. Axis 0 runs top to bottom (12 rows), axis 1 left to right (8 columns).

<div class="grid-2" markdown>

![block_partition](block_partition.svg)

![bfs_partition](bfs_partition.svg)

</div>

On the left, consecutive ids are strips of a row and a half; worker `10`'s strip borders the strips above and below it along their whole length. On the right, BFS grows compact regions, so worker `10`'s ghosts form a short ring around its region. The random partition scatters every worker over the plate:

<div class="figure-svg" markdown>

![random_partition](random_partition.svg)

</div>

## What the library refuses

- **A `TableMap` on 2-D pieces.** Binding the plate's 3×4 blocks with a table instead of a `Map` raises `NotImplementedError` ("give pieces of one cut"): a table lists one worker per piece id of a single cut. That is why the graph view numbers the nodes along one axis first.
- **Inspecting the 2-D view.** `inspect` works on 1-D id spaces. Given the 12×8 plate view it compares the pattern's 96 rows with the view's first extent and refuses with `ValueError`.
- **An owner outside the grid.** Owner 9 on eight workers is an `IndexError`, not a ninth worker created on the fly.

## Pitfalls

- **Ghost counts are not messages.** BFS has fewer ghosts than the blocks, but more (sender, receiver) pairs. Which matters more depends on the machine.
- **Balance is by count.** All four partitions give every worker 12 nodes. A cost-aware partitioner (balancing work or bytes, not nodes) is not implemented.
- **Order matters for runs.** The same partition can be 32 pieces or 8 depending on the numbering; renumber before generating DMAs.
- **The structure is gone.** Once the plate is a graph, the library no longer knows that ghosts form boxes; it lists them by id. For a regular plate, the boxes of chapters 4 and 5 are cheaper to describe and to plan.

## Next

Back to the [start page](../index.md), or to [chapter 11](../11_final/index.md) for the whole structured example in one picture.

## References

- `README.md`, sections "6. Irregular partitions (category 3)" and "Irregular partitions (category 3)"
- `distlayout/irregular.py`: `grid_graph`, `owner_array`, `block_partition`, `random_partition`, `bfs_partition`, `renumber`, `inspect`, `scatter`, `exchange`, `spmv`, `gather`
- `tests/test_irregular.py`, `tests/test_air_ghosts.py`
