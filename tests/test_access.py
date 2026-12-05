"""Access requirements between independently bound views (milestone 07): shared_workers, access_plans, output_plans.

The oracles below never call the functions under test or ``plan``: they walk
every iteration and ask the views (the inputs) who executes it and who holds or
owns each element. The NumPy check runs the program from worker stores, reading
only through the planned transfers and writing only through the output plans.
"""

import random
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from distlayout import (Block, Box, DataSource, Decomposition, Domain, Grid, Layout, Map, OwnerMap, UnevenBlock,
                        access_plans, bind, bind_tree, compose, cyclic, grid_graph, inspect, output_plans,
                        owner_array, placement_problems, shared_workers)

SHAPE = (8, 4)
WORKERS = Grid((4, 2))
IDENT = {0: 0, 1: 1}
BLOCKS = Decomposition(Block(0, 4), Block(1, 2))
STRIPS = Decomposition(Block(0, 8), Block(1, 1))
STENCIL = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
PROGRAMS = {"elementwise": [(0, 0)], "stencil": STENCIL}

# the three_maps / stencil experiment layouts, written out here (tests do not import experiments)
LAYOUTS = {
    "blocks": Layout(BLOCKS, Map(WORKERS, IDENT)),
    "blocks, x flip": Layout(BLOCKS, OwnerMap(WORKERS, {0: "3 - t0", 1: "t1"})),
    "row strips": Layout(STRIPS, OwnerMap(WORKERS, {0: "t0 floordiv 2", 1: "t0 mod 2"})),
    "shifted by one": Layout(BLOCKS, OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"})),
    "dealt rows": Layout(STRIPS, OwnerMap(WORKERS, {0: "t0 mod 4", 1: "t0 floordiv 4"})),
}
DATA_NAMES = ["blocks", "blocks, x flip", "row strips"]
COMPUTE_NAMES = ["blocks", "shifted by one", "dealt rows", "row strips"]
PLACEMENTS = {
    "identity": Map(WORKERS, IDENT),
    "rotate x": OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"}),
    "interleave": OwnerMap(WORKERS, {0: "(t0 mod 2) * 2 + t0 floordiv 2", 1: "t1"}),
}


def view(name, shape=SHAPE):
    return bind(DataSource(None, shape), LAYOUTS[name])


def placement(name):
    return bind(DataSource(None, (4, 2)), Decomposition(Block(0, 4), Block(1, 2)), PLACEMENTS[name])


# -- the independent oracle ---------------------------------------------------------------------

def oracle_reads(data, compute, offsets):
    """Per worker: positions, references, local references, {owner: remote references}, remote element set."""
    out = {}
    for w in compute.grid.coords():
        out[w] = {"positions": 0, "references": 0, "local": 0, "remote": {}, "unique": set()}
    domain = Box.full(data.shape)
    for i in domain.indices():
        holders = compute.holders(i)
        assert len(holders) == 1
        w = holders[0]
        for off in offsets:
            out[w]["positions"] += 1
            e = tuple(a + b for a, b in zip(i, off))
            if not domain.contains(e):
                continue
            out[w]["references"] += 1
            if w in data.holders(e):
                out[w]["local"] += 1
            else:
                owner = data.primary_owner(e)
                out[w]["remote"][owner] = out[w]["remote"].get(owner, 0) + 1
                out[w]["unique"].add(e)
    return out


def measured_reads(data, compute, offsets):
    """The same quantities read off access_plans."""
    plans = access_plans(data, compute, offsets)
    out = {}
    for w, per_box in plans.items():
        row = {"positions": 0, "references": 0, "local": 0, "remote": {}, "unique": set()}
        boxes = compute.held_regions(w)
        assert len(per_box) == len(boxes)
        for k in range(len(boxes)):
            assert len(per_box[k]) == len(offsets)
            for m in range(len(offsets)):
                row["positions"] += boxes[k].volume
                plan = per_box[k][m]
                if plan is None:
                    continue
                assert plan.pe == w
                expected = boxes[k].shift(offsets[m]).intersect(Box.full(data.shape))
                assert plan.request == expected                     # the documented [w][k][m] association
                for t in plan.transfers:
                    row["references"] += t.region.volume
                    if t.local:
                        row["local"] += t.region.volume
                    else:
                        row["remote"][t.src_pe] = row["remote"].get(t.src_pe, 0) + t.region.volume
                        for e in t.region.indices():
                            row["unique"].add(e)
        out[w] = row
    return out


def totals(per_worker):
    t = {"positions": 0, "references": 0, "local": 0, "remote": 0, "unique": 0, "pairs": 0}
    for row in per_worker.values():
        t["positions"] += row["positions"]
        t["references"] += row["references"]
        t["local"] += row["local"]
        for n in row["remote"].values():
            t["remote"] += n
        t["unique"] += len(row["unique"])
        t["pairs"] += len(row["remote"])
    return t


# -- 1, 2: element oracles and the count vocabulary ---------------------------------------------

@pytest.mark.parametrize("program", list(PROGRAMS))
def test_reads_agree_with_the_element_oracle(program):
    for d in DATA_NAMES:
        for c in COMPUTE_NAMES:
            data, compute = view(d), view(c)
            offsets = PROGRAMS[program]
            assert measured_reads(data, compute, offsets) == oracle_reads(data, compute, offsets), (program, d, c)


def test_counts_of_the_8x4_five_point_stencil():
    t = totals(measured_reads(view("blocks"), view("blocks"), STENCIL))
    assert (t["positions"], t["references"], t["positions"] - t["references"]) == (160, 136, 24)
    assert (t["local"], t["remote"], t["unique"], t["pairs"]) == (96, 40, 40, 20)
    t = totals(measured_reads(view("blocks"), view("shifted by one"), STENCIL))
    assert (t["local"], t["remote"], t["unique"], t["pairs"]) == (12, 124, 60, 22)
    t = totals(measured_reads(view("row strips"), view("blocks"), STENCIL))
    assert (t["local"], t["remote"], t["unique"], t["pairs"]) == (56, 80, 48, 20)
    t = totals(measured_reads(view("blocks"), view("blocks"), [(0, 0)]))
    assert (t["positions"], t["references"], t["local"], t["remote"]) == (32, 32, 32, 0)


def test_one_worker_by_hand():
    """Worker (1, 0) runs [0:2, 0:2) under 'shifted by one'; its data block is [2:4, 0:2)."""
    plans = access_plans(view("blocks"), view("shifted by one"), STENCIL)[(1, 0)]
    assert len(plans) == 1
    got = []
    for plan in plans[0]:
        parts = []
        for t in plan.transfers:
            parts.append((t.region, None if t.local else t.src_pe))
        got.append((plan.request, parts))
    assert got == [
        (Box((0, 0), (2, 2)), [(Box((0, 0), (2, 2)), (0, 0))]),
        (Box((0, 0), (1, 2)), [(Box((0, 0), (1, 2)), (0, 0))]),
        (Box((1, 0), (2, 2)), [(Box((1, 0), (1, 2)), (0, 0)), (Box((2, 0), (1, 2)), None)]),
        (Box((0, 0), (2, 1)), [(Box((0, 0), (2, 1)), (0, 0))]),
        (Box((0, 1), (2, 2)), [(Box((0, 1), (2, 1)), (0, 0)), (Box((0, 2), (2, 1)), (0, 1))]),
    ]


def test_a_box_wholly_outside_gives_none_and_idle_workers_give_nothing():
    src = DataSource(None, (8,))
    data = bind(src, Decomposition(Block(0, 4)), Map(Grid(4), {0: 0}))
    compute = bind(src, Decomposition(Block(0, 4)), OwnerMap(Grid(4), {0: "t0 floordiv 2"}))   # workers 2, 3 idle
    plans = access_plans(data, compute, [(-2,), (0,)])
    assert plans[(2,)] == () and plans[(3,)] == ()
    assert plans[(0,)][0][0] is None                     # [0:2) shifted by -2 lies outside: no request
    assert plans[(0,)][0][1].request == Box((0,), (2,))
    assert list(plans) == list(Grid(4).coords())


# -- 3: the existing 1-D inspector ---------------------------------------------------------------

def linear(v):
    owner = []
    for i in Box.full(v.shape).indices():
        owner.append(v.grid.linearize(v.primary_owner(i)))
    return bind(DataSource(None, (v.shape[0] * v.shape[1],)), *owner_array(owner, grid=Grid(v.grid.size)))


def test_inspect_agrees_on_the_linearized_stencil():
    pattern = grid_graph(8, 4)                            # node (i, j) = id 4 i + j: C order of the 8x4 domain
    for d in DATA_NAMES:
        for c in COMPUTE_NAMES:
            data, compute = view(d), view(c)
            t = totals(measured_reads(data, compute, STENCIL))
            sched = inspect(linear(compute), pattern, linear(data))
            assert (sched.volume, sched.messages) == (t["unique"], t["pairs"]), (d, c)


def test_inspect_agrees_in_one_dimension_with_stacked_compute():
    src = DataSource(None, (12,))
    data = bind(src, Decomposition(Block(0, 4)), Map(Grid(4), {0: 0}))
    compute = bind(src, *cyclic(12, 4))
    offsets = [(-1,), (0,), (1,)]
    rows = []
    for i in range(12):
        row = []
        for (o,) in offsets:
            if 0 <= i + o < 12:
                row.append(i + o)
        rows.append(row)
    from distlayout import CSRPattern
    sched = inspect(compute, CSRPattern.from_rows(rows), data)
    t = totals(measured_reads(data, compute, offsets))
    assert (sched.volume, sched.messages) == (t["unique"], t["pairs"])


# -- 4, 5: NumPy, computing only through planned transfers ----------------------------------------

def run_through_plans(A, data, compute, output, offsets, combine, reads=None, writes=None, wrong_source=False):
    """Execute from worker stores, reading only along ``reads`` and writing only along ``writes``."""
    reads = access_plans(data, compute, offsets) if reads is None else reads
    writes = output_plans(output, compute) if writes is None else writes
    store = {}                                                  # each worker stores only what it holds
    for w in data.grid.coords():
        store[w] = {}
        for box in data.held_regions(w):
            for e in box.indices():
                store[w][e] = A[e]
    computed = {}                                               # executing worker -> {iteration: value}
    for w, per_box in reads.items():
        computed[w] = {}
        boxes = compute.held_regions(w)
        for k in range(len(boxes)):
            buffers = []
            for m in range(len(offsets)):
                buffer = {}
                plan = per_box[k][m]
                if plan is not None:
                    for t in plan.transfers:
                        holder = w if t.local else t.src_pe
                        if wrong_source and not t.local:
                            holder = w
                        for e in t.region.indices():
                            buffer[e] = store[holder][e]        # KeyError when the holder does not hold it
                buffers.append(buffer)
            for i in boxes[k].indices():
                values = []
                for m in range(len(offsets)):
                    e = tuple(a + b for a, b in zip(i, offsets[m]))
                    values.append(buffers[m].get(e, 0.0))       # outside the domain: the program's zero padding
                computed[w][i] = combine(values)
    owned = {}                                                  # output owner -> {element: value}
    for o, plans in writes.items():
        owned[o] = {}
        for plan in plans:
            for t in plan.transfers:
                producer = o if t.local else t.src_pe
                for e in t.region.indices():
                    owned[o][e] = computed[producer][e]         # KeyError when the producer did not compute it
    result = {}
    for e in Box.full(output.shape).indices():
        result[e] = owned[output.primary_owner(e)][e]            # read back from the independent owner
    return result


def numpy_reference(A, program):
    import numpy
    if program == "elementwise":
        return 2 * A + 1
    P = numpy.pad(A, 1)
    return P[1:-1, 1:-1] + P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]


