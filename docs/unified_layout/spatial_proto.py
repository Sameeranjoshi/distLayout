"""Smallest prototype: AIR spatial placement from existing distlayout primitives.

Nothing here adds a layout primitive. The physical PE array is bound as a
"tensor" whose elements are PEs; segments and herds are the pieces of a
two-level layout tree. Every answer below is one existing query:

    segment footprint / origin     tree.view.held_region(seg)               (Box)
    herd origin in its segment     tree.children[seg].view.held_region(h)    (Box, segment coords)
    who sits on physical PE (x,y)  tree.primary_owner((x, y))                 -> (seg, herd)
    herd-local PE coordinate       tree.local_index((x, y), (seg, herd))
    global PE coordinate           tree.global_index(local, (seg, herd))
    closed-form inverse for a      solve(tree.flatten())                     ('pair' recipes, no loops)
    herd body

The only helper that is not an existing call is ``linear`` (row-major rank of a
grid coordinate); it is marked PROPOSED.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # the repo root

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        bind_tree)
from distlayout.backends.schedule import solve  # noqa: E402


def spatial_tree(array=(12, 8), seg=(6, 4), herd=(2, 2), seg_map=None, herd_map=None):
    """Array -> segments -> herds, with existing Block / Map / Layout only.

    ``seg_map`` / ``herd_map`` replace the identity placement (e.g. an OwnerMap
    permutation) without touching the cuts.
    """
    ns = tuple(a // s for a, s in zip(array, seg))          # segments per axis
    nh = tuple(s // h for s, h in zip(seg, herd))           # herds per segment, per axis
    seg_cut = Decomposition(*(Block(a, n) for a, n in enumerate(ns)))
    herd_cut = Decomposition(*(Block(a, n) for a, n in enumerate(nh)))
    seg_map = seg_map or Map(Grid(ns, names=("sx", "sy")), {0: 0, 1: 1})
    herd_map = herd_map or Map(Grid(nh, names=("hx", "hy")), {0: 0, 1: 1})
    layout = Layout(seg_cut, seg_map, level="segment", inner=Layout(herd_cut, herd_map, level="herd"))
    return bind_tree(DataSource(None, array), layout)


def linear(grid: Grid, coord: Sequence[int]) -> int:
    """PROPOSED (Grid has no rank API today): row-major rank, the order of Grid.coords()."""
    r = 0
    for c, s in zip(coord, grid.shape):
        r = r * s + c
    return r


def placement_table(tree) -> Dict[Tuple, dict]:
    """Every (segment, herd) with its ranks, origins and footprint, from existing queries."""
    out = {}
    sgrid = tree.view.grid
    for seg in sgrid.coords():
        sbox = tree.view.held_region(seg)                     # segment footprint, global coords
        child = tree.children[tree.view.partition_at(seg)]
        hgrid = child.view.grid
        for h in hgrid.coords():
            hbox = child.view.held_region(h)                  # herd footprint, segment coords
            out[(seg, h)] = dict(
                seg_rank=linear(sgrid, seg),
                herd_rank_local=linear(hgrid, h),
                herd_rank_global=linear(sgrid, seg) * hgrid.size + linear(hgrid, h),
                seg_origin=sbox.offset, seg_size=sbox.size,
                herd_origin_rel=hbox.offset, herd_size=hbox.size,
                herd_origin_abs=tuple(a + b for a, b in zip(sbox.offset, hbox.offset)),
            )
    return out


def air_placement(tree) -> Dict[Tuple, dict]:
    """The integers AIR's placement attributes carry, per (segment, herd).

    Both relative and absolute herd origins are given; which one an AIR
    consumer wants depends on the pass (see the report).
    """
    return {k: dict(segment=dict(x_loc=v["seg_origin"][0], y_loc=v["seg_origin"][1],
                                 x_size=v["seg_size"][0], y_size=v["seg_size"][1]),
                    herd=dict(x_loc=v["herd_origin_rel"][0], y_loc=v["herd_origin_rel"][1],
                              x_abs=v["herd_origin_abs"][0], y_abs=v["herd_origin_abs"][1],
                              sizes=v["herd_size"]))
            for k, v in placement_table(tree).items()}


def herd_body_inverse(tree):
    """Closed-form 'which global herd-row/col am I' recipe from the existing owner-map solver."""
    return solve(tree.flatten())


if __name__ == "__main__":
    tree = spatial_tree()
    tab = placement_table(tree)
    print(f"{'seg':>7} {'herd':>7} {'sR':>3} {'hR':>3} {'gR':>3} {'seg origin':>11} {'herd rel':>9} {'herd abs':>9}")
    for (s, h), v in tab.items():
        print(f"{str(s):>7} {str(h):>7} {v['seg_rank']:>3} {v['herd_rank_local']:>3} {v['herd_rank_global']:>3} "
              f"{str(v['seg_origin']):>11} {str(v['herd_origin_rel']):>9} {str(v['herd_origin_abs']):>9}")
    print("PE (7,5):", tree.primary_owner((7, 5)), "local", tree.local_index((7, 5), tree.primary_owner((7, 5))))
    print(tree.flatten().to_attr())
    print("inverse recipes:", herd_body_inverse(tree).recipes)
    swapped = spatial_tree(seg_map=OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"}))
    print("segment rows swapped; logical seg (0,0) now at", swapped.view.held_region((0, 0)))
