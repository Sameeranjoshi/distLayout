"""Changing one layout decision with existing mechanisms (milestone 06).

    python3 examples/transformations.py

There is no transformation API. Each decision of a layout is a separate object,
so it is changed by building a new layout around the other, unchanged objects:

    dataclasses.replace(layout, cut=...)        a new decomposition, same map
    dataclasses.replace(layout, map=...)        a new map, same decomposition
    composed.replace(i, part)                   one step of a composed map
    compose(P, map) / compose(map, Q)           permute pieces before, or workers after, the map
    replace(layout, inner=...)                  a refinement that keeps the levels
    refine(view, axis, k)                       the same refinement, flat
    bind(...) / bind_tree(...)                  a new view; the old layout and views are untouched

Representation is independent; validity is not. A replaced decision must still
fit the others; when it does not, construction or binding says so, and nothing
is adjusted to make it fit.

The domain is the 12x8 array of the hierarchy example: four 6x4 segment pieces,
each cut into six 2x2 herd pieces. Axis 0 (x) runs left to right, axis 1 (y)
top to bottom; piece (b0, b1) is x-block b0, y-block b1; worker (1, 0) prints "10".
"""

from __future__ import annotations

import copy
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        UnevenBlock, bind, bind_tree, compose, refine)

ARRAY = DataSource(None, (12, 8))
SEGMENTS = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="segment")
HERDS = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), {0: 0, 1: 1}), level="herd")
FABRIC = replace(SEGMENTS, inner=HERDS)

FLIP = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})          # (a, b) -> (1 - a, b)
TRANSPOSE = OwnerMap(Grid((2, 2)), {0: "t1", 1: "t0"})         # (a, b) -> (b, a)


def short(coord):
    text = ""
    for c in coord:
        text += str(c)
    return text


def quadrants(label_of_piece):
    """The four segment pieces as they lie on the array, each labelled."""
    lines = ["+------+------+"]
    for b1 in range(2):
        row = "|"
        for b0 in range(2):
            row += f" {label_of_piece((b0, b1)):^4} |"
        lines.append(row)
        lines.append("+------+------+")
    return lines


def side_by_side(*columns):
    for row in range(len(columns[0])):
        line = ""
        for lines in columns:
            line += f"{lines[row]:<22}"
        print("  " + line)


def segment_workers(layout):
    view = bind(ARRAY, replace(layout, inner=None, overrides=None))
    return lambda piece: short(view.mapping.primary(piece))


