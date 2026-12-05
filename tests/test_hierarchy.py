"""Hierarchy semantics on the 12x8 spatial example: per-level control, worker paths, coordinates.

The PE array is bound as a domain whose elements are PEs. The root level cuts it
into four 6x4 segment pieces, the inner level cuts each segment into six 2x2 herd
pieces. The oracles below are written from the arithmetic of the problem
(``x // 6``, ``x % 6 // 2``, ...) and never call distlayout.

Coordinate systems used here (see ``TreeView``):

* root-global element coordinates: an element (a PE of the array) ``(x, y)``;
* parent-piece-local element coordinates: offsets inside the piece of a level;
* per-level piece coordinates: what a level's decomposition calls its pieces;
* per-level worker coordinates: where the level's map sends a piece; a path is one per level;
* flattened coordinates: the cuts and grid of ``TreeView.flatten()``.
"""

from __future__ import annotations

import importlib.util
import random
from dataclasses import replace
from itertools import product
from pathlib import Path

import pytest

from combos import Buf, all_indices, random_inner, random_view
from distlayout import (Block, Box, DataSource, Decomposition, Grid, Layout, Map, OwnerMap, Replicate,
                        UnevenBlock, bind_tree, cyclic, linearize)

ROOT = Path(__file__).resolve().parents[1]

X, Y = 12, 8                      # the PE array
SX, SY = 6, 4                     # one segment piece
HX, HY = 2, 2                     # one herd piece
PES = list(product(range(X), range(Y)))

SEG_CUT = Decomposition(Block(0, 2), Block(1, 2))
HERD_CUT = Decomposition(Block(0, 3), Block(1, 2))
SEG_MAP = Map(Grid((2, 2), names=("sx", "sy")), {0: 0, 1: 1})
HERD_MAP = Map(Grid((3, 2), names=("hx", "hy")), {0: 0, 1: 1})
HERD = Layout(HERD_CUT, HERD_MAP, level="herd")
FABRIC = Layout(SEG_CUT, SEG_MAP, level="segment", inner=HERD)

SEG_SWAP = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})              # segment piece (b0, b1) -> worker (1 - b0, b1)
HERD_ROT = OwnerMap(Grid((3, 2)), {0: "(t0 + 1) mod 3", 1: "t1"})      # herd piece (h0, h1) -> worker ((h0 + 1) % 3, h1)
HERD_RECUT = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="herd")
COLUMNS = Layout(Decomposition(Block(0, 6)), Map(Grid(6), {0: 0}), level="herd")   # six 1x4 columns


def array():
    return DataSource(None, (X, Y))


def seg_swap(b):
    return (1 - b[0], b[1])


def herd_rot(h):
    return ((h[0] + 1) % 3, h[1])


