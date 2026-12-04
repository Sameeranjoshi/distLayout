"""Generic maps: the shared contract, explicit endpoints, composition and reverse queries (milestone 02).

Oracles are independent of the code under test: expected owners come from
evaluating each map's own rule by hand and chaining the results in plain
Python; preimages from scanning every source point; bound views from the
existing ``bind`` and ``pieces_at``.
"""

from __future__ import annotations

import importlib.util
import random
from itertools import product
from pathlib import Path

import pytest

from combos import Buf, random_view
from distlayout import (Block, BoundMap, Composed, DataSource, Decomposition, Domain, Grid, IndexMap, Map, Mapping,
                        OwnerMap, Replicate, TableMap, bind, compose, nest)
from distlayout.backends.schedule import solve
from distlayout.mapping import as_placement
from distlayout.viz import to_spec

SEEDS = range(60)
ROOT = Path(__file__).resolve().parents[1]

PIECES = Domain(4, "pieces")
SLOTS = Domain(4, "slots")
WORKERS = Domain(2, "workers")
REVERSE = OwnerMap(Grid(4), {0: "3 - t0"})
ROTATE = OwnerMap(Grid(4), {0: "(t0 + 1) mod 4"})
DEAL = OwnerMap(Grid(2), {0: "t0 floordiv 2"})


def owners(m, num_parts):
    """{piece: primary} by asking the map for every piece."""
    out = {}
    for pid in product(*(range(n) for n in num_parts)):
        out[pid] = m.pes_of(pid)[0]
    return out


# -- one abstraction, three spellings --------------------------------------------------

def test_the_three_map_types_are_index_maps_with_one_contract():
    g = Grid(4)
    spellings = [Map(g, {0: 0}), OwnerMap(g, {0: "t0"}), TableMap(g, [0, 1, 2, 3])]
    for m in spellings:
        assert isinstance(m, IndexMap)
        for k in range(4):
            assert m.primary((k,)) == (k,)
            assert m.pes_of((k,)) == ((k,), ((k,),))
    assert spellings[0] != spellings[1] != spellings[2]                 # equality stays structural


def test_replication_widens_the_primary_in_every_type():
    g = Grid((2, 3))
    spellings = [Map(g, {0: 0}, replicate=[1]), OwnerMap(g, {0: "t0"}, replicate=[1]),
                 TableMap(g, [(0, 0), (1, 0)], replicate=[1])]
    for m in spellings:
        assert m.pes_of((1,)) == ((1, 0), ((1, 0), (1, 1), (1, 2)))
        assert m.is_primary((1, 0)) and not m.is_primary((1, 2))


def test_on_does_not_change_the_rule():
    rule = OwnerMap(Grid(4), {0: "3 - t0"})
    bound = rule.on(PIECES, SLOTS)
    assert rule == OwnerMap(Grid(4), {0: "3 - t0"}) and bound.map is rule
    assert (bound.source, bound.destination) == (PIECES, SLOTS)
    assert rule.on(4).destination == Domain(4)                           # anonymous by default


# -- endpoints of a bound map ------------------------------------------------------------

def test_bound_map_checks_its_endpoints_once():
    with pytest.raises(ValueError):
        DEAL.on(Domain(6))                                               # t0 floordiv 2 reaches 2 on 6 points
    with pytest.raises(ValueError):
        Map(Grid(4), {0: 0}).on(Domain(3))                               # one piece per point
    with pytest.raises(ValueError):
        TableMap(Grid(2), [0, 1, 1]).on(Domain(4))                       # three entries for four pieces
    with pytest.raises(ValueError):
        REVERSE.on(PIECES, Domain(5))                                    # destination is not the grid
    with pytest.raises(IndexError):
        REVERSE.on(PIECES).pes_of((4,))                                  # outside the source
    assert REVERSE.pes_of((9,))[0] == (-6,)                              # the unbound rule does not check (unchanged)


