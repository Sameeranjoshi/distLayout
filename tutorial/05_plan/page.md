# 5 · What has to move

!!! abstract "In this chapter you will"
    - write a halo request as a `Box` and clip it to the plate;
    - ask a bound view for a `MaterializationPlan` and read its `Transfer`s;
    - see how `dst_offset` places each transfer in the local buffer;
    - see why a box is an honest but generous request, and what the library refuses.

## The idea

In chapter 4 worker `10` received the block `[3:6, 0:4)` of the plate: rows 3 to 5 and columns 0 to 3 (as in every picture of the tutorial, **axis 0 runs down and axis 1 across**, as the library's figures do). The five-point stencil updates an element from itself and its four neighbours. On the edge of the block some of those neighbours belong to other workers. Before the worker can compute, **those values have to be brought to it**.

The library does not guess what a computation reads. You state it as a **request**: a box, in plate coordinates, that you want available in the worker's local memory. `view.plan(worker, request)` answers with a **materialization plan**: the request cut at piece boundaries, one transfer per piece it touches, each saying where the data comes from and where it lands.

**The request.** A halo of radius 1 is the block grown by one on every side: `[2:7, -1:5)`. Column −1 does not exist, so the request is clipped to the plate: `[2:7, 0:5)`, which is `Box((2, 0), (5, 5))` (a `Box` takes an offset and a **size**). It holds 25 elements; the worker already owns the block inside it.

```text
             col 0   1   2   3 | 4  ...
   row 2       00  00  00  00 | 01          piece of worker 00 | piece of worker 01
   row 3       ##  ##  ##  ## | 11
   row 4       ##  ##  ##  ## | 11          ## = worker 10's own block
   row 5       ##  ##  ##  ## | 11
   row 6       20  20  20  20 | 21
```

**The plan.** The request overlaps six pieces, so the plan has six transfers:

| Field | Meaning |
|---|---|
| `region` | the part of the request inside one piece, in **plate** coordinates |
| `dst_offset` | where that part starts in the **local buffer**, whose shape is the request's shape, `(5, 5)` |
| `src_pe` | the piece's **primary owner**, or `None` when the requester already holds it |
| `local` | `True` when no data has to move |

`dst_offset` is simply `region.offset − request.offset`. The local block `[3:6, 0:4)` starts at plate row 3; the request starts at row 2; so it lands at buffer row 1: `dst_offset = (1, 0)`. The buffer is the request, laid out zero-based.

**Who sends.** A remote transfer always comes from the piece's primary owner, never from a replica. With replication (section 7 of the output) the worker may already hold more of the request, and the remaining transfers still name the primary owners, `00` and `20`, although `01` and `21` hold copies.

## The code

```python
--8<-- "05_plan/run.py:view"
```

```python
--8<-- "05_plan/run.py:request"
```

```python
--8<-- "05_plan/run.py:plan"
```

```python
--8<-- "05_plan/run.py:buffer"
```

| Line | Meaning |
|---|---|
| `Box.from_bounds(start, stop)` | the block grown by one; its start may be negative, it is only a box |
| `grown.intersect(Box.full(A.global_shape))` | clipping is your job: `plan` refuses a request outside the plate |
| `data.plan(me, request)` | split the request at piece boundaries; nothing is copied, this is a description |
| `plan.local`, `plan.remote` | the transfers that do and do not move data |
| `g[0] - request.offset[0]` | a plate coordinate turned into a buffer coordinate, the same arithmetic as `dst_offset` |

## Run it

```bash
python3 tutorial/05_plan/run.py
```

=== "Output"

    ```text
    --8<-- "05_plan/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "05_plan/run.py"
    ```

Section 3 is the plan: one local transfer and five remote ones, from `00`, `01`, `11`, `20` and `21`, corners included; 13 of the 25 elements arrive from other workers. Section 4 draws the buffer cell by cell from the transfers, so you can check every `dst_offset` by eye. Section 5 repeats the request for all eight workers: workers in the first and last rows of the grid have a plate edge on one more side, so they need 3 remote sources instead of 5.

## The figure

`visualize` draws plans as relations. It takes plans in the shape that `access_plans` returns (chapter 10), a tuple per compute box, so the script wraps the single plan as `{(1, 0): ((plan,),)}`; a bare plan is refused (section 9). Tick **arrows** and search for worker `(1,0)`: the request `[2:7, 0:5)` is outlined on the plate, the relation panel lists the six transfers with their `dst_offset`s, and the arrows point from the five sources to worker `10`.

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank}

## What the library refuses

- **A request outside the plate.** The unclipped halo `[2:7, -1:5)` is refused with `ValueError`. The library does not clip silently: whether column −1 should be zero, a copy of column 0 or an error is the computation's decision (the stencil here says zero), not the layout's.
- **A request of the wrong rank** is refused rather than read as a prefix of the coordinates.
- **A worker outside the grid**, `(4, 0)` on a 4×2 grid, raises `IndexError`.
- **A bare plan given to `visualize`** raises `TypeError`: the figure needs to know which worker and which box each plan belongs to.

## The box over-fetches

A box is easy to state and to copy, but it is a rectangle, and the five-point stencil's footprint is a plus sign. Section 8 of the output counts what the stencil really reads from the request: 23 of the 25 elements. The two that are never read are the corners `(2, 4)` and `(6, 4)`, and they are the whole contribution of workers `01` and `21`. **The stencil needs only three remote sources, `00`, `11` and `20`**, but the box asks five.

The library is not wrong here: it delivers exactly the box it was given. The over-fetch comes from the request. [Chapter 10](../10_access/index.md) builds the requests from the stencil's offsets instead, one shifted box per offset, and the corner transfers disappear.

## Pitfalls

- **`Box` takes a size.** `Box((2, 0), (5, 5))` is `[2:7, 0:5)`. Write `Box.from_bounds` when you think in corners.
- **`region` is global, `dst_offset` is local.** Copying `region` to `region.offset` in the local buffer writes outside it.
- **A plan is a description.** `plan` copies nothing and allocates nothing; a backend (chapter E1) turns transfers into loads.
- **No request means "what I hold".** `data.plan(me)` is all local; it is useful as a check, not as a halo.

## Next

[Chapter 6](../06_compose/index.md) goes back to the map, and builds it from several decisions that can be changed one at a time.

## References

- `README.md`, section "3. Binding: attach a layout to existing data" (`DistributedView` queries, `plan`)
- `distlayout/view.py`: `DistributedView.plan`, `MaterializationPlan`, `Transfer`
- `distlayout/viz.py`: `visualize` (relations)
- `tests/test_core.py`, `tests/test_access.py`
- `examples/demo.py`, `examples/visualize.py`
