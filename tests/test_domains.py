"""Domains, enumeration order, piece-local queries and coverage checks (milestone 01).

The oracles here are independent of the code under test: enumeration order is
re-derived from nested loops, piece-local coordinates from brute-force
membership, coverage by counting every element.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import random
from itertools import product
from pathlib import Path

import pytest

from combos import random_view
from distlayout import (AxisRule, Block, Box, DataSource, Decomposition, Domain, Grid, Map, TableMap, UnevenBlock,
                        bind, delinearize, linearize)
from distlayout.mapping import _unlinear
from distlayout.view import _rowmajor, _unrowmajor

SEEDS = range(80)
ROOT = Path(__file__).resolve().parents[1]


# -- oracles --------------------------------------------------------------------

def axes_of(order, rank):
    if order == "C":
        return list(range(rank))
    if order == "F":
        return list(range(rank))[::-1]
    return list(order)


def loop_order(shape, order):
    """Every coordinate, in the order of nested loops over the axes, slowest first."""
    axes = axes_of(order, len(shape))
    out = []
    for loop in product(*(range(shape[a]) for a in axes)):
        c = [0] * len(shape)
        for a, v in zip(axes, loop):
            c[a] = v
        out.append(tuple(c))
    return out


def random_shape(rng, rank=None):
    rank = rng.randint(0, 3) if rank is None else rank
    return tuple(rng.randint(0 if rng.random() < 0.15 else 1, 4) for _ in range(rank))


def random_order(rng, rank):
    r = rng.random()
    if r < 0.3:
        return "C"
    if r < 0.6:
        return "F"
    axes = list(range(rank))
    rng.shuffle(axes)
    return tuple(axes)


def random_rule(rng, axis, n):
    kind = rng.choice(["block", "balanced", "tail", "sizes"])
    if kind == "block":
        return Block(axis, rng.choice([d for d in range(1, 8) if n % d == 0]))      # extent 0: empty blocks
    parts = rng.randint(1, max(n, 1) + 1)
    if kind == "balanced":
        return UnevenBlock(axis, parts=parts)
    if kind == "tail":
        return UnevenBlock(axis, parts=parts, policy="tail")          # may leave empty trailing parts
    cuts = sorted(rng.randint(0, n) for _ in range(parts - 1))         # repeated cuts give empty parts
    edges = [0] + cuts + [n]
    return UnevenBlock(axis, sizes=[b - a for a, b in zip(edges, edges[1:])])


def random_decomposition(rng):
    rank = rng.randint(1, 3)
    shape = tuple(rng.randint(0 if rng.random() < 0.1 else 1, 7) for _ in range(rank))
    axes = [a for a in range(rank) if rng.random() < 0.75]
    rng.shuffle(axes)                                                  # rule order != axis order
    return Decomposition(*(random_rule(rng, a, shape[a]) for a in axes)), shape


# -- enumeration ----------------------------------------------------------------

@pytest.mark.parametrize("seed", SEEDS)
def test_enumeration_is_nested_loop_order(seed):
    rng = random.Random(seed)
    shape = random_shape(rng)
    order = random_order(rng, len(shape))
    expected = loop_order(shape, order)
    assert [linearize(c, shape, order) for c in expected] == list(range(len(expected)))
    assert [delinearize(k, shape, order) for k in range(len(expected))] == expected
    d = Domain(shape)
    assert list(d.coords(order)) == expected and d.size == len(expected)
    assert [d.linearize(c, order) for c in expected] == list(range(d.size))
    assert [d.delinearize(k, order) for k in range(d.size)] == expected


@pytest.mark.parametrize("seed", SEEDS)
def test_f_order_is_c_order_on_reversed_axes(seed):
    rng = random.Random(seed)
    shape = random_shape(rng)
    for c in loop_order(shape, "C"):
        assert linearize(c, shape, "F") == linearize(c[::-1], shape[::-1], "C")
        assert linearize(c, shape, "F") == linearize(c, shape, tuple(range(len(shape)))[::-1])


@pytest.mark.parametrize("seed", SEEDS)
def test_default_order_is_unchanged(seed):
    """The new functions agree with every existing row-major copy, and Grid keeps its order."""
    rng = random.Random(seed)
    shape = random_shape(rng, rank=rng.randint(1, 3))
    shape = tuple(max(s, 1) for s in shape)                            # Grid needs at least one point per axis
    g = Grid(shape)
    assert list(g.coords()) == list(product(*(range(s) for s in shape))) == list(g.coords("C"))
    for k, c in enumerate(g.coords()):
        assert g.linearize(c) == linearize(c, shape) == _rowmajor(c, shape) == k
        assert g.delinearize(k) == delinearize(k, shape) == _unlinear(k, shape) == _unrowmajor(k, shape) == c
    table = [rng.randrange(g.size) for _ in range(rng.randint(1, 6))]
    tm = TableMap(g, table)
    assert tm.linear() == table == [g.linearize(c) for c in tm.table]


def test_grid_and_domain_enumerate_alike():
    g, d = Grid((2, 3)), Domain((2, 3))
    for order in ("C", "F", (1, 0)):
        assert list(g.coords(order)) == list(d.coords(order))
        assert [g.linearize(c, order) for c in g.coords()] == [d.linearize(c, order) for c in d.coords()]
    assert g.linearize((1, 1)) == 4 and g.linearize((1, 1), order="F") == 3 and g.delinearize(3, "F") == (1, 1)


def test_rank_zero_has_one_point():
    d = Domain(())
    assert d.rank == 0 and d.size == 1 and list(d.coords()) == [()] and d.box == Box((), ())
    assert d.contains(()) and d.check(()) == ()
    assert linearize((), ()) == 0 == d.linearize(()) and delinearize(0, ()) == () == d.delinearize(0)
    for bad in (1, -1):
        with pytest.raises(IndexError):
            d.delinearize(bad)


def test_empty_domain_has_no_points():
    d = Domain((3, 0))
    assert d.size == 0 and list(d.coords()) == [] and list(d.coords("F")) == [] and d.box.empty
    assert not d.contains((0, 0))
    with pytest.raises(IndexError):
        d.check((0, 0))
    with pytest.raises(IndexError):
        d.linearize((0, 0))
    with pytest.raises(IndexError):
        d.delinearize(0)


@pytest.mark.parametrize("call, error", [
    (lambda: linearize((0, 0), (2, 2), order="X"), ValueError),           # unknown order
    (lambda: linearize((0, 0), (2, 2), order="c"), ValueError),           # orders are case-sensitive
    (lambda: linearize((0, 0), (2, 2), order=(0, 0)), ValueError),        # not a permutation
    (lambda: linearize((0, 0), (2, 2), order=(0,)), ValueError),          # wrong length
    (lambda: linearize((0, 0), (2, 2), order=(0, 2)), ValueError),        # axis out of range
    (lambda: linearize((0,), (2, -1)), ValueError),                       # negative extent
    (lambda: linearize((0,), (2, 2)), ValueError),                        # coordinate rank mismatch
    (lambda: linearize((0, 2), (2, 2)), IndexError),                      # coordinate outside
    (lambda: linearize((-1, 0), (2, 2)), IndexError),
    (lambda: linearize((0.5, 0), (2, 2)), TypeError),                     # not an integer
    (lambda: delinearize(4, (2, 2)), IndexError),                         # linear index outside
    (lambda: delinearize(-1, (2, 2)), IndexError),
    (lambda: delinearize(1.0, (2, 2)), TypeError),
    (lambda: delinearize(0, (2, 2), order="F2"), ValueError),
    (lambda: Domain((2, -1)), ValueError),
    (lambda: Domain((2, 2.5)), TypeError),
    (lambda: Domain((2, 2), name=""), ValueError),
    (lambda: Domain((2, 2), name=3), TypeError),
    (lambda: Domain((2, 2)).contains((0,)), ValueError),                  # rank mismatch, as Box.contains
    (lambda: Domain((2, 2)).check((0,)), IndexError),                     # as Grid.check
    (lambda: Grid((2, 2)).coords(order="X"), ValueError),
])
def test_argument_validation(call, error):
    with pytest.raises(error):
        call()


# -- domain identity ------------------------------------------------------------

def test_domain_identity():
    anon, also_anon = Domain((8, 8)), Domain((8, 8))
    a, a_again, b, a_small = Domain((8, 8), "A"), Domain((8, 8), name="A"), Domain((8, 8), "B"), Domain((8, 4), "A")
    assert anon == also_anon and hash(anon) == hash(also_anon)         # anonymous: compared by shape
    assert a == a_again and hash(a) == hash(a_again)                   # a value: equal name and shape
    assert a != anon and a != b and a != a_small                       # a name never matches on shape alone
    assert a.box == anon.box == b.box and a.shape == b.shape           # geometric equality and shape compatibility
    assert len({anon, also_anon, a, a_again, b, a_small}) == 4
    assert Domain(8) == Domain((8,)) and Domain([2, 3]).shape == (2, 3)
    assert repr(Domain((8, 8))) == "Domain((8, 8))" and repr(a) == "Domain((8, 8), name='A')"
    with pytest.raises(dataclasses.FrozenInstanceError):
        a.name = "B"


def test_grid_and_data_source_unchanged():
    assert Grid((2, 2)) != Grid((2, 2), names=("x", "y"))              # axis names still part of Grid equality
    assert Grid((2, 2)) != Domain((2, 2))                              # a grid is not silently a domain value
    for bad in ((), (2, 0)):
        with pytest.raises(ValueError):
            Grid(bad)                                                  # Grid's role rule: at least one point per axis
    assert DataSource(None, (8, 8)) == DataSource(None, (8, 8))
    assert not hasattr(DataSource(None, (8, 8)), "domain")             # DataSource <-> Domain is milestone 03


# -- piece-local queries ----------------------------------------------------------

@pytest.mark.parametrize("seed", SEEDS)
def test_piece_local_queries_against_brute_force(seed):
    d, shape = random_decomposition(random.Random(seed))
    d.check(shape)
    pids = list(d.partitions(shape))
    regions = {p: d.region(p, shape) for p in pids}
    full = list(product(*(range(s) for s in shape)))
    for i in full:                                                     # cover, no overlap, by counting
        holders = [p for p in pids if regions[p].contains(i)]
        assert holders == [d.partition_of(i, shape)]
        local = d.local_index(i, shape)
        assert local == tuple(a - o for a, o in zip(i, regions[holders[0]].offset))
        assert d.global_index(holders[0], local, shape) == i
    assert sum(r.volume for r in regions.values()) == len(full)
    for p in pids:                                                     # every piece-local point maps back
        for local in Box.full(regions[p].size).indices():
            g = d.global_index(p, local, shape)
            assert d.partition_of(g, shape) == p and d.local_index(g, shape) == local
        if regions[p].empty:
            with pytest.raises(IndexError):
                d.global_index(p, (0,) * len(shape), shape)
    pd = d.partition_domain(shape)
    assert pd == Domain(d.num_parts(shape)) and pd.name is None
    assert list(pd.coords()) == pids and [pd.linearize(p) for p in pids] == list(range(len(pids)))


@pytest.mark.parametrize("seed", range(120))
def test_piece_local_index_is_the_view_local_index_with_one_piece_per_pe(seed):
    """The decomposition query needs no mapping; a view adds only a slot when a PE holds several pieces."""
    v = random_view(random.Random(seed))
    for pe in v.grid.coords():
        for r in v.held_regions(pe):
            for i in r.indices():
                local = v.decomposition.local_index(i, v.shape)
                if not v.stacked:
                    assert v.local_index(i, pe) == local
                elif len(v.local_index(i, pe)) == len(local) + 1:      # stacked tiles: (slot, *piece-local)
                    assert v.local_index(i, pe)[1:] == local


def test_regular_blocks_8x8():
    d, S = Decomposition(Block(0, 2), Block(1, 2)), (8, 8)
    assert [str(d.region(p, S)) for p in d.partitions(S)] == ["[0:4, 0:4)", "[0:4, 4:8)", "[4:8, 0:4)", "[4:8, 4:8)"]
    assert d.partition_of((5, 2), S) == (1, 0)
    assert d.local_index((5, 2), S) == (1, 2) and d.global_index((1, 0), (1, 2), S) == (5, 2)
    assert d.partition_domain(S).linearize((1, 0)) == 2 and d.partition_domain(S).delinearize(2) == (1, 0)


def test_strips_and_uneven():
    S = (8, 8)
    strips = Decomposition(Block(0, 4))
    assert [str(strips.region(p, S)) for p in strips.partitions(S)] == ["[0:2, 0:8)", "[2:4, 0:8)", "[4:6, 0:8)", "[6:8, 0:8)"]
    assert strips.local_index((5, 7), S) == (1, 7) and strips.partition_domain(S) == Domain((4,))
    uneven = Decomposition(UnevenBlock(0, parts=3))
    assert [str(uneven.region(p, S)) for p in uneven.partitions(S)] == ["[0:3, 0:8)", "[3:6, 0:8)", "[6:8, 0:8)"]
    assert uneven.local_index((7, 1), S) == (1, 1) and uneven.global_index((2,), (1, 1), S) == (7, 1)
    assert Decomposition().partition_domain(S) == Domain(()) and Decomposition().local_index((5, 2), S) == (5, 2)


@pytest.mark.parametrize("call, error", [
    (lambda d, S: d.local_index((8, 0), S), IndexError),                  # outside the domain
    (lambda d, S: d.global_index((1,), (0, 0), S), ValueError),           # pid has the wrong length
    (lambda d, S: d.global_index((2, 0), (0, 0), S), IndexError),         # no such piece
    (lambda d, S: d.global_index((1, 0), (0,), S), ValueError),           # local index has the wrong rank
    (lambda d, S: d.global_index((1, 0), (4, 0), S), IndexError),         # outside the piece
    (lambda d, S: d.global_index((1, 0), (-1, 0), S), IndexError),
    (lambda d, S: d.partition_domain((9, 8)), ValueError),                # the cut does not apply
])
def test_piece_query_rejects(call, error):
    with pytest.raises(error):
        call(Decomposition(Block(0, 2), Block(1, 2)), (8, 8))


# -- coverage contract ----------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class StandInRule(AxisRule):
    """A custom rule with explicit bounds, and optionally its own part_of."""

    axis: int
    edges: tuple
    owner: object = None

    def num_parts(self, extent):
        return len(self.edges)

    def bounds(self, part, extent):
        return self.edges[part]


class StandInWithPartOf(StandInRule):
    def part_of(self, i, extent):
        return self.owner(i)


@pytest.mark.parametrize("rule, why", [
    (StandInRule(0, ((0, 5), (4, 8))), "part 1 starts at 4.*overlap"),
    (StandInRule(0, ((0, 3), (4, 8))), "part 1 starts at 4.*gap"),
    (StandInRule(0, ((1, 8),)), "part 0 starts at 1"),
    (StandInRule(0, ((0, 3), (3, 7))), "end at 7.*extent is 8"),
    (StandInRule(0, ((0, 3), (3, 9))), "end at 9.*extent is 8"),
    (StandInRule(0, ((0, 4), (4, 2), (2, 8))), "part 1 ends at 2"),
    (StandInRule(0, ()), "at least one"),
    (StandInWithPartOf(0, ((0, 4), (4, 8)), lambda i: 0), r"part_of\(4\) = 0.*part 1"),
    (StandInWithPartOf(0, ((0, 4), (4, 8)), lambda i: 0 if i < 3 else 1), r"part_of\(3\) = 1.*part 0"),
])
def test_custom_rule_that_does_not_tile_is_refused(rule, why):
    with pytest.raises(ValueError, match=why):
        Decomposition(rule).check((8,))
    with pytest.raises(ValueError):                                    # bind checks it too, instead of a wrong view
        bind(DataSource(None, (8,)), Decomposition(rule), Map(Grid(rule.num_parts(8) or 1), {0: 0}))


def test_custom_rule_contract_is_checked_at_part_boundaries_only():
    """A part_of wrong only inside a part passes check (documented contract); enumeration still catches it."""
    rule = StandInWithPartOf(0, ((0, 4), (4, 8)), lambda i: 1 if i == 2 else (0 if i < 4 else 1))
    Decomposition(rule).check((8,))
    with pytest.raises(AssertionError):
        bind(DataSource(None, (8,)), Decomposition(rule), Map(Grid(2), {0: 0})).validate()


def test_custom_rule_that_tiles_is_accepted():
    rule = StandInRule(0, ((0, 0), (0, 5), (5, 5), (5, 8)))           # empty parts are allowed
    d = Decomposition(rule)
    d.check((8,))
    assert [d.partition_of(i, (8,)) for i in range(8)] == [(1,)] * 5 + [(3,)] * 3
    assert d.local_index(6, (8,)) == (1,) and d.global_index((3,), (2,), (8,)) == (7,)


def test_empty_parts_of_builtin_rules():
    assert Block(0, 2).sizes(0) == (0, 0)
    assert UnevenBlock(0, parts=6, policy="tail").sizes(10) == (2, 2, 2, 2, 2, 0)
    d = Decomposition(UnevenBlock(0, sizes=(0, 8, 0)))
    d.check((8,))
    assert [d.partition_of(i, (8,)) for i in range(8)] == [(1,)] * 8
    assert d.partition_domain((8,)) == Domain((3,))
    assert Decomposition(Block(0, 2)).partition_domain((0,)) == Domain((2,))        # two empty pieces


def test_uneven_block_check_is_linear(monkeypatch):
    """check computes the part sizes once (it used to recompute them for every part)."""
    calls = []
    sizes = UnevenBlock.sizes
    monkeypatch.setattr(UnevenBlock, "sizes", lambda self, extent: calls.append(1) or sizes(self, extent))
    for rule, n in ((UnevenBlock(0, sizes=[1] * 5000), 5000), (UnevenBlock(0, parts=700), 5000),
                    (UnevenBlock(0, parts=700, policy="tail"), 5000)):
        calls.clear()
        rule.check(n)
        assert len(calls) == 1
    with pytest.raises(ValueError, match="sum to 3"):
        UnevenBlock(0, sizes=(1, 2)).check(4)


def test_block_check_message_is_unchanged():
    with pytest.raises(ValueError, match="cannot cut extent 9 evenly"):
        Decomposition(Block(0, 2)).check((9, 8))


# -- the example ----------------------------------------------------------------

def test_example_runs(capsys):
    spec = importlib.util.spec_from_file_location("domains_example", ROOT / "examples" / "domains.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()
    out = capsys.readouterr().out
    assert "(5, 2) is in piece (1, 0) at piece-local (1, 2)" in out
    assert "strips" in out and "uneven" in out
