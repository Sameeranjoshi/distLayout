"""Chapter 2, cutting it: what the pieces are.

    python3 tutorial/02_cuts/run.py [figure directory]

The 12x8 plate (12 rows, 8 columns) is cut into 4 x 2 pieces of 3 rows by 4
columns. A cut is a rule per axis;
it answers which piece holds a cell and where the cell sits inside that piece,
from the plate's shape alone. It knows nothing about workers. This script
prints what the chapter states and checks every number it prints. With a
directory argument it also writes the chapter's figures there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout
sys.path.insert(0, str(HERE.parent))          # tutorial/, for figures

from distlayout import Block, Decomposition, Domain, UnevenBlock  # noqa: E402

import figures  # noqa: E402


def short(coord):
    """A piece or worker id printed the repository's way: (1, 0) -> "10"."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def cut_lines(cut, shape):
    """The positions on axis 0 and on axis 1 where one piece of ``cut`` ends and the next begins (for the figure)."""
    on_axis0 = set()
    on_axis1 = set()
    for pid in cut.partitions(shape):
        box = cut.region(pid, shape)
        on_axis0.add(box.offset[0])
        on_axis1.add(box.offset[1])
    on_axis0.discard(0)
    on_axis1.discard(0)
    return sorted(on_axis0), sorted(on_axis1)


