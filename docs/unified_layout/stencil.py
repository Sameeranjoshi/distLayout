"""Five-point stencil over the three mappings of ``three_maps.py``.

    B[i, j] = A[i, j] + A[i-1, j] + A[i+1, j] + A[i, j-1] + A[i, j+1]      zero outside the 8x4 domain

The data, compute and placement mappings are reused unchanged. The only new
piece of information is the access pattern: a list of offsets (``OFFSETS``).
An out-of-domain neighbour reads the constant 0; it has no owner and is not
counted as an access.

Two ways to get the communication, which must agree:

* ``report``      -- per element: for every iteration and offset, who owns the element.
* ``plan_report`` -- the EXISTING ``plan``: each worker requests its compute
                     boxes shifted by every offset (clipped to the domain), and
                     ``data.plan`` returns local and remote transfers.

Run:  python docs/unified_layout/stencil.py
"""

from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from three_maps import SHAPE, WORKERS, pe_of, views  # noqa: E402
from distlayout import Box  # noqa: E402

OFFSETS = {                                     # the access pattern: the one thing the layouts do not know
    "elementwise": [(0, 0)],                    # C = 2*A + 1 reads A[i, j]
    "stencil":     [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)],
}
DOMAIN = Box.full(SHAPE)


def reads(ij, program):
    """Data elements iteration ``ij`` reads (in-domain only: zero padding)."""
    for di, dj in OFFSETS[program]:
        n = (ij[0] + di, ij[1] + dj)
        if DOMAIN.contains(n):
            yield n


def report(program="stencil", data="blocks", compute="owner computes", place="identity"):
    """Compose the three mappings with the access pattern, element by element."""
    d, c, p = views(data, compute, place)
    where = pe_of(p)
    dist = lambda a, b: sum(abs(x - y) for x, y in zip(where[a], where[b]))     # noqa: E731
    local = remote = hops = max_hops = 0
    halo = {}                                   # worker -> {remote element: its owner}
    for ij in itertools.product(*(range(n) for n in SHAPE)):
        w = tuple(c.primary_owner(ij))
        for e in reads(ij, program):
            o = tuple(d.primary_owner(e))
            if o == w:
                local += 1
            else:
                remote += 1
                hops += dist(w, o)
                max_hops = max(max_hops, dist(w, o))
                halo.setdefault(w, {})[e] = o
    pairs = {}                                  # (owner, worker) -> unique elements sent
    for w, elems in halo.items():
        for o in elems.values():
            pairs[(o, w)] = pairs.get((o, w), 0) + 1
    return dict(accesses=local + remote, local=local, remote=remote,
                unique_remote=sum(len(v) for v in halo.values()), pairs=len(pairs),
                hops=hops, max_hops=max_hops,
                halo_hops=sum(n * dist(w, o) for (o, w), n in pairs.items()),
                pair_counts=pairs)


def plan_report(program="stencil", data="blocks", compute="owner computes"):
    """The same logical counts from the existing ``plan``: shifted boxes are the whole access representation."""
    d, c, _ = views(data, compute)
    local = remote = 0
    unique = 0
    for w in WORKERS.coords():
        got = set()
        for box in c.held_regions(w):                            # iterations this worker runs
            for off in OFFSETS[program]:
                req = box.shift(off).intersect(DOMAIN)            # their off-neighbours, clipped (zero padding)
                if req is None or req.empty:
                    continue
                for t in d.plan(w, req).transfers:
                    n = t.region.volume
                    local, remote = local + n * t.local, remote + n * (not t.local)
                    if not t.local:
                        got.update(t.region.indices())
        unique += len(got)
    return local, remote, unique


def run(A, program="stencil", data="blocks", compute="owner computes", place="identity"):
    """Execute distributed: A lives in per-owner stores; each worker computes only its iterations."""
    d, c, _ = views(data, compute, place)
    store = {}
    for e in itertools.product(*(range(n) for n in SHAPE)):
        store.setdefault(tuple(d.primary_owner(e)), {})[e] = A[e]
    B = np.full(SHAPE, np.nan)
    for w in WORKERS.coords():
        for box in c.held_regions(w):
            for ij in box.indices():
                vals = [store[tuple(d.primary_owner(e))][e] for e in reads(ij, program)]   # fetch from owners
                B[ij] = 2 * vals[0] + 1 if program == "elementwise" else sum(vals)
    return B


def reference(A, program="stencil"):
    if program == "elementwise":
        return 2 * A + 1
    P = np.pad(A, 1)                                             # zero padding
    return P[1:-1, 1:-1] + P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]


EXPERIMENTS = {   # each changes ONE mapping; the others stay fixed
    "1. compute":   [("blocks", "owner computes", "identity"), ("blocks", "shifted by one", "identity")],
    "2. placement": [("blocks", "owner computes", "identity"), ("blocks", "owner computes", "interleave")],
    "3. data":      [("blocks", "blocks", "identity"), ("row strips", "blocks", "identity")],
    "3b. data, compute follows": [("blocks", "owner computes", "identity"), ("row strips", "owner computes", "identity")],
}

if __name__ == "__main__":
    print("5-point stencil on 8x4, zero padding, 8 logical workers, 4x2 PEs\n")
    head = f"{'data':<11} {'compute':<15} {'placement':<10} {'local':>5} {'remote':>6} {'unique':>6} {'pairs':>5} {'hops':>5} {'max':>3} {'halo hops':>9}"
    for name, rows in EXPERIMENTS.items():
        print(f"Experiment {name}\n  {head}")
        for d, c, p in rows:
            r = report("stencil", d, c, p)
            print(f"  {d:<11} {c:<15} {p:<10} {r['local']:>5} {r['remote']:>6} {r['unique_remote']:>6} {r['pairs']:>5} "
                  f"{r['hops']:>5} {r['max_hops']:>3} {r['halo_hops']:>9}")
        print()
    print(f"local / remote: reads of A ({report()['accesses']} in-domain reads). unique: distinct remote elements per worker, summed.")
    print("pairs: (owner, reader) worker pairs that exchange data. hops: PE-grid Manhattan distance per remote read;")
    print("halo hops: the same per unique element. Distances are a layout proxy, not a hardware latency model.")
