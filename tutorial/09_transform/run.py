"""Chapter 9, changing one decision: swap the map, the cut or one step, keep the rest.

    python3 tutorial/09_transform/run.py [figure directory]

A layout is a few separate objects: a cut, a map, an optional inner level.
Changing one of them is building a new Layout around the others, with
dataclasses.replace, Composed.replace or compose. Nothing is edited in place,
and a replaced decision that no longer fits the others is refused, never
adjusted. This script prints what the chapter states and checks every number
it prints. With a directory argument it also writes the chapter's figure there.
"""

from __future__ import annotations

import copy
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, Composed, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        UnevenBlock, bind, bind_tree, compose, refine)
from distlayout.viz import visualize  # noqa: E402


def short(coord):
    """Worker (1, 0) printed as 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:example]
    PLATE = DataSource(
        handle=None,                            # no storage behind the plate in this chapter
        global_shape=(12, 8),                   # 12 rows, 8 columns
    )
    WORKERS = Grid(shape=(4, 2))
    DATA = Layout(
        cut=Decomposition(
            Block(axis=0, parts=4),             # four row bands
            Block(axis=1, parts=2),             # two column bands
        ),
        map=Map(
            grid=WORKERS,
            place={0: 0, 1: 1},                 # cut axis 0 -> grid axis 0, cut axis 1 -> grid axis 1
        ),
    )
    saved = copy.deepcopy(DATA)                 # to show, at the end, that nothing changed it
    before = bind(source=PLATE, decomposition=DATA)
    print("== 1. The running example")
    print(f"   piece (1, 0) is {before.partition_region(pid=(1, 0))}; A[5, 2] is held by "
          f"{short(before.primary_owner(index=(5, 2)))}")
    # --8<-- [end:example]
    assert str(before.partition_region(pid=(1, 0))) == "[3:6, 0:4)"
    assert before.primary_owner(index=(5, 2)) == (1, 0)

    # --8<-- [start:map]
    print("\n== 2. Replace only the map")
    SHIFT = OwnerMap(
        grid=WORKERS,
        exprs={0: "(t0 + 1) mod 4", 1: "t1"},   # every piece moves one worker down axis 0
    )
    shifted = replace(DATA, map=SHIFT)
    after_map = bind(source=PLATE, decomposition=shifted)
    print(f"   same cut object: {shifted.cut is DATA.cut}; piece (1, 0) is still "
          f"{after_map.partition_region(pid=(1, 0))}")
    print(f"   A[5, 2]: worker {short(before.primary_owner(index=(5, 2)))} -> "
          f"{short(after_map.primary_owner(index=(5, 2)))}"
          f"; worker 10 now holds {after_map.held_regions(pe=(1, 0))[0]}")
    # --8<-- [end:map]
    assert shifted.cut is DATA.cut
    assert after_map.partition_region(pid=(1, 0)) == before.partition_region(pid=(1, 0))
    assert after_map.primary_owner(index=(5, 2)) == (2, 0)
    assert str(after_map.held_regions(pe=(1, 0))[0]) == "[0:3, 0:4)"

    # --8<-- [start:cut]
    print("\n== 3. Replace only the cut (the same 4x2 piece count)")
    UNEVEN = Decomposition(
        UnevenBlock(axis=0, sizes=(2, 4, 4, 2)),    # row bands of 2, 4, 4 and 2 rows
        Block(axis=1, parts=2),
    )
    recut = replace(DATA, cut=UNEVEN)
    after_cut = bind(source=PLATE, decomposition=recut)
    print(f"   same map object: {recut.map is DATA.map}; piece (1, 0): "
          f"{before.partition_region(pid=(1, 0))} -> "
          f"{after_cut.partition_region(pid=(1, 0))}")
    print(f"   A[5, 2] is still held by {short(after_cut.primary_owner(index=(5, 2)))}, at local index "
          f"{before.local_index(index=(5, 2), pe=(1, 0))} -> "
          f"{after_cut.local_index(index=(5, 2), pe=(1, 0))}")
    # --8<-- [end:cut]
    assert recut.map is DATA.map
    assert str(after_cut.partition_region(pid=(1, 0))) == "[2:6, 0:4)"
    assert after_cut.primary_owner(index=(5, 2)) == (1, 0)
    assert before.local_index(index=(5, 2), pe=(1, 0)) == (2, 2)
    assert after_cut.local_index(index=(5, 2), pe=(1, 0)) == (3, 2)

    # --8<-- [start:compose]
    print("\n== 4. Permutations are compositions, and the order matters")
    MIRROR = OwnerMap(
        grid=WORKERS,
        exprs={0: "3 - t0", 1: "t1"},           # a0 -> 3 - a0, a permutation
    )
    pieces_first = compose(first=MIRROR, second=SHIFT)     # piece -> MIRROR -> SHIFT -> worker
    workers_after = compose(first=SHIFT, second=MIRROR)    # piece -> SHIFT -> MIRROR -> worker
    print("   piece   compose(MIRROR, SHIFT)   compose(SHIFT, MIRROR)")
    differ = 0
    for a0 in range(4):
        piece = (a0, 0)
        a = pieces_first.primary(pid=piece)
        b = workers_after.primary(pid=piece)
        if a != b:
            differ += 1
        print(f"   {short(piece)}      {short(a):<25}{short(b)}")
    print(f"   they differ on {differ} of the 4 pieces (a0, 0)")
    mirror_then_identity = compose(first=MIRROR, second=DATA.map)
    identity_then_mirror = compose(first=DATA.map, second=MIRROR)
    print(f"   with the identity map instead of SHIFT, the orders agree: "
          f"{mirror_then_identity.primary(pid=(1, 0)) == identity_then_mirror.primary(pid=(1, 0))}")
    one_step = pieces_first.replace(i=1, part=DATA.map)                # keep MIRROR, replace SHIFT
    print(f"   Composed.replace(1, identity): part 0 kept {one_step.parts[0] is MIRROR}; "
          f"piece 10 -> {short(pieces_first.primary(pid=(1, 0)))} -> "
          f"{short(one_step.primary(pid=(1, 0)))}")
    # --8<-- [end:compose]
    assert isinstance(pieces_first, Composed)
    assert differ == 4
    assert compose(MIRROR, DATA.map).primary((1, 0)) == compose(DATA.map, MIRROR).primary((1, 0))
    assert one_step.parts[0] is MIRROR
    assert pieces_first.primary((1, 0)) == (3, 0) and one_step.primary((1, 0)) == (2, 0)
    composed_view = bind(source=PLATE, decomposition=replace(DATA, map=pieces_first))

    # --8<-- [start:refine]
    print("\n== 5. Refinement two ways: a second level, or one flat view")
    HALVES = Layout(                            # split each piece in two along axis 1
        cut=Decomposition(Block(axis=1, parts=2)),
        map=Map(grid=Grid(shape=2), place={0: 0}),
    )
    tree = bind_tree(source=PLATE, layout=replace(DATA, inner=HALVES))
    flat = refine(view=before, axis=1, k=2)
    print(f"   tree: A[5, 2] -> path {tree.primary_owner(index=(5, 2))};  flat: grid {flat.grid.shape}, "
          f"A[5, 2] -> {flat.primary_owner(index=(5, 2))}")
    agree = 0
    for a0 in range(12):
        for a1 in range(8):
            path = tree.primary_owner(index=(a0, a1))
            if path[0] + path[1] == flat.primary_owner(index=(a0, a1)):
                agree += 1
    print(f"   the path, concatenated, is the flat worker for {agree} of 96 elements")
    # --8<-- [end:refine]
    assert tree.primary_owner(index=(5, 2)) == ((1, 0), (1,))
    assert flat.primary_owner(index=(5, 2)) == (1, 0, 1)
    assert flat.grid.shape == (4, 2, 2) and agree == 96

    # --8<-- [start:untouched]
    print("\n== 6. The originals are untouched")
    print(f"   DATA unchanged: {DATA == saved}; DATA.inner is still {DATA.inner}; the old view still says "
          f"A[5, 2] -> {short(before.primary_owner(index=(5, 2)))}")
    # --8<-- [end:untouched]
    assert DATA == saved and DATA.inner is None and before.primary_owner(index=(5, 2)) == (1, 0)

    print("\n== 7. What the library refuses")
    # --8<-- [start:refusals]
    five_pieces = Decomposition(
        UnevenBlock(axis=0, parts=5),           # 5 pieces on axis 0, but the map has 4 workers there
        Block(axis=1, parts=2),
    )
    small_grid = Map(grid=Grid(shape=(2, 2)), place={0: 0, 1: 1})
    small_permutation = OwnerMap(grid=Grid(shape=(2, 2)), exprs={0: "1 - t0", 1: "t1"})
    attempts = [
        ("cut with 5 pieces on axis 0, map for 4",
         lambda: bind(source=PLATE, decomposition=replace(DATA, cut=five_pieces))),
        ("map on Grid((2, 2)), cut 4x2",
         lambda: bind(source=PLATE, decomposition=replace(DATA, map=small_grid))),
        ("a 2x2 permutation composed before SHIFT",
         lambda: bind(
             source=PLATE,
             decomposition=replace(DATA, map=compose(first=small_permutation, second=SHIFT)),
         )),
        ("bind a layout with inner",
         lambda: bind(source=PLATE, decomposition=replace(DATA, inner=HALVES))),
    ]
    refused = 0
    for text, attempt in attempts:
        try:
            attempt()
        except ValueError as e:
            refused += 1
            print(f"   {text}:\n     ValueError: {e}")
        else:
            raise AssertionError(f"{text} was accepted")
    # --8<-- [end:refusals]
    assert refused == 4

    if out is not None:
        Path(out).mkdir(parents=True, exist_ok=True)
        visualize(
            views={"before": before, "map": after_map, "cut": after_cut, "composed": composed_view},
            labels={
                "before": "before: DATA",
                "map": "replace(DATA, map=SHIFT)",
                "cut": "replace(DATA, cut=UNEVEN)",
                "composed": "replace(DATA, map=compose(MIRROR, SHIFT))",
            },
            title="One decision changed at a time",
            filename=f"{out}/figure.html",
        )
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
