# 7 · Two levels

!!! abstract "In this chapter you will"
    - put a whole layout inside every piece of another with `Layout(inner=..., level=...)` and `bind_tree`;
    - name a worker by a **path**, one worker coordinate per level, and query at any level;
    - keep five coordinate systems apart: global, piece-local, piece, worker and flat;
    - give one piece a different inner layout (`overrides`), check memory with `fit`, and flatten a uniform tree.

## The idea

Chapters 2 to 6 cut the plate once and handed the pieces to one level of workers. A spatial accelerator has more than one memory. Data first lands in a larger shared memory (call it **L2**), and from there each piece is split again into the small memories next to the compute tiles (**L1**). So the layout question is asked twice: how is the plate cut for L2, and how is each L2 piece cut for L1?

distlayout answers with the same two objects as before, one per level. A `Layout` is a cut and a map; its `inner` field is the layout to use **inside every piece**, written in that piece's own coordinates.

```text
             L2: Block(0, 2), Block(1, 2) on Grid((2, 2))          L1 inside each 6x4 piece:
             axis 1 →                                              Block(0, 3), Block(1, 2) on Grid((3, 2))
   axis 0  ┌───────────┬───────────┐                               ┌─────┬─────┐
     ↓     │ L2 worker │ L2 worker │  rows 0-5                     │ 00  │ 01  │  rows 0-1
           │    00     │    01     │                               ├─────┼─────┤
           ├───────────┼───────────┤                               │ 10  │ 11  │  rows 2-3
           │    10     │    11     │  rows 6-11                    ├─────┼─────┤
           │           │           │                               │ 20  │ 21  │  rows 4-5
           └───────────┴───────────┘                               └─────┴─────┘
            cols 0-3    cols 4-7                                   cols 0-1 cols 2-3
```

Four L2 pieces of 6×4, each cut into six L1 pieces of 2×2: 24 leaf workers. **A leaf worker is a path**: `((0, 0), (2, 1))` is L1 worker `21` inside L2 worker `00`. A path may stop early: `((0, 0),)` is the L2 worker itself, and every query answers at the level where the path ends.

`level="L2"` and `level="L1"` are only labels. The library reads them in one place, `fit`, as the keys of a memory budget.

### Five coordinate systems

The same element has a different number in each system, and a number that happens to agree across two of them means nothing. Element `(9, 6)` from section 3 of the output:

