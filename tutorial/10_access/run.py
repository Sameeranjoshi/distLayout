"""Chapter 10, data, compute, output: what the five-point stencil actually needs.

    python3 tutorial/10_access/run.py [figure directory]

Three layouts that were one so far are now separate bound views on the same
eight workers: where A lives (data), which worker runs iteration (i, j)
(compute) and where B[i, j] must end up (output). access_plans asks the data
view for every compute box shifted by every stencil offset; output_plans asks
the compute view for every region an output worker owns. Both are ordinary
plans (chapter 5). This script prints what the chapter states and checks
every number it prints. With a directory argument it also writes the
chapter's figures there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, Box, DataSource, Decomposition, Domain, Grid, Layout, Map, OwnerMap,  # noqa: E402
                        access_plans, bind, output_plans, shared_workers)
from distlayout.viz import visualize  # noqa: E402


def short(coord):
    """Worker (1, 0) printed as 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def names(workers):
    text = []
    for w in sorted(workers):
        text.append(short(w))
    return ", ".join(text)


def worker_reads(reads, worker):
    """Local and remote reference counts of one worker, and the workers it reads from."""
    local = remote = 0
    sources = set()
    for per_offset in reads[worker]:
        for plan in per_offset:
            if plan is None:                # the shifted box lies wholly outside the plate
                continue
            for t in plan.transfers:
                if t.local:
                    local += t.region.volume
                else:
                    remote += t.region.volume
                    sources.add(t.src_pe)
    return local, remote, sources


def totals(reads, compute, offsets):
    """Access positions, in-plate references, local and remote references, over all workers."""
    positions = local = remote = 0
    for worker, per_box in reads.items():
        boxes = compute.held_regions(worker)
        for k in range(len(boxes)):
            positions += boxes[k].volume * len(offsets)
        worker_local, worker_remote, _ = worker_reads(reads, worker)
        local += worker_local
        remote += worker_remote
    return positions, local + remote, local, remote