def test_respecializing_a_bound_map_only_narrows():
    anon = REVERSE.on(4)
    named = anon.on(PIECES, SLOTS)                                       # R3: anonymous accepts a name
    assert (named.source, named.destination) == (PIECES, SLOTS) and named.map is REVERSE
    with pytest.raises(ValueError, match="names differ"):
        named.on(Domain(4, "rows"))                                      # R2
    with pytest.raises(ValueError, match="anonymous"):
        named.on(Domain(4))                                              # R4 strict, R5: a name is never dropped


def test_anonymous_bound_maps_bind_and_named_ones_wait_for_milestone_03():
    src, cut = Buf(8), Decomposition(Block(0, 4))
    plain = bind(src, cut, REVERSE)
    bound = bind(src, cut, REVERSE.on(4))
    for pe in plain.grid.coords():
        assert bound.pieces_at(pe) == plain.pieces_at(pe)
    diagnostic = "explicitly named source domains cannot yet be associated with anonymous decomposition partition"
    with pytest.raises(ValueError, match=diagnostic):
        bind(src, cut, REVERSE.on(PIECES))                               # R4 strict at bind
    with pytest.raises(ValueError, match=diagnostic):
        bind(src, cut, compose(REVERSE.on(PIECES), DEAL))                # the same through a composition
    with pytest.raises(ValueError, match="shapes differ"):
        bind(src, Decomposition(Block(0, 2)), REVERSE.on(4))             # R1 at bind


# -- endpoint rules in composition --------------------------------------------------------

def test_endpoint_rules_in_composition():
    p = REVERSE.on(PIECES, SLOTS)
    d = DEAL.on(SLOTS, WORKERS)
    c = compose(p, d)
    assert c.domains == (PIECES, SLOTS, WORKERS)
    with pytest.raises(ValueError, match="shapes differ"):               # R1
        compose(d, p)
    with pytest.raises(ValueError, match="names differ"):                # R2, though both have 4 points
        compose(p, DEAL.on(Domain(4, "rows")))
    with pytest.raises(ValueError, match="anonymous"):                   # R4 strict: an unnamed provider
        compose(REVERSE, d)
    assert compose(REVERSE.on(4, SLOTS), d).domains == (Domain(4), SLOTS, WORKERS)   # explicit specialization


def test_unbound_parts_are_specialized_without_being_changed():
    c = compose(REVERSE.on(PIECES, SLOTS), DEAL)                         # R3: DEAL's source becomes "slots"
    assert c.domains == (PIECES, SLOTS, Domain(2))
    assert c.parts[1] is DEAL and DEAL == OwnerMap(Grid(2), {0: "t0 floordiv 2"})
    assert compose(REVERSE.on(4, Domain(4, "rows")), DEAL).domains[1] == Domain(4, "rows")   # reusable elsewhere


def test_names_never_meet_through_an_anonymous_intermediate():
    to_rows = REVERSE.on(PIECES, Domain(4, "rows"))
    from_cols = DEAL.on(Domain(4, "cols"), WORKERS)
    with pytest.raises(ValueError):                                      # R5: rows -> (unbound) -> cols
        compose(to_rows, ROTATE, from_cols)


def test_unbound_parts_must_accept_the_whole_previous_grid():
    with pytest.raises(ValueError, match="between part 0 and part 1"):
        compose(ROTATE, OwnerMap(Grid(2), {0: "t0"}))                    # t0 reaches 3 on a grid of 2


# -- composition semantics -----------------------------------------------------------------

def test_composition_order_is_first_then_second():
    a_then_b = owners(compose(ROTATE, REVERSE), (4,))
    b_then_a = owners(compose(REVERSE, ROTATE), (4,))
    for t in range(4):
        assert a_then_b[(t,)] == (3 - (t + 1) % 4,)
        assert b_then_a[(t,)] == ((3 - t + 1) % 4,)
    assert a_then_b != b_then_a


