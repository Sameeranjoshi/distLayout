# 1 · The plate

!!! abstract "In this chapter you will"
    - describe the 12×8 plate as a `Domain`, an integer coordinate space with a name;
    - turn a coordinate into a linear position and back, in an order you choose;
    - describe rectangles of the plate with half-open `Box`es, and other sets of points with an `IndexSet`;
    - see what the library refuses, and why.

## The idea

Our story computes one step of heat diffusion on a plate of temperatures `A`:

```text
B[i, j] = A[i, j] + A[i-1, j] + A[i+1, j] + A[i, j-1] + A[i, j+1]      (zero outside the plate)
```

Eight workers will share the work. Before we can say who owns what, we need a precise way to name *where* things are. That is all this chapter does. Nothing is cut, mapped or stored yet.

**A domain is a coordinate space, not storage.** `Domain((12, 8), name="A")` is the set of integer points `(i, j)` with `0 ≤ i < 12` and `0 ≤ j < 8`. It holds no numbers. The same class will later describe an iteration space, a grid of workers or an array of physical PEs. The name is part of the identity: two domains are equal only if their shapes *and* names are, so a 12×8 plate `A` and an anonymous 12×8 domain are different things.

Throughout the tutorial, pictures follow one convention, the same as the library's own visualizer: **axis 0 (i) runs top to bottom, axis 1 (j) left to right.** The plate is 12 rows of 8.

```text
        j →  0  1  2  3  4  5  6  7
  i  0       .  .  .  .  .  .  .  .
  ↓  1       .  .  .  .  .  .  .  .
     2       .  .  .  .  .  .  .  .
     3       ■  ■  ■  ■  .  .  .  .
     4       ■  ■  ■  ■  .  .  .  .
     5       ■  ■  ●  ■  .  .  .  .      ● = (5, 2)
     6       .  .  .  .  .  .  .  .
     …
    11       .  .  .  .  .  .  .  .
```

The marked rectangle is the block `[3:6, 0:4)` that worker `(1, 0)` will own from chapter 4 on. The point `(5, 2)` is our test element for the rest of the tutorial.

### Linear order is a choice

Memory is one-dimensional, so every 2-D point also has a **linear position**. Which one depends on the order:

| Order | Rule | Position of `(5, 2)` |
|---|---|---|
| `"C"` (default) | last axis moves fastest: `i·8 + j` | `5·8 + 2 = 42` |
| `"F"` | first axis moves fastest: `i + j·12` | `5 + 2·12 = 29` |
| `(1, 0)` | an explicit axis order, slowest first | `29` (in 2-D, the same as F) |

The library never assumes an order silently. Every linearization takes the order as an argument, and `"C"` is used only when you don't pass one.

### Boxes are half-open

A `Box(offset, size)` is a rectangle. `Box((3, 0), (3, 4))` starts at `(3, 0)` and spans 3 rows and 4 columns, so it covers `i ∈ [3, 6)` and `j ∈ [0, 4)`, printed `[3:6, 0:4)`. Half-open intervals make the arithmetic clean: the volume is `3·4 = 12`, adjacent boxes share no point, and the box that ends where another starts touches it without overlapping. `Box.from_bounds(start, stop)` builds the same thing from corners.

When a worker later needs its block plus one ring of neighbours (a **halo** of radius 1), that is the box grown by one and clipped to the plate: `[2:7, 0:5)`, 25 points.

### Index sets: what is not a box

Not every set of points is a rectangle. An `IndexSet` keeps a set of linear ids as merged half-open runs: the ids `[3, 4, 5, 9]` become the runs `((3, 6), (9, 10))`. Extension E2 uses index sets for the ghost nodes of an irregular mesh, where no box describes them.

## The code

```python
--8<-- "01_plate/run.py:domain"
```

```python
--8<-- "01_plate/run.py:order"
```

```python
--8<-- "01_plate/run.py:box"
```

```python
--8<-- "01_plate/run.py:indexset"
```

| Line | Meaning |
|---|---|
| `Domain((12, 8), name="A")` | The plate's coordinate space. The name makes it distinct from other 12×8 spaces. |
| `A.linearize((5, 2), order="F")` | Position of a point when the first axis moves fastest. |
| `Box((3, 0), (3, 4))` | Offset and **size**, not stop. A common slip is to pass the stop corner. |
| `halo.intersect(block)` | Boxes intersect to boxes; here the block lies inside its halo. |

## Run it

```bash
python3 tutorial/01_plate/run.py
```

=== "Output"

    ```text
    --8<-- "01_plate/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "01_plate/run.py"
    ```

Every number printed is also checked by an `assert` in the script, so if the library changes, the script fails rather than printing something different from this page.

## The figure

Each cell shows its linear position. The blue block is `[3:6, 0:4)`; the red cell is `(5, 2)`.

<div class="grid-2" markdown>

![C order](order_c.svg)

![F order](order_f.svg)

</div>

In C order, neighbours along a row are adjacent in memory (42, 43): this is row-major order. In F order, neighbours down a column are (29, 30). This will matter when a block is copied: a block is contiguous in one order and strided in the other.

## What the library refuses

The last section of the output lists four refusals. Each one is an error with a reason, never a silent fix:

- a coordinate outside the domain (`(12, 0)`: i must be below 12) raises `IndexError`;
- a coordinate of the wrong rank raises `ValueError`, instead of reading only the first two numbers;
- an order that is not a permutation of the axes (`(0, 0)`) is refused;
- a negative extent is refused. A **zero** extent is allowed: `Domain((0, 3))` has no points, and `Domain(())`, of rank 0, has exactly one.

## Pitfalls

- **`Box` takes a size.** `Box((2, 0), (7, 5))` is `[2:9, 0:5)`, not `[2:7, 0:5)`. Use `Box.from_bounds` when you think in corners.
- **Names matter for equality.** `Domain((12, 8)) != Domain((12, 8), name="A")`. This becomes useful in chapter 6, where a map's endpoints are checked by name.
- **Order is per call.** Mixing C positions from one call with F positions from another gives wrong answers with no error, because the library cannot know which you meant.

## Next

[Chapter 2](../02_cuts/index.md) cuts the plate into pieces. It does this without mentioning workers at all.

## References

- `README.md`, section "1. Index spaces and cuts"
- `distlayout/region.py`: `Domain`, `Box`, `IndexSet`, `linearize`, `delinearize`
- `tests/test_domains.py`
- `examples/domains.py`