COMBINE = {"elementwise": lambda values: 2 * values[0] + 1, "stencil": sum}


@pytest.mark.parametrize("program", list(PROGRAMS))
def test_numpy_result_through_planned_reads_and_output_plans(program):
    numpy = pytest.importorskip("numpy")
    A = numpy.arange(32, dtype=float).reshape(SHAPE) * 1.5 - 7
    want = numpy_reference(A, program)
    for d in DATA_NAMES:
        for c in COMPUTE_NAMES:
            for o in DATA_NAMES + ["shifted by one"]:
                got = run_through_plans(A, view(d), view(c), view(o), PROGRAMS[program], COMBINE[program])
                for e, value in got.items():
                    assert value == want[e], (program, d, c, o, e)


def test_a_wrong_source_fails_the_numpy_check():
    numpy = pytest.importorskip("numpy")
    A = numpy.arange(32, dtype=float).reshape(SHAPE)
    with pytest.raises(KeyError):
        run_through_plans(A, view("blocks"), view("shifted by one"), view("blocks"), STENCIL, sum, wrong_source=True)


def test_a_wrong_producer_fails_the_numpy_check():
    numpy = pytest.importorskip("numpy")
    A = numpy.arange(32, dtype=float).reshape(SHAPE)
    data, compute, output = view("blocks"), view("shifted by one"), view("blocks")
    writes = output_plans(output, compute)
    misdirected = {}
    for o, plans in writes.items():
        changed = []
        for plan in plans:
            parts = []
            for t in plan.transfers:
                parts.append(replace(t, src_pe=o, local=True))   # claim every value was computed by its owner
            changed.append(replace(plan, transfers=tuple(parts)))
        misdirected[o] = tuple(changed)
    with pytest.raises(KeyError):
        run_through_plans(A, data, compute, output, [(0, 0)], COMBINE["elementwise"], writes=misdirected)


