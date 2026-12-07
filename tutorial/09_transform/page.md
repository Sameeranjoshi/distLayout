# 9 · Changing one decision

!!! abstract "In this chapter you will"
    - change only the map, or only the cut, of the running example with `dataclasses.replace`, and keep everything else;
    - permute pieces before the map, or workers after it, with `compose`, and see that the order matters;
    - refine every piece once more, either as a second level or as one flat view, and get the same owners;
    - see that a replaced decision that no longer fits is refused, never adjusted.

## The idea

Chapters 2 to 8 each built one decision: a cut, a map, a chain of maps, an inner level, a placement. A layout is not one opaque object. It is a few **independent decisions**, each its own object:

```text
Layout( cut = Decomposition(Block(0, 4), Block(1, 2)),     what the pieces are
        map = Map(Grid((4, 2)), {0: 0, 1: 1}),            who gets which piece
        inner = None )                                    how a piece is cut again
```

So there is **no transformation API**. To change one decision you build a new `Layout` around the other, unchanged objects, and bind it again. The old layout and the old view are not touched: they keep answering as before.

| Change | How | What is kept (`is`) | What changes |
|---|---|---|---|
| the map | `replace(DATA, map=SHIFT)` | the cut, every piece's region | which worker holds each piece |
| the cut | `replace(DATA, cut=UNEVEN)` | the map | piece regions, so owners of elements near a boundary |
| one step of a composed map | `chain.replace(i, part)` | every other step | that step |
| pieces, before the map | `compose(P, M)`: piece → P → M | `M`, the cut | the assignment |
| workers, after the map | `compose(M, Q)`: piece → M → Q | `M`, the cut | the assignment |
| refine, levels kept | `replace(DATA, inner=HALVES)` | the cut and map | one more path step |
| refine, flat | `refine(view, axis, k)` | the source view | a new flat view on a bigger grid |

**Representation is independent; validity is not.** A new map must still accept the cut's piece count, a new cut must still give the map what it expects. When it does not, `bind` raises and says why. Nothing is adjusted to make it fit.

### Worked example

Start from the data layout: piece `(1, 0)` is `[3:6, 0:4)`, and `A[5, 2]` is held by worker `10`.

- **New map.** `SHIFT` sends piece `(a0, a1)` to worker `((a0 + 1) mod 4, a1)`: one worker further down axis 0. The cut object is kept, piece `(1, 0)` is still `[3:6, 0:4)`, and `A[5, 2]` moves from worker `10` to `20`.
- **New cut.** `UnevenBlock(0, sizes=(2, 4, 4, 2))` keeps 4×2 pieces, so the same map object still fits. Piece `(1, 0)` becomes `[2:6, 0:4)`. `A[5, 2]` stays with worker `10`, but at local index `(3, 2)` instead of `(2, 2)`.

### Permuting pieces or workers

A permutation is just another map, composed with the first. `MIRROR` sends `a0` to `3 - a0` (and keeps `a1`). Applied **before** `SHIFT` it reorders the pieces; applied **after** it reorders the workers:

```text
compose(MIRROR, SHIFT):  piece a0  →  3 - a0         →  (3 - a0 + 1) mod 4
compose(SHIFT, MIRROR):  piece a0  →  (a0 + 1) mod 4 →  3 - ((a0 + 1) mod 4)
```

On the 4 pieces `(a0, 0)` the two differ every time. They agree exactly when the two maps commute; with the identity map in place of `SHIFT` they do. `Composed.replace(1, part)` swaps one step of a chain and keeps the others (`MIRROR` is still part 0).

### Refining: two forms, same owners

Cutting every 3×4 piece in two along axis 1 can be written as a **second level** (`inner=HALVES`, bound with `bind_tree`, chapter 7) or as one **flat** view (`refine(view, 1, 2)`, on a `(4, 2, 2)` grid). `A[5, 2]` has the path `((1, 0), (1,))` in the tree and the worker `(1, 0, 1)` in the flat view: the path concatenated. The script checks this for all 96 elements. The forms agree for layouts both accept; a tree with per-piece overrides, for instance, has no flat form.

