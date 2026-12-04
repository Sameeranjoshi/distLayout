"""Generic maps: replace one decision, compose with checked endpoints (milestone 02).

    python3 examples/maps.py

1. A vector cut into 4 pieces. A permutation sends pieces to 4 slots and a
   fixed assignment deals the slots to 2 workers. Only the permutation is
   replaced; the cut and the assignment are the same objects every time.
2. The same chain with named endpoints: pieces -> slots -> workers. The
   composition checks each junction, answers reverse queries, and says why a
   map has no inverse.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distlayout import Block, DataSource, Decomposition, Domain, Grid, OwnerMap, bind, compose  # noqa: E402

CUT = Decomposition(Block(0, 4))                                  # 4 pieces of an 8-element vector
DEAL = OwnerMap(Grid(2), {0: "t0 floordiv 2"})                    # slots 0, 1 -> worker 0; slots 2, 3 -> worker 1
PERMUTATIONS = {
    "identity": OwnerMap(Grid(4), {0: "t0"}),
    "reverse": OwnerMap(Grid(4), {0: "3 - t0"}),
    "rotate": OwnerMap(Grid(4), {0: "(t0 + 1) mod 4"}),
}


def replace_the_permutation() -> None:
    print("1. replace the permutation; the cut and the assignment stay")
    chain = compose(PERMUTATIONS["identity"], DEAL)
    for name, perm in PERMUTATIONS.items():
        chain = chain.replace(0, perm)                            # part 1 (DEAL) is kept as it is
        view = bind(DataSource(None, (8,)), CUT, chain)
        workers = []
        for t in range(4):
            workers.append(view.mapping.pes_of((t,))[0][0])
        print(f"   {name:<9} pieces -> workers {workers}   parts kept: {view.mapping.parts[1] is DEAL}")
        print(f"             flat form for existing consumers: {view.to_attr().split('owner = ')[1]}")


def named_endpoints() -> None:
    print("2. named endpoints")
    pieces, slots, workers = Domain(4, "pieces"), Domain(4, "slots"), Domain(2, "workers")
    perm = PERMUTATIONS["reverse"].on(pieces, slots)
    deal = DEAL.on(slots, workers)
    chain = compose(perm, deal)
    print(f"   {chain.source} -> {chain.destination}, junctions {chain.domains}")
    print(f"   worker 0 holds pieces {chain.preimage((0,))}")
    print(f"   flat: {chain.flat()}")
    try:
        chain.inverse()
    except ValueError as e:
        print(f"   inverse: {e}")
    print(f"   the permutation inverts: {perm.inverse()}")
    for label, attempt in [("deal then perm", lambda: compose(deal, perm)),
                           ("slots vs rows", lambda: compose(perm, DEAL.on(Domain(4, "rows"), workers)))]:
        try:
            attempt()
        except ValueError as e:
            print(f"   {label}: {e}")


def main() -> None:
    replace_the_permutation()
    named_endpoints()


if __name__ == "__main__":
    main()
