"""Three independent mappings over one logical worker space, for ``C[i, j] = 2 * A[i, j] + 1``.

    data       index (i, j)      -> logical worker that OWNS A[i, j] and C[i, j]
    compute    iteration (i, j)  -> logical worker that EXECUTES it
    placement  logical worker    -> physical PE

Nothing here adds a layout primitive. Each mapping is one existing ``bind``:
the data tensor, the iteration space, and the PE array are each bound as an
index space over the SAME worker grid. Logical locality needs no new code either:
``data.plan(worker, compute.held_region(worker))`` already lists local and remote
transfers (``plan_join``). ``report`` is the per-element version, and adds the
PE distance, which is the one thing that needs all three views.

Run:  python docs/unified_layout/three_maps.py
"""

from __future__ import annotations

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from distlayout import Block, DataSource, Decomposition, Grid, Map, OwnerMap, bind  # noqa: E402

SHAPE = (8, 4)             # data and iteration space
WORKERS = Grid((4, 2))     # the shared logical execution space: 8 workers
PES = (4, 2)               # physical PE array, one worker per PE
BLOCKS = Decomposition(Block(0, 4), Block(1, 2))     # 2x2 blocks, one per worker
IDENT = {0: 0, 1: 1}

# -- 1. data: index -> owning worker ------------------------------------------------------
DATA = {
    "blocks":         (BLOCKS, Map(WORKERS, IDENT)),
    "blocks, x flip": (BLOCKS, OwnerMap(WORKERS, {0: "3 - t0", 1: "t1"})),
    "row strips":     (Decomposition(Block(0, 8), Block(1, 1)), OwnerMap(WORKERS, {0: "t0 floordiv 2", 1: "t0 mod 2"})),
}

