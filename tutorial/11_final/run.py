"""Chapter 11, the whole picture: every decision of the stencil, assembled in one script.

    python3 tutorial/11_final/run.py [figure directory]

One step of heat diffusion on the 12x8 plate,

    B[i, j] = A[i, j] + A[i-1, j] + A[i+1, j] + A[i, j-1] + A[i, j+1]      (zero outside)

computed by eight logical workers, Grid((4, 2)), placed on an 8x4 array of
physical PEs. Each decision is its own bound view, made in an earlier chapter;
this script makes them again, checks that they agree on one worker domain,
asks the library what they imply, and draws them together. With a directory
argument it writes the chapter's figures there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, Decomposition, Domain, Grid, Layout, Map, OwnerMap, access_plans,  # noqa: E402
                        bind, bind_tree, check_placement, output_plans, placement_problems, shared_workers)
from distlayout.viz import visualize  # noqa: E402

STENCIL = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]       # B[i, j] reads A at (i, j) + each offset


def short(coord):
    """Worker (1, 0) printed as 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def read_counts(reads):
    """Local and remote element reads, summed over every worker, compute box and offset."""
    local = remote = 0
    for per_box in reads.values():
        for per_offset in per_box:
            for plan in per_offset:
                if plan is None:                      # the shifted box lies outside the plate: clipped
                    continue
                for t in plan.transfers:
                    if t.local:
                        local += t.region.volume
                    else:
                        remote += t.region.volume
    return local, remote


