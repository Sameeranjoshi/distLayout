# 2 · Cutting it

!!! abstract "In this chapter you will"
    - cut the 12×8 plate (12 rows, 8 columns) into 8 pieces with a `Decomposition` of two `Block` rules;
    - ask which piece holds a cell, where the cell sits inside it, and go back;
    - number the pieces with their own `Domain`;
    - cut an axis that does not divide, with `UnevenBlock`, and meet an empty piece.

## The idea

Eight workers will share the plate, so the plate must first be split into pieces. This chapter only decides **what the pieces are**. Who receives which piece is the next chapter's question, and the two are kept apart on purpose.

**A cut knows nothing about workers.** `Decomposition(Block(0, 4), Block(1, 2))` says "split axis 0 (the 12 rows) into 4 equal parts and axis 1 (the 8 columns) into 2". It holds no grid, no worker, not even the plate: it is a rule that you apply to a shape. Because of that, the same cut can later be handed out in many different ways (chapter 3), reused for an iteration space instead of data (chapter 10), or applied to a bigger plate unchanged.

### One rule per axis

Each rule cuts one axis into contiguous parts. A piece is named by one part number per rule, in rule order, so the pieces of our cut are `(t0, t1)` with `t0` in `0..3` and `t1` in `0..1`:

```text
          j →  0 1 2 3 | 4 5 6 7
   i  0-2      (0, 0)  | (0, 1)         Block(0, 4): 12 / 4 = 3 rows per band
   ↓  3-5      (1, 0)  | (1, 1)         Block(1, 2):  8 / 2 = 4 columns per half
      6-8      (2, 0)  | (2, 1)
      9-11     (3, 0)  | (3, 1)
```

`Block(0, 4)` makes **4 horizontal bands of 3 rows**; `Block(1, 2)` splits each band into a left and a right half of 4 columns. Piece `(1, 0)` is the box `[3:6, 0:4)`: rows 3 to 5, columns 0 to 3, the second band, left half. It is the same block chapter 1 marked in blue.

### Three questions a cut answers alone

For our test cell `(5, 2)`:

| Question | Method | Answer |
|---|---|---|
| Which piece holds it? | `partition_of((5, 2), shape)` | `(1, 0)` |
| What does that piece cover? | `region((1, 0), shape)` | `[3:6, 0:4)` |
| Where is the cell inside the piece? | `local_index((5, 2), shape)` | `(2, 2)` = `(5 - 3, 2 - 0)` |
| And back? | `global_index((1, 0), (2, 2), shape)` | `(5, 2)` |

Every one of these takes the plate's **shape** as an argument and nothing else. That is the precise meaning of "a cut knows nothing about workers".

### The pieces are a domain too

`partition_domain(shape)` returns the piece ids as an ordinary `Domain((4, 2))`. Everything from chapter 1 applies to it: piece `(1, 0)` has linear number 2 in C order and 1 in F order. Chapter 3 will map *this* domain onto the workers, so it matters that it is a domain like any other.

### When the extent does not divide

`Block` promises equal parts. Twelve cells do not split into 5 equal parts, and the library does not round silently: it says so and suggests `UnevenBlock`. With `UnevenBlock` you say **where the remainder goes**:

| Rule | Sizes on 12 | How |
|---|---|---|
| `UnevenBlock(0, parts=5)` (`"balanced"`) | 3, 3, 2, 2, 2 | the first `12 % 5 = 2` parts get one extra cell |
| `UnevenBlock(0, parts=5, policy="tail")` | 3, 3, 3, 3, 0 | every part `ceil(12 / 5) = 3`, the last gets what is left |
| `UnevenBlock(0, sizes=(4, 4, 2, 1, 1))` | 4, 4, 2, 1, 1 | exactly as given; they must sum to 12 |

The tail policy shows something easy to miss: **a piece can be empty**. Piece `(4, 0)` of the tail cut is `[12:12, 0:4)`, volume 0. It still exists, it still has an id, and later it may still be assigned to a worker who then holds nothing. No cell ever lands in it: the last cell `(11, 7)` is in piece `(3, 1)`.