# -- outputs ------------------------------------------------------------------------------------

def oracle_writes(output, compute):
    out = {}
    for o in output.grid.coords():
        out[o] = {"local": 0, "remote": {}}
    for e in Box.full(output.shape).indices():
        owner, producer = output.primary_owner(e), compute.primary_owner(e)
        if owner == producer:
            out[owner]["local"] += 1
        else:
            out[owner]["remote"][producer] = out[owner]["remote"].get(producer, 0) + 1
    return out


def measured_writes(output, compute):
    out = {}
    for o, plans in output_plans(output, compute).items():
        assert len(plans) == len(output.owned_regions(o))
        row = {"local": 0, "remote": {}}
        for k in range(len(plans)):
            assert plans[k].pe == o and plans[k].request == output.owned_regions(o)[k]
            for t in plans[k].transfers:
                if t.local:
                    row["local"] += t.region.volume
                else:
                    row["remote"][t.src_pe] = row["remote"].get(t.src_pe, 0) + t.region.volume
        out[o] = row
    return out


def test_writes_agree_with_the_element_oracle():
    for o in DATA_NAMES + ["shifted by one"]:
        for c in COMPUTE_NAMES:
            assert measured_writes(view(o), view(c)) == oracle_writes(view(o), view(c)), (o, c)