def piece_picture(cut, shape, title):
    """The plate with each cell labelled and coloured by the piece that holds it."""
    pieces = list(cut.partitions(shape))

    def label(cell):
        return short(cut.partition_of(cell, shape))

    def color(cell):
        return figures.color_of(cut.partition_of(cell, shape), pieces)

    return figures.grid_svg(shape, label, color, cuts=cut_lines(cut, shape), title=title)


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:cut]
    A = Domain((12, 8), name="A")
    cut = Decomposition(Block(0, 4), Block(1, 2))   # axis 0 (rows) into 4 parts, axis 1 (columns) into 2
    print("== 1. A cut is one rule per axis")
    print(f"   {cut!r}")
    print(f"   on {A.shape}: {cut.num_parts(A.shape)} parts per axis, piece (1, 0) is {cut.region((1, 0), A.shape)}")
    print(f"   pieces in order: {list(cut.partitions(A.shape))}")
    # --8<-- [end:cut]
    assert cut.num_parts(A.shape) == (4, 2)
    assert cut.region((1, 0), A.shape).size == (3, 4)
    assert list(cut.partitions(A.shape))[:3] == [(0, 0), (0, 1), (1, 0)]
    assert cut.is_uniform(A.shape)

    # --8<-- [start:queries]
    print("\n== 2. Which piece, and where inside it")
    piece = cut.partition_of((5, 2), A.shape)                 # the piece that holds cell (5, 2)
    box = cut.region(piece, A.shape)                          # that piece as a Box of the plate
    inside = cut.local_index((5, 2), A.shape)                 # (5, 2) minus the piece's offset
    back = cut.global_index(piece, inside, A.shape)           # and back again
    print(f"   (5, 2) is in piece {piece} = {box}, at {inside} inside it; back: {back}")
    # --8<-- [end:queries]
    assert piece == (1, 0) and str(box) == "[3:6, 0:4)"
    assert inside == (2, 2) and back == (5, 2)

    # --8<-- [start:pieces]
    print("\n== 3. The pieces form a domain of their own")
    P = cut.partition_domain(A.shape)                         # piece ids (t0, t1), 0 <= t0 < 4, 0 <= t1 < 2
    print(f"   {P!r}: {P.size} pieces; piece (1, 0) is number {P.linearize((1, 0))} (C), "
          f"{P.linearize((1, 0), order='F')} (F)")
    # --8<-- [end:pieces]
    assert P == Domain((4, 2)) and P.size == 8
    assert P.linearize((1, 0)) == 2 and P.linearize((1, 0), order="F") == 1

    # --8<-- [start:noworkers]
    print("\n== 4. The same cut on another plate")
    big = (24, 16)                                            # the cut is a rule, not a fixed table
    print(f"   on {big}: piece (1, 0) is {cut.region((1, 0), big)}; (5, 2) is in piece {cut.partition_of((5, 2), big)}")
    # --8<-- [end:noworkers]
    assert str(cut.region((1, 0), big)) == "[6:12, 0:8)"
    assert cut.partition_of((5, 2), big) == (0, 0)

    # --8<-- [start:uneven]
    print("\n== 5. When 12 does not divide")
    five = Decomposition(Block(0, 5))                         # accepted: no shape known yet
    print(f"   Block(0, 5) is accepted, and counts its parts: {five.num_parts(A.shape)}")
    try:
        five.region((0,), A.shape)                            # refused as soon as it meets extent 12
    except ValueError as e:
        print(f"   Block(0, 5) on 12: {e}")
    balanced = UnevenBlock(0, parts=5)                        # the first 12 % 5 = 2 parts get one more
    tail = UnevenBlock(0, parts=5, policy="tail")             # ceil(12 / 5) = 3 each, the last gets the rest
    chosen = UnevenBlock(0, sizes=(4, 4, 2, 1, 1))            # you say exactly
    for rule in (balanced, tail, chosen):
        print(f"   {rule!r:<45} sizes {rule.sizes(12)}")
    # --8<-- [end:uneven]
    assert five.num_parts(A.shape) == (5,)
    assert balanced.sizes(12) == (3, 3, 2, 2, 2)
    assert tail.sizes(12) == (3, 3, 3, 3, 0)
    assert chosen.sizes(12) == (4, 4, 2, 1, 1)

    # --8<-- [start:empty]
    print("\n== 6. An empty piece is still a piece")
    tail_cut = Decomposition(UnevenBlock(0, parts=5, policy="tail"), Block(1, 2))
    last = tail_cut.region((4, 0), A.shape)
    print(f"   parts per axis {tail_cut.num_parts(A.shape)}; piece (4, 0) is {last}: volume {last.volume}, empty {last.empty}")
    print(f"   the last cell (11, 7) is in piece {tail_cut.partition_of((11, 7), A.shape)}")
    # --8<-- [end:empty]
    assert tail_cut.num_parts(A.shape) == (5, 2)
    assert str(last) == "[12:12, 0:4)" and last.volume == 0 and last.empty
    assert tail_cut.partition_of((11, 7), A.shape) == (3, 1)
    assert not tail_cut.is_uniform(A.shape)

    print("\n== 7. What the library refuses")
    attempts = [("Decomposition(Block(0, 5)).check((12, 8))", lambda: five.check(A.shape)),
                ("UnevenBlock(0, sizes=(4, 4, 2)) on 12",
                 lambda: Decomposition(UnevenBlock(0, sizes=(4, 4, 2))).check(A.shape)),
                ("UnevenBlock(0, parts=5, sizes=(4, 4, 4, 0, 0))",
                 lambda: UnevenBlock(0, parts=5, sizes=(4, 4, 4, 0, 0))),
                ("Decomposition(Block(0, 2), Block(0, 3))", lambda: Decomposition(Block(0, 2), Block(0, 3))),
                ("Decomposition(Block(2, 2)) on (12, 8)", lambda: Decomposition(Block(2, 2)).check(A.shape)),
                ("cut.global_index((1, 0), (3, 0), ...)", lambda: cut.global_index((1, 0), (3, 0), A.shape)),
                ("tail_cut.global_index((4, 0), (0, 0), ...)", lambda: tail_cut.global_index((4, 0), (0, 0), A.shape))]
    for text, attempt in attempts:
        try:
            attempt()
        except (IndexError, ValueError) as e:
            print(f"   {text:<50} {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")

    figures.write(out, "cut.svg", piece_picture(cut, A.shape, "Block(0, 4), Block(1, 2): piece ids"))
    figures.write(out, "balanced.svg", piece_picture(
        Decomposition(balanced, Block(1, 2)), A.shape, 'balanced: 3, 3, 2, 2, 2'))
    figures.write(out, "tail.svg", piece_picture(
        tail_cut, A.shape, 'tail: 3, 3, 3, 3, 0 (4 is empty)'))
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
