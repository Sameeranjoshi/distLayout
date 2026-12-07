"""Chapter 3, handing out pieces: who gets which piece.

    python3 tutorial/03_maps/run.py [figure directory]

Eight logical workers, Grid((4, 2)), receive the pieces of chapter 2's cut. A
map is a rule from piece coordinates to worker coordinates. It is unbound: it
does not know the plate, only piece ids, so this chapter never calls bind
(chapter 4 does). This script prints what the chapter states and checks every
number it prints. With a directory argument it also writes the chapter's
figures there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout
sys.path.insert(0, str(HERE.parent))          # tutorial/, for figures

from distlayout import (Block, Decomposition, Grid, Map, OwnerMap, Replicate, TableMap,  # noqa: E402
                        block_cyclic, cyclic, skew)

import figures  # noqa: E402


def short(coord):
    """A piece or worker id printed the repository's way: (1, 0) -> "10"."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def assignment(cut, rule, shape):
    """Every piece of ``cut`` on ``shape`` with the worker ``rule`` sends it to, as "piece->worker" text."""
    parts = []
    for pid in cut.partitions(shape=shape):
        parts.append(f"{short(pid)}->{short(rule.primary(pid=pid))}")
    return " ".join(parts)


def owner_picture(cut, rule, shape, workers, title):
    """The plate with each cell coloured and labelled by the worker its piece goes to: cell -> piece -> worker."""

    def worker_of(cell):
        return rule.primary(pid=cut.partition_of(index=cell, shape=shape))

    def label(cell):
        return short(worker_of(cell))

    def color(cell):
        return figures.color_of(worker_of(cell), workers)

    on_axis0 = set()
    on_axis1 = set()
    for pid in cut.partitions(shape=shape):
        box = cut.region(pid=pid, shape=shape)
        on_axis0.add(box.offset[0])
        on_axis1.add(box.offset[1])
    on_axis0.discard(0)
    on_axis1.discard(0)
    return figures.grid_svg(shape, label, color, cuts=(sorted(on_axis0), sorted(on_axis1)), title=title)