def remote_writes(output, compute):
    n = 0
    for row in measured_writes(output, compute).values():
        for count in row["remote"].values():
            n += count
    return n


def test_output_ownership_independent_of_compute():
    assert remote_writes(view("blocks"), view("blocks")) == 0                    # owner computes
    assert remote_writes(view("shifted by one"), view("shifted by one")) == 0    # output laid out like compute
    assert remote_writes(view("blocks"), view("shifted by one")) == 32
    assert remote_writes(view("row strips"), view("blocks")) == 16
    plan = output_plans(view("blocks"), view("shifted by one"))[(0, 0)][0]
    assert [(t.region, t.src_pe, t.local) for t in plan.transfers] == [(Box((0, 0), (2, 2)), (1, 0), False)]


# -- 6: worker compatibility ----------------------------------------------------------------------

NAMED = Domain((4, 2), "workers")
OTHER = Domain((4, 2), "pes")


def named(name, domain):
    """The named layout with its worker domain named ``domain``."""
    layout = LAYOUTS[name]
    pieces = layout.cut.num_parts(SHAPE)
    return bind(DataSource(None, SHAPE), replace(layout, map=layout.map.on(pieces, domain)))


COMPATIBILITY = [   # (description, views, error fragment or None)
    ("anonymous, same shape", lambda: (view("blocks"), view("shifted by one")), None),
    ("three anonymous incl. placement", lambda: (view("blocks"), view("dealt rows"), placement("interleave")), None),
    ("named, same name", lambda: (named("blocks", NAMED), named("shifted by one", NAMED)), None),
    ("names differ", lambda: (named("blocks", NAMED), named("shifted by one", OTHER)), "(R2)"),
    ("named and anonymous", lambda: (named("blocks", NAMED), view("shifted by one")), "(R4)"),
    ("anonymous and named", lambda: (view("blocks"), named("shifted by one", NAMED)), "(R4)"),
    ("shapes differ", lambda: (view("blocks"), bind(DataSource(None, SHAPE), Decomposition(Block(0, 2), Block(1, 2)),
                                                    Map(Grid((2, 2)), IDENT))), "(R1)"),
    ("transposed grid", lambda: (view("blocks"), bind(DataSource(None, SHAPE), Decomposition(Block(0, 2), Block(1, 4)),
                                                      Map(Grid((2, 4)), IDENT))), "(R1)"),
    ("third view differs", lambda: (view("blocks"), view("blocks"), named("blocks", NAMED)), "view 2"),
    ("composed, named destination", lambda: (named("blocks", NAMED), bind(DataSource(None, SHAPE), BLOCKS, compose(
        OwnerMap(WORKERS, {0: "3 - t0", 1: "t1"}), Map(WORKERS, IDENT).on((4, 2), NAMED)))), None),
    ("composed, anonymous destination", lambda: (view("blocks"), bind(DataSource(None, SHAPE), BLOCKS, compose(
        OwnerMap(WORKERS, {0: "3 - t0", 1: "t1"}), Map(WORKERS, IDENT)))), None),
    ("grid axis names are ignored", lambda: (view("blocks"), bind(DataSource(None, SHAPE), BLOCKS,
                                                                  Map(Grid((4, 2), names=("x", "y")), IDENT))), None),
]


