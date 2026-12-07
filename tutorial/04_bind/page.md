# 4 · Attaching to data

!!! abstract "In this chapter you will"
    - pair a cut and a map into a reusable `Layout`, and attach it to the plate with `bind`;
    - ask the resulting `DistributedView` who owns `A[5, 2]` and where it sits in the owner's buffer;
    - read what each worker holds, owns and must allocate, with copies, uneven pieces and stacks;
    - check a layout with `validate`, and print it with `table` and `to_attr`.

## The idea

Chapters 2 and 3 built two rules that know nothing about data: a cut that needs a shape, and a map that needs piece ids. **Binding is the moment both meet the plate.** `bind(A, layout)` fixes the shape `(12, 8)`, so the cut produces its 8 pieces, the map receives exactly those piece ids, and every question from the earlier chapters now has one answer.

```mermaid
flowchart LR
    S["DataSource(None, (12, 8))<br/>the plate's buffer"] --> B(("bind"))
    L["Layout(cut, map)<br/>tied to no data"] --> B
    B --> V["DistributedView<br/>who owns what, where"]
```

**Binding copies nothing.** A `DataSource` wraps a buffer that already exists (an AIR L2 allocation, an MLIR value, a NumPy array, anything) and records its shape. The view is metadata over it. In this chapter the handle is `None`, a stand-in: the questions we ask need only the shape.

**A `Layout` is a value.** `Layout(cut, map)` is the pair, ready to bind to any plate of a fitting shape. The view keeps it: `view.layout is layout`. The rest of the tutorial changes one decision of a layout at a time and binds again.

### The questions a view answers

For our test cell `(5, 2)` and its owner, worker `(1, 0)`:

| Group | Query | Answer | Comes from |
|---|---|---|---|
| Who owns | `primary_owner((5, 2))` | `(1, 0)` | the cut's `partition_of`, then the map's `primary` |
| | `holders((5, 2))` | `((1, 0),)` | primary first, then replicas (none here) |
| | `is_local((5, 2), (0, 0))` | `False` | does that worker hold it? |
| What it holds | `held_region((1, 0))` | `[3:6, 0:4)` | the piece the worker stores |
| | `owned_region((1, 0))` | `[3:6, 0:4)` | the same, because `(1, 0)` is a primary |
| | `local_shape((1, 0))`, `max_local_shape()` | `(3, 4)`, `(3, 4)` | its buffer, and a size that fits every worker |
| Index conversion | `local_index((5, 2), (1, 0))` | `(2, 2)` | position in that worker's buffer |
| | `global_index((2, 2), (1, 0))` | `(5, 2)` | and back |

### Holding versus owning

With the replicated map of chapter 3, worker `(1, 1)` *holds* the band `[3:6, 0:8)` (rows 3 to 5, all columns) but does not *own* it: `owned_region((1, 1))` is `None`. Holding answers "can I read it locally?"; owning answers "am I the one who writes it, and whom others ask?". Keeping one owner per cell is what makes the second question well defined.

```text
   band [3:6, 0:8)         worker (1, 0): held, owned        (primary)
                           worker (1, 1): held, owned None   (replica)
   A[5, 2] is at (2, 2) in both buffers
```

### Exact sizes, one allocation

With `UnevenBlock(0, sizes=(4, 4, 2, 2))`, worker `(0, 0)` holds `(4, 4)` cells and worker `(3, 0)` only `(2, 4)`. `local_shape` is **exact**: the library never pads the logical plate. `max_local_shape()` is `(4, 4)`, the one size that fits every worker. Whether a backend allocates that, and how it pads, is the backend's decision.

### Several pieces per worker

With chapter 3's cyclic map, worker `(1, 0)` holds 3 tiles of 1 row by 4 columns. Its buffer is a **stack**, `(slot, *tile)` = `(3, 1, 4)`, and `A[5, 2]` sits at `(1, 0, 2)`: slot 1 (its second piece, `(5, 0)`), then `(0, 2)` inside the tile. This is the slot that chapter 2 warned about: the cut's `local_index` would say `(0, 2)`; the view adds where in the stack.

