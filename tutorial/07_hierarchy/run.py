"""Chapter 7, two levels: an L2 layout with an L1 layout inside every piece.

    python3 tutorial/07_hierarchy/run.py [figure directory]

The outer level cuts the 12x8 plate into four 6x4 pieces for a 2x2 grid of
L2 workers. Inside every piece the inner level cuts six 2x2 pieces for a 3x2
grid of L1 workers. A worker is now a path, one coordinate per level. The
script prints what the chapter states and checks every number it prints. With
a directory argument it also writes the chapter's figures there
(figure.html, overrides.html).
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, Box, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        bind, bind_tree)
from distlayout.viz import visualize  # noqa: E402


def boxes(regions):
    """Held regions printed as half-open ranges, [4:6, 2:4)."""
    text = []
    for r in regions:
        text.append(str(r))
    return ", ".join(text)


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:tree]
    A = DataSource(
        handle=None,                          # no storage behind the plate in this chapter
        global_shape=(12, 8),                 # 12 rows, 8 columns
    )
    L1 = Layout(
        cut=Decomposition(
            Block(axis=0, parts=3),           # three row bands inside a piece
            Block(axis=1, parts=2),           # two column bands inside a piece
        ),
        map=Map(
            grid=Grid(shape=(3, 2)),          # 3x2 L1 workers
            place={0: 0, 1: 1},               # grid axis 0 takes cut axis 0, grid axis 1 takes cut axis 1
        ),
        level="L1",
    )
    L2 = Layout(
        cut=Decomposition(
            Block(axis=0, parts=2),
            Block(axis=1, parts=2),
        ),
        map=Map(
            grid=Grid(shape=(2, 2)),          # 2x2 L2 workers
            place={0: 0, 1: 1},
        ),
        level="L2",
        inner=L1,                             # L1 goes inside every L2 piece
    )
    tree = bind_tree(source=A, layout=L2)
    paths = list(tree.paths())
    print("== 1. One tree, two levels")
    print(f"   L2: {tree.view.shape} cut into pieces of {tree.view.local_shape(pe=(0, 0))} "
          f"on grid {tree.view.grid.shape}")
    print(f"   L1: each piece cut into pieces of {tree.local_shape(path=((0, 0), (0, 0)))} on grid "
          f"{tree.subtree(path=((0, 0),)).view.grid.shape}")
    print(f"   {len(paths)} leaf workers; the first three paths {paths[:3]}")
    # --8<-- [end:tree]
    assert tree.layout is L2 and len(paths) == 24
    assert tree.view.local_shape((0, 0)) == (6, 4) and tree.local_shape(((0, 0), (0, 0))) == (2, 2)

    # --8<-- [start:owner]
    path = tree.primary_owner(index=(5, 2))
    print("\n== 2. Who owns (5, 2): a path, one worker per level")
    print(f"   primary_owner((5, 2)) = {path}; holders {tree.holders(index=(5, 2))}")
    print(f"   L2 worker {path[0]} holds {boxes(tree.held_regions(path=path[:1]))}")
    print(f"   L1 worker {path} holds {boxes(tree.held_regions(path=path))}")
    # --8<-- [end:owner]
    assert path == ((0, 0), (2, 1)) and tree.holders((5, 2)) == (path,)
    assert tree.held_regions(path[:1]) == (Box((0, 0), (6, 4)),)
    assert tree.held_regions(path) == (Box((4, 2), (2, 2)),)

    # --8<-- [start:coords]
    print("\n== 3. One element, every coordinate system")
    for element in [(5, 2), (9, 6)]:
        p = tree.primary_owner(index=element)
        in_l2 = tree.local_index(index=element, path=p[:1])
        in_l1 = tree.local_index(index=element, path=p)
        back = tree.global_index(local=in_l1, path=p)
        print(f"   global {element}: path {p}, L2-local {in_l2}, L1-local {in_l1}, "
              f"global_index({in_l1}, path) = {back}")
    # --8<-- [end:coords]
    assert tree.local_index((5, 2), ((0, 0),)) == (5, 2) and tree.local_index((5, 2), path) == (1, 0)
    assert tree.primary_owner((9, 6)) == ((1, 1), (1, 1))
    assert tree.local_index((9, 6), ((1, 1),)) == (3, 2)
    assert tree.local_index((9, 6), ((1, 1), (1, 1))) == (1, 0)
    assert tree.global_index((1, 0), ((1, 1), (1, 1))) == (9, 6)

    # --8<-- [start:subtree]
    inside = tree.subtree(path=((1, 1),))                          # the L1 tree of L2 worker 11, zero-based
    print("\n== 4. subtree: the L1 tree inside one L2 worker")
    print(f"   subtree(((1, 1),)): frame {inside.view.shape}, layout is L1: {inside.layout is L1}; "
          f"(3, 2) -> {inside.primary_owner(index=(3, 2))}")
    # --8<-- [end:subtree]
    assert inside.view.shape == (6, 4) and inside.layout is L1 and inside.primary_owner((3, 2)) == ((1, 1),)

    # --8<-- [start:overrides]
    strips = Layout(
        cut=Decomposition(Block(axis=0, parts=6)),                  # six 1x4 rows
        map=Map(grid=Grid(shape=6), place={0: 0}),
        level="L1",
    )
    mixed = bind_tree(
        source=A,
        layout=replace(L2, overrides={(1, 0): strips}),             # only L2 piece (1, 0) is different
    )
    print("\n== 5. overrides: a different L1 layout in one L2 piece")
    print(f"   (9, 2) -> {mixed.primary_owner(index=(9, 2))}, holding "
          f"{boxes(mixed.held_regions(path=mixed.primary_owner(index=(9, 2))))}")
    print(f"   (5, 2) -> {mixed.primary_owner(index=(5, 2))}, unchanged")
    for layout, shape, pieces in mixed.classes():
        print(f"   class: L1 cut {layout.cut.rules}, piece shape {shape}, L2 pieces {pieces}")
    # --8<-- [end:overrides]
    assert mixed.primary_owner((9, 2)) == ((1, 0), (3,)) and mixed.primary_owner((5, 2)) == path
    assert len(tree.classes()) == 1 and len(mixed.classes()) == 2

    # --8<-- [start:fit]
    budget = {"L2": 128, "L1": 16}                            # usable bytes per memory: a toy budget
    print("\n== 6. fit: does the fullest memory of each level hold its data? (4-byte elements)")
    for depth in [1, 2]:
        for f in tree.fit(capacity=budget, element_bytes=4, depth=depth):
            print(f"   depth {depth}: {f.level} needs {f.needed} of {f.available} bytes at {f.where}: "
                  f"fits {f.fits}, split {f.split}")
    # --8<-- [end:fit]
    single = tree.fit(capacity=budget, element_bytes=4)
    double = tree.fit(capacity=budget, element_bytes=4, depth=2)
    assert [(f.level, f.needed, f.fits) for f in single] == [("L2", 96, True), ("L1", 16, True)]
    assert [(f.level, f.needed, f.fits, f.split) for f in double] == [("L2", 192, False, 2), ("L1", 32, False, 2)]

    # --8<-- [start:flatten]
    flat = tree.flatten()
    print("\n== 7. flatten: the uniform tree as one view")
    print(f"   grid {flat.grid.shape}; (5, 2) -> piece {flat.partition_of(index=(5, 2))}, "
          f"worker {flat.primary_owner(index=(5, 2))}")
    print(f"   {flat.to_attr()}")
    # --8<-- [end:flatten]
    assert flat.grid.shape == (2, 2, 3, 2) and flat.primary_owner((5, 2)) == path[0] + path[1]
    assert flat.partition_of((5, 2)) == (2, 1)

    print("\n== 8. What the library refuses")
    too_fine = replace(
        L2,
        inner=Layout(                                   # 4 parts do not divide the 6 rows of a piece evenly
            cut=Decomposition(Block(axis=0, parts=4), Block(axis=1, parts=2)),
            map=Map(grid=Grid(shape=(4, 2)), place={0: 0, 1: 1}),
        ),
    )
    stacked = Layout(
        cut=Decomposition(Block(axis=0, parts=4), Block(axis=1, parts=2)),
        map=OwnerMap(grid=Grid(shape=(2, 2)), exprs={0: "t0 mod 2", 1: "t1"}),   # several pieces per worker
        inner=Layout(
            cut=Decomposition(Block(axis=0, parts=3)),
            map=Map(grid=Grid(shape=3), place={0: 0}),
        ),
    )
    attempts = [
        ("bind(A, L2)", lambda: bind(source=A, decomposition=L2)),
        ("bind_tree(A, too_fine)", lambda: bind_tree(source=A, layout=too_fine)),
        ("bind_tree(A, stacked)", lambda: bind_tree(source=A, layout=stacked)),
        ("mixed.flatten()", lambda: mixed.flatten()),
        ('tree.fit({"L2": 128}, 4)', lambda: tree.fit(capacity={"L2": 128}, element_bytes=4)),
        ("tree.held_regions(path + ((0, 0),))", lambda: tree.held_regions(path=path + ((0, 0),))),
    ]
    for text, attempt in attempts:
        try:
            attempt()
        except (ValueError, NotImplementedError) as e:
            print(f"   {text:<37} {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")

    if out is not None:
        visualize(
            views=tree,
            labels={"view": "A: L2 2x2, L1 3x2 in every piece"},
            title="Chapter 7: two levels",
            filename=f"{out}/figure.html",
        )
        visualize(
            views=mixed,
            labels={"view": "A: L2 piece (1, 0) cut into rows"},
            title="Chapter 7: one override",
            filename=f"{out}/overrides.html",
        )
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