## The code

```python
--8<-- "09_transform/run.py:example"
```

```python
--8<-- "09_transform/run.py:map"
```

```python
--8<-- "09_transform/run.py:cut"
```

```python
--8<-- "09_transform/run.py:compose"
```

```python
--8<-- "09_transform/run.py:refine"
```

```python
--8<-- "09_transform/run.py:untouched"
```

| Line | Meaning |
|---|---|
| `replace(DATA, map=SHIFT)` | A new `Layout`; `DATA` is unchanged. `dataclasses.replace` works on `Layout`, `Block`, `Grid`, `Map`. |
| `shifted.cut is DATA.cut` | Not a copy: the same cut object is shared. |
| `compose(MIRROR, SHIFT)` | M∘P with P = `MIRROR`: the pieces are permuted, then mapped. Returns a `Composed`. |
| `pieces_first.replace(1, DATA.map)` | `Composed.replace(i, part)`: a new chain with part `i` swapped. |
| `refine(before, 1, 2)` | Split every piece of a view 2 ways along axis 1; the slices go to a new grid axis. |
| `copy.deepcopy(DATA)` | Taken before the changes, so `DATA == saved` shows that nothing modified it. |

## Run it

```bash
python3 tutorial/09_transform/run.py
```

=== "Output"

    ```text
    --8<-- "09_transform/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "09_transform/run.py"
    ```

## The figure

Four layers: the data layout before any change, the new map, the new cut and the composed map. They share one worker domain, so selecting a worker shows its pieces in every layer: worker `(1, 0)` holds `[3:6, 0:4)`, then `[0:3, 0:4)` after the shift, then `[2:6, 0:4)` after the recut. Axis 0 runs down and axis 1 across, as everywhere in the tutorial.

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank}

## What the library refuses

```python
--8<-- "09_transform/run.py:refusals"
```

The output shows four `ValueError`s, all raised by `bind`:

- **A cut with 5 pieces on axis 0 under a map for 4.** `UnevenBlock(0, parts=5)` is a perfectly good cut of extent 12, but the kept map has 4 workers along axis 0. The library does not shrink the cut or grow the grid: "component 0 has 5 parts but grid axis 0 has 4 PEs". (In library messages "PE" still means a grid point, its historical name.)
- **A map on `Grid((2, 2))` under the 4×2 cut.** The same rule from the other side.
- **A 2×2 permutation composed before `SHIFT`.** `compose` accepts the two unbound maps; binding evaluates them on the real pieces and finds piece `(2, 0)` sent to `1 - 2 = -1`, outside the permutation's grid.
- **`bind` on a layout with `inner`.** `bind` would drop the second level silently, so it refuses and names `bind_tree`.

## Pitfalls

- **Rebind after a change.** A view belongs to one layout. `replace` gives a new layout; only a new `bind` gives its view.
- **Same count is not the same meaning.** After a recut, piece `(1, 0)` names a different region. Anything keyed by piece id (overrides, chapter 7) now applies there.
- **`compose(P, M)` is not `compose(M, P)`.** The first argument acts first. Check which one you mean.
- **Not every object supports `replace`.** `Decomposition`, `UnevenBlock` and `OwnerMap` are built again instead; a composed map uses `Composed.replace`.

## Next

[Chapter 10](../10_access/index.md) separates three layouts that so far were one: where the data lives, where each iteration runs, and where the output goes. It then asks what the stencil really needs.

## References

- `README.md`, section "Changing one decision"
- `distlayout/tree.py` (`Layout`), `distlayout/composition.py` (`compose`, `Composed.replace`), `distlayout/layouts.py` (`refine`)
- `tests/test_transformations.py`
- `examples/transformations.py`
