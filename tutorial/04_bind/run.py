"""Chapter 4, attaching to data: who owns A[5, 2], and where is it locally?

    python3 tutorial/04_bind/run.py [figure directory]

A Layout pairs chapter 2's cut with chapter 3's map. bind attaches it to the
plate's data and returns a DistributedView, which answers ownership and index
questions. Binding copies nothing: it is metadata over a buffer that already
exists. This script prints what the chapter states and checks every number it
prints. With a directory argument it also writes the chapter's figure there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        UnevenBlock, bind)
from distlayout.viz import visualize  # noqa: E402


def main(argv):
    out = argv[0] if argv else None
    W = Grid((4, 2))

    # --8<-- [start:bind]
    print("== 1. A source, a layout, a view")
    A = DataSource(None, (12, 8))                     # the plate's buffer; None is a stand-in handle
    layout = Layout(Decomposition(Block(0, 4), Block(1, 2)), Map(W, {0: 0, 1: 1}))
    view = bind(A, layout)                            # checks the cut against (12, 8), the map against 4 x 2 pieces
    print(f"   source window {A.window}, global {A.is_global}; view.layout is the layout: {view.layout is layout}")
    # --8<-- [end:bind]
    assert str(A.window) == "[0:12, 0:8)" and A.is_global
    assert view.layout is layout and view.decomposition is layout.cut and view.mapping is layout.map

    # --8<-- [start:owner]
    print("\n== 2. Who owns A[5, 2]?")
    print(f"   primary_owner {view.primary_owner((5, 2))}, holders {view.holders((5, 2))}")
    print(f"   is_local at (1, 0): {view.is_local((5, 2), (1, 0))}, at (0, 0): {view.is_local((5, 2), (0, 0))}")
    # --8<-- [end:owner]
    assert view.primary_owner((5, 2)) == (1, 0) and view.holders((5, 2)) == ((1, 0),)
    assert view.is_local((5, 2), (1, 0)) and not view.is_local((5, 2), (0, 0))

    # --8<-- [start:held]
    print("\n== 3. What does worker (1, 0) hold?")
    print(f"   held_region {view.held_region((1, 0))}, owned_region {view.owned_region((1, 0))}")
    print(f"   local_shape {view.local_shape((1, 0))}, max_local_shape {view.max_local_shape()}")
    # --8<-- [end:held]
    assert str(view.held_region((1, 0))) == "[3:6, 0:4)" and view.owned_region((1, 0)) == view.held_region((1, 0))
    assert view.local_shape((1, 0)) == (3, 4) and view.max_local_shape() == (3, 4)

    # --8<-- [start:index]
    print("\n== 4. Where is A[5, 2] in its owner's buffer?")
    local = view.local_index((5, 2), (1, 0))
    print(f"   local_index {local}; global_index({local}, (1, 0)) = {view.global_index(local, (1, 0))}")
    # --8<-- [end:index]
    assert local == (2, 2) and view.global_index(local, (1, 0)) == (5, 2)

    # --8<-- [start:check]
    print("\n== 5. Check it, print it")
    view.validate()                                   # every cell: one piece, owner holds it, indices round-trip
    print("   validate(): passed")
    print("   " + view.table().replace("\n", "\n   "))
    print(f"   {view.to_attr()}")
    # --8<-- [end:check]
    assert view.table().count("  primary") == 8
    assert "place = [0 -> g0, 1 -> g1], replicate = []" in view.to_attr()

    # --8<-- [start:replicated]
    print("\n== 6. With copies: 4 bands, grid axis 1 replicated")
    copies = bind(A, Layout(Decomposition(Block(0, 4)), Map(W, {0: 0}, replicate=[1])))
    print(f"   holders of A[5, 2]: {copies.holders((5, 2))}, primary {copies.primary_owner((5, 2))}")
    print(f"   worker (1, 1): held_region {copies.held_region((1, 1))}, owned_region {copies.owned_region((1, 1))}, "
          f"local_index of A[5, 2] {copies.local_index((5, 2), (1, 1))}")
    copies.validate()
    print(f"   {copies.to_attr()}")
    # --8<-- [end:replicated]
    assert copies.holders((5, 2)) == ((1, 0), (1, 1)) and copies.primary_owner((5, 2)) == (1, 0)
    assert str(copies.held_region((1, 1))) == "[3:6, 0:8)" and copies.owned_region((1, 1)) is None
    assert copies.local_index((5, 2), (1, 1)) == (2, 2)
    roles = []
    for line in copies.table().splitlines()[1:]:
        roles.append(line.split()[-1])
    assert roles == ["primary", "replica"] * 4

    # --8<-- [start:uneven]
    print("\n== 7. Uneven pieces: exact local shapes, one allocation size")
    uneven = bind(A, Layout(Decomposition(UnevenBlock(0, sizes=(4, 4, 2, 2)), Block(1, 2)), Map(W, {0: 0, 1: 1})))
    print(f"   local_shape at (0, 0) {uneven.local_shape((0, 0))}, at (3, 0) {uneven.local_shape((3, 0))}; "
          f"max_local_shape {uneven.max_local_shape()}")
    print(f"   A[5, 2] is owned by {uneven.primary_owner((5, 2))} at {uneven.local_index((5, 2), (1, 0))}")
    # --8<-- [end:uneven]
    assert uneven.local_shape((0, 0)) == (4, 4) and uneven.local_shape((3, 0)) == (2, 4)
    assert uneven.max_local_shape() == (4, 4)
    assert uneven.primary_owner((5, 2)) == (1, 0) and uneven.local_index((5, 2), (1, 0)) == (1, 2)

    # --8<-- [start:stacked]
    print("\n== 8. Several pieces per worker: a stack of tiles")
    dealt = bind(A, Layout(Decomposition(Block(0, 12), Block(1, 2)), OwnerMap(W, {0: "t0 mod 4", 1: "t1"})))
    print(f"   worker (1, 0) holds pieces {dealt.pieces_at((1, 0))}; local_shape {dealt.local_shape((1, 0))}")
    print(f"   A[5, 2] is at {dealt.local_index((5, 2), (1, 0))}: slot 1, then (0, 2) inside the tile")
    # --8<-- [end:stacked]
    assert dealt.pieces_at((1, 0)) == ((1, 0), (5, 0), (9, 0))
    assert dealt.local_shape((1, 0)) == (3, 1, 4) and dealt.local_index((5, 2), (1, 0)) == (1, 0, 2)
    dealt.validate()

    print("\n== 9. What the library refuses")
    attempts = [("bind(A, Layout(Decomposition(Block(0, 5), Block(1, 2)), ...))",
                 lambda: bind(A, Layout(Decomposition(Block(0, 5), Block(1, 2)), Map(W, {0: 0, 1: 1})))),
                ("bind(A, Layout(Decomposition(Block(0, 6), Block(1, 2)), ...))",
                 lambda: bind(A, Layout(Decomposition(Block(0, 6), Block(1, 2)), Map(W, {0: 0, 1: 1})))),
                ("bind(None, layout)", lambda: bind(None, layout)),
                ("DataSource(None, (12, 8), origin=(10, 0), extent=(4, 8))",
                 lambda: DataSource(None, (12, 8), origin=(10, 0), extent=(4, 8))),
                ("view.local_index((5, 2), (0, 0))", lambda: view.local_index((5, 2), (0, 0))),
                ("view.global_index((3, 0), (1, 0))", lambda: view.global_index((3, 0), (1, 0))),
                ("view.primary_owner((12, 0))", lambda: view.primary_owner((12, 0))),
                ("dealt.held_region((1, 0))", lambda: dealt.held_region((1, 0)))]
    for text, attempt in attempts:
        try:
            attempt()
        except (KeyError, IndexError, ValueError, TypeError) as e:
            message = e.args[0] if isinstance(e, KeyError) else e
            print(f"   {text}\n      {type(e).__name__}: {message}")
        else:
            raise AssertionError(f"{text} was accepted")

    if out is not None:
        visualize({"data": view, "copies": copies},
                  labels={"data": "A: one piece per worker", "copies": "A: bands of rows, grid axis 1 replicated"},
                  title="Chapter 4: the plate bound two ways", filename=f"{out}/figure.html")
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