@pytest.mark.parametrize("description, make, error", COMPATIBILITY, ids=[c[0] for c in COMPATIBILITY])
def test_shared_workers(description, make, error):
    views = make()
    if error is None:
        domain = shared_workers(*views)
        assert domain.shape == (4, 2)
        return
    with pytest.raises(ValueError, match=error.replace("(", r"\(").replace(")", r"\)")):
        shared_workers(*views)


def test_shared_workers_returns_the_named_domain():
    assert shared_workers(named("blocks", NAMED), named("dealt rows", NAMED)) == NAMED
    assert shared_workers(view("blocks"), view("blocks")) == Domain((4, 2))


def test_access_functions_check_workers_themselves():
    other = bind(DataSource(None, SHAPE), Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), IDENT))
    with pytest.raises(ValueError, match="worker domains"):
        access_plans(view("blocks"), other)
    with pytest.raises(ValueError, match="worker domains"):
        output_plans(other, view("blocks"))
    with pytest.raises(ValueError, match="worker domains"):
        access_plans(named("blocks", NAMED), named("shifted by one", OTHER))


# -- trees: refused, flatten explicitly -----------------------------------------------------------

SEG = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), IDENT), level="segment")
HERD = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), IDENT), level="herd")


def test_tree_views_are_refused_with_a_hint():
    tree = bind_tree(DataSource(None, (12, 8)), replace(SEG, inner=HERD))
    flat = tree.flatten()
    for call in (lambda: shared_workers(tree, flat), lambda: access_plans(tree, flat),
                 lambda: access_plans(flat, tree), lambda: output_plans(tree, flat)):
        with pytest.raises(TypeError, match="flatten"):
            call()
    with pytest.raises(TypeError, match="DistributedView"):
        shared_workers(flat, "not a view")


def test_an_explicitly_flattened_tree_plans_like_a_flat_view():
    src = DataSource(None, (12, 8))
    tree = bind_tree(src, replace(SEG, inner=HERD))
    data = tree.flatten()
    # compute: each segment's herds rotated by one along x, on the concatenated (2, 2, 3, 2) grid
    compute = bind(src, data.decomposition, OwnerMap(Grid((2, 2, 3, 2)), {
        0: "t0 floordiv 3", 1: "t1 floordiv 2", 2: "(t0 mod 3 + 1) mod 3", 3: "t1 mod 2"}))
    assert shared_workers(data, compute) == Domain((2, 2, 3, 2))
    assert measured_reads(data, compute, STENCIL) == oracle_reads(data, compute, STENCIL)
    for i in Box.full((12, 8)).indices():                 # the flat worker is the concatenated tree path
        path = tree.primary_owner(i)
        assert data.primary_owner(i) == path[0] + path[1]


