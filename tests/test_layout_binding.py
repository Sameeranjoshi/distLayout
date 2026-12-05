"""Layout construction and binding (milestone 03).

Oracles: the three-argument ``bind`` for what a layout binding must equal, and
hand-computed pieces for the role examples.
"""

from __future__ import annotations

import importlib.util
import random
from dataclasses import replace
from pathlib import Path

import pytest

from combos import Buf, random_view
from distlayout import (AxisRule, Block, Box, DataSource, Decomposition, Domain, Grid, Layout, Map, OwnerMap,
                        TableMap, UnevenBlock, bind, bind_tree, compose)

ROOT = Path(__file__).resolve().parents[1]

G = Grid((4, 2))
WORKERS = Domain((4, 2), "workers")
SLOTS = Domain((4, 2), "slots")
CUT = Decomposition(Block(0, 4), Block(1, 2))
IDENT = Map(G, {0: 0, 1: 1})
FLIP = OwnerMap(G, {0: "3 - t0", 1: "t1"})
NAMED = FLIP.on(SLOTS, WORKERS)                        # a map whose source is named


def held(view):
    out = {}
    for pe in view.grid.coords():
        out[pe] = view.held_regions(pe)
    return out


# -- the two spellings ---------------------------------------------------------

@pytest.mark.parametrize("seed", range(60))
def test_binding_a_layout_equals_the_three_argument_form(seed):
    v = random_view(random.Random(seed))
    layout = Layout(v.decomposition, v.mapping)
    got = bind(v.source, layout)
    assert held(got) == held(bind(v.source, v.decomposition, v.mapping))
    assert got.layout is layout
    assert got.decomposition is layout.cut and got.mapping is layout.map


def test_three_argument_binding_builds_an_equivalent_layout():
    view = bind(Buf(8, 4), CUT, IDENT)
    assert view.layout == Layout(CUT, IDENT)
    assert view.layout.cut is CUT and view.layout.map is IDENT
    assert held(bind(Buf(8, 4), view.layout)) == held(view)


def test_global_shape_is_keyword_only_with_a_layout():
    layout = Layout(CUT, IDENT)
    assert bind(object(), layout, global_shape=(8, 4)).shape == (8, 4)
    with pytest.raises(TypeError, match="already has its map"):
        bind(object(), layout, (8, 4))
    with pytest.raises(TypeError, match="mapping"):
        bind(Buf(8, 4), CUT)


def test_one_layout_binds_several_sources_and_shapes():
    layout = Layout(CUT, IDENT, level="L2")
    a, b = bind(Buf(8, 4), layout), bind(Buf(16, 8), layout)
    assert a.layout is layout and b.layout is layout
    assert a.held_region((1, 0)) == Box((2, 0), (2, 2))
    assert b.held_region((1, 0)) == Box((4, 0), (4, 4))


def test_replacing_the_map_keeps_the_cut():
    layout = Layout(CUT, IDENT)
    other = replace(layout, map=FLIP)
    assert other.cut is CUT and layout.map is IDENT
    assert bind(Buf(8, 4), other).held_region((1, 0)) == Box((4, 0), (2, 2))


def test_a_composed_map_keeps_its_parts():
    chain = compose(FLIP, OwnerMap(Grid(2), {0: "t0 floordiv 2"}))
    view = bind(Buf(8, 4), Layout(CUT, chain))
    assert view.mapping is chain
    assert view.mapping.parts[0] is FLIP
    swapped = replace(view.layout, map=chain.replace(0, IDENT))
    assert swapped.map.parts[1] is chain.parts[1]


# -- endpoints: what is checked at construction --------------------------------

def test_named_source_binds_when_the_layout_names_its_pieces():
    layout = Layout(CUT, NAMED, pieces="slots")
    view = bind(Buf(8, 4), layout)
    assert view.mapping is NAMED and view.layout is layout
    assert view.mapping.destination == WORKERS
    assert held(view) == held(bind(Buf(8, 4), CUT, FLIP))


@pytest.mark.parametrize("pieces, rule", [(None, "R4"), ("rows", "R2")])
def test_endpoint_names_are_checked_at_construction(pieces, rule):
    with pytest.raises(ValueError, match=rule) as error:
        Layout(CUT, NAMED, pieces=pieces)
    assert "map source" in str(error.value) and "slots" in str(error.value)


def test_anonymous_requirements_accept_named_pieces():           # R3
    for mapping in (IDENT, FLIP.on((4, 2), WORKERS)):
        assert bind(Buf(8, 4), Layout(CUT, mapping, pieces="tiles")).mapping is mapping


def test_static_part_counts_are_checked_at_construction():       # R1
    with pytest.raises(ValueError, match="R1"):
        Layout(Decomposition(Block(0, 2), Block(1, 2)), NAMED, pieces="slots")
    with pytest.raises(ValueError, match="R1"):
        Layout(Decomposition(UnevenBlock(0, sizes=[3, 5]), Block(1, 2)), NAMED, pieces="slots")
    with pytest.raises(ValueError, match="rank"):
        Layout(Decomposition(Block(0, 8)), NAMED, pieces="slots")


class PerTwo(AxisRule):
    """Parts of two elements: the part count depends on the extent."""

    axis = 0

    def num_parts(self, extent):
        return extent // 2

    def bounds(self, part, extent):
        return 2 * part, 2 * part + 2