def test_composition_is_associative_and_keeps_its_parts():
    left = compose(compose(ROTATE, REVERSE), DEAL)
    right = compose(ROTATE, compose(REVERSE, DEAL))
    assert left == right == compose(ROTATE, REVERSE, DEAL)
    assert left.parts == (ROTATE, REVERSE, DEAL)


def test_identity_is_neutral():
    ident = Map(Grid(4), {0: 0})
    for c in (compose(ident, REVERSE), compose(REVERSE, ident)):
        assert owners(c, (4,)) == owners(REVERSE, (4,))


def test_only_the_last_part_may_replicate():
    with pytest.raises(NotImplementedError, match="replicate"):
        compose(Map(Grid((4, 2)), {0: 0}, replicate=[1]), DEAL)
    c = compose(REVERSE, OwnerMap(Grid((2, 3)), {0: "t0 floordiv 2"}, replicate=[1]))
    assert c.pes_of((0,)) == ((1, 0), ((1, 0), (1, 1), (1, 2)))
    assert c.replicate == (1,)


def test_replacing_one_part_keeps_the_others():
    cut, src = Decomposition(Block(0, 4)), Buf(8)
    c = compose(REVERSE, DEAL)
    expected = {"t0": [0, 0, 1, 1], "3 - t0": [1, 1, 0, 0], "(t0 + 1) mod 4": [0, 1, 1, 0]}
    for perm, workers in expected.items():
        r = c.replace(0, OwnerMap(Grid(4), {0: perm}))
        assert r.parts[1] is DEAL
        view = bind(src, cut, r)
        got = []
        for t in range(4):
            got.append(view.mapping.pes_of((t,))[0][0])
        assert got == workers
        assert view.mapping.parts[0] == OwnerMap(Grid(4), {0: perm})     # the bound view keeps the parts
    assert c.parts == (REVERSE, DEAL)
    with pytest.raises(IndexError):
        c.replace(2, DEAL)


# -- reverse queries -------------------------------------------------------------------------

def test_preimage_and_inverse():
    c = compose(REVERSE.on(PIECES, SLOTS), DEAL)
    assert c.preimage((0,)) == ((2,), (3,)) and c.preimage((1,)) == ((0,), (1,))
    assert not c.is_bijective()
    with pytest.raises(ValueError, match=r"\(0,\) and \(1,\) both go to \(1,\)"):
        c.inverse()
    inv = REVERSE.on(PIECES, SLOTS).inverse()
    assert isinstance(inv.map, TableMap) and inv.map.linear() == [3, 2, 1, 0]
    assert (inv.source, inv.destination) == (SLOTS, PIECES)
    with pytest.raises(ValueError, match="receives nothing"):
        OwnerMap(Grid(5), {0: "t0"}).on(4).inverse()
    with pytest.raises(ValueError, match="replicated"):
        Map(Grid((4, 2)), {0: 0}, replicate=[1]).on(4).inverse()


def test_reverse_queries_need_a_known_source():
    c = compose(REVERSE, DEAL)
    assert c.source is None
    for query in (lambda: c.preimage((0,)), c.inverse, c.is_bijective):
        with pytest.raises(ValueError, match="known source"):
            query()
    assert c.on(4).preimage((0,)) == ((2,), (3,))


def test_a_placement_inverts_to_a_placement():
    m = Map(Grid((2, 3)), {0: 1, 1: 0}).on((3, 2))                      # piece (a, b) -> point (b, a)
    inv = m.inverse()
    assert isinstance(inv.map, Mapping)
    for s in Domain((3, 2)).coords():
        assert inv.primary(m.primary(s)) == s


