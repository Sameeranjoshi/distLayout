"""One Layout abstraction for data, computation and spatial placement (milestone 03).

    python3 examples/layout_binding.py

A Layout is a cut plus a map, tied to no data. ``bind`` puts it on a concrete
domain. The three roles are ordinary layouts; what relates them is that their
maps name the same destination, ``WORKERS``.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distlayout import Block, DataSource, Decomposition, Domain, Grid, Layout, Map, OwnerMap, bind  # noqa: E402

WORKERS = Domain((4, 2), "workers")
SLOTS = Domain((4, 2), "slots")
GRID = Grid((4, 2))
BLOCKS = Decomposition(Block(0, 4), Block(1, 2))

# data: 2x2 blocks of an 8x4 tensor, block (i, j) on worker (i, j)
DATA = Layout(BLOCKS, Map(GRID, {0: 0, 1: 1}).on((4, 2), WORKERS))

# computation: one row of the 8x4 iteration space per piece, dealt over the workers
COMPUTE = Layout(Decomposition(Block(0, 8)), OwnerMap(GRID, {0: "t0 floordiv 2", 1: "t0 mod 2"}).on(8, WORKERS))

# spatial: the 4x2 PE array; the map takes "slots", so the layout names its pieces that way
INTERLEAVE = OwnerMap(GRID, {0: "(t0 mod 2) * 2 + t0 floordiv 2", 1: "t1"}).on(SLOTS, WORKERS)
SPATIAL = Layout(BLOCKS, INTERLEAVE, pieces="slots")


def main():
    tensor = DataSource(None, (8, 4))
    data = bind(tensor, DATA)
    compute = bind(Domain((8, 4), "iterations"), COMPUTE)
    spatial = bind(Domain((4, 2), "pes"), SPATIAL)

    for name, view in (("data", data), ("compute", compute), ("spatial", spatial)):
        print(f"-- {name}")
        print(view.table())

    # the same worker space on all three
    assert data.mapping.destination == compute.mapping.destination == spatial.mapping.destination

    # what worker (1, 0) needs for the iterations it runs, using the existing planner
    print("-- requests of worker (1, 0)")
    for transfer in data.plan((1, 0), compute.held_region((1, 0))).transfers:
        print(f"  {transfer.region}  " + ("local" if transfer.local else f"from {transfer.src_pe}"))

    # replace one decision; the cut is the same object
    flipped = replace(DATA, map=OwnerMap(GRID, {0: "3 - t0", 1: "t1"}).on((4, 2), WORKERS))
    assert flipped.cut is DATA.cut
    print("-- data map flipped: worker (1, 0) holds", bind(tensor, flipped).held_region((1, 0)))
    return data, compute, spatial


if __name__ == "__main__":
    main()