def main(argv):
    out = argv[0] if argv else None
    plate = (12, 8)
    cut = Decomposition(                                    # chapter 2: 8 pieces (t0, t1) of 3 rows x 4 columns
        Block(axis=0, parts=4),
        Block(axis=1, parts=2),
    )

    # --8<-- [start:grid]
    print("== 1. Eight workers")
    W = Grid(shape=(4, 2))                                  # logical workers, not physical PEs
    workers = list(W.coords())                              # C order: (0, 0), (0, 1), (1, 0), ...
    number = W.linearize(coord=(1, 0))
    print(f"   Grid((4, 2)): rank {W.rank}, {W.size} workers; worker (1, 0) is number {number}")
    # --8<-- [end:grid]
    assert W.rank == 2 and W.size == 8 and number == 2
    assert workers[:3] == [(0, 0), (0, 1), (1, 0)]

    # --8<-- [start:identity]
    print("\n== 2. Map: piece coordinate k goes to grid axis g")
    same = Map(
        grid=W,
        place={0: 0, 1: 1},                                 # t0 -> axis 0, t1 -> axis 1
    )
    same.check(num_parts=cut.num_parts(shape=plate))        # 4 x 2 pieces fit a 4 x 2 grid
    print(f"   piece (1, 0) -> worker {same.primary(pid=(1, 0))}")
    print(f"   {assignment(cut, same, plate)}")
    # --8<-- [end:identity]
    assert same.primary(pid=(1, 0)) == (1, 0)
    for pid in cut.partitions(shape=plate):
        assert same.primary(pid=pid) == pid

    # --8<-- [start:replicate]
    print("\n== 3. Replication: a grid axis that holds copies")
    bands = Decomposition(Block(axis=0, parts=4))           # 4 bands of 3 rows x 8 columns, one coordinate t0
    copies = Map(
        grid=W,
        place={0: 0},                                       # t0 -> axis 0
        replicate=[1],                                      # axis 1 holds copies
    )
    copies.check(num_parts=bands.num_parts(shape=plate))
    primary, holders = copies.pes_of(pid=(1,))
    print(f"   band (1,): primary {primary}, holders {holders}")
    print(f"   is (1, 1) a primary? {copies.is_primary(pe=(1, 1))}")
    # --8<-- [end:replicate]
    assert primary == (1, 0) and holders == ((1, 0), (1, 1))
    assert not copies.is_primary(pe=(1, 1)) and copies.is_primary(pe=(1, 0))

    # --8<-- [start:owner]
    print("\n== 4. OwnerMap: worker coordinates as expressions in t0, t1")
    skewed = OwnerMap(
        grid=W,
        exprs={
            0: "(t0 + t1) mod 4",                           # the right column of pieces rotated by one
            1: "t1",
        },
    )
    skewed.check(num_parts=cut.num_parts(shape=plate))      # every expression lands inside the grid
    print(f"   {skewed!r}")
    print(f"   piece (1, 1) -> worker {skewed.primary(pid=(1, 1))}, piece (3, 1) -> {skewed.primary(pid=(3, 1))}")
    print(f"   {assignment(cut, skewed, plate)}")
    # --8<-- [end:owner]
    assert skewed.primary(pid=(1, 1)) == (2, 1) and skewed.primary(pid=(3, 1)) == (0, 1)
    assert skewed.primary(pid=(1, 0)) == (1, 0)

    # --8<-- [start:recipes]
    print("\n== 5. Recipes: a cut and an owner map together, on a 1-D grid")
    recipes = [
        ("cyclic(12, 4)", cyclic(n=12, parts=4)),
        ("block_cyclic(12, 3, 4)", block_cyclic(n=12, block=3, parts=4)),
        ("skew((12, 8), 4)", skew(shape=plate, parts=4)),
    ]
    for name, (rcut, rmap) in recipes:
        print(f"   {name:<23} {rcut!r} + {rmap!r}")
    single_rows, deal = cyclic(n=12, parts=4)               # axis 0 cut into 12 pieces of one row each
    dealt = []
    for i in range(12):
        piece = single_rows.partition_of(index=(i, 0), shape=plate)
        dealt.append(deal.primary(pid=piece)[0])
    print(f"   cyclic: row i -> worker {dealt}")
    # --8<-- [end:recipes]
    assert dealt == [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
    assert block_cyclic(n=12, block=3, parts=4)[0].num_parts(shape=plate) == (4,)
    assert skew(shape=plate, parts=4)[0].num_parts(shape=plate) == (12, 8)

    # --8<-- [start:cyclic2d]
    print("\n== 6. Cyclic on the 8 workers: several pieces per worker")
    halves = Decomposition(                                 # each row cut in two: 12 x 2 pieces of 1 row x 4 columns
        Block(axis=0, parts=12),
        Block(axis=1, parts=2),
    )
    dealt2d = OwnerMap(
        grid=W,
        exprs={0: "t0 mod 4", 1: "t1"},
    )
    dealt2d.check(num_parts=halves.num_parts(shape=plate))
    count = {}
    mine = []                                               # the pieces worker (1, 0) gets
    for pid in halves.partitions(shape=plate):
        worker = dealt2d.primary(pid=pid)
        count[worker] = count.get(worker, 0) + 1
        if worker == (1, 0):
            mine.append(pid)
    total = halves.partition_domain(shape=plate).size
    size = halves.region(pid=(0, 0), shape=plate).size
    print(f"   {total} pieces of size {size}; worker (1, 0) gets {count[(1, 0)]}; "
          f"every worker gets {sorted(set(count.values()))}")
    print(f"   worker (1, 0) gets pieces {mine}: rows 1, 5 and 9, left half")
    # --8<-- [end:cyclic2d]
    assert mine == [(1, 0), (5, 0), (9, 0)]
    assert total == 24 and size == (1, 4)
    assert count[(1, 0)] == 3 and set(count.values()) == {3} and len(count) == 8

    # --8<-- [start:table]
    print("\n== 7. TableMap: any assignment, written out")
    columns = Decomposition(Block(axis=1, parts=8))         # 8 columns of 12 rows x 1, one coordinate t0
    table = TableMap(
        grid=W,
        table=[0, 2, 4, 6, 1, 3, 5, 7],                     # column k -> worker with that linear number
    )
    table.check(num_parts=columns.num_parts(shape=plate))
    print(f"   {table!r}: column 1 -> worker {table.primary(pid=(1,))}, column 4 -> {table.primary(pid=(4,))}")
    # --8<-- [end:table]
    assert table.primary(pid=(1,)) == (1, 0) and table.primary(pid=(4,)) == (0, 1)

    # --8<-- [start:everyone]
    print("\n== 8. Replicate: everybody holds everything")
    whole = Decomposition()                                 # no rule: one piece, ()
    everyone = Replicate(grid=W)                            # every grid axis replicated
    everyone.check(num_parts=whole.num_parts(shape=plate))
    primary, holders = everyone.pes_of(pid=())
    print(f"   piece (): primary {primary}, {len(holders)} holders")
    # --8<-- [end:everyone]
    assert primary == (0, 0) and len(holders) == 8 and everyone.replicate == (0, 1)

    # --8<-- [start:unbound]
    print("\n== 9. A map is an unbound rule")
    far_away = same.primary(pid=(7, 0))
    print(f"   Map(...).primary((7, 0)) = {far_away}   (no piece (7, 0) exists, but the rule does not know)")
    named = same.on(source=cut.partition_domain(shape=plate))   # the same rule with its source fixed (chapter 6)
    try:
        named.primary(pid=(7, 0))
    except IndexError as e:
        print(f"   with its source fixed: IndexError: {e}")
    # --8<-- [end:unbound]
    assert far_away == (7, 0)

    print("\n== 10. What the library refuses")
    attempts = [
        ("Map(W, {0: 0})",
         lambda: Map(grid=W, place={0: 0})),
        ("Map(W, {0: 0, 1: 0})",
         lambda: Map(grid=W, place={0: 0, 1: 0})),
        ("Map(W, {0: 0, 1: 1}, replicate=[1])",
         lambda: Map(grid=W, place={0: 0, 1: 1}, replicate=[1])),
        ("Map(W, {0: 0, 1: 1}).check((5, 2))",
         lambda: same.check(num_parts=(5, 2))),
        ("Map(W, {0: 1, 1: 0}).check((4, 2))",
         lambda: Map(grid=W, place={0: 1, 1: 0}).check(num_parts=(4, 2))),
        ('OwnerMap(W, {0: "t0"})',
         lambda: OwnerMap(grid=W, exprs={0: "t0"})),
        ('OwnerMap(W, {0: "t0 + 1", 1: "t1"}).check((4, 2))',
         lambda: OwnerMap(grid=W, exprs={0: "t0 + 1", 1: "t1"}).check(num_parts=(4, 2))),
        ('OwnerMap(W, {0: "t0 * t1", 1: "t1"})',
         lambda: OwnerMap(grid=W, exprs={0: "t0 * t1", 1: "t1"})),
        ("TableMap(W, [8])",
         lambda: TableMap(grid=W, table=[8])),
        ("TableMap(...).primary((1, 0))",
         lambda: table.primary(pid=(1, 0))),
        ("block_cyclic(12, 5, 4)",
         lambda: block_cyclic(n=12, block=5, parts=4)),
    ]
    for text, attempt in attempts:
        try:
            attempt()
        except (IndexError, ValueError, TypeError, NotImplementedError) as e:
            print(f"   {text:<52} {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")

    figures.write(out, "identity.svg", owner_picture(
        cut, same, plate, workers, "Map(W, {0: 0, 1: 1})"))
    figures.write(out, "skewed.svg", owner_picture(
        cut, skewed, plate, workers, 'skewed: "(t0 + t1) mod 4", "t1"'))
    figures.write(out, "cyclic.svg", owner_picture(
        halves, dealt2d, plate, workers, 'cyclic: "t0 mod 4", "t1"'))
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
