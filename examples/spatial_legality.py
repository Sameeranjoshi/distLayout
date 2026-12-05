"""Reading a layout as a spatial placement: which constraints does it meet? (milestone 05)

    python3 examples/spatial_legality.py

The bound domain is a 12x8 PE array and each map's grid is logical workers, so
pieces are physical regions and the map assigns them to workers. Every layout
below is a valid generic layout (``validate()`` passes); the placement checks
then apply the constraints the caller selects:

    generic layout validity        constructors, bind, validate()
            |
    selected spatial constraints   placement_problems / check_placement
            |
    target-specific legality       AIR limits, milestone 08 (not checked here)

Pictures: axis 0 (x) runs left to right, axis 1 (y) top to bottom; ``|`` and
``-`` are the 6x4 piece boundaries. Passing these checks is not AIR legality.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        bind, bind_tree, placement_problems)

ARRAY = DataSource(None, (12, 8))
SEG_CUT = Decomposition(Block(0, 2), Block(1, 2))
HERDS = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), {0: 0, 1: 1}), level="herd")

EXCLUSIVE = Map(Grid((2, 2)), {0: 0, 1: 1})
REPLICATED = Map(Grid((2, 2, 2)), {0: 0, 1: 1}, replicate=[2])        # two workers per piece
ROW_STACK = OwnerMap(Grid(2), {0: "t1"})                              # worker y holds both pieces of row y
DIAGONAL = OwnerMap(Grid(2), {0: "(t0 + t1) mod 2"})                  # worker 0 holds two opposite corners
IDLE = OwnerMap(Grid((3, 2)), {0: "t0", 1: "t1"})                     # column x = 2 of workers holds nothing


def short(coord):
    text = ""
    for c in coord:
        text += str(c)
    return text


def draw(label_of, width=12, height=8, piece=(6, 4)):
    lines = []
    for y in range(height):
        if y and y % piece[1] == 0:
            lines.append("-" * len(lines[-1]))
        row = ""
        for x in range(width):
            row += " | " if x and x % piece[0] == 0 else " "
            row += f"{label_of((x, y)):>3}"
        lines.append(row)
    return lines


def show(title, lines):
    print(title)
    for line in lines:
        print(line)


def report(layout, **constraints):
    chosen = []
    for name, value in constraints.items():
        chosen.append(f"{name}={value}")
    problems = placement_problems(layout, **constraints)
    print(f"  placement_problems({', '.join(chosen)}):")
    if not problems:
        print("    no problems")
    for p in problems:
        print(f"    {p}")


def primary_worker(view):
    return lambda pe: short(view.primary_owner(pe))


def main():
    print("== 1. An exclusive rectangular placement: one worker per 6x4 region\n")
    view = bind(ARRAY, Layout(SEG_CUT, EXCLUSIVE, level="segment"))
    view.validate()
    show("worker of each PE", draw(primary_worker(view)))
    report(view)
    print()

    print("== 2. Data replication: a valid layout, not an exclusive placement\n")
    view = bind(ARRAY, Layout(SEG_CUT, REPLICATED, level="segment"))
    view.validate()
    show("workers holding each PE (the primary, then the copy)",
         draw(lambda pe: str(len(view.holders(pe))) + "x"))
    print(f"  holders of PE (0, 0): {view.holders((0, 0))}")
    print("  As data, worker (0, 0, 1) holds a copy. As a placement, two execution groups claim the same PEs.")
    report(view)
    report(view, require_exclusive=False)
    print()

    print("== 3. Stacking whose union is a box: accepted\n")
    view = bind(ARRAY, Layout(SEG_CUT, ROW_STACK, level="segment"))
    show("worker of each PE (each holds two pieces)", draw(primary_worker(view)))
    report(view)
    print()

    print("== 4. Stacking whose union is not a box: the same layout under two constraint choices\n")
    view = bind(ARRAY, Layout(SEG_CUT, DIAGONAL, level="segment"))
    view.validate()
    show("worker of each PE", draw(primary_worker(view)))
    report(view)
    report(view, require_rectangular=False)
    print()

    print("== 5. Idle logical workers: allowed unless occupancy is required\n")
    view = bind(ARRAY, Layout(SEG_CUT, IDLE, level="segment"))
    view.validate()
    show("worker of each PE (grid 3x2: workers (2, 0) and (2, 1) appear nowhere)", draw(primary_worker(view)))
    report(view)
    report(view, require_occupied=True)
    print()

    print("== 6. Hierarchical conflicts caused by replication\n")
    tree = bind_tree(ARRAY, Layout(SEG_CUT, REPLICATED, level="segment", inner=HERDS))
    tree.validate()
    show("herd paths holding each PE", draw(lambda pe: str(len(tree.holders(pe))) + "x"))
    print(f"  holders of PE (0, 0): {tree.holders((0, 0))}")
    print("  Both segment copies share one herd subtree: each PE is held by two herds.")
    report(tree)
    replicated_herds = Layout(HERDS.cut, Map(Grid((3, 2, 2)), {0: 0, 1: 1}, replicate=[2]), level="herd")
    tree = bind_tree(ARRAY, Layout(SEG_CUT, EXCLUSIVE, level="segment", inner=replicated_herds))
    print("  A replicated herd level instead: a problem at every segment node")
    report(tree)
    return tree


if __name__ == "__main__":
    main()
