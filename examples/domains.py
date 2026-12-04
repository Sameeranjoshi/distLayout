"""Domains and decompositions, without any mapping.

    python3 examples/domains.py

Three cuts of an 8x8 domain (regular blocks, strips, an uneven partition) and the
queries every decomposition answers by itself: which piece holds an element,
where the piece is, piece-local coordinates, and linear piece ids in an explicit
order.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # run from a checkout

from distlayout import Block, Decomposition, Domain, UnevenBlock  # noqa: E402


def draw(cut: Decomposition, domain: Domain, order: str = "C") -> str:
    """Each element labelled with the linear id of the piece holding it."""
    pieces = cut.partition_domain(domain.shape)
    rows = []
    for i in range(domain.shape[0]):
        cells = []
        for j in range(domain.shape[1]):
            piece = cut.partition_of((i, j), domain.shape)
            cells.append(f"{pieces.linearize(piece, order):x}")
        rows.append("    " + " ".join(cells))
    return "\n".join(rows)


def describe(title: str, cut: Decomposition, domain: Domain) -> None:
    S = domain.shape
    pieces = cut.partition_domain(S)
    print(f"{title}: {cut!r} on {domain!r}")
    print(f"  {pieces.size} pieces, ids in a domain of shape {pieces.shape}")
    for pid in cut.partitions(S):
        r = cut.region(pid, S)
        print(f"  piece {pid}  linear id {pieces.linearize(pid)}  region {r}  origin {r.offset}  extent {r.size}")
    print("  which piece holds each element (linear piece id):")
    print(draw(cut, domain))


def main() -> None:
    A = Domain((8, 8), name="A")

    blocks = Decomposition(Block(0, 2), Block(1, 2))
    describe("regular blocks", blocks, A)
    pid = blocks.partition_of((5, 2), A.shape)
    local = blocks.local_index((5, 2), A.shape)
    print(f"  element (5, 2) is in piece {pid} at piece-local {local}; "
          f"back to {blocks.global_index(pid, local, A.shape)}")
    P = blocks.partition_domain(A.shape)
    c_order = [P.linearize(p) for p in P.coords()]
    f_order = [P.linearize(p, "F") for p in P.coords()]
    print(f"  piece ids, C order (last axis fastest): {c_order}")
    print(f"  piece ids, F order (first axis fastest): {f_order}")
    print()

    describe("strips", Decomposition(Block(0, 4)), A)
    print()

    uneven = Decomposition(UnevenBlock(0, parts=3), UnevenBlock(1, sizes=(5, 0, 3)))
    describe("uneven", uneven, A)
    print(f"  8 rows over 3 parts (balanced): {uneven.rules[0].sizes(8)}; "
          f"columns by explicit sizes, one piece empty: {uneven.rules[1].sizes(8)}")
    print(f"  element (7, 6) is at piece-local {uneven.local_index((7, 6), A.shape)} "
          f"of piece {uneven.partition_of((7, 6), A.shape)}")
    print()

    print("identity: same shape, different meaning")
    I = Domain((8, 8), name="iterations")
    print(f"  {A!r} == {I!r}: {A == I}   same coordinates: {A.box == I.box}   same shape: {A.shape == I.shape}")


if __name__ == "__main__":
    main()