@pytest.mark.parametrize("seed", SEEDS)
def test_inverse_round_trips_on_random_bijections(seed):
    rng = random.Random(seed)
    shape = (rng.randint(1, 4), rng.randint(1, 4))
    points = list(Domain(shape).coords())
    rng.shuffle(points)
    m = TableMap(Grid(shape), points).on((len(points),))
    assert m.is_bijective()
    inv = m.inverse()
    for s in Domain(len(points)).coords():
        assert inv.primary(m.primary(s)) == s
    for y in m.grid.coords():
        assert m.primary(inv.primary(y)) == y
    round_trip = compose(m, inv)
    for s in Domain(len(points)).coords():
        assert round_trip.primary(s) == s


# -- tables over pieces with several coordinates -----------------------------------------------

def test_snake_order_over_two_by_three_pieces():
    snake = TableMap(Grid(6), [0, 1, 2, 5, 4, 3]).on((2, 3))
    order = {}
    for s in Domain((2, 3)).coords():
        order[snake.primary(s)[0]] = s
    assert [order[k] for k in range(6)] == [(0, 0), (0, 1), (0, 2), (1, 2), (1, 1), (1, 0)]
    halves = compose(snake, OwnerMap(Grid(2), {0: "t0 floordiv 3"}))
    assert halves.preimage((1,)) == ((1, 0), (1, 1), (1, 2))
    assert snake.inverse().primary((4,)) == (1, 1)
    with pytest.raises(NotImplementedError):                             # views read one-coordinate tables
        bind(Buf(4, 6), Decomposition(Block(0, 2), Block(1, 3)), snake)
    with pytest.raises(NotImplementedError):
        snake.flat()
    with pytest.raises(NotImplementedError):                             # unchanged: the raw table refuses too
        bind(Buf(4, 6), Decomposition(Block(0, 2), Block(1, 3)), TableMap(Grid(6), [0, 1, 2, 5, 4, 3]))


# -- random compositions against an independent oracle --------------------------------------------

def random_second_map(rng, grid):
    """A map from ``grid``'s points, and its rule written out by hand."""
    kind = rng.choice(["shift", "deal", "permute"])
    if kind == "shift":
        offsets = [rng.randint(0, 3) for _ in grid.shape]
        exprs = {}
        for g, n in enumerate(grid.shape):
            exprs[g] = f"(t{g} + {offsets[g]}) mod {n}"

        def shift_rule(x):
            return tuple((v + o) % n for v, o, n in zip(x, offsets, grid.shape))
        return OwnerMap(Grid(grid.shape), exprs), shift_rule, (1,)
    if kind == "deal":
        P = rng.randint(1, 3)
        R = rng.choice([1, 1, 2])
        m = OwnerMap(Grid((P, R)), {0: f"t0 mod {P}"}, replicate=[1])

        def deal_rule(x):
            return (x[0] % P, 0)
        return m, deal_rule, (R,)
    points = list(grid.coords())
    rng.shuffle(points)
    table = TableMap(Grid(grid.shape), points).on(grid.shape)

    def table_rule(x):
        return points[grid.linearize(x)]
    return table, table_rule, (1,)


@pytest.mark.parametrize("seed", SEEDS)
def test_random_compositions_agree_with_chained_rules(seed):
    rng = random.Random(seed)
    view = random_view(rng, kinds=["placement", "owner", "table"])
    first = view.mapping
    num = view.decomposition.num_parts(view.shape)
    second, rule, copies = random_second_map(rng, first.grid)
    if first.replicate:
        with pytest.raises(NotImplementedError):
            compose(first, second)
        return
    c = compose(first, second)
    assert c.parts == (first, second)
    for pid in view.partitions():
        primary, holders = c.pes_of(pid)
        assert primary == rule(first.pes_of(pid)[0])
        assert len(holders) == copies[0]

    bound = c.on(Domain(num))
    by_hand = {}
    for pe in c.grid.coords():
        by_hand[pe] = []
    for pid in view.partitions():
        for h in c.pes_of(pid)[1]:
            by_hand[h].append(pid)
    for pe in c.grid.coords():
        assert bound.preimage(pe) == tuple(by_hand[pe])

    if len(num) != 1 and isinstance(second, BoundMap):
        with pytest.raises(NotImplementedError):                         # a table over several coordinates
            bind(view.source, view.decomposition, c)
        return
    composed_view = bind(view.source, view.decomposition, c)
    flat_view = bind(view.source, view.decomposition, c.flat(num))
    for pe in c.grid.coords():
        assert composed_view.pieces_at(pe) == flat_view.pieces_at(pe) == tuple(by_hand[pe])
    assert composed_view.to_attr() == flat_view.to_attr()


