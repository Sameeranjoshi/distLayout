"""A two-level hierarchy on the 12x8 PE array: per-level control and coordinate systems (milestone 04).

    python3 examples/hierarchy.py

The PE array is bound as a domain whose elements are PEs. The segment level cuts
it into four 6x4 pieces and maps them to a 2x2 grid of segment workers; inside
every segment, the herd level cuts six 2x2 pieces and maps them to a 3x2 grid of
herd workers. Each level is an ordinary ``Layout``; ``inner`` puts one inside
the other. Every picture below is drawn from library queries.

Pictures: axis 0 (x) runs left to right, axis 1 (y) top to bottom. ``|`` and
``-`` are segment boundaries, ``:`` and ``.`` herd boundaries.

What the pictures show, and what they do not: the footprints tile the array
because the decomposition tiles it. That says nothing about exclusive resource
ownership, capacity or legality of a placement, which milestone 05 checks.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        bind_tree, linearize)

ARRAY = DataSource(None, (12, 8))

SEGMENTS = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2), names=("sx", "sy")), {0: 0, 1: 1}),
                  level="segment")
HERDS = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2), names=("hx", "hy")), {0: 0, 1: 1}),
               level="herd")
FABRIC = replace(SEGMENTS, inner=HERDS)

# one decision changed at a time; everything else is the same object
SEG_SWAP = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})              # segment piece (b0, b1) -> worker (1 - b0, b1)
HERD_ROT = OwnerMap(Grid((3, 2)), {0: "(t0 + 1) mod 3", 1: "t1"})      # herd piece (h0, h1) -> worker (h0 + 1 mod 3, h1)
SEGMENTS_SWAPPED = replace(FABRIC, map=SEG_SWAP)
HERDS_ROTATED = replace(FABRIC, inner=replace(HERDS, map=HERD_ROT))
HERDS_RECUT = replace(FABRIC, inner=Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}),
                                           level="herd"))
ONE_OVERRIDE = replace(FABRIC, overrides={(1, 0): Layout(Decomposition(Block(0, 6)), Map(Grid(6), {0: 0}), level="herd")})

ELEMENT = (9, 6)


# -- drawing ----------------------------------------------------------------------------------

def short(coord):
    text = ""
    for c in coord:
        text += str(c)
    return text


def draw(label_of, width=12, height=8, segment=(6, 4), herd=(2, 2)):
    """The array as text, one label per PE, with segment and herd boundaries."""
    lines = []
    for y in range(height):
        if y and y % segment[1] == 0:
            lines.append("-" * len(lines[-1]))
        elif y and herd[1] and y % herd[1] == 0:
            lines.append("." * len(lines[-1]))
        row = ""
        for x in range(width):
            if x and x % segment[0] == 0:
                row += " | "
            elif x and herd[0] and x % herd[0] == 0:
                row += " : "
            else:
                row += " "
            row += f"{label_of((x, y)):>2}"
        lines.append(row)
    return lines


def side_by_side(title_left, left, title_right, right):
    width = len(left[0])
    print(f"{title_left:<{width}}     {title_right}")
    for a, b in zip(left, right):
        print(f"{a:<{width}}     {b}")
    print()


def show(title, lines):
    print(title)
    for line in lines:
        print(line)
    print()


# -- the pictures -------------------------------------------------------------------------------

def segment_pieces(tree):
    """Which segment piece each PE is in: the segment level's decomposition only."""
    return draw(lambda pe: short(tree.view.partition_of(pe)), herd=(0, 0))


def herd_pieces(tree):
    """Which herd piece each PE is in, in its segment's own piece coordinates."""
    def label(pe):
        seg = tree.primary_owner(pe)[0]
        local = tree.local_index(pe, (seg,))
        return short(tree.subtree((seg,)).view.partition_of(local))
    return draw(label)


def segment_workers(tree):
    return draw(lambda pe: short(tree.primary_owner(pe)[0]), herd=(0, 0))


def herd_workers(tree):
    return draw(lambda pe: short(tree.primary_owner(pe)[1]))


def mark_element(tree, element):
    """``*`` the element, ``o`` the rest of its herd, ``+`` the rest of its segment."""
    seg, herd = tree.primary_owner(element)
    (seg_box,) = tree.held_regions((seg,))
    (herd_box,) = tree.held_regions((seg, herd))

    def label(pe):
        if pe == element:
            return "*"
        if herd_box.contains(pe):
            return "o"
        if seg_box.contains(pe):
            return "+"
        return "."
    return draw(label)


