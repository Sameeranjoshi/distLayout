# 10 · Data, compute, output

!!! abstract "In this chapter you will"
    - describe where `A` lives, where each iteration runs and where `B` goes as **three separate bound views** on the same eight workers;
    - ask `access_plans` what the five-point stencil really reads, offset by offset, and compare it with chapter 5's halo box;
    - move the computation to other workers and watch the local and remote references change;
    - ask `output_plans` how results reach the owners of `B`, and see what is refused.

## The idea

Until now one layout answered every question: worker `10` holds `A[3:6, 0:4)`, so it computes `B[3:6, 0:4)` and keeps it. That is one choice among many. A program makes **three** decisions, and they need not agree:

| Role | Question | Bound view |
|---|---|---|
| data | who holds `A[i, j]`? | `bind(A, DATA)` |
| compute | who runs iteration `(i, j)`? | `bind(ITERATIONS, ...)`: the iteration space is a 12×8 domain like any other |
| output | who must own `B[i, j]` at the end? | `bind(B, ...)` |

Nothing groups them. Three small functions connect them through plans you already know from chapter 5:

```mermaid
flowchart LR
    D["data view<br/>A"] -- "access_plans:<br/>compute box + offset, planned on data" --> C["compute view<br/>iterations"]
    C -- "output_plans:<br/>owned region, planned on compute" --> O["output view<br/>B"]
```

`shared_workers(data, compute, output)` first checks that all three name the same worker domain, here `Domain((4, 2))`. That is **compatibility, not locality**: a remote read is a requirement to fulfil, never an error.

### What the stencil reads

Iteration `(i, j)` reads `A[(i, j) + offset]` for the five offsets of `STENCIL`. For each worker, each of its compute boxes and each offset, `access_plans` shifts the box, clips it to the plate, and asks the data view for an ordinary plan. With **owner computes** (the compute view is bound to the data layout), worker `10` runs `[3:6, 0:4)`:

```text
   a1 →    0  1  2  3  4  5  6  7
   a0=0    .  .  .  .  .  .  .  .        LL  read from itself
   a0=1    .  .  .  .  .  .  .  .        rr  read from another worker
   a0=2   rr rr rr rr xx  .  .  .        xx  in chapter 5's halo box, never read
   a0=3   LL LL LL LL rr  .  .  .
   a0=4   LL LL LL LL rr  .  .  .            axis 0 down, axis 1 across
   a0=5   LL LL LL LL rr  .  .  .
   a0=6   rr rr rr rr xx  .  .  .
   a0=7    .  .  .  .  .  .  .  .
```

It makes 46 local and 11 remote references, and its remote sources are only `00`, `11` and `20`. Chapter 5's halo request `[2:7, 0:5)` asked for 13 remote elements from five workers, `00, 01, 11, 20, 21`. The difference is the box's two corners, `(2, 4)` and `(6, 4)`: **a five-point stencil has no diagonal**, so the workers `01` and `21` it reached through the corners are not needed at all. A box is a convenient over-approximation; the offsets are the exact requirement.

The offsets `(-1, 0)` and `(0, -1)` at `i = 0` or `j = 0` fall outside the plate. With `boundary="clip"` those positions request nothing. The zero the program uses there is the program's boundary rule, not part of the plan. Over the whole plate: 480 access positions (96 iterations × 5 offsets), 40 clipped, 440 references.

### Moving the computation

Now let iteration `(i, j)` run on the **next** worker along axis 0, `OwnerMap(Grid((4, 2)), {0: "(t0 + 1) mod 4", 1: "t1"})` on the same cut. Only the compute view changes; data and output are untouched.

| Compute layout | Local references | Remote references |
|---|---|---|
| owner computes | 368 | 72 |
| shifted by one worker | 24 | 416 |

Worker `10` now runs `[0:3, 0:4)`, which it does not hold: 4 local and 49 remote references, from `00` and `01`. These are **logical** requirements. How they become messages, DMAs or routes is not decided here, and a placement (chapter 8) does not change them, only how far they travel.