| System | `(9, 6)` is | Asked with |
|---|---|---|
| global (the tree's frame) | `(9, 6)` | `primary_owner`, `held_regions`, `global_index` |
| piece-local, at a level | `(3, 2)` in its L2 piece, `(1, 0)` in its L1 piece | `local_index(element, path)` |
| piece coordinates of a level | L2 piece `(1, 1)`, then L1 piece `(1, 1)` | a level's `view.partition_of` |
| worker coordinates (a path) | `((1, 1), (1, 1))` | paths, `holders` |
| flat (uniform trees only) | one 4-coordinate worker | `flatten()` |

The test element `(5, 2)` is a warning case: its L2 piece starts at the origin, so its L2-local index is also `(5, 2)`. Same numbers, different system.

### Overrides, fit and flatten

- **`overrides={piece: layout}`** replaces `inner` in the pieces it names. Here L2 piece `(1, 0)` is cut into six one-row strips instead of 2×2 blocks. Overrides are keyed by **piece**, not by worker, so they follow the data if the L2 map changes. `classes()` groups pieces by (inner layout, shape): one class for the uniform tree, two with the override. A backend pays per class, not per piece.
- **`fit(capacity, element_bytes, depth)`** finds the fullest memory on each level and compares its bytes with the budget. With 4-byte elements the fullest L2 memory needs 96 bytes and the fullest L1 memory 16. With `depth=2` (double buffering, so the next piece loads while this one computes) both double and neither fits a budget of 128 and 16 bytes; `split` says how many equal parts would fit. The budgets are toy numbers for a toy plate; the arithmetic is the same at real sizes.
- **`flatten()`** turns a tree with one inner layout per level into one ordinary view on the grid `(2, 2, 3, 2)`. A leaf path concatenated is the flat worker: `((0, 0), (2, 1))` becomes `(0, 0, 2, 1)`. Code that takes views (plans, AIR) takes the flat view.

## The code

```python
--8<-- "07_hierarchy/run.py:tree"
```

```python
--8<-- "07_hierarchy/run.py:owner"
```

```python
--8<-- "07_hierarchy/run.py:coords"
```

```python
--8<-- "07_hierarchy/run.py:overrides"
```

```python
--8<-- "07_hierarchy/run.py:fit"
```

| Line | Meaning |
|---|---|
| `Layout(..., level="L2", inner=L1)` | L1 goes inside every L2 piece; the levels are separate objects |
| `bind_tree(A, L2)` | binds the root to the plate and every inner layout to its parent's piece, zero-based |
| `tree.held_regions(path[:1])` | a path stopped at L2: what the L2 worker holds, in global coordinates |
| `tree.local_index(element, p)` | the element's offset inside the worker the path ends at |
| `tree.subtree(((1, 1),))` | the L1 tree inside L2 worker `11`, in that piece's own frame |
| `replace(L2, overrides={(1, 0): strips})` | `dataclasses.replace` (more in chapter 9): the same tree with one piece changed; `L1` and the other pieces untouched |

## Run it

```bash
python3 tutorial/07_hierarchy/run.py
```

=== "Output"

    ```text
    --8<-- "07_hierarchy/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "07_hierarchy/run.py"
    ```

Section 2 is the chapter's question answered for the test element: `(5, 2)` lies in L2 worker `(0, 0)`, which holds `[0:6, 0:4)`, and inside it in L1 worker `(2, 1)`, which holds `[4:6, 2:4)`. Section 7 prints the flat layout's owner expressions: `t0 floordiv 3` picks the L2 worker along axis 0, `t0 mod 3` the L1 worker inside it.

## The figure

`visualize` draws a tree directly (axis 0 down, axis 1 across). The tensor shows L2 boundaries as solid lines and L1 boundaries as dashed ones; worker cards are labelled by path, `(0,0)/(2,1)`; panel ④ draws the tree from the tensor through the four L2 pieces to the 24 leaf workers (numbered in path order).

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank}

With the override, the lower-left L2 piece is cut into six one-row strips, and only that piece's cards change:

<iframe class="figure" src="overrides.html"></iframe>

[Open the figure full size](overrides.html){target=_blank}

## What the library refuses

- **`bind(A, L2)`**: `bind` makes one flat view and would drop the inner level silently, so it refuses and names `bind_tree`.
- **An inner cut that does not fit**: four L1 blocks along an axis of 6 leave a remainder. The message is the ordinary `bind` refusal, raised when the inner layout is bound to the 6×4 piece.
- **Inner layouts under a worker with several pieces** (`NotImplementedError`): with `t0 mod 2` each L2 worker holds two pieces, and a path would not say which one it descends into. This is a stated limit of the library, not a rule of the model.
- **`flatten()` of a tree with overrides**: different pieces have different inner layouts, so there is no single flat view.
- **`fit` without a budget for a level**: the library does not guess a capacity.
- **A path deeper than the tree**: L1 is the last level, so nothing lies below `((0, 0), (2, 1))`.

## Pitfalls

- **Inner layouts use piece coordinates.** `L1` cuts a 6×4 region starting at `(0, 0)`, whichever piece it lands in. Convert with `local_index` / `global_index` and the path.
- **Overrides name pieces, not workers.** After a change of the L2 map, the override moves with its piece to another worker.
- **`fit` counts one tensor, without halos.** Pass a budget that already leaves room for the rest.
- **The flat grid is C order.** Linear leaf ids follow `paths()`; state the order whenever you use a linear id.

## Next

[Chapter 8](../08_placement/index.md) reads a layout as a placement on physical PEs and asks whether it is legal.

## References

- `README.md`, section "5. Hierarchies: a layout inside each piece", "Layouts inside layouts" and "Hierarchy and coordinates"
- `distlayout/tree.py`: `Layout`, `bind_tree`, `TreeView`, `Fit`
- `tests/test_tree.py`, `tests/test_hierarchy.py`
- `examples/hierarchy.py`