def test_flatten_drops_named_endpoints():
    src = DataSource(None, (12, 8))
    tree = bind_tree(src, replace(SEG, map=SEG.map.on((2, 2), Domain((2, 2), "segments")), inner=HERD))
    assert tree.view.mapping.destination == Domain((2, 2), "segments")
    assert shared_workers(tree.flatten(), tree.flatten()) == Domain((2, 2, 3, 2))   # anonymous


def test_trees_with_different_inner_grids_flatten_to_different_worker_domains():
    src = DataSource(None, (12, 8))
    a = bind_tree(src, replace(SEG, inner=HERD)).flatten()
    small = Layout(Decomposition(Block(0, 3), Block(1, 1)), Map(Grid((3, 1)), IDENT), level="herd")
    b = bind_tree(src, replace(SEG, inner=small)).flatten()
    with pytest.raises(ValueError, match=r"\(R1\)"):
        shared_workers(a, b)


# -- 7, 8: replication, stacking, uneven ----------------------------------------------------------

SRC1 = DataSource(None, (8,))
ONE_D = Decomposition(Block(0, 4))


def test_replicated_data_reads_locally_at_a_replica():
    data = bind(SRC1, ONE_D, Map(Grid((4, 2)), {0: 0}, replicate=[1]))
    compute = bind(SRC1, Decomposition(Block(0, 8)), OwnerMap(Grid((4, 2)), {0: "t0 floordiv 2", 1: "t0 mod 2"}))
    offsets = [(-1,), (0,), (1,)]
    assert measured_reads(data, compute, offsets) == oracle_reads(data, compute, offsets)
    plan = access_plans(data, compute, offsets)[(0, 1)][0][1]          # replica (0, 1) runs iteration 1
    assert [(t.region, t.local) for t in plan.transfers] == [(Box((1,), (1,)), True)]
    plan = access_plans(data, compute, offsets)[(0, 1)][0][2]          # reads 2, held by (1, 0) and (1, 1)
    assert [(t.region, t.src_pe) for t in plan.transfers] == [(Box((2,), (1,)), (1, 0))]   # from the primary


def test_replicated_computation_is_refused():
    compute = bind(SRC1, ONE_D, Map(Grid((4, 2)), {0: 0}, replicate=[1]))
    data = bind(SRC1, ONE_D, Map(Grid((4, 2)), {0: 0}, replicate=[1]))
    with pytest.raises(NotImplementedError, match="O24"):
        access_plans(data, compute)
    output = bind(SRC1, Decomposition(Block(0, 8)), OwnerMap(Grid((4, 2)), {0: "t0 floordiv 2", 1: "t0 mod 2"}))
    with pytest.raises(NotImplementedError, match="O24"):
        output_plans(output, compute)


def test_replicated_output_is_refused():
    output = bind(SRC1, ONE_D, Map(Grid((4, 2)), {0: 0}, replicate=[1]))
    compute = bind(SRC1, Decomposition(Block(0, 8)), OwnerMap(Grid((4, 2)), {0: "t0 floordiv 2", 1: "t0 mod 2"}))
    with pytest.raises(NotImplementedError, match="replicated output"):
        output_plans(output, compute)


def test_extent_one_replication_is_executed_once():
    one = bind(SRC1, ONE_D, Map(Grid((4, 1)), {0: 0}, replicate=[1]))
    assert measured_reads(one, one, [(0,), (1,)]) == oracle_reads(one, one, [(0,), (1,)])
    assert measured_writes(one, one) == oracle_writes(one, one)


ASSIGNMENTS = {    # 1-D, 12 elements, on Grid(4); none replicated
    "block": (Decomposition(Block(0, 4)), Map(Grid(4), {0: 0})),
    "cyclic (stacked)": cyclic(12, 4),
    "uneven with an empty piece": (Decomposition(UnevenBlock(0, sizes=(5, 0, 3, 4))), Map(Grid(4), {0: 0})),
    "collapsed (stacked, idle workers)": (Decomposition(Block(0, 4)), OwnerMap(Grid(4), {0: "t0 floordiv 2"})),
    "table": owner_array([0, 0, 3, 1, 1, 2, 2, 2, 3, 0, 1, 3], grid=Grid(4)),
    "composed": (Decomposition(Block(0, 4)), compose(OwnerMap(Grid(4), {0: "3 - t0"}), Map(Grid(4), {0: 0}))),
}


