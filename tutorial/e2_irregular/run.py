"""Extension E2, an irregular mesh: the 12x8 plate treated as a graph.

    python3 tutorial/e2_irregular/run.py [figure directory]

The five-point stencil is a sparse matrix S: B = S @ A, where row n of S lists
node n and its neighbours (the library's y = A @ x, with x the plate A and y
the result B). Treating the plate as a graph forgets that it is a rectangle,
so any partition of its 96 nodes over the 8 workers can be described: an owner
array. The inspector derives each worker's ghosts and messages from the owner
array and the sparsity pattern; the executor computes B with them. With a
directory argument the script writes the chapter's figures there.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout
sys.path.insert(0, str(HERE.parent))          # tutorial/, for figures

from distlayout import (Block, DataSource, Decomposition, Grid, Map, TableMap, bfs_partition,  # noqa: E402
                        bind, block_partition, exchange, gather, grid_graph, inspect, owner_array,
                        random_partition, renumber, scatter, spmv)

import figures  # noqa: E402

N0, N1 = 12, 8                 # extents of axis 0 (rows) and axis 1 (columns)
WORKERS = Grid(shape=(4, 2))
ME = (1, 0)                     # the worker whose ghosts the figures mark


def short(coord):
    """Worker (1, 0) printed as 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def node(i, j):
    """grid_graph's numbering: node (i, j) is id i*8 + j (C order, as in chapter 1)."""
    return i * N1 + j


def stencil_reference(a):
    """B[i, j] = A[i, j] + its four neighbours (zero outside), computed on the plate directly."""
    b = [0.0] * (N0 * N1)
    for i in range(N0):
        for j in range(N1):
            total = a[node(i, j)]
            for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 <= i + di < N0 and 0 <= j + dj < N1:
                    total += a[node(i + di, j + dj)]
            b[node(i, j)] = total
    return b


