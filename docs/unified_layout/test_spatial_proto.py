"""Correctness tests for the spatial-placement prototype.

Oracles are written from the arithmetic of the problem (x // 6, x % 6 // 2, ...)
and never call distlayout, so they check the library rather than restate it.
"""

import itertools
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from spatial_proto import (Grid, OwnerMap, air_placement, herd_body_inverse, linear,  # noqa: E402
                           placement_table, spatial_tree)
from distlayout import Block, DataSource, Decomposition, Map, TableMap, UnevenBlock, bind  # noqa: E402

X, Y, SX, SY, HX, HY = 12, 8, 6, 4, 2, 2
PES = list(itertools.product(range(X), range(Y)))


def oracle(x, y, seg_perm=None, herd_perm=None):
    """(segment, herd, herd-local PE) of physical PE (x, y).

    ``seg_perm`` / ``herd_perm`` map a *physical* block to the *logical* id placed on it.
    """
    blk = (x // SX, y // SY)
    hb = ((x % SX) // HX, (y % SY) // HY)
    seg = seg_perm[blk] if seg_perm else blk
    herd = herd_perm[hb] if herd_perm else hb
    return seg, herd, (x % HX, y % HY)


# -- identity placement --------------------------------------------------------------

def test_owner_and_local_index_match_oracle():
    tree = spatial_tree()
    tree.validate()
    for x, y in PES:
        seg, herd, local = oracle(x, y)
        assert tree.primary_owner((x, y)) == (seg, herd)
        assert tree.local_index((x, y), (seg, herd)) == local
        assert tree.global_index(local, (seg, herd)) == (x, y)          # round trip


def test_footprints_tile_the_array_exactly():
    tab = placement_table(spatial_tree())
    assert len(tab) == 24 and len({s for s, _ in tab}) == 4
    covered = {}
    for (seg, herd), v in tab.items():
        assert v["seg_size"] == (SX, SY) and v["herd_size"] == (HX, HY)
        for dx, dy in itertools.product(range(HX), range(HY)):
            pe = (v["herd_origin_abs"][0] + dx, v["herd_origin_abs"][1] + dy)
            assert pe not in covered, f"PE {pe} in two herds"
            covered[pe] = (seg, herd)
            # herd lies inside its segment
            assert all(o <= p < o + s for p, o, s in zip(pe, v["seg_origin"], v["seg_size"]))
    assert set(covered) == set(PES)


def test_ranks_are_bijective_and_compose():
    tab = placement_table(spatial_tree())
    assert sorted({v["seg_rank"] for v in tab.values()}) == [0, 1, 2, 3]
    assert sorted(v["herd_rank_global"] for v in tab.values()) == list(range(24))
    for (seg, herd), v in tab.items():
        assert v["seg_rank"] == seg[0] * 2 + seg[1]
        assert v["herd_rank_local"] == herd[0] * 2 + herd[1]
        assert v["herd_rank_global"] == v["seg_rank"] * 6 + v["herd_rank_local"]


def test_flatten_is_the_same_layout():
    """Metamorphic: the tree and its flattened owner map own every PE identically."""
    tree = spatial_tree()
    flat = tree.flatten()
    flat.validate()
    for pe in PES:
        seg, herd = tree.primary_owner(pe)
        assert flat.primary_owner(pe) == seg + herd


def test_herd_body_inverse_is_closed_form():
    """The existing owner-map solver inverts the identity placement with no loops."""
    s = herd_body_inverse(spatial_tree())
    assert s.loops == [] and not s.checks and not s.scanned
    for seg in Grid((2, 2)).coords():
        for herd in Grid((3, 2)).coords():
            t0, t1 = s.pieces(seg + herd, ())
            assert (t0, t1) == (seg[0] * 3 + herd[0], seg[1] * 2 + herd[1])   # global herd-grid position


# -- placement permuted, decomposition unchanged ----------------------------------------

SEG_SWAP = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})          # swap the two segment columns
HERD_ROT = OwnerMap(Grid((3, 2)), {0: "(t0 + 1) mod 3", 1: "t1"})  # rotate herd columns in a segment


def _perm(mapping, shape):
    return {b: mapping.pes_of(b)[0] for b in itertools.product(*(range(n) for n in shape))}


@pytest.mark.parametrize("seg_map,herd_map", [(SEG_SWAP, None), (None, HERD_ROT), (SEG_SWAP, HERD_ROT)])
def test_permuted_placement_keeps_the_cuts(seg_map, herd_map):
    base, tree = spatial_tree(), spatial_tree(seg_map=seg_map, herd_map=herd_map)
    tree.validate()
    assert tree.view.decomposition == base.view.decomposition            # same segment cut
    assert all(c.view.decomposition == base.children[k].view.decomposition for k, c in tree.children.items())
    sp = _perm(seg_map, (2, 2)) if seg_map else None
    hp = _perm(herd_map, (3, 2)) if herd_map else None
    for x, y in PES:
        seg, herd, local = oracle(x, y, sp, hp)
        assert tree.primary_owner((x, y)) == (seg, herd)
        assert tree.local_index((x, y), (seg, herd)) == local


def test_permuted_placement_moves_footprints_only():
    base = placement_table(spatial_tree())
    perm = placement_table(spatial_tree(seg_map=SEG_SWAP))
    for (seg, herd), v in perm.items():
        moved = ((1 - seg[0], seg[1]), herd)                             # physical block it now sits on
        assert v["seg_origin"] == base[moved]["seg_origin"]
        assert v["herd_origin_rel"] == base[moved]["herd_origin_rel"]   # inside a segment nothing moves
        assert v["seg_rank"] == base[(seg, herd)]["seg_rank"]            # logical ranks unchanged


def test_permuted_inverse_is_correct_but_not_closed_form():
    """Documents a solver gap: reversal/rotation of a digit is inverted by guarded trips, not a formula."""
    s = herd_body_inverse(spatial_tree(seg_map=SEG_SWAP))
    assert s.loops and s.checks                                         # correct (solve verifies), not closed form


# -- AIR placement attributes ------------------------------------------------------------

def test_air_placement_attributes():
    att = air_placement(spatial_tree())
    assert att[((1, 1), (2, 1))]["segment"] == dict(x_loc=6, y_loc=4, x_size=6, y_size=4)
    assert att[((1, 1), (2, 1))]["herd"]["x_loc"] == 4 and att[((1, 1), (2, 1))]["herd"]["y_loc"] == 2
    assert (att[((1, 1), (2, 1))]["herd"]["x_abs"], att[((1, 1), (2, 1))]["herd"]["y_abs"]) == (10, 6)


# -- current limits, written down so they show up if they change ------------------------

def test_limit_table_permutation_needs_one_piece_coordinate():
    with pytest.raises(NotImplementedError):
        bind(DataSource(None, (X, Y)), Decomposition(Block(0, 2), Block(1, 2)), TableMap(Grid(4), [2, 0, 3, 1]))


def test_limit_snake_order_is_not_quasi_affine():
    with pytest.raises(TypeError):
        OwnerMap(Grid(6), {0: "t0 * 2 + (t0 mod 2) * t1"})


def test_limit_every_piece_needs_an_owner():
    """A reserved row (memtile/shim) cannot be left out of every segment."""
    with pytest.raises(ValueError):
        bind(DataSource(None, (12, 9)), Decomposition(Block(0, 2), UnevenBlock(1, sizes=(1, 4, 4))),
             Map(Grid((2, 2)), {0: 0, 1: 1}))


def test_linear_matches_grid_order():
    g = Grid((3, 2))
    assert [linear(g, c) for c in g.coords()] == list(range(6))