def main():
    saved = copy.deepcopy(FABRIC)
    old_tree = bind_tree(ARRAY, FABRIC)

    print("== 1. Replace only the segment map: replace(FABRIC, map=FLIP)\n")
    moved = replace(FABRIC, map=FLIP)
    print(f"  {'pieces (unchanged)':<22}{'workers before':<22}workers after")
    side_by_side(quadrants(short), quadrants(segment_workers(FABRIC)), quadrants(segment_workers(moved)))
    new_tree = bind_tree(ARRAY, moved)
    print(f"  kept: cut {moved.cut is FABRIC.cut}, herd level {moved.inner is FABRIC.inner}")
    print(f"  piece (1, 0) is still {new_tree.view.partition_region((1, 0))}; its worker is now (0, 0).")
    print(f"  PE (9, 2): path {old_tree.primary_owner((9, 2))} -> {new_tree.primary_owner((9, 2))}"
          " (the herd part of the path is unchanged)\n")

    print("== 2. Replace only the herd cut\n")
    uneven = replace(FABRIC, inner=replace(HERDS, cut=Decomposition(UnevenBlock(0, sizes=(1, 2, 3)), Block(1, 2))))
    tree = bind_tree(ARRAY, uneven)
    print("  Same piece count (3x2), new sizes 1, 2, 3; the herd map object is kept"
          f" ({uneven.inner.map is HERDS.map}). Top row of segment (0, 0), herd worker of each PE:")
    before, after = "", ""
    for x in range(6):
        before += short(old_tree.primary_owner((x, 0))[1]) + " "
        after += short(tree.primary_owner((x, 0))[1]) + " "
    print(f"    before Block(0, 3):        {before}")
    print(f"    after  sizes (1, 2, 3):    {after}")
    print("  A different count (2x2 herds) with the 3x2 herd map is not adjusted:")
    try:
        bind_tree(ARRAY, replace(FABRIC, inner=replace(HERDS, cut=Decomposition(Block(0, 2), Block(1, 2)))))
    except ValueError as e:
        print(f"    refused at bind_tree: ...{str(e)[str(e).index('component'):][:60]}")
    print("  The herd map must be replaced too: replace(HERDS, cut=..., map=Map(Grid((2, 2)), ...)).\n")

    print("== 3. Permutations are compositions; the order is part of the decision\n")
    piece_first = compose(FLIP, TRANSPOSE)
    worker_after = compose(TRANSPOSE, FLIP)
    print("  piece   piece -> FLIP -> TRANSPOSE -> worker   piece -> TRANSPOSE -> FLIP -> worker")
    for b1 in range(2):
        for b0 in range(2):
            piece = (b0, b1)
            print(f"  {short(piece)}      {short(piece_first.primary(piece)):<37}  {short(worker_after.primary(piece))}")
    print("  compose(P, M) is M o P, compose(M, Q) is Q o M: the same assignment exactly when M o P = Q o M")
    print("  (a transpose does commute with flipping both axes; it does not commute with FLIP).")
    print("  The cut is not touched by either. Both are bijective; COLLAPSE = (a, b) -> (0, b) is a")
    print("  remapping that is valid as a layout but not a permutation (two pieces per worker).")
    chain = Layout(SEGMENTS.cut, piece_first, level="segment", inner=HERDS)
    changed = replace(chain, map=chain.map.replace(0, SEGMENTS.map))
    print(f"  chain.map.replace(0, identity): part 1 kept {changed.map.parts[1] is chain.map.parts[1]},"
          f" herds kept {changed.inner is chain.inner}; piece (1, 0) -> worker"
          f" {short(chain.map.primary((1, 0)))} -> {short(changed.map.primary((1, 0)))}\n")

    print("== 4. An override belongs to a piece id: a remap moves its worker, a recut moves its region\n")
    line = DataSource(None, (12,))
    inner = Layout(Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}), level="inner")
    special = Layout(Decomposition(UnevenBlock(0, parts=3)), Map(Grid(3), {0: 0}), level="special")
    base = Layout(Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}), inner=inner, overrides={(1,): special})
    remapped = replace(base, map=OwnerMap(Grid(2), {0: "1 - t0"}))
    recut = replace(base, cut=Decomposition(UnevenBlock(0, sizes=(4, 8))))
    for name, layout in (("base", base), ("remap", remapped), ("recut", recut)):
        t = bind_tree(line, layout)
        worker = t.view.mapping.primary((1,))
        cuts = []
        for w in range(3):
            cuts.append(str(t.held_regions((worker, (w,)))[0]))
        print(f"  {name:<6} piece (1,) = {str(t.view.partition_region((1,))):<8} worker {worker}"
              f"  child {t.children[(1,)].layout.level}: {' '.join(cuts)}")
    print("  After a recut, check that each override key still names the piece you meant.\n")

    print("== 5. Refinement: an inner level keeps the levels, refine() flattens them\n")
    level = Layout(Decomposition(Block(0, 3)), Map(Grid(3), {0: 0}))
    tree = bind_tree(ARRAY, replace(SEGMENTS, inner=level))
    flat = refine(bind(ARRAY, SEGMENTS), 0, 3)
    print("  Layout(SEGMENTS.cut, SEGMENTS.map, inner=level)      refine(bind(ARRAY, SEGMENTS), 0, 3)")
    print("  segment 6x4 piece --> 3 slices of 2x4                one view, grid (2, 2, 3)")
    print(f"  PE (5, 2) -> path {tree.primary_owner((5, 2))}{'':<25}PE (5, 2) -> worker {flat.primary_owner((5, 2))}")
    print("  Same owners, holders, regions and local coordinates (concatenate the path) for layouts both forms")
    print("  accept: compatible endpoints, the refinement valid in every parent piece, no parent worker holding")
    print("  several pieces, no overrides (and no named-source inner map for a direct nest). Not a general")
    print("  equivalence: a stacked parent refines only flat; a tree with overrides has no flat form.")
    print("  replace(L, inner=level) adds a level only when L is a leaf; on a non-leaf L it replaces the default child.\n")

    print("== 6. One level of three, every parent: nested replace\n")
    pe_level = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="pe")
    three = replace(FABRIC, inner=replace(HERDS, inner=pe_level))
    swapped = replace(three, inner=replace(three.inner, inner=replace(three.inner.inner, map=TRANSPOSE)))
    a, b = bind_tree(ARRAY, three), bind_tree(ARRAY, swapped)
    print("  replace(three, inner=replace(three.inner, inner=replace(three.inner.inner, map=TRANSPOSE)))")
    print(f"  PE (1, 0): {a.primary_owner((1, 0))} -> {b.primary_owner((1, 0))}; segment and herd levels kept"
          f" ({swapped.inner.map is three.inner.map})\n")

    print("== 7. The original is untouched\n")
    print(f"  FABRIC unchanged: {FABRIC == saved}; its old tree still answers PE (9, 2) ->"
          f" {old_tree.primary_owner((9, 2))}")
    return tree


if __name__ == "__main__":
    main()