def main(argv):
    out = argv[0] if argv else None

    # --8<-- [start:graph]
    pattern = grid_graph(nx=N0, ny=N1)                 # 96 rows; row i: node i and its neighbours
    print("== 1. The plate as a graph")
    print(f"   {pattern.nrows} nodes, {pattern.nnz} nonzeros; row of node (5, 2) = id {node(5, 2)}: "
          f"{pattern.row(i=node(5, 2))}")
    # --8<-- [end:graph]
    assert pattern.nrows == 96 and pattern.nnz == 440 and pattern.row(i=42) == (34, 41, 42, 43, 50)

    # --8<-- [start:partitions]
    blocks = []                                  # chapter 4's blocks, written as an owner array
    for i in range(N0):
        for j in range(N1):
            blocks.append((i // 3) * 2 + j // 4)     # linear id of worker (i // 3, j // 4)
    owners = {"ch. 4 blocks": blocks,
              "block_partition": block_partition(n=96, parts=8),
              "random_partition": random_partition(n=96, parts=8, seed=0),
              "bfs_partition": bfs_partition(pattern=pattern, parts=8)}
    # --8<-- [end:partitions]

    # --8<-- [start:compare]
    print("\n== 2. Four owner arrays over the same 8 workers")
    print(f"   {'partition':<18}{'pieces':>7}{'cut edges':>10}{'ghosts':>7}{'messages':>9}{'max/worker':>11}"
          f"{'worker 10':>10}")
    results = {}
    for name, owner in owners.items():
        cut, table = owner_array(owner=owner, grid=WORKERS)    # a Decomposition and a TableMap
        rows = bind(
            source=DataSource(handle=None, global_shape=(96,)),
            decomposition=cut,
            mapping=table,
        )
        sched = inspect(rows=rows, pattern=pattern)   # A (the library's x) laid out like the rows of B
        most = 0
        for plan in sched.values():
            most = max(most, len(plan.ghosts))
        pieces = rows.decomposition.num_parts(rows.shape)[0]
        results[name] = (pieces, pattern.cut_edges(owner=owner), sched.volume, sched.messages, most,
                         len(sched[ME].ghosts))
        line = f"   {name:<18}"
        for number, width in zip(results[name], (7, 10, 7, 9, 11, 10)):
            line += f"{number:>{width}}"
        print(line)
    sizes = set()                                # nodes per worker, over every partition
    for owner in owners.values():
        for worker in range(WORKERS.size):
            sizes.add(owner.count(worker))
    print(f"   nodes per worker, in every partition: {sorted(sizes)}")
    # --8<-- [end:compare]
    assert sizes == {12}
    assert results == {"ch. 4 blocks": (24, 72, 72, 20, 11, 11),
                       "block_partition": (8, 120, 112, 14, 16, 16),
                       "random_partition": (87, 308, 266, 56, 39, 35),
                       "bfs_partition": (32, 96, 68, 26, 13, 12)}

    # --8<-- [start:inspect]
    print("\n== 3. inspect: worker 10 under chapter 4's blocks")
    cut, table = owner_array(owner=blocks, grid=WORKERS)
    rows = bind(
        source=DataSource(handle=None, global_shape=(96,)),
        decomposition=cut,
        mapping=table,
    )
    sched = inspect(rows=rows, pattern=pattern)
    plan = sched[ME]
    print(f"   owned ids {plan.owned.runs}")
    print(f"   ghosts {len(plan.ghosts)}: {plan.ghosts.ids()}")
    for src, ids in plan.imports.items():
        print(f"   imports from {short(src)}: {ids.ids()}")
    for dst, ids in plan.exports.items():
        print(f"   exports to {short(dst)}: {ids.ids()}")
    local = plan.local_csr(pattern=pattern)
    k = plan.rows.ids().index(node(5, 2))
    print(f"   local CSR: {local.nrows} rows x {local.ncols} columns (12 owned, then ghosts); "
          f"node (5, 2) -> local row {k}: {local.row(k)}")
    # --8<-- [end:inspect]
    assert plan.owned.runs == ((24, 28), (32, 36), (40, 44))
    assert plan.ghosts.ids() == [16, 17, 18, 19, 28, 36, 44, 48, 49, 50, 51]
    assert [short(s) for s in plan.imports] == ["00", "11", "20"]
    assert (local.nrows, local.ncols) == (12, 23) and local.row(k) == (6, 9, 10, 11, 21)

    # --8<-- [start:spmv]
    print("\n== 4. B = S @ A, the distributed way, against the plate computed directly")
    a = []
    for i in range(96):
        a.append(float(i % 7))                   # any plate values
    ones = [1.0] * pattern.nnz                   # every stencil weight is 1
    expected = stencil_reference(a)
    for name, owner in owners.items():
        cut, table = owner_array(owner=owner, grid=WORKERS)    # a Decomposition and a TableMap
        rows = bind(
            source=DataSource(handle=None, global_shape=(96,)),
            decomposition=cut,
            mapping=table,
        )
        sched = inspect(rows=rows, pattern=pattern)
        x_local = scatter(view=rows, data=a)                       # each worker's own entries of A
        ghosts = exchange(sched=sched, x_local=x_local)            # ghost values, sent along the export lists
        y_local = spmv(
            sched=sched,
            pattern=pattern,
            values=ones,
            x_local=x_local,
        )
        b = gather(view=rows, local=y_local)
        sent = 0
        for values in ghosts.values():
            sent += len(values)
        print(f"   {name:<18} B equal to the direct stencil: {b == expected}; ghost values delivered {sent}")
        assert b == expected and sent == sched.volume and gather(view=rows, local=x_local) == a
    # --8<-- [end:spmv]

    # --8<-- [start:renumber]
    print("\n== 5. renumber: the same partition, contiguous ids")
    perm, owner2 = renumber(owner=owners["bfs_partition"])
    pattern2 = pattern.permute(perm=perm)
    cut2, table2 = owner_array(owner=owner2, grid=WORKERS)
    rows2 = bind(
        source=DataSource(handle=None, global_shape=(96,)),
        decomposition=cut2,
        mapping=table2,
    )
    sched2 = inspect(rows=rows2, pattern=pattern2)
    pieces2 = rows2.decomposition.num_parts(rows2.shape)[0]
    print(f"   bfs_partition: {results['bfs_partition'][0]} pieces -> {pieces2} after renumbering; "
          f"ghosts {results['bfs_partition'][2]} -> {sched2.volume}")
    # --8<-- [end:renumber]
    assert pieces2 == 8 and sched2.volume == 68

    print("\n== 6. What the library refuses")
    plate_blocks = Decomposition(
        Block(axis=0, parts=4),
        Block(axis=1, parts=2),
    )
    plate = bind(
        source=DataSource(handle=None, global_shape=(N0, N1)),
        decomposition=plate_blocks,
        mapping=Map(grid=WORKERS, place={0: 0, 1: 1}),
    )

    def bind_with_table_map():
        return bind(
            source=DataSource(handle=None, global_shape=(N0, N1)),
            decomposition=plate_blocks,
            mapping=TableMap(grid=WORKERS, table=list(range(8))),
        )

    def bind_with_owner_nine():
        cut, table = owner_array(owner=[0] * 48 + [9] * 48, grid=WORKERS)
        return bind(
            source=DataSource(handle=None, global_shape=(96,)),
            decomposition=cut,
            mapping=table,
        )

    attempts = [
        ("bind(plate, blocks, TableMap)", bind_with_table_map),
        ("inspect(2-D plate view, pattern)", lambda: inspect(rows=plate, pattern=pattern)),
        ("owner_array with owner 9 on 8 workers", bind_with_owner_nine),
    ]
    for text, attempt in attempts:
        try:
            attempt()
        except (IndexError, NotImplementedError, ValueError) as e:
            print(f"   {text:<38} {type(e).__name__}: {e}")
        else:
            raise AssertionError(f"{text} was accepted")

    # --8<-- [start:figure]
    keys = list(WORKERS.coords())
    for name, file in (("block_partition", "block_partition.svg"), ("bfs_partition", "bfs_partition.svg"),
                       ("random_partition", "random_partition.svg")):
        owner = owners[name]
        cut, table = owner_array(owner=owner, grid=WORKERS)    # a Decomposition and a TableMap
        rows = bind(
            source=DataSource(handle=None, global_shape=(96,)),
            decomposition=cut,
            mapping=table,
        )
        ghosts = set(inspect(rows=rows, pattern=pattern)[ME].ghosts.ids())

        def label(cell, owner=owner, ghosts=ghosts):
            if node(*cell) in ghosts:
                return "g"
            return short(keys[owner[node(*cell)]])

        def color(cell, owner=owner):
            return figures.color_of(keys[owner[node(*cell)]], keys)

        figures.write(out, file, figures.grid_svg(
            (N0, N1), label, color, title=f"{name}: g = ghost of worker 10"))
    # --8<-- [end:figure]
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
