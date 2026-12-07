# 6 · Chaining decisions

!!! abstract "In this chapter you will"
    - build a map from pieces to workers as a chain of two decisions with `compose`;
    - name every end of the chain with a `Domain`, so the library checks each junction;
    - ask a chain backwards: `preimage`, `is_bijective`, `inverse`;
    - replace one decision with `Composed.replace` and keep the other unchanged.

## The idea

In chapter 3 one map sent each piece straight to a worker. Real assignments are often **two decisions made for different reasons**: first an order of the pieces (to balance work, or to follow a space-filling curve), then a rule that deals that order onto the workers (to match the machine). Written as one expression, the two are fused and neither can be changed alone. Written as a **composition**, each stays a separate object.

```mermaid
flowchart LR
    P["pieces<br/>Domain((4, 2), 'pieces')"] -- "shift: (t0 + 1) mod 4" --> S["slots<br/>Domain((4, 2), 'slots')"]
    S -- "deal: slot (a, b) → worker (a, b)" --> W["workers<br/>Domain((4, 2), 'workers')"]
```

`compose(shift, deal)` applies `shift` first, then `deal`. Here `shift` moves every piece one row down the grid of slots, wrapping around, and `deal` gives slot `(a, b)` to worker `(a, b)`. Piece `P(0,0)`, the top-left 3×4 block of the plate, ends at worker `10`; piece `P(3,0)` wraps around to worker `00`.

**Named endpoints.** `m.on(source, destination)` states which spaces a rule connects; the result is a `BoundMap`. `Domain((4, 2), "slots")` and `Domain((4, 2), "workers")` have the same shape but are different spaces, and the name is how the library tells them apart. At every junction of a chain the shapes must agree, and the names too, under one rule:

| Producer's end | Consumer's start | Accepted? |
|---|---|---|
| `"slots"` | `"slots"` | yes |
| `"workers"` | `"pieces"` | no, the names differ |
| anonymous | `"slots"` | **no**: a named start never accepts an anonymous end |
| `"slots"` | anonymous | yes: an anonymous start accepts anything of its shape |

So naming a map's side is a promise you can rely on: nothing unnamed can slip into it. The cut's pieces are anonymous unless you name them, which is why the bound layout says `Layout(CUT, chain, pieces="pieces")`.

**Reverse queries.** A forward map answers "where does this piece go?". A bound chain also answers the questions a scheduler asks: `preimage(worker)` lists the pieces that land on a worker, `is_bijective()` says whether every worker gets exactly one piece, and `inverse()` returns the map back, from workers to pieces, or refuses with the reason.

**One flat map for the consumers.** `flat()` substitutes the parts into one `OwnerMap`: `((t0 + 1) mod 4) floordiv 2` after the deal is replaced. Text output, the explorer and AIR read this flat form; the chain itself stays in `view.mapping`.

## The code

```python
--8<-- "06_compose/run.py:chain"
```

```python
--8<-- "06_compose/run.py:queries"
```

```python
--8<-- "06_compose/run.py:bind"
```

```python
--8<-- "06_compose/run.py:replace_second"
```

| Line | Meaning |
|---|---|
| `.on(PIECES, SLOTS)` | the same rule, bound to named spaces; queries outside `PIECES` raise `IndexError` |
| `compose(shift, deal)` | checks the junction `slots` once, here, and keeps both parts in `chain.parts` |
| `chain.inverse()` | a `BoundMap` from `workers` to `pieces`, built only because the chain is a bijection |
| `Layout(CUT, chain, pieces="pieces")` | names the cut's piece domain so the chain's named source accepts it |
| `chain.replace(1, pairs)` | a new composition: part 1 replaced, part 0 the very same object, junctions checked again |

## Run it

```bash
python3 tutorial/06_compose/run.py
```

=== "Output"

    ```text
    --8<-- "06_compose/output.txt"
    ```

=== "Full script"

    ```python
    --8<-- "06_compose/run.py"
    ```

Section 3 binds the chain to the plate: worker `10` holds piece `P(0,0)`, `[0:3, 0:4)`, and the test element `(5, 2)` now belongs to worker `20`. Section 4 replaces the permutation by a reversal and keeps the deal. Section 5 does the opposite: it keeps the permutation and replaces the deal by one that gives **two slots to each worker of the top half** of the grid. That chain is no longer a bijection: worker `00` gets the pieces `(0, 0)` and `(3, 0)`, and the workers `20, 21, 30, 31` get nothing.

## The figure

Two figures, the same cut, the same permutation; only the deal differs. Both are drawn by `visualize` from the bound views (axis 0 down, axis 1 across). In the first every worker card names one piece, shifted by one row. In the second the four top cards hold two pieces each, stacked as tiles in one local buffer, and the four bottom cards are empty.

**Before:** `compose(shift, deal)`.

<iframe class="figure" src="before.html"></iframe>

[Open the figure full size](before.html){target=_blank}

**After** `chain.replace(1, pairs)`:

<iframe class="figure" src="after.html"></iframe>

[Open the figure full size](after.html){target=_blank}

## What the library refuses

Section 6 of the output shows six refusals:

- **`paired.inverse()`**: two pieces go to one worker, so "the piece of worker 10" is not one piece. The message names the first collision it finds.
- **`chain.replace(0, anonymous)`**: the new permutation has no named destination, and the deal's start is the named `slots`. The library cannot know the anonymous 4×2 space is the slots, so it refuses rather than assume (rule R4 in the message).
- **`compose(deal, shift)`**: the order is wrong; `workers` are not `pieces` although both are 4×2 (R2).
- **`bind(A, Layout(CUT, chain))`**: the same rule at the other end of the chain: the chain starts at the named `pieces`, the cut's pieces are anonymous until `pieces="pieces"` names them.
- **`compose(rows, deal)`** raises `NotImplementedError`: a replicating map sends one source point to several places, so composing after it would compose relations, not functions. Only the last part of a chain may replicate.
- **`chain.primary((4, 0))`**: a bound map knows its source, so a piece outside it is an `IndexError`, not a wrapped-around answer.

## Pitfalls

- **Name both sides or neither.** A named map next to an anonymous one is refused at the junction. Give the replacement the same `.on(...)` as the part it replaces.
- **`compose(a, b)` means `a` first.** It reads left to right, like a pipeline, not like mathematical `a ∘ b`.
- **`flat()` is a view of the chain, not the chain.** Edit the parts with `replace`; the flat form is for consumers that read one map.
- **A non-bijective deal is legal.** `bind` accepts it; idle workers and stacked pieces are a fact about the layout, which chapter 8 checks when you ask.

## Next

[Chapter 7](../07_hierarchy/index.md) puts a whole layout inside every piece: two levels of memory, L2 and L1.

## References

- `README.md`, section "2. Mapping: which PE holds each piece" (`compose`, `.on`, the endpoint rule)
- `distlayout/composition.py`: `compose`, `Composed`, `BoundMap`
- `tests/test_maps.py`
- `examples/maps.py`