def test_part_counts_that_depend_on_the_shape_wait_for_binding():
    layout = Layout(Decomposition(PerTwo()), OwnerMap(Grid(4), {0: "t0"}).on(4))
    assert bind(Buf(8), layout).held_region((1,)) == Box((2,), (2,))
    with pytest.raises(ValueError, match="R1"):
        bind(Buf(6), layout)


def test_a_composed_map_with_a_named_source():
    chain = compose(NAMED, OwnerMap(Grid(2), {0: "t0 floordiv 2"}).on(WORKERS))
    assert bind(Buf(8, 4), Layout(CUT, chain, pieces="slots")).mapping is chain
    with pytest.raises(ValueError, match="R4"):
        Layout(CUT, chain)


def test_replace_revalidates():
    with pytest.raises(ValueError, match="R4"):
        replace(Layout(CUT, IDENT), map=NAMED)


@pytest.mark.parametrize("bad, error", [("", ValueError), (3, TypeError)])
def test_pieces_must_be_a_name(bad, error):
    with pytest.raises(error):
        Layout(CUT, IDENT, pieces=bad)


def test_three_argument_bind_still_refuses_a_named_source():
    with pytest.raises(ValueError, match=r'(?s)R4.*pieces='):
        bind(Buf(8, 4), CUT, NAMED)


# -- binding diagnostics -------------------------------------------------------

def test_diagnostic_names_the_decomposition():
    with pytest.raises(ValueError, match=r"bind: the decomposition .* does not fit shape \(8, 5\): .*evenly"):
        bind(Buf(8, 5), Layout(CUT, IDENT))


def test_diagnostic_names_the_map():
    small = Map(Grid((2, 2)), {0: 0, 1: 1})
    expected = r"bind: the map does not accept the pieces Domain\(\(4, 2\)\) .*shape \(8, 4\): .*2 PEs"
    with pytest.raises(ValueError, match=expected):
        bind(Buf(8, 4), Layout(CUT, small))


# -- trees ----------------------------------------------------------------------

def test_bind_refuses_a_tree():
    leaf = Layout(Decomposition(Block(0, 1)), Map(Grid(1), {0: 0}))
    for tree in (Layout(CUT, IDENT, inner=leaf), Layout(CUT, IDENT, overrides={(0, 0): leaf})):
        with pytest.raises(ValueError, match="bind_tree"):
            bind(Buf(8, 4), tree)


def test_bind_tree_names_the_pieces_at_every_node():
    inner = Layout(Decomposition(Block(0, 2)), OwnerMap(Grid(2), {0: "1 - t0"}).on(Domain(2, "halves")),
                   pieces="halves")
    outer = Layout(CUT, NAMED, level="L2", inner=inner, pieces="slots")
    tree = bind_tree(Buf(8, 4), outer)
    tree.validate()
    assert tree.layout is outer
    assert tree.view.layout == Layout(CUT, NAMED, level="L2", pieces="slots")     # views hold leaf layouts
    leaf = tree.children[(0, 0)]
    assert leaf.view.layout is inner
    flat = tree.flatten()
    assert flat.primary_owner((0, 0)) == (3, 0, 1)
    assert tree.primary_owner((0, 0)) == ((3, 0), (1,))


def test_flatten_with_named_sources_matches_the_tree():
    """Owners agree element by element; names stay on the tree, the flat view is flat (as nest's output)."""
    halves = Domain(2, "halves")
    inner = Layout(Decomposition(Block(1, 2)), OwnerMap(Grid((2, 3)), {0: "1 - t0"}, replicate=[1]).on(halves),
                   pieces="halves")
    outer = Layout(CUT, NAMED, inner=inner, pieces="slots")
    tree = bind_tree(Buf(8, 4), outer)
    flat = tree.flatten()
    flat.validate()
    for index in Box.full((8, 4)).indices():
        path = tree.primary_owner(index)
        assert flat.primary_owner(index) == path[0] + path[1]
        assert {h[0] + h[1] for h in tree.holders(index)} == set(flat.holders(index))
    assert tree.view.mapping.source == SLOTS and tree.children[(0, 0)].view.mapping.source == halves
    assert getattr(flat.mapping, "source", None) is None and flat.layout.pieces is None


def test_nest_still_refuses_a_named_source():                      # deferred: nest is unchanged in 03
    view = bind(Buf(8, 4), CUT, IDENT)
    with pytest.raises(ValueError, match="R4"):
        from distlayout import nest
        nest(view, Decomposition(Block(1, 2)), OwnerMap(Grid(2), {0: "t0"}).on(Domain(2, "halves")))


def test_a_table_map_in_a_layout():
    table = TableMap(Grid(2), [1, 0]).on(Domain(2, "runs"))
    view = bind(Buf(8), Layout(Decomposition(Block(0, 2)), table, pieces="runs"))
    assert view.primary_owner(0) == (1,)


def test_binding_does_not_copy_a_data_source():
    source = DataSource(None, (8, 4))
    assert bind(source, Layout(CUT, IDENT)).source is source


# -- the example ----------------------------------------------------------------

def test_example_runs():
    spec = importlib.util.spec_from_file_location("layout_binding_example", ROOT / "examples" / "layout_binding.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data, compute, spatial = module.main()
    assert data.held_region((1, 0)) == Box((2, 0), (2, 2))
    assert compute.held_region((1, 0)) == Box((2, 0), (1, 4))
    assert [spatial.primary_owner((i, 0)) for i in range(4)] == [(0, 0), (2, 0), (1, 0), (3, 0)]
