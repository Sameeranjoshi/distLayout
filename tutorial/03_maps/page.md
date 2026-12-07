# 3 · Handing out pieces

!!! abstract "In this chapter you will"
    - describe the 8 workers as a `Grid((4, 2))`;
    - send each piece to a worker with `Map`, and give a grid axis copies with `replicate=`;
    - write any affine assignment as an `OwnerMap`, use the `cyclic` / `block_cyclic` / `skew` recipes, or write the assignment out with `TableMap`;
    - see why a map, on its own, does not yet know the plate.

## The idea

Chapter 2 produced 8 pieces with ids `(t0, t1)`. Now each piece needs a home. A **map** is a function from piece ids to worker coordinates, nothing more. It does not know the plate, the cells or the sizes of the pieces, only the ids.

```mermaid
flowchart LR
    C["cell (5, 2)"] -- "cut (ch. 2)" --> P["piece (1, 0)"]
    P -- "map (this chapter)" --> W["worker (1, 0)"]
```

Keeping the two arrows apart is what lets you change one without the other. The figures below hand out **the same 8 pieces** in two different ways; nothing about the cut changes.

### Workers are a grid of logical points

`Grid((4, 2))` is 8 workers arranged 4 by 2. A worker is a **logical** grid point: an index in the program, not a physical tile. Where the workers sit on hardware (PEs) is chapter 8's question. Like a domain, the grid has a linear order: worker `(1, 0)` is number 2 in C order, and we print it `10`.

### Map: piece coordinate k on grid axis g

`Map(W, {0: 0, 1: 1})` reads "piece coordinate 0 goes to grid axis 0, coordinate 1 to grid axis 1": piece `(t0, t1)` goes to worker `(t0, t1)`. It is strict on purpose:

- every grid axis must be **placed or replicated**; an axis you forgot is an error, not a silent default;
- the number of parts along a placed coordinate must equal the grid extent along its axis: one piece per worker.

### Replication: copies along an axis

Cut the plate into 4 horizontal bands of 3 rows (`Block(0, 4)`, one coordinate `t0`) and write `Map(W, {0: 0}, replicate=[1])`. Grid axis 1 receives no coordinate; instead, **both** workers along it hold the band:

```text
   band t0 = 1  (rows 3 to 5, all 8 columns)
        primary   (1, 0)   owns it: the one that writes, the one others ask
        replica   (1, 1)   holds a copy, owns nothing
```

There is always exactly one **primary**: the holder with coordinate 0 on every replicated axis. That keeps "who owns this?" a question with one answer, even when several workers hold the data.

### OwnerMap: any quasi-affine expression

A `Map` can only send coordinate to axis. An `OwnerMap` writes each worker coordinate as an expression in `t0, t1, …` using `+`, `-`, multiplication by a constant, `floordiv` and `mod`, MLIR's quasi-affine language. The skewed map

```text
g0 = (t0 + t1) mod 4        g1 = t1
```

leaves the left column of pieces (`t1 = 0`) in place and rotates the right column (`t1 = 1`) by one band: piece `(1, 1)` goes to worker `(2, 1)`, and piece `(3, 1)` wraps around to `(0, 1)`. An owner map may also send **several pieces to one worker**, which a `Map` cannot.

### Recipes, tables, everyone

| Tool | What it gives | On our plate |
|---|---|---|
| `cyclic(12, 4)` | `Block(0, 12)` + `t0 mod 4` on `Grid(4)` | row `i` goes to worker `i mod 4` |
| `block_cyclic(12, 3, 4)` | `Block(0, 4)` + `t0 mod 4` | bands of 3 rows dealt round-robin (4 bands, so one each) |
| `skew((12, 8), 4)` | 1×1 pieces + `(t0 + t1) mod 4` | cell `(i, j)` to `(i + j) mod 4`: each row shifted by one from the row above |
| `TableMap(W, [...])` | piece `k` goes to the worker in entry `k` | any assignment, written out |
| `Replicate(W)` | every grid axis replicated | all 8 workers hold the whole plate; `(0, 0)` is the primary |

The recipes return a **(cut, map) pair** for a one-axis grid. For our 4×2 grid we write the 2-D version ourselves: `Block(0, 12), Block(1, 2)` with `{0: "t0 mod 4", 1: "t1"}` cuts every row into a left and a right half (pieces of 1 row by 4 columns) and gives each of the 8 workers 3 of them.

## The code

```python
--8<-- "03_maps/run.py:grid"
```

```python
--8<-- "03_maps/run.py:identity"
```

```python
--8<-- "03_maps/run.py:replicate"
```

```python
--8<-- "03_maps/run.py:owner"
```

```python
--8<-- "03_maps/run.py:recipes"
```

