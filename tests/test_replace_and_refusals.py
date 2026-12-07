"""dataclasses.replace on every layout value, and clear refusals for owner maps in the AIR region code."""

from dataclasses import replace

import pytest

from distlayout import (Block, CSRPattern, DataSource, Decomposition, Grid, Map, OwnerMap, UnevenBlock, bind,
                        grid_graph, inspect)
from distlayout.backends import air as air_backend


def test_replace_decomposition():
    d = Decomposition(Block(0, 4), Block(1, 2))
    assert replace(d) == d
    assert replace(d, rules=(Block(0, 2),)) == Decomposition(Block(0, 2))
    assert Decomposition(rules=(Block(0, 4),)) == Decomposition(Block(0, 4))
    with pytest.raises(TypeError):
        Decomposition(Block(0, 4), rules=(Block(1, 2),))


def test_replace_uneven_block():
    by_parts = UnevenBlock(0, parts=3)
    by_sizes = UnevenBlock(0, sizes=(1, 2, 3))
    assert replace(by_parts) == by_parts and replace(by_sizes) == by_sizes
    assert replace(by_parts, policy="tail") == UnevenBlock(0, parts=3, policy="tail")
    assert replace(by_sizes, sizes_=(3, 3)) == UnevenBlock(0, sizes=(3, 3))
    with pytest.raises(ValueError):
        UnevenBlock(0, sizes=(1, 2), sizes_=(3,))


def test_replace_owner_map():
    m = OwnerMap(Grid(4), {0: "t0 mod 4"})
    assert replace(m) == m
    assert replace(m, grid=Grid(2), exprs_=((0, "t0 mod 2"),)) == OwnerMap(Grid(2), {0: "t0 mod 2"})
    with pytest.raises(TypeError):
        OwnerMap(Grid(4))


def owner_view():
    return bind(DataSource(None, (8, 4)), Decomposition(Block(0, 4)), OwnerMap(Grid(4), {0: "3 - t0"}))   # one piece per worker, reversed


def test_owner_map_halo_is_refused_before_air_is_needed():
    view = owner_view()
    for attempt in (lambda: air_backend.copy_kernel(view, halo=1),
                    lambda: air_backend.region_shape(view, halo=1),
                    lambda: air_backend.size_classes(view, halo=1),
                    lambda: air_backend.halo_load(view, None, (0,), halo=1)):
        with pytest.raises(NotImplementedError, match="owner map"):
            attempt()


def test_offsets_on_owner_map_names_the_real_reason():
    with pytest.raises(NotImplementedError, match="no per-axis placement"):
        air_backend.offsets(owner_view(), (0,))


def test_inspect_refuses_a_2d_view_first():
    view = bind(DataSource(None, (16, 4)), Decomposition(Block(0, 4)), Map(Grid(4), {0: 0}))
    pattern = grid_graph(4, 4)
    with pytest.raises(NotImplementedError, match="1-D index spaces"):
        inspect(view, pattern)