### Where the results go

`output_plans(output, compute)` asks the **compute** view for each region an output worker owns, so a transfer's `src_pe` is the worker that computed those values. With `B` owned like the data and owner computes, 0 values have to move. Two other choices:

- `B` owned like the data, compute shifted: all 96 values are written remotely.
- `B` in **column strips**, `Decomposition(Block(0, 1), Block(1, 8))` with column `j` on worker `(j floordiv 2, j mod 2)`: worker `10` owns column `[0:12, 2:3)`, computed by `00`, itself, `20` and `30`. That gives 84 remote writes, with either compute layout.

## The code

```python
--8<-- "10_access/run.py:views"
```

```python
--8<-- "10_access/run.py:reads"
```

```python
--8<-- "10_access/run.py:halo"
```

```python
--8<-- "10_access/run.py:shifted"
```

```python
--8<-- "10_access/run.py:outputs"
```

| Line | Meaning |
|---|---|
| `compute = bind(ITERATIONS, DATA)` | Owner computes is not implicit: it is a compute view bound to the data's layout. |
| `reads[w][k][m]` | The plan for worker `w`, its `k`-th compute box, offset `STENCIL[m]`; `None` if the shifted box lies outside the plate. |
| `t.local` / `t.src_pe` | As in chapter 5: a part the worker holds, or the primary holder it comes from. |
| `output_plans(strips, compute)[(1, 0)][0]` | How worker `10` gets its first owned region of `B`, planned on the compute view. |
| `Block(0, 1), Block(1, 8)` | One piece along axis 0 and eight along axis 1: a whole column (all 12 rows) per piece. |

## Run it

```bash
python3 tutorial/10_access/run.py
```

=== "Output"

    ```text
    --8<-- "10_access/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "10_access/run.py"
    ```

## The figure

The data, compute and output views of the owner-computes baseline, with `B` in column strips, drawn together. The **Relations** box at the bottom lists the stencil reads and the writes of `B`; tick its *arrows* boxes to draw them, and click worker `(1, 0)` to see its requests outlined. Axis 0 runs down and axis 1 across, as in the printed picture.

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank} · [the same with the shifted compute layout](shifted.html){target=_blank}

## What the library refuses

```python
--8<-- "10_access/run.py:refusals"
```

- **`boundary="wrap"`** raises `NotImplementedError`. A periodic boundary would need each shifted box split into its wrapped parts; the library says so instead of clipping quietly.
- **A compute layout on `Grid((2, 2))`** raises `ValueError` from `shared_workers`: the worker domains differ. The library does not redistribute between four and eight workers; you would have to say how.
- **Replicated computation** (every band of three rows of iterations held by two workers) raises `NotImplementedError`: each iteration would run twice, and which result counts is an open decision. Replicated *data* is fine (a replica reads its own copy); a replicated *output* is refused the same way by `output_plans`.

## Pitfalls

- **Same worker domain is not same placement.** `shared_workers` checks names and shapes only. It says nothing about locality or cost.
- **Remote is not wrong.** A remote reference is a requirement. The shifted layout is valid; it is just expensive.
- **Clipped positions are not references.** They are counted as positions, not as reads, and the boundary value is yours to supply.
- **Counts are logical.** References and sources are not messages: merging, DMA and routing are not decided here.
- **Flat views only.** A `TreeView` is refused; flatten a uniform tree explicitly with `tree.flatten()` first.

## Next

[Chapter 11](../11_final/index.md) puts everything together: data, compute, output and the placement on PEs, in one picture with its relations and problems.

## References

- `README.md`, section "What a computation needs: data, compute and output views together"
- `distlayout/access.py`: `shared_workers`, `access_plans`, `output_plans`
- `tests/test_access.py`
- `examples/access.py` (the same stencil on 8×4), `examples/visualize.py` (`roles()`)