## The code

```python
--8<-- "02_cuts/run.py:cut"
```

```python
--8<-- "02_cuts/run.py:queries"
```

```python
--8<-- "02_cuts/run.py:pieces"
```

```python
--8<-- "02_cuts/run.py:noworkers"
```

```python
--8<-- "02_cuts/run.py:uneven"
```

```python
--8<-- "02_cuts/run.py:empty"
```

| Line | Meaning |
|---|---|
| `Block(0, 4)` | Axis 0 (rows) into 4 equal parts. The first argument is the **axis**, the second the number of parts, not their size. |
| `cut.partition_of((5, 2), A.shape)` | The shape is passed on every query; the cut stores none. |
| `cut.local_index(...)` | The cell's offset from the piece's corner. It needs no worker: it is a property of the cut. |
| `cut.partition_domain(A.shape)` | Piece ids as a `Domain`, after checking that the cut fits the shape. |
| `cut.region((1, 0), big)` | The same object on a 24×16 plate: pieces are now 6 rows by 8 columns. |
| `Decomposition(Block(0, 5))` | Accepted: the rule cannot know yet that it will meet 12. |

## Run it

```bash
python3 tutorial/02_cuts/run.py
```

=== "Output"

    ```text
    --8<-- "02_cuts/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "02_cuts/run.py"
    ```

## The figure

Each cell shows the id of the piece that holds it, computed by `partition_of`; thick lines are the piece boundaries, computed by `region`.

![The plate cut into 4 x 2 pieces](cut.svg)

Two uneven cuts of axis 0 into 5 bands (axis 1 still into 2 halves). On the left the remainder is spread over the first bands: two bands of 3 rows, then three of 2. On the right every visible band has 3 rows and the fifth band, pieces `40` / `41`, is empty, so it never appears on the plate.

<div class="grid-2" markdown>

![Balanced](balanced.svg)

![Tail](tail.svg)

</div>

## What the library refuses

The last section of the output lists the refusals. Each says what is wrong, never fixes it silently:

- **`Block(0, 5)` on 12** is refused with "use UnevenBlock to place the remainder". Rounding would change the logical plate or hide which pieces are short; deciding that is your job, so the library makes you say it with `UnevenBlock`. The refusal comes when the cut first meets the extent (`region`, `partition_of`, `check`, `partition_domain`, or `bind` in chapter 4), not when `Block(0, 5)` is written.
- **Explicit sizes must sum to the extent**: `(4, 4, 2)` covers 10 of 12 cells, which would leave cells in no piece.
- **`parts=` and `sizes=` together** are ambiguous, so `UnevenBlock` takes exactly one.
- **Two rules on one axis** would make a cell belong to two pieces at once.
- **A rule on a missing axis** (axis 2 of a 2-D plate) is refused when the shape is known.
- **A local index outside its piece** has no global position. For an empty piece, *every* local index is outside.

## Pitfalls

- **`Block(axis, parts)`, not `Block(parts, size)`.** `Block(1, 2)` cuts axis 1 (the columns) into two halves; it does not make pieces of size 2.
- **Counting parts is not checking.** `num_parts` and `partitions` report 5 parts for `Block(0, 5)` on 12 without complaint; call `check(shape)` (or any region query) to be told the cut does not fit.
- **`"tail"` can create empty pieces.** 12 over 5 with `policy="tail"` is 3, 3, 3, 3, 0. If you wanted five non-empty parts, use the balanced default.
- **Piece-local is not worker-local.** `cut.local_index` is the offset inside a piece. After binding (chapter 4), a worker that holds several pieces gets an extra slot coordinate in front.

## Next

[Chapter 3](../03_maps/index.md) hands the 8 pieces to the 8 workers, and shows that this is a separate decision with many possible answers.

## References

- `README.md`, section "1. Index spaces and cuts"
- `distlayout/decomposition.py`: `Block`, `UnevenBlock`, `Decomposition`, `AxisRule.check`
- `tests/test_domains.py`, `tests/test_core.py`
- `examples/domains.py`