def oracle(x, y, seg_worker=None, herd_worker=None, herd=(HX, HY)):
    """``(segment worker, herd worker, segment-local, herd-local)`` of PE (x, y).

    ``seg_worker`` / ``herd_worker`` send a piece coordinate to its worker
    (identity when ``None``); ``herd`` is the size of one herd piece.
    """
    seg_piece = (x // SX, y // SY)
    in_seg = (x % SX, y % SY)
    herd_piece = (in_seg[0] // herd[0], in_seg[1] // herd[1])
    in_herd = (in_seg[0] % herd[0], in_seg[1] % herd[1])
    if seg_worker is not None:
        seg_piece = seg_worker(seg_piece)
    if herd_worker is not None:
        herd_piece = herd_worker(herd_piece)
    return seg_piece, herd_piece, in_seg, in_herd


def segment_paths(tree):
    paths = []
    for worker in tree.view.grid.coords():
        paths.append((worker,))
    return paths


def herd_paths(tree):
    paths = []
    for (seg,) in segment_paths(tree):
        for herd in tree.subtree((seg,)).view.grid.coords():
            paths.append((seg, herd))
    return paths


def regions_by_path(tree, paths):
    out = {}
    for path in paths:
        out[path] = tree.held_regions(path)
    return out


# -- worker paths at every level ----------------------------------------------------------

def test_owner_and_coordinates_at_every_level_match_the_oracle():
    tree = bind_tree(array(), FABRIC)
    tree.validate()
    for x, y in PES:
        seg, herd, in_seg, in_herd = oracle(x, y)
        assert tree.primary_owner((x, y)) == (seg, herd)
        assert tree.local_index((x, y), (seg,)) == in_seg                   # interior worker: segment-local
        assert tree.local_index((x, y), (seg, herd)) == in_herd             # leaf worker: herd-local
        assert tree.global_index(in_seg, (seg,)) == (x, y)
        assert tree.global_index(in_herd, (seg, herd)) == (x, y)
        # the same element in the segment's own frame
        assert tree.subtree((seg,)).local_index(in_seg, (herd,)) == in_herd


def test_segment_regions_tile_the_array_and_contain_their_herds():
    tree = bind_tree(array(), FABRIC)
    covered = {}
    for (seg,) in segment_paths(tree):
        (box,) = tree.held_regions((seg,))
        assert box == Box((SX * seg[0], SY * seg[1]), (SX, SY))
        assert tree.local_shape((seg,)) == (SX, SY)
        for pe in box.indices():
            assert pe not in covered
            covered[pe] = seg
        sub = tree.subtree((seg,))
        for herd in sub.view.grid.coords():
            (inside,) = tree.held_regions((seg, herd))                      # root-global
            (relative,) = sub.held_regions((herd,))                         # the segment's frame
            assert inside.offset == tuple(o + r for o, r in zip(box.offset, relative.offset))
            assert relative == Box((HX * herd[0], HY * herd[1]), (HX, HY))
            assert box.contains_box(inside)
    assert set(covered) == set(PES)


def test_subtree_of_the_empty_path_is_the_tree_and_of_a_worker_its_child():
    tree = bind_tree(array(), FABRIC)
    assert tree.subtree(()) is tree
    for (seg,) in segment_paths(tree):
        sub = tree.subtree((seg,))
        assert sub is tree.children[tree.view.partition_at(seg)]
        assert sub.view.shape == (SX, SY)                                  # zero-based, the piece's size
        assert sub.layout is HERD


def test_interior_queries_ignore_the_descendants_mapping():
    """A segment's region is the segment level's answer, whatever the herd level does below it."""
    base = bind_tree(array(), FABRIC)
    for inner in (replace(HERD, map=HERD_ROT), HERD_RECUT, COLUMNS):
        tree = bind_tree(array(), replace(FABRIC, inner=inner))
        for path in segment_paths(base):
            assert tree.held_regions(path) == base.held_regions(path)
            assert tree.local_shape(path) == base.local_shape(path)


# -- independent per-level control ------------------------------------------------------------

def test_changing_only_the_segment_map():
    base, layout = bind_tree(array(), FABRIC), replace(FABRIC, map=SEG_SWAP)
    tree = bind_tree(array(), layout)
    tree.validate()
    # structure: the cut and the child layout are the same objects; the child decisions are unchanged
    assert layout.cut is FABRIC.cut and layout.inner is FABRIC.inner
    for path in segment_paths(tree):
        sub, before = tree.subtree(path), base.subtree(path)
        assert sub.layout is HERD
        # in the segment's own frame, every herd worker holds what it held before
        assert regions_by_path(sub, segment_paths(sub)) == regions_by_path(before, segment_paths(before))
    # semantics: the worker of a segment piece changes, so a worker path's global region moves
    for x, y in PES:
        seg, herd, in_seg, in_herd = oracle(x, y, seg_worker=seg_swap)
        assert tree.primary_owner((x, y)) == (seg, herd)
        assert tree.local_index((x, y), (seg,)) == in_seg
        assert tree.local_index((x, y), (seg, herd)) == in_herd
    moved = 0
    for path in herd_paths(tree):
        if tree.held_regions(path) != base.held_regions(path):
            moved += 1
    assert moved == 24                                                    # every herd's global region moved


def test_changing_only_the_herd_map():
    base, layout = bind_tree(array(), FABRIC), replace(FABRIC, inner=replace(HERD, map=HERD_ROT))
    tree = bind_tree(array(), layout)
    tree.validate()
    assert layout.cut is FABRIC.cut and layout.map is FABRIC.map and layout.inner.cut is HERD.cut
    assert tree.view.layout == base.view.layout                            # the segment level is unchanged
    assert regions_by_path(tree, segment_paths(tree)) == regions_by_path(base, segment_paths(base))
    for x, y in PES:
        seg, herd, in_seg, in_herd = oracle(x, y, herd_worker=herd_rot)
        assert tree.primary_owner((x, y)) == (seg, herd)
        assert tree.local_index((x, y), (seg,)) == in_seg
        assert tree.local_index((x, y), (seg, herd)) == in_herd


def test_changing_only_the_herd_decomposition():
    base, layout = bind_tree(array(), FABRIC), replace(FABRIC, inner=HERD_RECUT)
    tree = bind_tree(array(), layout)
    tree.validate()
    assert layout.cut is FABRIC.cut and layout.map is FABRIC.map
    assert regions_by_path(tree, segment_paths(tree)) == regions_by_path(base, segment_paths(base))
    assert len(list(tree.paths())) == 16
    for x, y in PES:
        seg, herd, in_seg, in_herd = oracle(x, y, herd=(3, 2))
        assert tree.primary_owner((x, y)) == (seg, herd)
        assert tree.local_index((x, y), (seg, herd)) == in_herd


def test_overriding_the_child_of_one_parent_piece():
    base, layout = bind_tree(array(), FABRIC), replace(FABRIC, overrides={(1, 0): COLUMNS})
    tree = bind_tree(array(), layout)
    tree.validate()
    assert layout.inner is HERD
    for path in segment_paths(tree):
        sub = tree.subtree(path)
        if path == ((1, 0),):
            assert sub.layout is COLUMNS
            assert sub.held_regions(((5,),)) == (Box((5, 0), (1, 4)),)
            continue
        assert sub.layout is HERD                                          # every other piece keeps the default
    for x, y in PES:
        if (x // SX, y // SY) == (1, 0):
            assert tree.primary_owner((x, y)) == ((1, 0), (x % SX,))
        else:
            assert tree.primary_owner((x, y)) == base.primary_owner((x, y))


def test_an_override_follows_the_piece_not_the_worker():
    """Overrides are keyed by piece: under a remapped segment level the override stays with the region."""
    tree = bind_tree(array(), replace(FABRIC, map=SEG_SWAP, overrides={(1, 0): COLUMNS}))
    worker = seg_swap((1, 0))                                              # (0, 0)
    assert tree.subtree((worker,)).layout is COLUMNS
    assert tree.held_regions((worker,)) == (Box((6, 0), (6, 4)),)          # piece (1, 0)'s region
    assert tree.subtree(((1, 0),)).layout is HERD                          # worker (1, 0) holds piece (0, 0)


# -- coordinate systems ----------------------------------------------------------------------

def test_a_uniform_tree_concatenates_paths_into_flat_worker_coordinates():
    tree = bind_tree(array(), FABRIC)
    flat = tree.flatten()
    assert flat.grid.shape == (2, 2, 3, 2) and flat.grid.names == ("sx", "sy", "hx", "hy")
    flat_paths = []
    for path in tree.paths():
        flat_paths.append(path[0] + path[1])
    assert flat_paths == list(flat.grid.coords())                         # depth first, C order per level
    for pe in PES:
        seg, herd = tree.primary_owner(pe)
        assert flat.primary_owner(pe) == seg + herd


def test_linear_ids_are_mixed_radix_in_an_explicit_order():
    tree = bind_tree(array(), FABRIC)
    flat = tree.flatten()
    for seg, herd in herd_paths(tree):
        # C order (last coordinate fastest): the order of paths() and Grid.coords()
        c_id = linearize(seg, (2, 2)) * 6 + linearize(herd, (3, 2))
        assert c_id == flat.grid.linearize(seg + herd)
        # F order reproduces the design record's x-fast formulas
        segment_id = linearize(seg, (2, 2), "F")
        local_herd_id = linearize(herd, (3, 2), "F")
        assert segment_id == seg[0] + 2 * seg[1]
        assert local_herd_id == herd[0] + 3 * herd[1]
        assert 6 * segment_id + local_herd_id == linearize(seg + herd, (2, 2, 3, 2), (1, 0, 3, 2))
    assert linearize((1, 0), (2, 2)) != linearize((1, 0), (2, 2), "F")    # the order must be stated


def test_flat_piece_coordinates_are_not_per_level_piece_coordinates():
    tree = bind_tree(array(), FABRIC)
    flat = tree.flatten()
    assert flat.decomposition == Decomposition(Block(0, 6), Block(1, 4))   # cuts merged per axis
    assert flat.partition_of((9, 6)) == (4, 3)
    assert tree.view.partition_of((9, 6)) == (1, 1)
    assert tree.subtree(((1, 1),)).view.partition_of((3, 2)) == (1, 1)


def test_piece_and_worker_coordinates_differ_under_a_map():
    tree = bind_tree(array(), replace(FABRIC, map=SEG_SWAP))
    for b in product(range(2), range(2)):
        worker = seg_swap(b)
        assert tree.view.partition_at(worker) == b
        assert tree.held_regions((worker,)) == (Box((SX * b[0], SY * b[1]), (SX, SY)),)


def test_three_levels_segment_herd_pe():
    pe = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="pe")
    tree = bind_tree(array(), replace(FABRIC, inner=replace(HERD, inner=pe)))
    tree.validate()
    flat = tree.flatten()
    assert len(list(tree.paths())) == 96
    for x, y in PES:
        seg, herd, in_seg, in_herd = oracle(x, y)
        path = tree.primary_owner((x, y))
        assert path == (seg, herd, in_herd)
        assert flat.primary_owner((x, y)) == seg + herd + in_herd
        assert tree.local_index((x, y), (seg, herd)) == in_herd           # interior at depth 2
        assert tree.held_regions(path) == (Box((x, y), (1, 1)),)
    assert tree.subtree(((1, 1), (2, 1))).view.shape == (HX, HY)


def test_interior_regions_agree_with_leaves_on_random_trees():
    """Metamorphic, on random uniform trees: an interior worker's region holds every leaf below it."""
    checked = 0
    for seed in range(150):
        rng = random.Random(seed)
        outer = random_view(rng)
        if outer.stacked:
            continue
        d, m = random_inner(rng, outer)
        try:
            tree = bind_tree(outer.source, Layout(outer.decomposition, outer.mapping, inner=Layout(d, m)))
        except (ValueError, NotImplementedError):
            continue
        for worker in tree.view.grid.coords():
            regions = tree.held_regions((worker,))
            assert regions == outer.held_regions(worker)
            if not regions:
                continue
            (box,) = regions
            for i in box.indices():
                local = tree.local_index(i, (worker,))
                assert tree.global_index(local, (worker,)) == i
            sub = tree.subtree((worker,))
            for inner in sub.view.grid.coords():
                for leaf in tree.held_regions((worker, inner)):
                    assert box.contains_box(leaf)
        for i in all_indices(outer.shape):
            path = tree.primary_owner(i)
            assert tree.held_regions(path[:1])[0].contains(i)
        checked += 1
    assert checked > 20


# -- replication, empty workers and refusals -----------------------------------------------

def test_replicated_workers_share_one_piece_and_one_subtree():
    tree = bind_tree(Buf(8, 4), Layout(Decomposition(Block(0, 2)), Map(Grid((2, 2)), {0: 0}, replicate=[1]),
                                       inner=Layout(Decomposition(Block(1, 2)), Map(Grid(2), {0: 0}))))
    first, second = ((0, 0),), ((0, 1),)
    assert tree.subtree(first) is tree.subtree(second)
    assert tree.held_regions(first) == tree.held_regions(second) == (Box((0, 0), (4, 4)),)
    assert tree.local_index((3, 1), first) == tree.local_index((3, 1), second) == (3, 1)
    assert tree.holders((3, 1)) == (((0, 0), (0,)), ((0, 1), (0,)))


def test_a_worker_with_no_piece():
    tree = bind_tree(Buf(8), Layout(Decomposition(Block(0, 2)), OwnerMap(Grid(3), {0: "t0"}),   # worker 2 is idle
                                    inner=Layout(Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}))))
    empty = ((2,),)
    assert tree.held_regions(empty) == ()
    assert tree.local_shape(empty) == (0,)
    with pytest.raises(KeyError):
        tree.local_index(0, empty)
    with pytest.raises(ValueError, match="holds no piece"):
        tree.subtree(empty)
    with pytest.raises(ValueError, match="holds no piece"):
        tree.held_regions(((2,), (0,)))