# -- existing consumers see the flat form ------------------------------------------------------------

def test_consumers_read_a_composition_as_its_flat_form():
    src, cut = DataSource(None, (8,)), Decomposition(Block(0, 4))
    composed = bind(src, cut, compose(REVERSE, DEAL))
    flat = bind(src, cut, compose(REVERSE, DEAL).flat())
    assert composed.to_attr() == flat.to_attr()
    assert "owner = [g0 = (3 - t0) floordiv 2]" in composed.to_attr()
    for key in ("cuts", "map", "grid"):
        assert to_spec(composed)[key] == to_spec(flat)[key]
    s1, s2 = solve(composed), solve(flat)
    for pe in composed.grid.coords():
        assert s1.concrete(pe) == s2.concrete(pe)
    inner = (Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}))
    assert nest(composed, *inner).mapping == nest(flat, *inner).mapping   # nest output is flat


def test_composed_placements_are_still_placements():
    swap = Map(Grid((2, 3)), {0: 1, 1: 0})                               # piece (a, b) -> (b, a)
    back = Map(Grid((3, 2)), {0: 1, 1: 0})
    c = compose(swap, back)
    assert as_placement(c, (3, 2)) == Map(Grid((3, 2)), {0: 0, 1: 1})
    view = bind(Buf(6, 4), Decomposition(Block(0, 3), Block(1, 2)), c)
    assert "place = [0 -> g0, 1 -> g1]" in view.to_attr()


def test_compositions_with_tables_print_as_tables():
    src, cut = Buf(8), Decomposition(Block(0, 4))
    c = compose(TableMap(Grid(4), [3, 2, 1, 0]), DEAL)
    view = bind(src, cut, c)
    assert c.flat() == TableMap(Grid(2), [1, 1, 0, 0])
    assert "owner = table<[1, 1, 0, 0]>" in view.to_attr()
    assert to_spec(view)["table"] == [1, 1, 0, 0]
    with pytest.raises(NotImplementedError):
        c.exprs()                                                        # as for any TableMap
    with pytest.raises(NotImplementedError):
        solve(view)


def test_existing_constructors_are_unchanged():
    assert Map(Grid(4), {0: 0}) == Mapping(Grid(4), {0: 0})
    assert Replicate(Grid(2)).pes_of(()) == ((0,), ((0,), (1,)))
    assert compose(REVERSE, DEAL) == Composed(REVERSE, DEAL)


def test_a_replacement_is_checked_like_the_original():
    c = compose(REVERSE.on(PIECES, SLOTS), DEAL.on(SLOTS, WORKERS))
    with pytest.raises(ValueError, match="names differ"):
        c.replace(0, REVERSE.on(PIECES, Domain(4, "rows")))
    with pytest.raises(ValueError, match="at least two"):
        compose(REVERSE, DEAL).__class__(REVERSE)


# -- the example ---------------------------------------------------------------------------------

def test_example_runs(capsys):
    spec = importlib.util.spec_from_file_location("maps_example", ROOT / "examples" / "maps.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()
    out = capsys.readouterr().out
    assert "reverse   pieces -> workers [1, 1, 0, 0]   parts kept: True" in out
    assert "worker 0 holds pieces ((2,), (3,))" in out
    assert "the names differ" in out
