"""What a computation needs from independently bound views (milestone 07).

    python3 examples/access.py

Elementwise C = 2*A + 1 and the five-point stencil
B[i, j] = A[i, j] + A[i-1, j] + A[i+1, j] + A[i, j-1] + A[i, j+1] (zero outside)
on an 8x4 domain and eight logical workers, Grid((4, 2)).

Each role is an ordinary bound view; nothing groups them:

    data     bind(A, layout)        which worker holds A[i, j]
    compute  bind(iterations, ...)  which worker executes iteration (i, j)
    output   bind(B, layout)        which worker owns B[i, j]
    place    bind(PEs, ...)         which logical worker each physical PE belongs to

The requirements are existing plans (``DistributedView.plan``):
``access_plans`` asks the data view for every compute box shifted by every
offset; ``output_plans`` asks the compute view for every region an output worker
owns. A remote part is a requirement, not an error.

Axis 0 (i) runs left to right, axis 1 (j) top to bottom; worker (1, 0) prints "10".
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        access_plans, bind, bind_tree, output_plans, shared_workers)

SHAPE = (8, 4)
WORKERS = Grid((4, 2))
BLOCKS = Decomposition(Block(0, 4), Block(1, 2))
STRIPS = Decomposition(Block(0, 8), Block(1, 1))
STENCIL = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]

DATA = Layout(BLOCKS, Map(WORKERS, {0: 0, 1: 1}))                                        # 2x2 blocks
STRIP_DATA = Layout(STRIPS, OwnerMap(WORKERS, {0: "t0 floordiv 2", 1: "t0 mod 2"}))       # one row per piece
SHIFTED = Layout(BLOCKS, OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"}))              # run on the next worker
PE_BLOCKS = Decomposition(Block(0, 4), Block(1, 2))
PLACEMENTS = {
    "identity": Map(WORKERS, {0: 0, 1: 1}),
    "interleave": OwnerMap(WORKERS, {0: "(t0 mod 2) * 2 + t0 floordiv 2", 1: "t1"}),
}


def short(coord):
    text = ""
    for c in coord:
        text += str(c)
    return text


def picture(label):
    lines = []
    for j in range(SHAPE[1]):
        row = f"    j={j}  "
        for i in range(SHAPE[0]):
            row += f"{label((i, j)):>2} "
            if i == 3:
                row += "| "
        lines.append(row)
    return lines


def side_by_side(title_a, a, title_b, b):
    print(f"    {title_a:<36}{title_b}")
    for k in range(len(a)):
        print(f"{a[k]:<40}{b[k].strip()}")


def counts(data, compute, offsets):
    """Positions, references, local and remote references, unique remote elements, owner -> reader pairs."""
    plans = access_plans(data, compute, offsets)
    positions = references = local = remote = unique = 0
    pairs = set()
    for worker, per_box in plans.items():
        boxes = compute.held_regions(worker)
        seen = set()
        for k in range(len(boxes)):
            for m in range(len(offsets)):
                positions += boxes[k].volume
                plan = per_box[k][m]
                if plan is None:
                    continue
                for t in plan.transfers:
                    references += t.region.volume
                    if t.local:
                        local += t.region.volume
                    else:
                        remote += t.region.volume
                        pairs.add((t.src_pe, worker))
                        for e in t.region.indices():        # small domain: enumerate for the unique count
                            seen.add(e)
        unique += len(seen)
    return positions, references, positions - references, local, remote, unique, len(pairs)


def remote_writes(output, compute):
    n = 0
    for plans in output_plans(output, compute).values():
        for plan in plans:
            for t in plan.transfers:
                if not t.local:
                    n += t.region.volume
    return n


def main():
    A, B = DataSource(None, SHAPE), DataSource(None, SHAPE)
    iterations = DataSource(None, SHAPE)
    data, compute, output = bind(A, DATA), bind(iterations, SHIFTED), bind(B, DATA)
    print("== 1. Data ownership and compute assignment are separate views on one worker domain")
    print(f"   shared_workers(data, compute, output) = {shared_workers(data, compute, output)!r}\n")
    side_by_side("data: owner of A[i, j] (blocks)", picture(lambda e: short(data.primary_owner(e))),
                 "compute: executor of (i, j) (shifted by one)", picture(lambda e: short(compute.primary_owner(e))))

    print("\n== 2. Stencil reads of worker (1, 0): one existing plan per compute box and offset")
    reads = access_plans(data, compute, STENCIL)
    box = compute.held_regions((1, 0))[0]
    need = {}
    for plan in reads[(1, 0)][0]:
        if plan is None:
            continue
        for t in plan.transfers:
            for e in t.region.indices():
                need[e] = "LL" if t.local else "rr"
    print(f"   it runs {box}. rr: read from another worker, LL: read from itself; '.': not read")
    print("\n".join(picture(lambda e: need.get(e, " ."))))
    for m in range(len(STENCIL)):
        plan = reads[(1, 0)][0][m]
        parts = []
        for t in plan.transfers:
            parts.append(f"{t.region} " + ("local" if t.local else f"from {short(t.src_pe)}"))
        print(f"   offset {str(STENCIL[m]):<8} request {str(plan.request):<11} -> {', '.join(parts)}")
    print("   The i-1 and j-1 positions of i = 0 and j = 0 are outside: clipped, nothing is requested.")
    print("   Their value (zero) is the program's boundary rule, not part of the plan.")

    print("\n== 3. Counts (8x4; reads of A)")
    print(f"   {'program':<12}{'data':<11}{'compute':<15}{'positions':>9}{'refs':>6}{'outside':>8}"
          f"{'local':>6}{'remote':>7}{'unique':>7}{'pairs':>6}")
    rows = [("elementwise", [(0, 0)], "blocks", DATA, "owner computes", DATA),
            ("elementwise", [(0, 0)], "blocks", DATA, "shifted", SHIFTED),
            ("stencil", STENCIL, "blocks", DATA, "owner computes", DATA),
            ("stencil", STENCIL, "blocks", DATA, "shifted", SHIFTED),
            ("stencil", STENCIL, "row strips", STRIP_DATA, "blocks", DATA)]
    for program, offsets, dname, dlayout, cname, clayout in rows:
        n = counts(bind(A, dlayout), bind(iterations, clayout), offsets)
        print(f"   {program:<12}{dname:<11}{cname:<15}{n[0]:>9}{n[1]:>6}{n[2]:>8}{n[3]:>6}{n[4]:>7}{n[5]:>7}{n[6]:>6}")
    print("   positions: iterations x offsets; refs: in-domain reads, with multiplicity; outside: clipped positions;")
    print("   unique: distinct remote elements per worker, summed; pairs: (owner, reader) worker pairs.")
    print("   Runtime transfers and messages (merging, DMA, routing) are not determined here.")

    print("\n== 4. Output ownership is its own layout: output_plans asks the compute view")
    plan = output_plans(output, compute)[(0, 0)][0]
    t = plan.transfers[0]
    print(f"   B owned like A (blocks): owner 00 owns {plan.request}, computed by {short(t.src_pe)}"
          f" -> remote writes {remote_writes(output, compute)}")
    print(f"   B owned like the compute layout: remote writes {remote_writes(bind(B, SHIFTED), compute)}")
    print(f"   owner computes (compute = the data layout object): remote writes "
          f"{remote_writes(output, bind(iterations, DATA))}")

    print("\n== 5. Changing one layout recomputes only what depends on it; nothing is rewritten")
    owner = bind(iterations, DATA)
    print(f"   owner computes:          stencil remote refs {counts(data, owner, STENCIL)[4]:>3}, remote writes "
          f"{remote_writes(output, owner)}")
    print(f"   compute replaced only:   stencil remote refs {counts(data, compute, STENCIL)[4]:>3}, remote writes "
          f"{remote_writes(output, compute)}")
    print(f"   data replaced only:      stencil remote refs {counts(bind(A, STRIP_DATA), owner, STENCIL)[4]:>3}, "
          f"remote writes {remote_writes(output, owner)}")
    print(f"   output replaced only:    stencil remote refs {counts(data, owner, STENCIL)[4]:>3}, remote writes "
          f"{remote_writes(bind(B, STRIP_DATA), owner)}")
    other = bind(iterations, Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1})))
    try:
        access_plans(data, other)
    except ValueError as e:
        print("   compute on Grid((2, 2)): refused, not redistributed:")
        print(f"     {e}")

    print("\n== 6. Physical placement is independent: same plans, different PEs")
    for name, mapping in PLACEMENTS.items():
        place = bind(DataSource(None, (4, 2)), PE_BLOCKS, mapping)
        shared_workers(data, compute, place)
        same = access_plans(data, compute, STENCIL) == reads
        print(f"   {name:<11} plans unchanged: {same}; worker 10 is at PE {place.held_region((1, 0))},"
              f" its data owner 00 at PE {place.held_region((0, 0))}")
    print("   A remote read stays remote under any placement; how far it goes is not a logical requirement.")

    print("\n== 7. Limits")
    replicated = bind(DataSource(None, (8,)), Decomposition(Block(0, 4)), Map(Grid((4, 2)), {0: 0}, replicate=[1]))
    try:
        access_plans(replicated, replicated)
    except NotImplementedError as e:
        print(f"   replicated computation: {str(e)[str(e).index('each'):]}")
    try:
        access_plans(data, compute, STENCIL, boundary="wrap")
    except NotImplementedError:
        print("   boundary='wrap': not supported; only 'clip'")
    tree = bind_tree(DataSource(None, (12, 8)), Layout(Decomposition(Block(0, 2), Block(1, 2)),
                                                       Map(Grid((2, 2)), {0: 0, 1: 1}),
                                                       inner=Layout(Decomposition(Block(0, 3), Block(1, 2)),
                                                                    Map(Grid((3, 2)), {0: 0, 1: 1}))))
    try:
        access_plans(tree, tree)
    except TypeError:
        print(f"   a TreeView is refused; tree.flatten() gives a flat view on {tree.flatten().grid.shape}"
              " (named endpoints are not carried)")
    print("   Replicated data is fine (a replica reads its own copy); replicated outputs are refused.")
    return reads


if __name__ == "__main__":
    main()