def main():
    tree = bind_tree(ARRAY, FABRIC)
    swapped = bind_tree(ARRAY, SEGMENTS_SWAPPED)
    rotated = bind_tree(ARRAY, HERDS_ROTATED)

    print("== 1. The decompositions: pieces, before any map\n")
    show("Segment level: the 12x8 array cut into four 6x4 segment pieces (piece coordinate b0 b1)",
         segment_pieces(tree))
    show("Herd level: each segment cut into 3x2 herd pieces of 2x2 PEs (piece coordinate inside its segment)",
         herd_pieces(tree))

    print("== 2. Pieces are not workers: the map assigns pieces to worker coordinates\n")
    side_by_side("segment piece of each PE", segment_pieces(swapped),
                 "segment worker after SEG_SWAP", segment_workers(swapped))
    for (worker,) in [((0, 0),), ((1, 0),), ((0, 1),), ((1, 1),)]:
        piece = swapped.view.partition_at(worker)
        print(f"  segment piece {piece} -> worker {worker}: holds {swapped.held_regions((worker,))[0]}")
    print("  A path names workers: ((0, 0),) is the segment worker (0, 0), wherever its piece is.\n")

    print("== 3. Change one level at a time\n")
    side_by_side("segment workers: identity map", segment_workers(tree),
                 "segment workers: SEG_SWAP (segment map only)", segment_workers(swapped))
    print("  The herd level is the same object; in each segment's own frame nothing moved:")
    for (worker,) in [((0, 0),), ((1, 0),)]:
        before = tree.subtree((worker,)).held_regions(((2, 1),))[0]
        after = swapped.subtree((worker,)).held_regions(((2, 1),))[0]
        print(f"    herd worker (2, 1) of segment worker {worker}: segment frame {before} -> {after}, "
              f"global {tree.held_regions((worker, (2, 1)))[0]} -> {swapped.held_regions((worker, (2, 1)))[0]}")
    print()
    side_by_side("herd workers: identity map", herd_workers(tree),
                 "herd workers: HERD_ROT (herd map only)", herd_workers(rotated))
    print("  Segment regions are unchanged:",
          tree.held_regions(((1, 1),)) == rotated.held_regions(((1, 1),)), "\n")
    recut = bind_tree(ARRAY, HERDS_RECUT)
    side_by_side("herd pieces: 3x2 herds of 2x2", herd_pieces(tree),
                 "herd pieces: 2x2 herds of 3x2 (herd cut only)",
                 draw(lambda pe: short(recut.primary_owner(pe)[1]), herd=(3, 2)))
    override = bind_tree(ARRAY, ONE_OVERRIDE)
    show("herd workers with one override: segment piece (1, 0) is cut into six 1x4 columns",
         draw(lambda pe: short(override.primary_owner(pe)[1]), herd=(0, 0)))

    print("== 4. One element in every coordinate system\n")
    both = bind_tree(ARRAY, replace(SEGMENTS_SWAPPED, inner=replace(HERDS, map=HERD_ROT)))
    path = both.primary_owner(ELEMENT)
    seg, herd = path
    seg_piece = both.view.partition_of(ELEMENT)
    in_seg = both.local_index(ELEMENT, (seg,))
    herd_piece = both.subtree((seg,)).view.partition_of(in_seg)
    in_herd = both.local_index(ELEMENT, path)
    flat = both.flatten()
    show(f"Element {ELEMENT} with SEG_SWAP and HERD_ROT ('*' the element, 'o' its herd, '+' its segment)",
         mark_element(both, ELEMENT))
    print(f"  root frame        global {ELEMENT}")
    print(f"  segment level     piece {seg_piece} -> worker {seg}; segment-local {in_seg}")
    print(f"  herd level        piece {herd_piece} -> worker {herd}; herd-local (leaf-local) {in_herd}")
    print(f"  path              {path}")
    print(f"  flattened         piece {flat.partition_of(ELEMENT)} -> worker {flat.primary_owner(ELEMENT)}")
    print(f"  linear worker id  C order {flat.grid.linearize(seg + herd)}; "
          f"x-fast per level {6 * linearize(seg, (2, 2), 'F') + linearize(herd, (3, 2), 'F')} "
          f"(an order must always be stated; neither is an AIR convention)")
    return tree


if __name__ == "__main__":
    main()
