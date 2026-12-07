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
    for pid in cut.partitions(shape):
        parts.append(f"{short(pid)}->{short(rule.primary(pid))}")
    return " ".join(parts)


def owner_picture(cut, rule, shape, workers, title):
    """The plate with each cell coloured and labelled by the worker its piece goes to: cell -> piece -> worker."""

    def worker_of(cell):
        return rule.primary(cut.partition_of(cell, shape))

    def label(cell):
        return short(worker_of(cell))

    def color(cell):
        return figures.color_of(worker_of(cell), workers)

    on_axis0 = set()
    on_axis1 = set()
    for pid in cut.partitions(shape):
        box = cut.region(pid, shape)
        on_axis0.add(box.offset[0])
        on_axis1.add(box.offset[1])
    on_axis0.discard(0)
    on_axis1.discard(0)
    return figures.grid_svg(shape, label, color, cuts=(sorted(on_axis0), sorted(on_axis1)), title=title)


def main(argv):
    out = argv[0] if argv else None
    plate = (12, 8)
    cut = Decomposition(Block(0, 4), Block(1, 2))           # chapter 2: 8 pieces (t0, t1) of 3 rows x 4 columns

    # --8<-- [start:grid]
    print("== 1. Eight workers")
    W = Grid((4, 2))                                        # logical workers, not physical PEs
    workers = list(W.coords())                              # C order: (0, 0), (0, 1), (1, 0), ...
    print(f"   Grid((4, 2)): rank {W.rank}, {W.size} workers; worker (1, 0) is number {W.linearize((1, 0))}")
    # --8<-- [end:grid]
    assert W.rank == 2 and W.size == 8 and W.linearize((1, 0)) == 2
    assert workers[:3] == [(0, 0), (0, 1), (1, 0)]

    # --8<-- [start:identity]
    print("\n== 2. Map: piece coordinate k goes to grid axis g")
    same = Map(W, {0: 0, 1: 1})                             # t0 -> axis 0, t1 -> axis 1
    same.check(cut.num_parts(plate))                        # 4 x 2 pieces fit a 4 x 2 grid
    print(f"   piece (1, 0) -> worker {same.primary((1, 0))}")
    print(f"   {assignment(cut, same, plate)}")
    # --8<-- [end:identity]
    assert same.primary((1, 0)) == (1, 0)
    for pid in cut.partitions(plate):
        assert same.primary(pid) == pid

    # --8<-- [start:replicate]
    print("\n== 3. Replication: a grid axis that holds copies")
    bands = Decomposition(Block(0, 4))                      # 4 bands of 3 rows x 8 columns, one coordinate t0
    copies = Map(W, {0: 0}, replicate=[1])                  # t0 -> axis 0; axis 1 holds copies
    copies.check(bands.num_parts(plate))
    primary, holders = copies.pes_of((1,))
    print(f"   band (1,): primary {primary}, holders {holders}")
    print(f"   is (1, 1) a primary? {copies.is_primary((1, 1))}")
    # --8<-- [end:replicate]
    assert primary == (1, 0) and holders == ((1, 0), (1, 1))
    assert not copies.is_primary((1, 1)) and copies.is_primary((1, 0))

    # --8<-- [start:owner]
    print("\n== 4. OwnerMap: worker coordinates as expressions in t0, t1")
    skewed = OwnerMap(W, {0: "(t0 + t1) mod 4", 1: "t1"})  # the right column of pieces rotated by one
    skewed.check(cut.num_parts(plate))                      # every expression lands inside the grid
    print(f"   {skewed!r}")
    print(f"   piece (1, 1) -> worker {skewed.primary((1, 1))}, piece (3, 1) -> {skewed.primary((3, 1))}")
    print(f"   {assignment(cut, skewed, plate)}")
    # --8<-- [end:owner]
    assert skewed.primary((1, 1)) == (2, 1) and skewed.primary((3, 1)) == (0, 1)
    assert skewed.primary((1, 0)) == (1, 0)

    # --8<-- [start:recipes]
    print("\n== 5. Recipes: a cut and an owner map together, on a 1-D grid")
    for name, (rcut, rmap) in (("cyclic(12, 4)", cyclic(12, 4)),
                               ("block_cyclic(12, 3, 4)", block_cyclic(12, 3, 4)),
                               ("skew((12, 8), 4)", skew(plate, 4))):
        print(f"   {name:<23} {rcut!r} + {rmap!r}")
    single_rows, deal = cyclic(12, 4)                       # axis 0 cut into 12 pieces of one row each
    dealt = []
    for i in range(12):
        dealt.append(deal.primary(single_rows.partition_of((i, 0), plate))[0])
    print(f"   cyclic: row i -> worker {dealt}")
    # --8<-- [end:recipes]
    assert dealt == [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
    assert block_cyclic(12, 3, 4)[0].num_parts(plate) == (4,)
    assert skew(plate, 4)[0].num_parts(plate) == (12, 8)

    # --8<-- [start:cyclic2d]
    print("\n== 6. Cyclic on the 8 workers: several pieces per worker")
    halves = Decomposition(Block(0, 12), Block(1, 2))       # each row cut in two: 12 x 2 pieces of 1 row x 4 columns
    dealt2d = OwnerMap(W, {0: "t0 mod 4", 1: "t1"})
    dealt2d.check(halves.num_parts(plate))
    count = {}
    mine = []                                               # the pieces worker (1, 0) gets
    for pid in halves.partitions(plate):
        worker = dealt2d.primary(pid)
        count[worker] = count.get(worker, 0) + 1
        if worker == (1, 0):
            mine.append(pid)
    total = halves.partition_domain(plate).size
    size = halves.region((0, 0), plate).size
    print(f"   {total} pieces of size {size}; worker (1, 0) gets {count[(1, 0)]}; "
          f"every worker gets {sorted(set(count.values()))}")
    print(f"   worker (1, 0) gets pieces {mine}: rows 1, 5 and 9, left half")
    # --8<-- [end:cyclic2d]
    assert mine == [(1, 0), (5, 0), (9, 0)]
    assert total == 24 and size == (1, 4)
    assert count[(1, 0)] == 3 and set(count.values()) == {3} and len(count) == 8

    # --8<-- [start:table]
    print("\n== 7. TableMap: any assignment, written out")
    columns = Decomposition(Block(1, 8))                    # 8 columns of 12 rows x 1, one coordinate t0
    table = TableMap(W, [0, 2, 4, 6, 1, 3, 5, 7])           # column k -> worker with that linear number
    table.check(columns.num_parts(plate))
    print(f"   {table!r}: column 1 -> worker {table.primary((1,))}, column 4 -> {table.primary((4,))}")
    # --8<-- [end:table]
    assert table.primary((1,)) == (1, 0) and table.primary((4,)) == (0, 1)

    # --8<-- [start:everyone]
    print("\n== 8. Replicate: everybody holds everything")
    whole = Decomposition()                                 # no rule: one piece, ()
    everyone = Replicate(W)                                 # every grid axis replicated
    everyone.check(whole.num_parts(plate))
    primary, holders = everyone.pes_of(())
    print(f"   piece (): primary {primary}, {len(holders)} holders")
    # --8<-- [end:everyone]
    assert primary == (0, 0) and len(holders) == 8 and everyone.replicate == (0, 1)

    # --8<-- [start:unbound]
    print("\n== 9. A map is an unbound rule")
    print(f"   Map(...).primary((7, 0)) = {same.primary((7, 0))}   (no piece (7, 0) exists, but the rule does not know)")
    named = same.on(cut.partition_domain(plate))            # the same rule with its source fixed (chapter 6)
    try:
        named.primary((7, 0))
    except IndexError as e:
        print(f"   with its source fixed: IndexError: {e}")
    # --8<-- [end:unbound]
    assert same.primary((7, 0)) == (7, 0)

    print("\n== 10. What the library refuses")
    attempts = [("Map(W, {0: 0})", lambda: Map(W, {0: 0})),
                ("Map(W, {0: 0, 1: 0})", lambda: Map(W, {0: 0, 1: 0})),
                ("Map(W, {0: 0, 1: 1}, replicate=[1])", lambda: Map(W, {0: 0, 1: 1}, replicate=[1])),
                ("Map(W, {0: 0, 1: 1}).check((5, 2))", lambda: same.check((5, 2))),
                ("Map(W, {0: 1, 1: 0}).check((4, 2))", lambda: Map(W, {0: 1, 1: 0}).check((4, 2))),
                ('OwnerMap(W, {0: "t0"})', lambda: OwnerMap(W, {0: "t0"})),
                ('OwnerMap(W, {0: "t0 + 1", 1: "t1"}).check((4, 2))',
                 lambda: OwnerMap(W, {0: "t0 + 1", 1: "t1"}).check((4, 2))),
                ('OwnerMap(W, {0: "t0 * t1", 1: "t1"})', lambda: OwnerMap(W, {0: "t0 * t1", 1: "t1"})),
                ("TableMap(W, [8])", lambda: TableMap(W, [8])),
                ("TableMap(...).primary((1, 0))", lambda: table.primary((1, 0))),
                ("block_cyclic(12, 5, 4)", lambda: block_cyclic(12, 5, 4))]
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