# -- 2. compute: iteration -> executing worker (the iteration space is bound like a tensor) --
COMPUTE = {
    "owner computes": None,                              # the data mapping itself: run where the data lives
    "blocks":         (BLOCKS, Map(WORKERS, IDENT)),     # fixed 2x2 blocks, whatever the data does
    "shifted by one": (BLOCKS, OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"})),
    "row strips":     (Decomposition(Block(0, 8), Block(1, 1)), OwnerMap(WORKERS, {0: "t0 mod 4", 1: "t0 floordiv 4"})),
}

# -- 3. placement: the map says which worker sits on each physical slot ---------------------
PLACE = {
    "identity":  Map(WORKERS, IDENT),
    "reverse x": OwnerMap(WORKERS, {0: "3 - t0", 1: "t1"}),
    "rotate x":  OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"}),
    "interleave": OwnerMap(WORKERS, {0: "(t0 mod 2) * 2 + t0 floordiv 2", 1: "t1"}),   # x order 0, 2, 1, 3
}


def views(data="blocks", compute="owner computes", place="identity"):
    """The three bound views. Each is an ordinary ``bind``; none knows about the others."""
    d = bind(DataSource(None, SHAPE), *DATA[data])                       # tensor index space
    c = bind(DataSource(None, SHAPE), *(COMPUTE[compute] or DATA[data]))  # iteration space
    p = bind(DataSource(None, PES), Decomposition(Block(0, PES[0]), Block(1, PES[1])), PLACE[place])  # PE array
    return d, c, p


def pe_of(place_view):
    """worker -> PE. The bound view answers PE -> worker, so invert it by enumeration."""
    return {tuple(place_view.primary_owner(pe)): pe for pe in itertools.product(*(range(n) for n in PES))}


def report(data="blocks", compute="owner computes", place="identity"):
    """Join the three views: for every iteration, is the data it touches on its own worker?"""
    d, c, p = views(data, compute, place)
    where = pe_of(p)
    rows = []
    for ij in itertools.product(*(range(n) for n in SHAPE)):
        worker, owner = tuple(c.primary_owner(ij)), tuple(d.primary_owner(ij))   # who runs it, who owns A[ij] and C[ij]
        hops = sum(abs(a - b) for a, b in zip(where[worker], where[owner]))
        rows.append(dict(ij=ij, worker=worker, owner=owner, pe=where[worker], owner_pe=where[owner],
                         local=worker == owner, hops=hops))
    n = len(rows)
    remote = [r for r in rows if not r["local"]]
    return dict(rows=rows, iterations=n, local=n - len(remote), remote=len(remote),
                hops=sum(r["hops"] for r in rows), max_hops=max(r["hops"] for r in rows))


def plan_join(data="blocks", compute="owner computes"):
    """The same local / remote count from the EXISTING ``plan``: each worker requests the region it computes."""
    d, c, _ = views(data, compute)
    local = remote = 0
    for worker in WORKERS.coords():
        for box in c.held_regions(worker):                   # the iterations this worker runs
            for t in d.plan(worker, box).transfers:          # where that data comes from
                n = 1
                for k in t.region.size:
                    n *= k
                local, remote = local + n * t.local, remote + n * (not t.local)
    return local, remote


def run(A, data="blocks", compute="owner computes", place="identity"):
    """Execute the kernel the distributed way and return (C, remote reads + writes).

    A and C live in per-owner stores. Each worker runs only its own iterations
    and reaches into another worker's store when the data is not its own.
    """
    rows = report(data, compute, place)["rows"]
    a_store, c_store, remote = {}, {}, 0
    for r in rows:                                           # scatter A to its owners
        a_store.setdefault(r["owner"], {})[r["ij"]] = A[r["ij"][0]][r["ij"][1]]
    for worker in sorted({r["worker"] for r in rows}):       # each worker, its iterations only
        for r in (r for r in rows if r["worker"] == worker):
            remote += 2 * (r["owner"] != worker)             # one read of A, one write of C
            c_store.setdefault(r["owner"], {})[r["ij"]] = 2 * a_store[r["owner"]][r["ij"]] + 1
    C = [[None] * SHAPE[1] for _ in range(SHAPE[0])]         # gather C from its owners
    for store in c_store.values():
        for (i, j), v in store.items():
            C[i][j] = v
    return C, remote


COMPARISONS = [  # each row changes the named mappings relative to the baseline in row 0
    ("baseline",          "blocks",         "owner computes", "identity"),
    ("placement",         "blocks",         "owner computes", "reverse x"),
    ("placement",         "blocks",         "owner computes", "interleave"),
    ("compute",           "blocks",         "shifted by one", "identity"),
    ("compute",           "blocks",         "row strips",     "identity"),
    ("data",              "blocks, x flip", "blocks",         "identity"),
    ("data + compute",    "blocks, x flip", "owner computes", "identity"),
    ("compute + place",   "blocks",         "shifted by one", "reverse x"),
    ("compute + place",   "blocks",         "shifted by one", "interleave"),
    ("all three",         "blocks, x flip", "row strips",     "interleave"),
]

if __name__ == "__main__":
    print(f"C[i,j] = 2*A[i,j] + 1   data {SHAPE[0]}x{SHAPE[1]}, {WORKERS.size} logical workers, {PES[0]}x{PES[1]} PEs\n")
    print(f"{'changed':<18} {'data':<15} {'compute':<15} {'placement':<10} {'local':>5} {'remote':>6} {'hops':>5} {'max':>4}")
    for what, d, c, p in COMPARISONS:
        r = report(d, c, p)
        print(f"{what:<18} {d:<15} {c:<15} {p:<10} {r['local']:>5} {r['remote']:>6} {r['hops']:>5} {r['max_hops']:>4}")
    print("\nlocal / remote: iterations whose data is on the executing worker (a logical fact, placement-free).")
    print("hops: PE-grid Manhattan distance from the executing PE to the owning PE, summed (a layout proxy, not a measurement).")
    r = report("blocks", "shifted by one", "identity")["rows"][0]
    print(f"\nexample, compute 'shifted by one': iteration {r['ij']} runs on worker {r['worker']} at PE {r['pe']}, "
          f"its data is owned by worker {r['owner']} at PE {r['owner_pe']}: {r['hops']} hop(s).")
