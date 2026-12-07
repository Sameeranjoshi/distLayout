"""Chapter 6, chaining decisions: pieces -> slots -> workers.

    python3 tutorial/06_compose/run.py [figure directory]

The plate is cut into the 4x2 pieces of the running example. Instead of one
map from pieces to workers, the script chains two decisions: a permutation of
the pieces into slots, then a deal of the slots onto the 4x2 workers. Each
endpoint is a named Domain, so the library checks every junction. Then one
decision is replaced and the other kept. The script prints what the chapter
states and checks every number it prints. With a directory argument it also
writes the chapter's figures there (before.html, after.html).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, DataSource, Decomposition, Domain, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        bind, compose)
from distlayout.viz import visualize  # noqa: E402


def short(coord):
    """Worker (1, 0) is printed 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def show_owners(chain):
    """The worker of every piece, drawn as the 4x2 piece grid (axis 0 down, axis 1 across).

    Pieces are printed P(a,b), as the figures print them; workers ab.
    """
    for row in range(4):
        line = ""
        for col in range(2):
            line += f"   P({row},{col}) -> {short(chain.primary(pid=(row, col)))}"
        print(line)


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:chain]
    PIECES = Domain(shape=(4, 2), name="pieces")
    SLOTS = Domain(shape=(4, 2), name="slots")
    WORKERS = Domain(shape=(4, 2), name="workers")
    shift = OwnerMap(
        grid=Grid(shape=(4, 2)),
        exprs={0: "(t0 + 1) mod 4", 1: "t1"},         # grid axis 0 = piece row + 1 mod 4; axis 1 = piece column
    ).on(source=PIECES, destination=SLOTS)            # a permutation
    deal = Map(
        grid=Grid(shape=(4, 2)),
        place={0: 0, 1: 1},
    ).on(source=SLOTS, destination=WORKERS)           # slot (a, b) -> worker (a, b)
    chain = compose(shift, deal)                      # shift first, then deal
    print("== 1. Two decisions chained: pieces -> slots -> workers")
    names = []
    for d in chain.domains:
        names.append(d.name)
    print(f"   junctions {' -> '.join(names)}; source {chain.source!r}")
    show_owners(chain)
    # --8<-- [end:chain]
    assert names == ["pieces", "slots", "workers"]
    assert chain.primary(pid=(0, 0)) == (1, 0) and chain.primary(pid=(3, 1)) == (0, 1)

    # --8<-- [start:queries]
    print("\n== 2. Reverse queries")
    print(f"   preimage of worker 10: pieces {chain.preimage(coord=(1, 0))}")
    print(f"   is_bijective: {chain.is_bijective()}")
    back = chain.inverse()                                       # a BoundMap from workers to pieces
    print(f"   inverse: {back.source.name} -> {back.destination.name}; worker 10 -> piece {back.primary(pid=(1, 0))}")
    print(f"   flat: {chain.flat()!r}")
    # --8<-- [end:queries]
    assert chain.preimage(coord=(1, 0)) == ((0, 0),) and chain.is_bijective()
    assert back.primary(pid=(1, 0)) == (0, 0)
    same_map = OwnerMap(
        grid=Grid(shape=(4, 2)),
        exprs={0: "(t0 + 1) mod 4", 1: "t1"},
    )
    assert chain.flat().exprs() == same_map.exprs()

    # --8<-- [start:bind]
    A = DataSource(
        handle=None,
        global_shape=(12, 8),
    )
    CUT = Decomposition(
        Block(axis=0, parts=4),
        Block(axis=1, parts=2),
    )
    view = bind(
        A,
        Layout(
            cut=CUT,
            map=chain,
            pieces="pieces",                          # name the cut's pieces to match the map's source domain
        ),
    )
    print("\n== 3. Bound to the plate")
    print(f"   worker 10 holds {view.held_regions(pe=(1, 0))[0]}; (5, 2) is in piece "
          f"P{view.partition_of(index=(5, 2))}, owned by {short(view.primary_owner(index=(5, 2)))}")
    print(f"   the view keeps the chain: {view.mapping is chain}")
    # --8<-- [end:bind]
    assert str(view.held_regions(pe=(1, 0))[0]) == "[0:3, 0:4)"
    assert view.partition_of(index=(5, 2)) == (1, 0) and view.primary_owner(index=(5, 2)) == (2, 0)
    assert view.mapping is chain

    # --8<-- [start:replace_first]
    reverse = OwnerMap(
        grid=Grid(shape=(4, 2)),
        exprs={0: "3 - t0", 1: "t1"},                 # reverse the piece rows
    ).on(source=PIECES, destination=SLOTS)
    flipped = chain.replace(i=0, part=reverse)                         # new permutation, the same deal
    print("\n== 4. Replace part 0 (the permutation); part 1 is the same object")
    print(f"   deal kept: {flipped.parts[1] is deal}; bijective: {flipped.is_bijective()}")
    show_owners(flipped)
    # --8<-- [end:replace_first]
    assert flipped.parts[1] is deal and flipped.is_bijective()
    assert flipped.primary(pid=(0, 0)) == (3, 0) and flipped.primary(pid=(1, 0)) == (2, 0)

    # --8<-- [start:replace_second]
    pairs = OwnerMap(
        grid=Grid(shape=(4, 2)),
        exprs={0: "t0 floordiv 2", 1: "t1"},          # two slots per worker along axis 0
    ).on(source=SLOTS, destination=WORKERS)
    paired = chain.replace(i=1, part=pairs)                            # the same permutation, a new deal
    print("\n== 5. Replace part 1 (the deal); part 0 is the same object")
    print(f"   permutation kept: {paired.parts[0] is shift}; bijective: {paired.is_bijective()}")
    print(f"   preimage of worker 00: {paired.preimage(coord=(0, 0))}; of worker 20: {paired.preimage(coord=(2, 0))}")
    print(f"   flat: {paired.flat()!r}")
    after = bind(
        A,
        Layout(
            cut=CUT,
            map=paired,
            pieces="pieces",
        ),
    )
    idle = []
    for w in after.grid.coords():
        if not after.held_regions(pe=w):
            idle.append(short(w))
    print(f"   workers holding nothing: {', '.join(idle)}")
    # --8<-- [end:replace_second]
    assert paired.parts[0] is shift and not paired.is_bijective()
    assert paired.preimage(coord=(0, 0)) == ((0, 0), (3, 0)) and paired.preimage(coord=(2, 0)) == ()
    assert idle == ["20", "21", "30", "31"]

    print("\n== 6. What the library refuses")
    anonymous = OwnerMap(
        grid=Grid(shape=(4, 2)),
        exprs={0: "3 - t0", 1: "t1"},
    )                                                 # no .on: anonymous ends
    rows = Map(
        grid=Grid(shape=(4, 2)),
        place={0: 0},
        replicate=[1],
    ).on(source=Domain(shape=4, name="rows"), destination=SLOTS)
    attempts = [("paired.inverse()", lambda: paired.inverse()),
                ("chain.replace(0, anonymous)", lambda: chain.replace(i=0, part=anonymous)),
                ("compose(deal, shift)", lambda: compose(deal, shift)),
                ("bind(A, Layout(CUT, chain))", lambda: bind(A, Layout(cut=CUT, map=chain))),
                ("compose(rows, deal)", lambda: compose(rows, deal)),
                ("chain.primary((4, 0))", lambda: chain.primary(pid=(4, 0)))]
    for text, attempt in attempts:
        try:
            attempt()
        except (IndexError, ValueError, NotImplementedError) as e:
            print(f"   {text:<29} {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")

    if out is not None:
        visualize(
            views={"before": view},
            labels={"before": "compose(shift, deal)"},
            title="Chapter 6: pieces -> slots -> workers",
            filename=f"{out}/before.html",
        )
        visualize(
            views={"after": after},
            labels={"after": "compose(shift, pairs)"},
            title="Chapter 6: the deal replaced",
            filename=f"{out}/after.html",
        )
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