def remote_writes(writes):
    count = 0
    for plans in writes.values():
        for plan in plans:
            for t in plan.transfers:
                if not t.local:
                    count += t.region.volume
    return count


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:views]
    PLATE = (12, 8)                   # 12 rows, 8 columns
    A = DataSource(handle=None, global_shape=PLATE)             # the plate we read
    B = DataSource(handle=None, global_shape=PLATE)             # the plate we write
    ITERATIONS = DataSource(handle=None, global_shape=PLATE)    # one iteration per output element
    WORKERS = Grid(shape=(4, 2))                                # eight logical workers
    BLOCKS = Decomposition(
        Block(axis=0, parts=4),       # 4 pieces along the rows
        Block(axis=1, parts=2),       # 2 pieces along the columns
    )
    DATA = Layout(
        cut=BLOCKS,
        map=Map(grid=WORKERS, place={0: 0, 1: 1}),     # axis 0 of the cut on grid axis 0, axis 1 on 1
    )
    STENCIL = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]       # B[i, j] reads A[i + di, j + dj]

    data = bind(source=A, decomposition=DATA)              # who holds A[i, j]
    compute = bind(source=ITERATIONS, decomposition=DATA)  # who runs iteration (i, j): owner computes, for now
    output = bind(source=B, decomposition=DATA)            # who owns B[i, j]
    print("== 1. Three views, one worker domain")
    print(f"   shared_workers(data, compute, output) = {shared_workers(data, compute, output)!r}")
    # --8<-- [end:views]
    assert shared_workers(data, compute, output) == Domain(shape=(4, 2))

    # --8<-- [start:reads]
    print("\n== 2. What worker 10 reads, offset by offset (owner computes)")
    reads = access_plans(
        data=data,
        compute=compute,
        offsets=STENCIL,
    )
    box = compute.held_regions(pe=(1, 0))[0]
    print(f"   it runs the iterations {box}")
    for m in range(len(STENCIL)):
        plan = reads[(1, 0)][0][m]
        parts = []
        for t in plan.transfers:
            parts.append(f"{t.region} " + ("local" if t.local else f"from {short(t.src_pe)}"))
        print(f"   offset {str(STENCIL[m]):<8} request {str(plan.request):<11} -> {', '.join(parts)}")
    local, remote, sources = worker_reads(reads, (1, 0))
    print(f"   {local} local and {remote} remote references; remote sources: {names(sources)}")
    # --8<-- [end:reads]
    assert box == Box(offset=(3, 0), size=(3, 4))
    assert (local, remote) == (46, 11)
    assert sources == {(0, 0), (1, 1), (2, 0)}

    # --8<-- [start:halo]
    print("\n== 3. The same worker, asking for its halo box instead (chapter 5)")
    halo = data.plan(
        pe=(1, 0),
        request=Box(offset=(2, 0), size=(5, 5)),     # rows 2..6, columns 0..4
    )
    halo_sources = set()
    halo_remote = 0
    for t in halo.transfers:
        if not t.local:
            halo_sources.add(t.src_pe)
            halo_remote += t.region.volume
    print(f"   {halo.request}: {halo_remote} remote elements from {names(halo_sources)}")
    print(f"   the stencil never reads {names(halo_sources - sources)}: the box's corners "
          f"(2, 4) and (6, 4), {halo_remote - remote} elements")
    # --8<-- [end:halo]
    assert halo_sources == {(0, 0), (0, 1), (1, 1), (2, 0), (2, 1)}
    assert halo_remote == 13 and halo_remote - remote == 2

    print("\n   what worker 10 reads: LL from itself, rr from another worker, xx only in the halo box")
    need = {}
    for e in halo.request.indices():
        need[e] = "xx"
    for per_offset in reads[(1, 0)]:
        for plan in per_offset:
            for t in plan.transfers:
                for e in t.region.indices():
                    need[e] = "LL" if t.local else "rr"
    header = "   a1 →  "
    for a1 in range(8):
        header += f" {a1:>2}"
    print(header)
    for a0 in range(8):
        line = f"   a0={a0}  "
        for a1 in range(8):
            line += f" {need.get((a0, a1), ' .')}"
        print(line)

    # --8<-- [start:shifted]
    print("\n== 4. Run each iteration on the next worker instead")
    SHIFTED = Layout(
        cut=BLOCKS,
        map=OwnerMap(
            grid=WORKERS,
            exprs={0: "(t0 + 1) mod 4", 1: "t1"},    # piece (p0, p1) goes to worker ((p0 + 1) mod 4, p1)
        ),
    )
    shifted = bind(source=ITERATIONS, decomposition=SHIFTED)
    shifted_reads = access_plans(
        data=data,
        compute=shifted,
        offsets=STENCIL,
    )
    local, remote, sources = worker_reads(shifted_reads, (1, 0))
    print(f"   worker 10 now runs {shifted.held_regions(pe=(1, 0))[0]}: {local} local, {remote} remote "
          f"references, from {names(sources)}")
    print("   whole plate      positions  references  local  remote")
    owner_totals = totals(reads, compute, STENCIL)
    shifted_totals = totals(shifted_reads, shifted, STENCIL)
    for name, n in (("owner computes", owner_totals), ("shifted", shifted_totals)):
        print(f"   {name:<16}{n[0]:>10}{n[1]:>12}{n[2]:>7}{n[3]:>8}")
    print(f"   {owner_totals[0]} positions = {A.global_shape[0] * A.global_shape[1]} iterations x {len(STENCIL)}"
          f" offsets; {owner_totals[0] - owner_totals[1]} fall outside the plate: clipped, nothing requested")
    # --8<-- [end:shifted]
    assert (local, remote, sources) == (4, 49, {(0, 0), (0, 1)})
    assert owner_totals == (480, 440, 368, 72)
    assert shifted_totals == (480, 440, 24, 416)

    # --8<-- [start:outputs]
    print("\n== 5. Where the results go: output_plans asks the compute view")
    STRIPS = Layout(
        cut=Decomposition(
            Block(axis=0, parts=1),       # no cut along the rows
            Block(axis=1, parts=8),       # one column (one axis-1 index) per piece
        ),
        map=OwnerMap(
            grid=WORKERS,
            exprs={0: "t1 floordiv 2", 1: "t1 mod 2"},    # column t1 belongs to worker (t1 // 2, t1 % 2)
        ),
    )
    strips = bind(source=B, decomposition=STRIPS)
    column = output_plans(output=strips, compute=compute)[(1, 0)][0]
    parts = []
    for t in column.transfers:
        parts.append(short(t.src_pe) if not t.local else "itself")
    print(f"   B in column strips: worker 10 owns {column.request}, computed by {', '.join(parts)}")
    print("   remote writes     B like the data  B in column strips")
    writes = {}
    for name, view in (("owner computes", compute), ("shifted", shifted)):
        like_data = output_plans(output=output, compute=view)
        in_strips = output_plans(output=strips, compute=view)
        writes[name] = (remote_writes(like_data), remote_writes(in_strips))
        print(f"   {name:<18}{writes[name][0]:>15}{writes[name][1]:>17}")
    # --8<-- [end:outputs]
    assert str(column.request) == "[0:12, 2:3)" and parts == ["00", "itself", "20", "30"]
    assert writes == {"owner computes": (0, 84), "shifted": (96, 84)}

    print("\n== 6. What the library refuses")
    # --8<-- [start:refusals]
    other = bind(
        source=ITERATIONS,
        decomposition=Layout(
            cut=Decomposition(Block(axis=0, parts=2), Block(axis=1, parts=2)),
            map=Map(grid=Grid(shape=(2, 2)), place={0: 0, 1: 1}),      # a different worker domain
        ),
    )
    twice = bind(
        source=ITERATIONS,
        decomposition=Layout(
            cut=Decomposition(Block(axis=0, parts=4)),
            map=Map(grid=WORKERS, place={0: 0}, replicate=[1]),        # grid axis 1 holds copies
        ),
    )
    attempts = [
        ('boundary="wrap"', lambda: access_plans(data=data, compute=compute, offsets=STENCIL, boundary="wrap")),
        ("compute on Grid((2, 2))", lambda: access_plans(data=data, compute=other, offsets=STENCIL)),
        ("replicated computation", lambda: access_plans(data=data, compute=twice, offsets=STENCIL)),
    ]
    for text, attempt in attempts:
        try:
            attempt()
        except (NotImplementedError, ValueError) as e:
            print(f"   {text}:\n     {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")
    # --8<-- [end:refusals]

    if out is not None:
        Path(out).mkdir(parents=True, exist_ok=True)
        labels = {"data": "A (data)", "compute": "iterations (compute)", "output": "B in column strips (output)"}
        for filename, view, view_reads in (("figure.html", compute, reads), ("shifted.html", shifted, shifted_reads)):
            relations = [
                {"id": "reads", "label": "stencil reads of A", "plans": view_reads, "at": "compute",
                 "source": "data", "offsets": STENCIL},
                {"id": "writes", "label": "B to its owners", "plans": output_plans(output=strips, compute=view),
                 "at": "output", "source": "compute"},
            ]
            visualize(
                views={"data": data, "compute": view, "output": strips},
                relations=relations,
                labels=labels,
                title="Data, compute and output of the stencil",
                filename=f"{out}/{filename}",
            )
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
