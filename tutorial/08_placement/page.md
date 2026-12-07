# 8 · Is the placement legal?

!!! abstract "In this chapter you will"
    - place the eight logical workers on an abstract 8×4 array of physical PEs, using the same `Layout` and `bind` as for data;
    - check a placement against three rules you choose: **exclusive**, **rectangular**, **occupied**;
    - see why a replicated, a scattered and an idle placement are legal *data* layouts but questionable placements;
    - know what these checks do not promise: legality on a real target such as AIR.

## The idea

So far the eight workers of `Grid((4, 2))` were logical: names for "whoever computes piece `(1, 0)`". On a spatial accelerator each worker finally runs on some **physical PEs** (tiles). We need a second assignment: which PEs belong to which worker.

**The library has no separate placement object.** A placement is an ordinary layout read the other way round: its domain is the PE array, its cut makes regions of PEs, and its map hands each region to a logical worker.

```mermaid
flowchart LR
    P["PE array<br/>Domain((8, 4), name='PE')"] --> C["cut<br/>2x2 PE regions"]
    C --> M["map<br/>regions → workers"]
    M --> W["Grid((4, 2))<br/>the same 8 workers as the data"]
```

The worked example: 32 PEs, cut by `Block(0, 4), Block(1, 2)` into a 4×2 grid of regions of 2×2 PEs each, mapped one region per worker. Worker `10` gets PEs `[2:4, 0:2)`; PE `(5, 2)` belongs to worker `21`. Because the map's destination is the same `Grid((4, 2))` as the plate's data layout, `shared_workers` accepts the two together. Chapter 10 relies on that.

```text
   PE array, axis 0 down, axis 1 across (worker of each PE)
   a1 →   0   1   2   3
   a0=0  00  00  01  01
   a0=1  00  00  01  01
   a0=2  10  10  11  11        worker 10: PEs [2:4, 0:2)
   a0=3  10  10  11  11
   a0=4  20  20  21  21
   a0=5  20  20  21  21        PE (5, 2): worker 21
   a0=6  30  30  31  31
   a0=7  30  30  31  31
```

### Three rules, chosen by you

Read as **data**, replication (two holders of one piece), stacking (one worker with several pieces) and idle workers are all fine, and `validate()` accepts them. Read as a **placement**, they may not be. So the spatial rules are **opt-in**: `placement_problems(view, ...)` lists what breaks, `check_placement(view, ...)` raises if anything does, and neither changes the layout.

| Rule | Default | A problem when | Our bad example |
|---|---|---|---|
| `require_exclusive` | on | a PE region has two holders: two workers claim the same PEs | bands of 2×4 PEs (two rows each), band `b` held by both workers `(b, 0)` and `(b, 1)` |
| `require_rectangular` | on | a worker's PEs do not form one box | half-row stripes of 1×2 PEs dealt cyclically: worker `10` gets the left halves of rows 1 and 5 |
| `require_occupied` | off | a worker holds no PE at all | two regions per worker, one above the other: workers `20`, `21`, `30`, `31` idle |

The defaults are the current placement convention, not laws: a caller who wants cyclic, non-rectangular placements turns `require_rectangular` off and the same layout passes.

**Can a PE sit idle?** Not in a bound layout: the cut tiles the whole PE domain and the map is total, so every PE belongs to some worker (the script counts 0 PEs without a worker). A PE you want unused stays outside the bound domain or goes to an explicit worker you reserve for it. The **occupied** rule checks the other direction: workers without PEs.

### Two levels

A tree placement is checked at every node. With segments of 4×2 PEs, each split between two workers, PE `(5, 2)` has the path `((1, 1), (0, 0))`: segment `11`, worker `00` inside it. Replicating the inner level breaks exclusivity once per segment, and each problem's `path` names the segment where it happens.

### Not target legality

