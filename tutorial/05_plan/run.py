"""Chapter 5, what has to move: a halo request and its materialization plan.

    python3 tutorial/05_plan/run.py [figure directory]

Worker (1, 0) owns the block [3:6, 0:4) of the 12x8 plate. To update the edge
of its block with the five-point stencil it also needs a ring of neighbour
values, a halo. The script asks the bound view for a plan that assembles the
halo box in the worker's local buffer, prints every transfer of that plan and
checks every number it prints. With a directory argument it also writes the
chapter's figure there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import Block, Box, DataSource, Decomposition, Grid, Map, bind  # noqa: E402
from distlayout.viz import visualize  # noqa: E402

STENCIL = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]       # the five-point stencil's offsets


def short(coord):
    """Worker (1, 0) is printed 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def describe(transfer):
    if transfer.local:
        return "local"
    return f"from {short(transfer.src_pe)}"


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:view]
    A = DataSource(
        handle=None,                                  # the plate; no storage needed here
        global_shape=(12, 8),                         # 12 rows, 8 columns
    )
    data = bind(
        source=A,
        decomposition=Decomposition(
            Block(axis=0, parts=4),                   # rows into 4 bands
            Block(axis=1, parts=2),                   # columns into 2 bands
        ),
        mapping=Map(
            grid=Grid(shape=(4, 2)),                  # 4 x 2 workers
            place={0: 0, 1: 1},                       # piece axis 0 -> grid axis 0, piece axis 1 -> grid axis 1
        ),
    )
    me = (1, 0)
    block = data.held_region(pe=me)
    print("== 1. Worker 10 and its block")
    print(f"   worker 10 holds {block}")
    # --8<-- [end:view]
    assert block == Box(offset=(3, 0), size=(3, 4))

    # --8<-- [start:request]
    start = []
    stop = []
    for axis in range(2):
        start.append(block.offset[axis] - 1)                         # grow by the halo radius, 1
        stop.append(block.stop[axis] + 1)
    grown = Box.from_bounds(start=start, stop=stop)
    request = grown.intersect(other=Box.full(shape=A.global_shape))  # clip to the plate
    print("\n== 2. The halo request: the block grown by one, clipped to the plate")
    print(f"   grown {grown}, clipped {request} = {request!r}, volume {request.volume}")
    # --8<-- [end:request]
    assert str(grown) == "[2:7, -1:5)"
    assert request == Box(offset=(2, 0), size=(5, 5)) and request.volume == 25

    # --8<-- [start:plan]
    plan = data.plan(pe=me, request=request)
    print("\n== 3. The plan: one transfer per piece the request touches")
    print(f"   plan for worker {short(plan.pe)}, request {plan.request}")
    print(f"   {'region':<16}{'dst_offset':<12}source")
    for t in plan.transfers:
        print(f"   {str(t.region):<16}{str(t.dst_offset):<12}{describe(t)}")
    remote_elements = 0
    for t in plan.remote:
        remote_elements += t.region.volume
    sources = []
    for t in plan.remote:
        sources.append(short(t.src_pe))
    print(f"   {len(plan.local)} local, {len(plan.remote)} remote (from {', '.join(sources)}); "
          f"{remote_elements} of {request.volume} elements arrive from other workers")
    # --8<-- [end:plan]
    assert len(plan.transfers) == 6 and len(plan.local) == 1 and len(plan.remote) == 5
    assert sources == ["00", "01", "11", "20", "21"]
    assert remote_elements == 13 and not plan.is_local
    assert plan.local[0].region == block and plan.local[0].dst_offset == (1, 0)

    # --8<-- [start:buffer]
    print("\n== 4. The local buffer of shape (5, 5): which transfer fills each cell")
    fill = {}
    for t in plan.transfers:
        for g in t.region.indices():
            cell = (g[0] - request.offset[0], g[1] - request.offset[1])   # = dst_offset + position in region
            fill[cell] = "##" if t.local else short(t.src_pe)
    for row in range(request.size[0]):                                # axis 0 runs down
        line = ""
        for col in range(request.size[1]):                            # axis 1 runs across
            line += f" {fill[(row, col)]}"
        print(f"   row {row}:{line}")
    # --8<-- [end:buffer]
    assert len(fill) == 25
    assert fill[(0, 0)] == "00" and fill[(0, 4)] == "01" and fill[(1, 0)] == "##"
    assert fill[(1, 4)] == "11" and fill[(4, 0)] == "20" and fill[(4, 4)] == "21"

    # --8<-- [start:every]
    print("\n== 5. Remote sources of every worker's halo (axis 0 down, axis 1 across)")
    counts = {}
    for w in data.grid.coords():
        held = data.held_region(pe=w)
        lo = []
        hi = []
        for axis in range(2):
            lo.append(held.offset[axis] - 1)
            hi.append(held.stop[axis] + 1)
        halo = Box.from_bounds(start=lo, stop=hi).intersect(other=Box.full(shape=A.global_shape))
        counts[w] = len(data.plan(pe=w, request=halo).remote)
    for row in range(4):
        print(f"   {short((row, 0))}: {counts[(row, 0)]}   {short((row, 1))}: {counts[(row, 1)]}")
    # --8<-- [end:every]
    assert counts[(0, 0)] == 3 and counts[(3, 1)] == 3 and counts[(1, 0)] == 5 and counts[(2, 1)] == 5

    # --8<-- [start:default]
    own = data.plan(pe=me)                                               # no request: what the worker holds
    print("\n== 6. With no request, the plan covers what the worker already holds")
    print(f"   request {own.request}: {len(own.transfers)} transfer, all local: {own.is_local}")
    # --8<-- [end:default]
    assert own.request == block and own.is_local and len(own.transfers) == 1

    # --8<-- [start:replicated]
    strips = bind(
        source=A,
        decomposition=Decomposition(Block(axis=0, parts=4)),
        mapping=Map(
            grid=Grid(shape=(4, 2)),
            place={0: 0},                             # piece axis 0 -> grid axis 0
            replicate=[1],                            # every worker along grid axis 1 holds a copy
        ),
    )
    copy = strips.plan(pe=(1, 1), request=request)                             # worker 11 holds a replica of [3:6, 0:8)
    print("\n== 7. The same request on a replicated layout (bands of rows, grid axis 1 replicated)")
    holders = []
    for h in strips.holders(index=(2, 0)):
        holders.append(short(h))
    print(f"   holders of (2, 0): {', '.join(holders)}; primary owner {short(strips.primary_owner(index=(2, 0)))}")
    for t in copy.transfers:
        print(f"   {str(t.region):<16}{str(t.dst_offset):<12}{describe(t)}")
    # --8<-- [end:replicated]
    assert strips.holders(index=(2, 0)) == ((0, 0), (0, 1))
    assert len(copy.local) == 1 and len(copy.remote) == 2
    assert [t.src_pe for t in copy.remote] == [(0, 0), (2, 0)]

    # --8<-- [start:overfetch]
    needed = set()                                                    # what the five-point stencil reads
    for c in block.indices():
        for off in STENCIL:
            g = (c[0] + off[0], c[1] + off[1])
            if request.contains(index=g):
                needed.add(g)
    read = []
    unread = []
    for t in plan.remote:
        used = False
        for g in t.region.indices():
            if g in needed:
                used = True
        if used:
            read.append(short(t.src_pe))
        else:
            unread.append(short(t.src_pe))
    print("\n== 8. The box over-fetches: what the five-point stencil really reads")
    skipped = []
    for g in request.indices():
        if g not in needed:
            skipped.append(g)
    print(f"   elements read: {len(needed)} of the {request.volume} requested; never read: {skipped}")
    print(f"   remote sources read: {', '.join(read)}; never read: {', '.join(unread)} (the corners)")
    # --8<-- [end:overfetch]
    assert skipped == [(2, 4), (6, 4)]
    assert len(needed) == 23 and read == ["00", "11", "20"] and unread == ["01", "21"]

    print("\n== 9. What the library refuses")
    relation = {"id": "halo", "plans": plan, "at": "A", "source": "A"}
    attempts = [("data.plan(me, grown)", lambda: data.plan(pe=me, request=grown)),
                ("data.plan(me, Box((2,), (5,)))",
                 lambda: data.plan(pe=me, request=Box(offset=(2,), size=(5,)))),
                ("data.plan((4, 0), request)", lambda: data.plan(pe=(4, 0), request=request)),
                ("visualize: a bare plan", lambda: visualize(views={"A": data}, relations=[relation]))]
    for text, attempt in attempts:
        try:
            attempt()
        except (IndexError, ValueError, TypeError) as e:
            print(f"   {text:<32} {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")

    if out is not None:
        relation = {"id": "halo", "label": "halo request of worker 10", "plans": {me: ((plan,),)},
                    "at": "A", "source": "A"}
        visualize(
            views={"A": data},
            relations=[relation],
            labels={"A": "A, 3x4 blocks on 4x2 workers"},
            title="Chapter 5: the halo plan of worker 10",
            filename=f"{out}/figure.html",
        )
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