@pytest.mark.parametrize("compute_name", list(ASSIGNMENTS))
@pytest.mark.parametrize("data_name", list(ASSIGNMENTS))
def test_non_replicated_assignments(data_name, compute_name):
    src = DataSource(None, (12,))
    data, compute = bind(src, *ASSIGNMENTS[data_name]), bind(src, *ASSIGNMENTS[compute_name])
    offsets = [(-2,), (0,), (1,)]
    assert measured_reads(data, compute, offsets) == oracle_reads(data, compute, offsets)
    assert measured_writes(data, compute) == oracle_writes(data, compute)


def test_idle_workers_are_not_missing_coverage():
    src = DataSource(None, (12,))
    compute = bind(src, *ASSIGNMENTS["collapsed (stacked, idle workers)"])
    data = bind(src, *ASSIGNMENTS["block"])
    plans = access_plans(data, compute)
    covered = 0
    for w, per_box in plans.items():
        for per_offset in per_box:
            covered += per_offset[0].request.volume
    assert plans[(2,)] == () and plans[(3,)] == () and covered == 12


# -- random views against the oracle -------------------------------------------------------------

def random_layout(rng, shape, grid, replicate):
    p, q = grid
    if replicate:
        return Decomposition(UnevenBlock(0, parts=p)), Map(Grid(grid), {0: 0}, replicate=[1])
    kind = rng.choice(["blocks", "cyclic rows", "permuted", "uneven"])
    if kind == "blocks":
        return Decomposition(UnevenBlock(0, parts=p), UnevenBlock(1, parts=q)), Map(Grid(grid), IDENT)
    if kind == "uneven":
        sizes = [0] * p
        for _ in range(shape[0]):
            sizes[rng.randrange(p)] += 1
        return Decomposition(UnevenBlock(0, sizes=sizes), UnevenBlock(1, parts=q)), Map(Grid(grid), IDENT)
    if kind == "cyclic rows":
        s = rng.randrange(q)
        return (Decomposition(Block(0, shape[0]), UnevenBlock(1, parts=q)),
                OwnerMap(Grid(grid), {0: f"t0 mod {p}", 1: f"(t1 + {s}) mod {q}"}))
    a, b = rng.randrange(p), rng.randrange(q)
    return (Decomposition(UnevenBlock(0, parts=p), UnevenBlock(1, parts=q)),
            compose(OwnerMap(Grid(grid), {0: f"(t0 + {a}) mod {p}", 1: f"(t1 + {b}) mod {q}"}), Map(Grid(grid), IDENT)))


@pytest.mark.parametrize("seed", range(40))
def test_random_views_against_the_oracle(seed):
    rng = random.Random(7000 + seed)
    shape = (rng.randint(2, 9), rng.randint(1, 6))
    grid = (rng.randint(1, min(shape[0], 4)), rng.randint(1, min(shape[1], 3)))
    src = DataSource(None, shape)
    data = bind(src, *random_layout(rng, shape, grid, replicate=rng.random() < 0.25 and grid[1] > 1))
    compute = bind(src, *random_layout(rng, shape, grid, replicate=False))
    output = bind(src, *random_layout(rng, shape, grid, replicate=False))
    offsets = []
    for _ in range(rng.randint(1, 4)):
        offsets.append((rng.randint(-2, 2), rng.randint(-2, 2)))
    assert measured_reads(data, compute, offsets) == oracle_reads(data, compute, offsets)
    assert measured_writes(output, compute) == oracle_writes(output, compute)


# -- 9, 10: independent replacement ---------------------------------------------------------------

