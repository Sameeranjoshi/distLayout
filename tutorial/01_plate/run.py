"""Chapter 1, the plate: coordinates, boxes and linear order.

    python3 tutorial/01_plate/run.py [figure directory]

The running example is a 12x8 plate of temperatures, A. Before anything is cut
or handed out, the plate is only an integer coordinate space: a Domain. This
script prints what the chapter states and checks every number it prints.
With a directory argument it also writes the chapter's figures there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout
sys.path.insert(0, str(HERE.parent))          # tutorial/, for figures

from distlayout import Box, Domain, IndexSet  # noqa: E402

import figures  # noqa: E402


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:domain]
    A = Domain(
        shape=(12, 8),                   # i in [0, 12) (rows), j in [0, 8) (columns)
        name="A",
    )
    anonymous = Domain(shape=(12, 8))    # same shape, no name
    empty = Domain(shape=(0, 3))         # an extent of 0 leaves no points
    scalar = Domain(shape=())            # rank 0: a single point, ()
    print("== 1. The plate is a domain")
    print(f"   {A!r}: rank {A.rank}, {A.size} points, contains (5, 2): {A.contains(coord=(5, 2))}")
    print(f"   equal to the anonymous Domain((12, 8)): {anonymous == A}")
    print(f"   Domain((0, 3)) has {empty.size} points; Domain(()), of rank 0, has {scalar.size}")
    # --8<-- [end:domain]
    assert A.rank == 2 and A.size == 96 and A.contains(coord=(5, 2))
    assert anonymous != A                          # same shape, but A has a name
    assert scalar.size == 1 and empty.size == 0

    # --8<-- [start:order]
    print("\n== 2. One point, three linear positions")
    c = A.linearize(coord=(5, 2))                   # "C": the last axis moves fastest
    f = A.linearize(coord=(5, 2), order="F")        # "F": the first axis moves fastest
    p = A.linearize(coord=(5, 2), order=(1, 0))     # any axis order: here the same as F
    print(f"   (5, 2) -> C {c}, F {f}, order (1, 0) {p}")
    print(f"   position 42 in C order is {A.delinearize(k=42)}")
    right = A.linearize(coord=(5, 3))                  # the next point along axis 1
    below = A.linearize(coord=(6, 2), order="F")       # the next point along axis 0
    print(f"   neighbours: (5, 3) is C {right}, (6, 2) is F {below}")
    # --8<-- [end:order]
    assert (c, f, p) == (42, 29, 29)
    assert (right, below) == (43, 30)
    assert A.delinearize(k=42) == (5, 2) and A.delinearize(k=29, order="F") == (5, 2)

    # --8<-- [start:box]
    print("\n== 3. Boxes: half-open rectangles")
    block = Box(
        offset=(3, 0),
        size=(3, 4),                          # i in [3, 6), j in [0, 4)
    )
    halo = Box.from_bounds(
        start=(2, 0),
        stop=(7, 5),                          # the same block grown by one, clipped at the edge
    )
    inside = block.contains(index=(5, 2))
    print(f"   block {block}: volume {block.volume}, stop {block.stop}, contains (5, 2): {inside}")
    print(f"   halo  {halo}: volume {halo.volume}; halo ∩ block = {halo.intersect(other=block)}")
    print(f"   the whole plate is {A.box}")
    # --8<-- [end:box]
    assert block.volume == 12 and block.stop == (6, 4) and block.contains(index=(5, 2))
    assert halo.volume == 25 and halo.intersect(other=block) == block

    # --8<-- [start:indexset]
    print("\n== 4. Index sets: ids kept as merged runs")
    rows = IndexSet.from_ids(ids=[3, 4, 5, 9])
    print(f"   ids [3, 4, 5, 9] -> runs {rows.runs}")
    # --8<-- [end:indexset]
    assert rows.runs == ((3, 6), (9, 10))

    print("\n== 5. What the library refuses")
    attempts = [
        ("A.linearize((12, 0))", lambda: A.linearize(coord=(12, 0))),
        ("A.linearize((1, 2, 3))", lambda: A.linearize(coord=(1, 2, 3))),
        ("A.linearize((5, 2), order=(0, 0))", lambda: A.linearize(coord=(5, 2), order=(0, 0))),
        ("Domain((12, -1))", lambda: Domain(shape=(12, -1))),
    ]
    for text, attempt in attempts:
        try:
            attempt()
        except (IndexError, ValueError) as e:
            print(f"   {text:<36} {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")

    def c_label(cell):
        return str(A.linearize(coord=cell))

    def f_label(cell):
        return str(A.linearize(coord=cell, order="F"))

    def mark(cell):
        if cell == (5, 2):
            return "#D95455"
        if block.contains(index=cell):
            return "#3978CF"
        return None

    figures.write(out, "order_c.svg", figures.grid_svg(
        A.shape, c_label, mark, title="C order: A.linearize((i, j))",
        legend={"(5, 2) -> 42": "#D95455", "block [3:6, 0:4)": "#3978CF"}))
    figures.write(out, "order_f.svg", figures.grid_svg(
        A.shape, f_label, mark, title='F order: A.linearize((i, j), order="F")',
        legend={"(5, 2) -> 29": "#D95455", "block [3:6, 0:4)": "#3978CF"}))
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