```python
--8<-- "03_maps/run.py:cyclic2d"
```

```python
--8<-- "03_maps/run.py:table"
```

```python
--8<-- "03_maps/run.py:everyone"
```

```python
--8<-- "03_maps/run.py:unbound"
```

| Line | Meaning |
|---|---|
| `same.check(cut.num_parts(plate))` | A map is checked against a **count of pieces**, not against a plate. |
| `copies.pes_of((1,))` | `(primary, holders)`: one owner, then everyone holding a copy. |
| `OwnerMap(W, {0: "(t0 + t1) mod 4", 1: "t1"})` | Grid axis → expression. Strings are parsed into expressions and printed back in MLIR syntax. |
| `cyclic(12, 4)` | A recipe returns `(cut, map)`, so `bind(src, *cyclic(12, 4))` reads "cut, then map". |
| `TableMap(W, [0, 2, 4, 6, 1, 3, 5, 7])` | Entries are linear worker numbers (or coordinate tuples); one entry per piece. |
| `same.on(cut.partition_domain(plate))` | The same rule with its source fixed; queries outside it are refused. Chapter 6 is about this. |

## Run it

```bash
python3 tutorial/03_maps/run.py
```

=== "Output"

    ```text
    --8<-- "03_maps/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "03_maps/run.py"
    ```

## The figure

No data is bound yet, so each cell is coloured by composing the two functions by hand: `cut.partition_of(cell)` gives the piece, `rule.primary(piece)` the worker. The label is the worker. Left: `Map(W, {0: 0, 1: 1})`. Right: the skewed `OwnerMap` on the **same cut**; only the right column changed: there each worker's piece is one band higher than on the left, and worker `01` wraps around to the bottom.

<div class="grid-2" markdown>

![Identity map](identity.svg)

![Skewed owner map](skewed.svg)

</div>

A different cut with a cyclic owner map: 24 pieces of size `(1, 4)`, one row by four columns, dealt round-robin down the rows. Each worker now holds 3 pieces that are not next to each other: worker `10` holds rows 1, 5 and 9 of the left half.

![Cyclic](cyclic.svg)

## What the library refuses

- **A grid axis nobody mentions** (`Map(W, {0: 0})`, `OwnerMap(W, {0: "t0"})`): every worker must have a defined role, so the library asks you to place or replicate axis 1 explicitly.
- **Two coordinates on one axis**, or **an axis both placed and replicated**: the role of that axis would be ambiguous.
- **Five parts on four workers**, or four parts on an axis of two, with a `Map`: `Map` means one piece per worker. Use an `OwnerMap` for several pieces per worker. (The message says "PEs": the historical parameter name for a worker.)
- **An expression that leaves the grid**: `t0 + 1` sends piece `(3, 0)` to `g0 = 4`, outside a 4-wide grid. `check` evaluates every piece, so this is caught before any data is involved.
- **A non-affine expression** (`t0 * t1`) is a `TypeError`: the backends need affine maps they can invert.
- **A table entry outside the grid** (`8` on 8 workers).
- **A table looked up with a two-coordinate piece** is `NotImplementedError`: a table is indexed by one coordinate; giving it pieces from a two-rule cut needs the explicit source of chapter 6.
- **`block_cyclic(12, 5, 4)`**: 12 rows are not whole blocks of 5.

## Pitfalls

- **An unbound map answers for any piece.** `Map(W, {0: 0, 1: 1}).primary((7, 0))` returns `(7, 0)`, a worker that does not exist, because the rule has no source to check against. Call `check(num_parts)` or bind it (chapter 4); `.on(...)` fixes its source.
- **Replicas are not owners.** `holders` includes the replica `(1, 1)`, `primary` never does. Code that writes data must write only at the primary.
- **Recipes target a one-axis grid.** `cyclic`, `block_cyclic` and `skew` build `Grid(4)`; on `Grid((4, 2))` write the owner map yourself, as section 6 does.
- **`Map` places coordinates, not pieces.** `Map(W, {0: 1, 1: 0})` puts coordinate 0, with 4 parts, on axis 1, which has 2 workers; `check` refuses it. Transposing needs a 2×4 grid, or an `OwnerMap`.

## Next

[Chapter 4](../04_bind/index.md) attaches a cut and a map to the plate's data, and asks the bound view who owns `A[5, 2]`.

## References

- `README.md`, sections "2. Mapping", "4. Layout recipes" and "Owner maps (category 2)"
- `distlayout/mapping.py`: `Grid`, `Map`, `OwnerMap`, `TableMap`, `Replicate`; `distlayout/layouts.py`: `cyclic`, `block_cyclic`, `skew`; `distlayout/expr.py`
- `tests/test_maps.py`, `tests/test_owner_maps.py`
- `examples/maps.py`