def test_placement_does_not_change_logical_plans():
    data, compute = view("blocks"), view("shifted by one")
    base = access_plans(data, compute, STENCIL)
    footprints = set()
    for name in PLACEMENTS:
        place = placement(name)
        assert shared_workers(data, compute, place) == Domain((4, 2))
        assert access_plans(data, compute, STENCIL) == base
        footprints.add(place.held_region((1, 0)))
    assert len(footprints) == 3                           # only where worker (1, 0) sits changes


def test_replacing_one_layout_changes_only_its_own_requirements():
    src = DataSource(None, SHAPE)
    data_layout, compute_layout = LAYOUTS["blocks"], LAYOUTS["blocks"]
    data, compute, output = bind(src, data_layout), bind(src, compute_layout), bind(src, data_layout)
    base_reads = totals(measured_reads(data, compute, STENCIL))
    assert (base_reads["remote"], remote_writes(output, compute)) == (40, 0)
    # compute replaced only: reads and writes recomputed, data and output untouched
    moved = bind(src, replace(compute_layout, map=LAYOUTS["shifted by one"].map))
    assert totals(measured_reads(data, moved, STENCIL))["remote"] == 124
    assert remote_writes(output, moved) == 32
    assert data.layout is data_layout and output.layout is data_layout
    # data replaced only: reads change, writes do not
    strips = bind(src, LAYOUTS["row strips"])
    assert totals(measured_reads(strips, compute, STENCIL))["remote"] == 80
    assert remote_writes(output, compute) == 0
    # output replaced only: writes change, reads do not
    assert totals(measured_reads(data, compute, STENCIL)) == base_reads
    assert remote_writes(bind(src, LAYOUTS["row strips"]), compute) == 16
    # a compute layout on another worker grid is refused, not redistributed
    other = bind(src, Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), IDENT)))
    with pytest.raises(ValueError, match=r"\(R1\)"):
        access_plans(data, other, STENCIL)


def test_missing_footprint_recipe_with_existing_queries():
    """A worker that runs iterations but has no physical element: found from existing queries, no API."""
    compute = view("blocks")
    place = bind(DataSource(None, (4, 2)), Decomposition(Block(0, 2), Block(1, 2)),
                 OwnerMap(WORKERS, {0: "t0 * 2", 1: "t1"}))
    shared_workers(compute, place)
    missing = []
    for w in compute.grid.coords():
        busy = False
        for box in compute.held_regions(w):
            if not box.empty:
                busy = True
        if busy and not place.held_regions(w):
            missing.append(w)
    assert missing == [(1, 0), (1, 1), (3, 0), (3, 1)]
    assert placement_problems(place) == ()               # the default spatial constraints do not ask for it


# -- 11: unsupported forms and the rank check -----------------------------------------------------

def test_unsupported_forms():
    data, compute = view("blocks"), view("blocks")
    with pytest.raises(NotImplementedError, match="periodic"):
        access_plans(data, compute, STENCIL, boundary="wrap")
    with pytest.raises(ValueError, match="rank 2"):
        access_plans(data, compute, [(1,)])
    with pytest.raises(ValueError, match="rank 2"):
        access_plans(data, compute, [(1, 0, 0)])              # Box.shift would truncate it silently
    with pytest.raises(ValueError, match="at least one offset"):
        access_plans(data, compute, [])
    bigger = bind(DataSource(None, (16, 4)), Decomposition(Block(0, 4), Block(1, 2)), Map(WORKERS, IDENT))
    with pytest.raises(ValueError, match="must be equal"):
        access_plans(data, bigger)
    with pytest.raises(ValueError, match="must be equal"):
        output_plans(bigger, compute)


def test_plan_refuses_a_request_of_another_rank():
    v = view("blocks")
    with pytest.raises(ValueError, match="rank 1, the tensor has rank 2"):
        v.plan((0, 0), Box((0,), (2,)))                   # was two duplicate local transfers
    with pytest.raises(ValueError, match="rank 3, the tensor has rank 2"):
        v.plan((0, 0), Box((0, 0, 0), (2, 2, 5)))         # was one local transfer of the wrong volume
    assert v.plan((0, 0)).is_local                        # the default request is unchanged


# -- 12: the example ------------------------------------------------------------------------------

def test_access_example_runs():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
    import access as example
    reads = example.main()
    assert reads[(1, 0)][0][0].transfers[0].src_pe == (0, 0)
