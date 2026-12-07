"""Chapter 8, is the placement legal? Reading a layout as a placement on PEs.

    python3 tutorial/08_placement/run.py [figure directory]

The eight logical workers of the running example, Grid((4, 2)), must finally
sit on physical PEs. An abstract 8x4 PE array is bound as a domain whose
elements are PEs, cut into 2x2-PE regions and mapped onto the same workers.
The placement checks then ask: does every PE belong to one worker, does each
worker get one rectangle, is any worker left without PEs? This script prints
what the chapter states and checks every number it prints. With a directory
argument it also writes the chapter's figure there.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, DataSource, Decomposition, Domain, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        bind, bind_tree, check_placement, placement_problems, shared_workers)
from distlayout.viz import visualize  # noqa: E402


def short(coord):
    """Worker (1, 0) printed as 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def picture(view, label):
    """Axis 0 runs top to bottom (one line per a0), axis 1 left to right (one column per a1)."""
    rows, columns = view.shape
    header = "   a1 →"
    for a1 in range(columns):
        header += f" {a1:>3}"
    print(header)
    for a0 in range(rows):
        line = f"   a0={a0}"
        for a1 in range(columns):
            line += f" {label((a0, a1)):>3}"
        print(line)


def report(name, view, **constraints):
    """Print the problems the selected constraints find, one per line; return them."""
    problems = placement_problems(layout=view, **constraints)
    arguments = [name]
    for key, value in constraints.items():
        arguments.append(f"{key}={value}")
    noun = "problem" if len(problems) == 1 else "problems"
    print(f"   placement_problems({', '.join(arguments)}): {len(problems)} {noun}")
    for p in problems:
        print(f"     {p}")
    return problems


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:pes]
    PE = Domain(
        shape=(8, 4),                                  # an abstract 8x4 PE array, not a device
        name="PE",
    )
    WORKERS = Grid(shape=(4, 2))                       # the same eight workers as the data
    REGIONS = Decomposition(
        Block(axis=0, parts=4),                        # 4x2 regions of 2x2 PEs
        Block(axis=1, parts=2),
    )
    good = bind(
        source=PE,
        decomposition=Layout(
            cut=REGIONS,
            map=Map(grid=WORKERS, place={0: 0, 1: 1}),
            level="PE",
        ),
    )
    good.validate()
    print("== 1. A placement is a layout whose domain is PEs")
    print(f"   worker 10 holds PEs {good.held_regions(pe=(1, 0))[0]}; PE (5, 2) belongs to worker "
          f"{short(good.primary_owner(index=(5, 2)))}")
    picture(good, lambda pe: short(good.primary_owner(index=pe)))
    # --8<-- [end:pes]
    assert good.held_regions((1, 0)) == (good.partition_region((1, 0)),)
    assert str(good.held_regions((1, 0))[0]) == "[2:4, 0:2)"
    assert good.primary_owner((5, 2)) == (2, 1)

    # --8<-- [start:shared]
    plate = bind(
        source=DataSource(handle=None, global_shape=(12, 8)),
        decomposition=Layout(
            cut=Decomposition(Block(axis=0, parts=4), Block(axis=1, parts=2)),
            map=Map(grid=WORKERS, place={0: 0, 1: 1}),
        ),
    )
    print(f"   shared_workers(plate, placement) = {shared_workers(first=plate, second=good)!r}")
    without_worker = 0
    for a0 in range(8):
        for a1 in range(4):
            if not good.holders(index=(a0, a1)):
                without_worker += 1
    print(f"   PEs without a worker: {without_worker} of {PE.size}")
    # --8<-- [end:shared]
    assert shared_workers(plate, good) == Domain((4, 2))
    assert without_worker == 0 and PE.size == 32

    # --8<-- [start:good]
    print("\n== 2. The good placement passes every rule")
    problems = report("good", good, require_occupied=True)
    check_placement(layout=good, require_occupied=True)        # returns None: nothing to report
    # --8<-- [end:good]
    assert problems == ()

    # --8<-- [start:replicated]
    print("\n== 3. Replicated: a legal data layout, not an exclusive placement")
    BANDS = Decomposition(Block(axis=0, parts=4))       # four bands of 2x4 PEs (2 rows each)
    replicated = bind(
        source=PE,
        decomposition=Layout(
            cut=BANDS,
            map=Map(
                grid=WORKERS,
                place={0: 0},                           # cut axis 0 goes to grid axis 0
                replicate=[1],                          # grid axis 1 holds copies
            ),
            level="PE",
        ),
    )
    replicated.validate()                               # fine as data: worker (b, 1) holds a copy
    print(f"   holders of PE (2, 0): {replicated.holders(index=(2, 0))}")
    replicated_problems = report("replicated", replicated)
    relaxed = placement_problems(layout=replicated, require_exclusive=False)
    print(f"   with require_exclusive=False: {len(relaxed)} problems")
    # --8<-- [end:replicated]
    assert replicated.holders((2, 0)) == ((1, 0), (1, 1))
    assert len(replicated_problems) == 1 and replicated_problems[0].rule == "exclusive"
    assert placement_problems(replicated, require_exclusive=False) == ()

    # --8<-- [start:scattered]
    print("\n== 4. Scattered: every PE has one worker, but a worker's PEs are not one rectangle")
    STRIPES = Decomposition(
        Block(axis=0, parts=8),                         # 8x2 pieces, each 1x2 PEs (half a row)
        Block(axis=1, parts=2),
    )
    scattered = bind(
        source=PE,
        decomposition=Layout(
            cut=STRIPES,
            map=OwnerMap(grid=WORKERS, exprs={0: "t0 mod 4", 1: "t1"}),
            level="PE",
        ),
    )
    scattered.validate()
    picture(scattered, lambda pe: short(scattered.primary_owner(index=pe)))
    print(f"   worker 10 holds {' and '.join(str(b) for b in scattered.held_regions(pe=(1, 0)))}")
    scattered_problems = report("scattered", scattered)
    print(f"   with require_rectangular=False: "
          f"{len(placement_problems(layout=scattered, require_rectangular=False))} problems")
    # --8<-- [end:scattered]
    assert len(scattered_problems) == 8
    for p in scattered_problems:
        assert p.rule == "rectangular"
    assert placement_problems(scattered, require_rectangular=False) == ()

    # --8<-- [start:idle]
    print("\n== 5. Idle workers: allowed by default, a problem when occupancy is required")
    PAIRS = OwnerMap(
        grid=WORKERS,
        exprs={0: "t0 floordiv 2", 1: "t1"},    # two regions per worker, one above the other
    )
    idle = bind(
        source=PE,
        decomposition=Layout(cut=REGIONS, map=PAIRS, level="PE"),
    )
    idle.validate()
    picture(idle, lambda pe: short(idle.primary_owner(index=pe)))
    default_problems = report("idle", idle)
    idle_problems = report("idle", idle, require_occupied=True)
    # --8<-- [end:idle]
    assert default_problems == ()
    idle_workers = []
    for p in idle_problems:
        assert p.rule == "occupied"
        idle_workers.append(p.path[0])
    assert idle_workers == [(2, 0), (2, 1), (3, 0), (3, 1)]

    # --8<-- [start:tree]
    print("\n== 6. Two levels: every node of the tree is checked")
    WORKER_LEVEL = Layout(
        cut=Decomposition(Block(axis=0, parts=2), Block(axis=1, parts=1)),
        map=Map(grid=Grid(shape=(2, 1)), place={0: 0, 1: 1}),
        level="worker",
    )
    SEGMENTS = Layout(
        cut=Decomposition(Block(axis=0, parts=2), Block(axis=1, parts=2)),
        map=Map(grid=Grid(shape=(2, 2)), place={0: 0, 1: 1}),
        level="segment",
        inner=WORKER_LEVEL,
    )
    tree = bind_tree(source=PE, layout=SEGMENTS)      # 4 segments of 4x2 PEs, 2 workers of 2x2 PEs each
    print(f"   PE (5, 2) -> path {tree.primary_owner(index=(5, 2))}")
    tree_problems = report("tree", tree, require_occupied=True)
    copies = replace(
        WORKER_LEVEL,
        map=Map(
            grid=Grid(shape=(2, 1, 2)),
            place={0: 0, 1: 1},
            replicate=[2],                              # the new grid axis 2 holds copies
        ),
    )
    copied = bind_tree(source=PE, layout=replace(SEGMENTS, inner=copies))
    copied_problems = report("copied", copied)
    # --8<-- [end:tree]
    assert tree.primary_owner((5, 2)) == ((1, 1), (0, 0))
    assert tree_problems == ()
    assert len(copied_problems) == 4
    for p in copied_problems:
        assert p.rule == "exclusive" and p.level == "worker" and len(p.path) == 1

    print("\n== 7. What the library refuses")
    # --8<-- [start:refusals]
    try:
        check_placement(layout=scattered)
    except ValueError as e:
        lines = str(e).splitlines()
        print(f"   check_placement(scattered)  ValueError: {lines[0]}")
        print(f"   {lines[1]}")
        print(f"     ... and {len(lines) - 2} more lines")
    else:
        raise AssertionError("check_placement accepted a scattered placement")
    try:
        placement_problems(
            layout=Layout(cut=REGIONS, map=Map(grid=WORKERS, place={0: 0, 1: 1})),
        )
    except TypeError as e:
        print(f"   placement_problems(Layout(...))  TypeError: {e}")
    else:
        raise AssertionError("placement_problems accepted an unbound layout")
    # --8<-- [end:refusals]
    assert len(lines) == 9

    if out is not None:
        Path(out).mkdir(parents=True, exist_ok=True)
        visualize(
            views={"good": good, "replicated": replicated, "scattered": scattered, "idle": idle},
            problems={
                "good": placement_problems(layout=good, require_occupied=True),
                "replicated": replicated_problems,
                "scattered": scattered_problems,
                "idle": idle_problems,
            },
            labels={
                "good": "good: 2x2 PEs per worker",
                "replicated": "replicated bands",
                "scattered": "scattered stripes",
                "idle": "idle workers",
            },
            title="Placements of 8 workers on an 8x4 PE array",
            filename=f"{out}/figure.html",
        )
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