**Passing these checks says nothing about a real device.** They are shape rules on boxes. AIR limits (herd sizes, memory capacity, routing, which tiles exist) are a separate, target-specific layer that is not checked here:

```text
generic layout validity        constructors, bind, validate()
        |
selected spatial constraints   placement_problems / check_placement   (this chapter)
        |
target-specific legality       AIR limits: not checked
```

## The code

The good placement and its link to the data's workers:

```python
--8<-- "08_placement/run.py:pes"
```

```python
--8<-- "08_placement/run.py:shared"
```

The three bad placements, each a valid layout:

```python
--8<-- "08_placement/run.py:replicated"
```

```python
--8<-- "08_placement/run.py:scattered"
```

```python
--8<-- "08_placement/run.py:idle"
```

And a two-level placement:

```python
--8<-- "08_placement/run.py:tree"
```

| Line | Meaning |
|---|---|
| `Domain((8, 4), name="PE")` | The PE array as a coordinate space. `bind` accepts any handle with a `.shape`; nothing is stored. |
| `level="PE"` | A label only. It appears in each problem so you know which level it came from. |
| `Map(WORKERS, {0: 0}, replicate=[1])` | Grid axis 1 holds copies, so workers `(b, 0)` and `(b, 1)` both hold band `b`. |
| `OwnerMap(WORKERS, {0: "t0 mod 4", 1: "t1"})` | Stripe `(t0, t1)` goes to worker `(t0 mod 4, t1)`: worker `10` gets the left halves of rows 1 and 5. |
| `placement_problems(view, require_occupied=True)` | Turns on the rule that is off by default. |
| `p.path` | `()` is the root; a worker's own problem names it, `((1, 0),)`; a tree node's problem names the segment. |

## Run it

```bash
python3 tutorial/08_placement/run.py
```

=== "Output"

    ```text
    --8<-- "08_placement/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "08_placement/run.py"
    ```

Read the output section by section. The good placement has 0 problems. The replicated one has 1 problem, at the root, and 0 once exclusivity is not required. The scattered one has 8 problems, one per worker. The idle one has 0 problems with the defaults and 4 with occupancy required.

## The figure

The four flat placements of the PE array, with their problems listed under each. Click a worker to select it in every layer: they share one worker domain. As in every picture of this tutorial, **axis 0 runs down and axis 1 across**, so the 8×4 PE array is 8 rows of 4 PEs, as in the printed pictures.

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank}

## What the library refuses

```python
--8<-- "08_placement/run.py:refusals"
```

- `check_placement` is `placement_problems` that **raises**: a `ValueError` whose text lists every problem, here 8 placement problems. Use it where a bad placement must stop the program; use `placement_problems` where you want to inspect or draw the problems.
- `placement_problems` on an unbound `Layout` raises `TypeError`: "bind it first". A layout alone has no domain, so it has no PEs to check; the rules are about the regions a bound view resolves.

What the library does **not** refuse matters as much: every bad placement here passes `validate()`. It is a correct description of who holds what. Only the reading as a placement, with the rules you select, calls it a problem.

## Pitfalls

- **Placement checks are opt-in.** `bind` and `validate()` never apply them. Call them where a layout is meant as a placement.
- **`require_occupied` is off by default.** A placement that leaves half the workers idle passes the defaults.
- **One problem per worker, or one per node.** Rectangularity is reported per worker, exclusivity per tree node (a shared subtree under replicated workers is reported once, under the primary holder).
- **Passing is not AIR legality.** No capacity, herd-size or routing limit is checked.

## Next

[Chapter 9](../09_transform/index.md) changes one decision of a layout (the map, the cut, one step of a composition) and shows what the library accepts and what it refuses.

## References

- `README.md`, section "Reading a layout as a placement: spatial checks"
- `distlayout/spatial.py`: `placement_problems`, `check_placement`, `PlacementProblem`
- `tests/test_spatial_legality.py`
- `examples/spatial_legality.py`