## The code

```python
--8<-- "04_bind/run.py:bind"
```

```python
--8<-- "04_bind/run.py:owner"
```

```python
--8<-- "04_bind/run.py:held"
```

```python
--8<-- "04_bind/run.py:index"
```

```python
--8<-- "04_bind/run.py:check"
```

```python
--8<-- "04_bind/run.py:replicated"
```

```python
--8<-- "04_bind/run.py:uneven"
```

```python
--8<-- "04_bind/run.py:stacked"
```

| Line | Meaning |
|---|---|
| `DataSource(None, (12, 8))` | The whole plate (`origin` and `extent` default to all of it). The handle is not read. |
| `bind(A, layout)` | Checks the cut against `(12, 8)` and the map against the `(4, 2)` piece ids, then answers queries. `bind(A, cut, map)` is the same without naming the pair. |
| `view.validate()` | Enumerates every cell: exactly one piece, the owner holds it, local and global indices round-trip. For small shapes and tests. |
| `view.table()` | One line per worker. It still says `PE`, the library's historical name for a logical worker. |
| `view.to_attr()` | The layout as text, a sketch of a future MLIR attribute. |
| `copies.owned_region((1, 1))` | `None` on a replica. |

## Run it

```bash
python3 tutorial/04_bind/run.py
```

=== "Output"

    ```text
    --8<-- "04_bind/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "04_bind/run.py"
    ```

## The figure

This is the first figure drawn by the library itself, `distlayout.viz.visualize`, from the bound views. It shows both layouts of this chapter; selecting a worker in one selects it in the other, because both name the same 4×2 workers. In the second layer, the light cards are replicas.

Axis 0 runs down and axis 1 across, as in every picture of the tutorial.

<iframe class="figure" src="figure.html"></iframe>

[Open the figure full size](figure.html){target=_blank}

## What the library refuses

- **A cut that does not fit the shape**: `Block(0, 5)` on 12. This is where chapter 2's refusal surfaces when you bind, prefixed with what was being bound.
- **A map that does not accept the pieces**: `Block(0, 6)` makes 6×2 pieces, but `Map` puts one piece per worker on a 4-wide axis. The cut and the map were each fine alone; only together, on a shape, do they disagree, which is why the check happens at binding.
- **A source with no shape**: `bind(None, layout)` cannot know the plate's extent. Pass a `DataSource` or `global_shape=`.
- **A window outside the plate**: a partial source must lie inside the global shape.
- **Asking a worker for a cell it does not hold**: `local_index((5, 2), (0, 0))` is a `KeyError` that says what `(0, 0)` does hold. It never returns a plausible-looking wrong position.
- **A local index outside the buffer**, or **a cell outside the plate**.
- **`held_region` on a worker with several pieces**: the single-piece form would have to pick one, so it asks you to use `pieces_at` (or `held_regions`).

## Pitfalls

- **`holders` is not `primary_owner`.** On the replicated layout, `holders((5, 2))` is `((1, 0), (1, 1))`; only the first is the owner.
- **`owned_region` can be `None`.** Code that loops over workers and writes their owned region must skip replicas.
- **`local_shape` is exact, not padded.** Allocate `max_local_shape()` if every worker needs the same buffer size; do not assume all pieces are equal.
- **Two `local_index` methods.** `cut.local_index(index, shape)` is the offset inside a piece; `view.local_index(index, worker)` is the position in that worker's buffer, with a slot in front when it holds several pieces.

## Next

[Chapter 5](../05_plan/index.md) asks what worker `(1, 0)` must receive from its neighbours to compute the stencil on its block.

## References

- `README.md`, section "3. Binding: attach a layout to existing data"
- `distlayout/view.py`: `DataSource`, `bind`, `DistributedView`; `distlayout/tree.py`: `Layout`; `distlayout/viz.py`: `visualize`
- `tests/test_core.py`, `tests/test_layout_binding.py`, `tests/test_visualize.py`
- `examples/layout_binding.py`, `examples/visualize.py`