def test_paths_that_name_no_worker_are_refused():
    tree = bind_tree(array(), FABRIC)
    with pytest.raises(ValueError, match="at least one worker"):
        tree.held_regions(())
    with pytest.raises(ValueError, match="below a leaf"):
        tree.held_regions(((0, 0), (0, 0), (0, 0)))
    with pytest.raises(ValueError, match="leaf"):
        tree.subtree(((0, 0), (0, 0)))
    with pytest.raises(IndexError):
        tree.held_regions(((2, 0),))                                    # outside the segment grid


def test_stacked_parents_with_children_stay_refused():
    with pytest.raises(NotImplementedError, match="several pieces"):
        bind_tree(Buf(8), Layout(*cyclic(8, 2), inner=Layout(*cyclic(1, 1))))


# -- representation of a reserved row (no legality is claimed) --------------------------------

def test_a_reserved_row_is_given_to_explicit_workers():
    """A 12x9 array whose row 0 is reserved: the reserved PEs belong to worker row (., 0), not to nobody."""
    reserved = Layout(Decomposition(Block(0, 1)), Map(Grid(1), {0: 0}), level="reserved")
    overrides = {}
    for i in range(2):
        overrides[(i, 0)] = reserved
        overrides[(i, 1)] = HERD
        overrides[(i, 2)] = HERD
    layout = Layout(Decomposition(Block(0, 2), UnevenBlock(1, sizes=(1, 4, 4))), Map(Grid((2, 3)), {0: 0, 1: 1}),
                    level="segment", overrides=overrides)
    tree = bind_tree(DataSource(None, (12, 9)), layout)
    tree.validate()
    assert tree.held_regions(((1, 0),)) == (Box((6, 0), (6, 1)),)
    assert tree.held_regions(((1, 2),)) == (Box((6, 5), (6, 4)),)
    assert tree.primary_owner((7, 6)) == ((1, 2), (0, 0))


# -- the example ----------------------------------------------------------------------------

def test_example_runs(capsys):
    spec = importlib.util.spec_from_file_location("hierarchy_example", ROOT / "examples" / "hierarchy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main()
    out = capsys.readouterr().out
    assert "segment piece (1, 0) -> worker (0, 0)" in out
    assert "global (9, 6)" in out