def remote_writes(writes):
    """Output elements computed by a worker other than their owner."""
    remote = 0
    for plans in writes.values():
        for plan in plans:
            for t in plan.transfers:
                if not t.local:
                    remote += t.region.volume
    return remote


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:views]
    A = Domain(shape=(12, 8), name="A")                       # ch. 1: the plate we read
    B = Domain(shape=(12, 8), name="B")                       #        the plate we write
    iterations = Domain(shape=(12, 8), name="iterations")     #        one iteration per output element
    PES = Domain(shape=(8, 4), name="PE")                     # ch. 8: an abstract 8x4 PE array
    WORKERS = Grid(shape=(4, 2))                              # ch. 3: eight logical workers
    BLOCKS = Decomposition(                                   # ch. 2: 3x4 pieces
        Block(axis=0, parts=4),
        Block(axis=1, parts=2),
    )

    data = bind(                                              # ch. 4: blocks on the grid
        source=A,
        decomposition=BLOCKS,
        mapping=Map(grid=WORKERS, place={0: 0, 1: 1}),
    )
    compute = bind(                                           # ch. 10: blocks, each on the next worker
        source=iterations,
        decomposition=BLOCKS,
        mapping=OwnerMap(grid=WORKERS, exprs={0: "(t0 + 1) mod 4", 1: "t1"}),
    )
    output = bind(                                            # ch. 10: one column per piece
        source=B,
        decomposition=Decomposition(
            Block(axis=0, parts=1),
            Block(axis=1, parts=8),
        ),
        mapping=OwnerMap(grid=WORKERS, exprs={0: "t1 floordiv 2", 1: "t1 mod 2"}),
    )
    place = bind(                                             # ch. 8: each worker on a 2x2 group of PEs
        source=PES,
        decomposition=Decomposition(
            Block(axis=0, parts=4),
            Block(axis=1, parts=2),
        ),
        mapping=Map(grid=WORKERS, place={0: 0, 1: 1}),
    )
    # --8<-- [end:views]

    print("== 1. Four decisions, four bound views")
    w = (1, 0)
    print(f"   worker {short(w)}: holds A {data.held_region(w)}, computes {compute.held_region(w)}, "
          f"owns B {output.owned_region(w)}, sits on PEs {place.held_region(w)}")
    print(f"   A[5, 2] is held by {short(data.primary_owner((5, 2)))}, computed by "
          f"{short(compute.primary_owner((5, 2)))}, B[5, 2] owned by {short(output.primary_owner((5, 2)))}")
    assert str(data.held_region(w)) == "[3:6, 0:4)"
    assert str(compute.held_region(w)) == "[0:3, 0:4)"
    assert str(output.owned_region(w)) == "[0:12, 2:3)"
    assert str(place.held_region(w)) == "[2:4, 0:2)"
    assert data.primary_owner((5, 2)) == (1, 0)
    assert compute.primary_owner((5, 2)) == (2, 0)
    assert output.primary_owner((5, 2)) == (1, 0)
    for view in (data, compute, output, place):
        view.validate()

    # --8<-- [start:shared]
    print("\n== 2. One worker domain")
    workers = shared_workers(data, compute, output, place)
    print(f"   shared_workers(data, compute, output, place) = {workers!r}")
    # --8<-- [end:shared]
    assert workers == Domain(shape=(4, 2))

    # --8<-- [start:plans]
    print("\n== 3. What the stencil needs")
    reads = access_plans(               # per worker, per compute box, per offset: a plan on A
        data=data,
        compute=compute,
        offsets=STENCIL,
    )
    writes = output_plans(              # per owner of B, per owned region: a plan on compute
        output=output,
        compute=compute,
    )
    local, remote = read_counts(reads)
    positions = 12 * 8 * len(STENCIL)
    print(f"   {positions} positions, {positions - local - remote} outside the plate (clipped); "
          f"{local + remote} reads of A ({local} local, {remote} remote); remote writes of B: {remote_writes(writes)}")
    # --8<-- [end:plans]
    assert (local, remote, remote_writes(writes)) == (24, 416, 84)
    assert (positions, local + remote) == (480, 440)

    # --8<-- [start:placement]
    print("\n== 4. Is the placement legal?")
    problems = placement_problems(     # exclusive, rectangular, occupied
        layout=place,
        require_occupied=True,
    )
    print(f"   placement_problems(place, require_occupied=True) = {problems}")
    print(f"   each worker sits on {place.held_region((0, 0)).volume} PEs")
    # --8<-- [end:placement]
    assert problems == () and place.held_region((0, 0)).volume == 4

    # --8<-- [start:hierarchy]
    print("\n== 5. The memory hierarchy of the plate (L2 -> L1)")
    l1 = Layout(
        cut=Decomposition(Block(axis=0, parts=3), Block(axis=1, parts=2)),
        map=Map(grid=Grid(shape=(3, 2)), place={0: 0, 1: 1}),
        level="L1",
    )
    l2 = Layout(
        cut=Decomposition(Block(axis=0, parts=2), Block(axis=1, parts=2)),
        map=Map(grid=Grid(shape=(2, 2)), place={0: 0, 1: 1}),
        level="L2",
        inner=l1,                     # every L2 piece is cut again into L1 pieces
    )
    tree = bind_tree(source=A, layout=l2)
    capacity = {"L2": 512 * 1024, "L1": 64 * 1024}    # usable bytes per memory
    for fit in tree.fit(capacity=capacity, element_bytes=4, depth=2):     # f32, double-buffered
        print(f"   {fit.level}: fullest memory needs {fit.needed} B of {fit.available} B -> fits: {fit.fits}")
    print(f"   {len(list(tree.paths()))} leaf paths; path ((1, 0), (2, 1)) holds "
          f"{tree.held_regions(path=((1, 0), (2, 1)))[0]}")
    # --8<-- [end:hierarchy]
    fits = tree.fit(capacity=capacity, element_bytes=4, depth=2)
    assert [(f.level, f.needed, f.fits) for f in fits] == [("L2", 192, True), ("L1", 32, True)]
    assert len(list(tree.paths())) == 24
    assert str(tree.held_regions(((1, 0), (2, 1)))[0]) == "[10:12, 2:4)"

    # --8<-- [start:summary]
    print("\n== 6. Summary: each decision changes only what depends on it")
    owner_computes = bind(
        source=iterations,
        decomposition=BLOCKS,
        mapping=Map(grid=WORKERS, place={0: 0, 1: 1}),
    )
    owned_like_data = bind(
        source=B,
        decomposition=BLOCKS,
        mapping=Map(grid=WORKERS, place={0: 0, 1: 1}),
    )
    idle = bind(                       # 2x2 pieces on a 4x2 grid: half the workers get no PEs
        source=PES,
        decomposition=Decomposition(
            Block(axis=0, parts=2),
            Block(axis=1, parts=2),
        ),
        mapping=OwnerMap(grid=WORKERS, exprs={0: "t0", 1: "t1"}),
    )
    rows = [("owner computes (ch. 10)", owner_computes, owned_like_data, place),
            ("shifted compute", compute, owned_like_data, place),
            ("+ column-strip output (final)", compute, output, place),
            ("final, PEs cut in 4 pieces", compute, output, idle)]
    table = []
    print(f"   {'layouts':<30}{'local reads':>12}{'remote reads':>13}{'remote writes':>14}{'placement problems':>20}")
    for name, c, o, p in rows:
        shared_workers(data, c, o, p)
        n_local, n_remote = read_counts(access_plans(data=data, compute=c, offsets=STENCIL))
        n_writes = remote_writes(output_plans(output=o, compute=c))
        n_problems = len(placement_problems(layout=p, require_occupied=True))
        table.append((n_local, n_remote, n_writes, n_problems))
        print(f"   {name:<30}{n_local:>12}{n_remote:>13}{n_writes:>14}{n_problems:>20}")
    # --8<-- [end:summary]
    assert table == [(368, 72, 0, 0), (24, 416, 96, 0), (24, 416, 84, 0), (24, 416, 84, 4)]

    print("\n== 7. What the library refuses")
    other = bind(
        source=iterations,
        decomposition=Decomposition(Block(axis=0, parts=2), Block(axis=1, parts=2)),
        mapping=Map(grid=Grid(shape=(2, 2)), place={0: 0, 1: 1}),
    )
    replicated = bind(
        source=iterations,
        decomposition=Decomposition(Block(axis=0, parts=4)),
        mapping=Map(grid=WORKERS, place={0: 0}, replicate=[1]),
    )
    attempts = [
        ("access_plans(..., boundary='wrap')",
         lambda: access_plans(data=data, compute=compute, offsets=STENCIL, boundary="wrap")),
        ("access_plans(data, replicated)",
         lambda: access_plans(data=data, compute=replicated, offsets=STENCIL)),
        ("access_plans(tree, compute)",
         lambda: access_plans(data=tree, compute=compute, offsets=STENCIL)),
        ("shared_workers(data, other)",
         lambda: shared_workers(data, other)),
        ("check_placement(idle, ...)",
         lambda: check_placement(layout=idle, require_occupied=True)),
    ]
    for text, attempt in attempts:
        try:
            attempt()
        except (NotImplementedError, TypeError, ValueError) as e:
            lines = str(e).splitlines()
            print(f"   {text:<36} {type(e).__name__}: {lines[0]}")
            for line in lines[1:2]:                   # check_placement lists one problem per line
                print(f"   {'':<36}   {line.strip()} ...")
        else:
            raise AssertionError(f"{text} was accepted")

    # --8<-- [start:figure]
    relations = [
        {"id": "reads", "label": "stencil reads of A", "plans": reads, "at": "compute", "source": "data",
         "offsets": STENCIL},
        {"id": "writes", "label": "B to its owners", "plans": writes, "at": "output", "source": "compute"},
    ]
    layers = {"data": data, "compute": compute, "output": output, "placement": place, "rejected": idle}
    labels = {"data": "A (data, blocks)", "compute": "iterations (shifted)", "output": "B (output, column strips)",
              "placement": "PEs (2x2 per worker)", "rejected": "PEs, a rejected placement"}
    problems = {"placement": placement_problems(place, require_occupied=True),
                "rejected": placement_problems(idle, require_occupied=True)}
    if out is not None:
        visualize(views=layers, relations=relations, problems=problems, labels=labels,
                  title="The stencil on the 12x8 plate: data, compute, output, placement",
                  filename=f"{out}/figure.html")
        visualize(views=tree, title="The plate in L2 and L1", filename=f"{out}/hierarchy.html")
    # --8<-- [end:figure]
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
