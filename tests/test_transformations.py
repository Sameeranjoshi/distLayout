"""Changing one layout decision with the existing mechanisms (milestone 06).

There is no transformation API. A decision is changed with ``dataclasses.replace``
on a ``Layout``, ``Composed.replace`` on a composed map, ``compose`` for a
permutation, an inner level (or the flat ``refine``) for a refinement, and a new
``bind`` / ``bind_tree`` for the result. These tests state what each of those
keeps, what it changes, and that an incompatible combination is reported, not
repaired. Coverage already in other files is not repeated here:

* per-level map / cut / override on the 12x8 example: ``test_hierarchy.py``;
* ``Composed.replace`` endpoint checks and part identity: ``test_maps.py``;
* replace re-validation and endpoint names: ``test_layout_binding.py``;
* tree versus ``nest`` on random layouts: ``test_tree.py``.

Representation is independent; validity is not: a replaced decision must still
fit the others, and when it does not, construction or binding says so.
"""

from __future__ import annotations

import copy
import dataclasses
import importlib.util
import pickle
import random
from dataclasses import replace
from itertools import product
from pathlib import Path

import pytest

from combos import all_indices, random_view
from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap, TableMap, UnevenBlock,
                        bind, bind_tree, compose, cyclic, refine)
from distlayout.region import Domain

ROOT = Path(__file__).resolve().parents[1]

PES = list(product(range(12), range(8)))
SEG_CUT = Decomposition(Block(0, 2), Block(1, 2))
SEG_MAP = Map(Grid((2, 2)), {0: 0, 1: 1})
HERD = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), {0: 0, 1: 1}), level="herd")
COLUMNS = Layout(Decomposition(Block(0, 6)), Map(Grid(6), {0: 0}), level="herd")
FABRIC = Layout(SEG_CUT, SEG_MAP, level="segment", inner=HERD)

FLIP = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})          # (a, b) -> (1 - a, b), on pieces or on workers
TRANSPOSE = OwnerMap(Grid((2, 2)), {0: "t1", 1: "t0"})         # (a, b) -> (b, a): a map that is not the identity
COLLAPSE = OwnerMap(Grid((2, 2)), {0: "0", 1: "t1"})           # (a, b) -> (0, b): a remapping, not a permutation


def array():
    return DataSource(None, (12, 8))


def flip(c):
    return (1 - c[0], c[1])


def transpose(c):
    return (c[1], c[0])


def owners(tree):
    result = {}
    for pe in PES:
        result[pe] = tree.primary_owner(pe)
    return result


# -- replace keeps every other decision ------------------------------------------------------------

REPLACEMENTS = {
    "cut": Decomposition(Block(0, 2), UnevenBlock(1, sizes=(2, 6))),
    "map": FLIP,
    "level": "L2",
    "inner": COLUMNS,
    "overrides": {(1, 0): COLUMNS},
}


@pytest.mark.parametrize("field", list(REPLACEMENTS))
def test_replacing_one_field_keeps_every_other_field(field):
    original = replace(FABRIC, overrides={(0, 1): COLUMNS})
    changed = replace(original, **{field: REPLACEMENTS[field]})
    for other in ("cut", "map", "level", "inner", "pieces"):
        if other != field:
            assert getattr(changed, other) is getattr(original, other)
    if field != "overrides":
        # the container is copied at construction; the child layouts in it are the same objects
        assert changed.overrides == original.overrides
        assert changed.overrides is not original.overrides
        assert changed.overrides[(0, 1)] is COLUMNS
    bind_tree(array(), changed).validate()


def test_replacing_the_deepest_of_three_levels_with_nested_replace():
    pe_level = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="pe")
    three = replace(FABRIC, inner=replace(HERD, inner=pe_level))
    changed = replace(three, inner=replace(three.inner, inner=replace(three.inner.inner, map=TRANSPOSE)))
    assert changed.cut is three.cut and changed.map is three.map
    assert changed.inner.cut is three.inner.cut and changed.inner.map is three.inner.map
    assert changed.inner.inner.cut is three.inner.inner.cut
    before, after = bind_tree(array(), three), bind_tree(array(), changed)
    for pe in PES:
        segment, herd, leaf = before.primary_owner(pe)
        assert after.primary_owner(pe) == (segment, herd, transpose(leaf))
        assert after.held_regions((segment, herd)) == before.held_regions((segment, herd))


# -- replacing the map: pieces and regions stay, workers move -----------------------------------

def reversed_pieces(num_parts):
    """An OwnerMap on the piece grid that reverses every piece coordinate: a permutation."""
    exprs = {}
    for axis, n in enumerate(num_parts):
        exprs[axis] = f"{n - 1} - t{axis}"
    return OwnerMap(Grid(num_parts), exprs)


def test_a_piece_permutation_before_any_map_moves_workers_only():
    built = 0
    for seed in range(150):
        rng = random.Random(seed)
        view = random_view(rng, allow_refine=False)
        num_parts = view.decomposition.num_parts(view.shape)
        if not num_parts or isinstance(view.mapping, TableMap) and len(num_parts) > 1:
            continue
        permutation = reversed_pieces(num_parts)
        try:
            changed = bind(view.source, replace(view.layout, map=compose(permutation, view.mapping)))
        except (ValueError, NotImplementedError):
            continue
        changed.validate()
        assert changed.decomposition is view.decomposition
        for pid in view.partitions():
            assert changed.partition_region(pid) == view.partition_region(pid)
            mirrored = permutation.primary(pid)
            assert changed.mapping.pes_of(pid) == view.mapping.pes_of(mirrored)
        built += 1
    assert built > 50


def test_piece_and_worker_permutations_are_different_decisions():
    piece_first = bind(array(), Layout(SEG_CUT, compose(FLIP, TRANSPOSE)))      # piece -> FLIP -> TRANSPOSE -> worker
    worker_after = bind(array(), Layout(SEG_CUT, compose(TRANSPOSE, FLIP)))     # piece -> TRANSPOSE -> FLIP -> worker
    differ = 0
    for pid in piece_first.partitions():
        assert piece_first.mapping.primary(pid) == transpose(flip(pid))
        assert worker_after.mapping.primary(pid) == flip(transpose(pid))
        assert piece_first.partition_region(pid) == worker_after.partition_region(pid)
        if piece_first.mapping.primary(pid) != worker_after.mapping.primary(pid):
            differ += 1
    assert differ == 4
    # compose(P, M) is M o P and compose(M, Q) is Q o M: equal exactly when M o P = Q o M. With P = Q that is
    # when the permutation commutes with M: always for the identity, also for some other maps, not for FLIP.
    assert compose(FLIP, SEG_MAP).flat() == compose(SEG_MAP, FLIP).flat()
    both = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "1 - t1"})             # flips both axes; commutes with TRANSPOSE
    commuting_a = bind(array(), Layout(SEG_CUT, compose(both, TRANSPOSE)))
    commuting_b = bind(array(), Layout(SEG_CUT, compose(TRANSPOSE, both)))
    for pid in commuting_a.partitions():
        assert commuting_a.mapping.primary(pid) == commuting_b.mapping.primary(pid)


def test_a_permutation_is_bijective_and_a_remapping_need_not_be():
    pieces = Domain((2, 2))
    assert FLIP.on(pieces).is_bijective()
    assert compose(FLIP, TRANSPOSE).on(pieces).is_bijective()
    assert not COLLAPSE.on(pieces).is_bijective()
    collapsed = bind(array(), Layout(SEG_CUT, compose(COLLAPSE, SEG_MAP)))
    collapsed.validate()                                       # a valid layout: two pieces per worker, two idle
    assert collapsed.pieces_at((0, 0)) == ((0, 0), (1, 0))
    assert collapsed.pieces_at((1, 0)) == ()


def test_replacing_one_part_of_a_composed_map_inside_a_tree():
    chain = Layout(SEG_CUT, compose(FLIP, TRANSPOSE), level="segment", inner=HERD)
    changed = replace(chain, map=chain.map.replace(0, SEG_MAP))
    assert changed.map.parts[1] is chain.map.parts[1]
    assert changed.inner is chain.inner and changed.cut is chain.cut
    before, after = bind_tree(array(), chain), bind_tree(array(), changed)
    for pe in PES:
        piece = (pe[0] // 6, pe[1] // 4)
        herd = ((pe[0] % 6) // 2, (pe[1] % 4) // 2)
        assert before.primary_owner(pe) == (transpose(flip(piece)), herd)
        assert after.primary_owner(pe) == (transpose(piece), herd)


# -- overrides: remapping moves the worker, recutting moves the region -----------------------------

def test_an_override_keeps_its_region_under_a_remap_and_its_key_under_a_recut():
    line = DataSource(None, (12,))
    inner = Layout(Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}), level="inner")
    special = Layout(Decomposition(UnevenBlock(0, parts=3)), Map(Grid(3), {0: 0}), level="special")
    base = Layout(Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}), inner=inner, overrides={(1,): special})

    remapped = bind_tree(line, replace(base, map=OwnerMap(Grid(2), {0: "1 - t0"})))
    assert remapped.subtree(((0,),)).layout is special                   # piece (1,) now at worker (0,)
    assert remapped.held_regions(((0,),)) == bind_tree(line, base).held_regions(((1,),))

    recut = bind_tree(line, replace(base, cut=Decomposition(UnevenBlock(0, sizes=(4, 8)))))
    assert recut.children[(1,)].layout is special                        # same key, different region
    assert str(bind_tree(line, base).view.partition_region((1,))) == "[6:12)"
    assert str(recut.view.partition_region((1,))) == "[4:12)"
    regions = []
    for worker in range(3):
        regions.append(str(recut.held_regions(((1,), (worker,)))[0]))
    assert regions == ["[4:7)", "[7:10)", "[10:12)"]


# -- incompatible replacements are reported, never adjusted -----------------------------------------

NAMED = Map(Grid((2, 2)), {0: 0, 1: 1}).on(Domain((2, 2), "tiles"))
NAMED_LAYOUT = Layout(SEG_CUT, NAMED, pieces="tiles")
THREE_BY_TWO = Decomposition(Block(0, 3), Block(1, 2))


def herd_recut_keeping_the_map():
    return replace(FABRIC, inner=replace(HERD, cut=Decomposition(Block(0, 2), Block(1, 2))))


CATALOG = [
    # (what, build the replacement, how it is bound (None: refused while building), error, message)
    ("piece count against an unbound map", lambda: replace(FABRIC, cut=THREE_BY_TWO), bind_tree,
     ValueError, "3 parts but grid axis 0 has 2"),
    ("piece count against a bound map", lambda: replace(NAMED_LAYOUT, cut=THREE_BY_TWO), None,
     ValueError, "shapes differ"),
    ("source name against the pieces name", lambda: replace(NAMED_LAYOUT, map=NAMED.map.on(Domain((2, 2), "rows"))),
     None, ValueError, "R2"),
    ("pieces name against the source name", lambda: replace(NAMED_LAYOUT, pieces="rows"), None, ValueError, "R2"),
    ("a part that breaks the next endpoint", lambda: compose(FLIP, SEG_MAP).replace(0, OwnerMap(Grid(4), {0: "t0"})),
     None, ValueError, "between part 0 and part 1"),
    ("replication before the last part",
     lambda: compose(FLIP, SEG_MAP).replace(0, Map(Grid((2, 2, 2)), {0: 0, 1: 1}, replicate=[2])),
     None, NotImplementedError, "Only the last map may replicate"),
    ("a table of the wrong length", lambda: Layout(Decomposition(Block(0, 4)), compose(TableMap(Grid(4), [0, 1, 2]),
                                                                                    Map(Grid(4), {0: 0}))),
     lambda layout: bind(DataSource(None, (8,)), layout), ValueError, "3 entries for 4 pieces"),
    ("an override key that is no longer a piece",
     lambda: replace(FABRIC, cut=Decomposition(Block(0, 2)), map=Map(Grid(2), {0: 0}), overrides={(1, 1): HERD}),
     bind_tree, ValueError, "overrides name"),
    ("a child cut that no longer fits its piece",
     lambda: replace(FABRIC, cut=Decomposition(Block(0, 4), Block(1, 2)), map=Map(Grid((4, 2)), {0: 0, 1: 1}),
                     inner=replace(HERD, cut=Decomposition(Block(0, 2), Block(1, 2)),
                                   map=Map(Grid((2, 2)), {0: 0, 1: 1}))),
     bind_tree, ValueError, "cannot cut extent 3 evenly"),
    ("a herd recut that changes the count, keeping the herd map", herd_recut_keeping_the_map, bind_tree,
     ValueError, "2 parts but grid axis 0 has 3"),
    ("a parent map that stacks pieces under children", lambda: replace(FABRIC, map=OwnerMap(Grid(2), {0: "t1"})),
     bind_tree, NotImplementedError, "several pieces cannot have inner layouts"),
]


@pytest.mark.parametrize("what, build, binder, error, message", CATALOG, ids=[row[0] for row in CATALOG])
def test_an_incompatible_replacement_is_reported_and_the_original_still_binds(what, build, binder, error, message):
    saved = copy.deepcopy(FABRIC)
    if binder is None:
        with pytest.raises(error, match=message):
            build()
    else:
        built = build()
        with pytest.raises(error, match=message):
            binder(array(), built) if binder is bind_tree else binder(built)
    assert FABRIC == saved
    bind_tree(array(), FABRIC).validate()


def test_the_same_recut_with_the_same_piece_count_needs_no_other_change():
    recut = replace(FABRIC, inner=replace(HERD, cut=Decomposition(UnevenBlock(0, sizes=(1, 2, 3)), Block(1, 2))))
    assert recut.inner.map is HERD.map
    before, after = bind_tree(array(), FABRIC), bind_tree(array(), recut)
    widths = []
    for herd in range(3):
        box = after.held_regions(((0, 0), (herd, 0)))[0]
        widths.append(box.size[0])
    assert widths == [1, 2, 3]
    for segment in product(range(2), range(2)):
        assert after.held_regions((segment,)) == before.held_regions((segment,))


# -- refinement: an inner level (levels kept) or refine (flat) ----------------------------------------

def refinement_level(view, axis, k):
    """The inner level that ``refine(view, axis, k)`` flattens in: the same cut choice."""
    rule = None
    for r in view.decomposition.rules:
        if r.axis == axis:
            rule = r
    cut = UnevenBlock(axis, parts=k) if isinstance(rule, UnevenBlock) else Block(axis, k)
    return Layout(Decomposition(cut), Map(Grid(k), {0: 0}))


def test_a_refinement_level_and_flat_refine_agree_on_owners_holders_and_coordinates():
    built, replicated = 0, 0
    for seed in range(200):
        rng = random.Random(seed)
        view = random_view(rng)
        if view.stacked:
            continue                                   # condition: no worker holds several pieces
        axis = rng.randrange(len(view.shape))
        k = rng.randint(1, 3)
        try:
            flat = refine(view, axis, k)
            tree = bind_tree(view.source, replace(view.layout, inner=refinement_level(view, axis, k)))
        except (ValueError, NotImplementedError):
            continue
        for i in all_indices(view.shape):
            assert sum(tree.primary_owner(i), ()) == flat.primary_owner(i)
            holders = set()
            for path in tree.holders(i):
                holders.add(sum(path, ()))
            assert holders == set(flat.holders(i))
        for path in tree.paths():
            worker = sum(path, ())
            assert tree.held_regions(path) == flat.held_regions(worker)
            for box in tree.held_regions(path):
                for i in box.indices():
                    assert tree.local_index(i, path) == flat.local_index(i, worker)
        assert tree.flatten().grid == flat.grid
        built += 1
        if view.mapping.replicate:
            replicated += 1
    assert built > 40 and replicated > 3


def test_replacing_inner_adds_a_level_only_on_a_leaf():
    level = Layout(Decomposition(Block(0, 3)), Map(Grid(3), {0: 0}))
    on_leaf = bind_tree(array(), replace(replace(FABRIC, inner=None), inner=level))
    on_tree = bind_tree(array(), replace(replace(FABRIC, overrides={(1, 0): COLUMNS}), inner=level))
    for path in on_leaf.paths():
        assert len(path) == 2
    for path in on_tree.paths():
        assert len(path) == 2                                  # the default child is replaced, not deepened
    assert on_tree.children[(0, 0)].layout is level
    assert on_tree.children[(1, 0)].layout is COLUMNS           # the override is untouched


def test_a_stacked_parent_refines_flat_but_not_as_a_level():
    stacked = bind(DataSource(None, (8,)), *cyclic(8, 2))
    assert refine(stacked, 0, 1).grid == Grid((2, 1))
    with pytest.raises(NotImplementedError, match="several pieces"):
        bind_tree(stacked.source, replace(stacked.layout, inner=refinement_level(stacked, 0, 1)))


# -- the original is never changed --------------------------------------------------------------------

def test_rebinding_a_replacement_leaves_the_original_layout_and_its_views():
    saved = copy.deepcopy(FABRIC)
    old = bind_tree(array(), FABRIC)
    answers = owners(old)
    chain = Layout(SEG_CUT, compose(FLIP, SEG_MAP), level="segment", inner=HERD)
    replacements = [
        replace(FABRIC, map=FLIP),
        replace(FABRIC, inner=COLUMNS),
        replace(FABRIC, overrides={(1, 0): COLUMNS}),
        replace(FABRIC, inner=replace(HERD, cut=Decomposition(UnevenBlock(0, sizes=(1, 2, 3)), Block(1, 2)))),
        replace(chain, map=chain.map.replace(0, TRANSPOSE)),
    ]
    for layout in replacements:
        bind_tree(array(), layout).validate()
        assert FABRIC == saved
        assert old.layout is FABRIC
        assert owners(old) == answers


def test_overrides_are_copied_when_a_layout_is_built():
    given: dict = {(1, 0): COLUMNS}
    layout = replace(FABRIC, overrides=given)
    given[(0, 0)] = COLUMNS                                    # editing the caller's dict afterwards
    assert set(layout.overrides) == {(1, 0)}
    assert bind_tree(array(), layout).children[(0, 0)].layout is HERD

    duplicate = replace(layout)                                # a replace copy gets its own container
    duplicate.overrides[(0, 1)] = COLUMNS
    assert set(layout.overrides) == {(1, 0)}
    assert layout.overrides[(1, 0)] is COLUMNS                 # the child layouts are not copied


def test_overrides_stay_a_plain_dict_that_copies_pickles_and_converts():
    layout = replace(FABRIC, overrides={(1, 0): COLUMNS})
    assert type(layout.overrides) is dict
    assert copy.copy(layout) == layout
    assert copy.deepcopy(layout) == layout
    assert pickle.loads(pickle.dumps(layout)) == layout
    assert dataclasses.asdict(layout)["overrides"][(1, 0)]["level"] == "herd"
    assert layout == replace(FABRIC, overrides={(1, 0): COLUMNS})
    assert "overrides={(1, 0): Layout(" in repr(layout)


# -- the example ----------------------------------------------------------------------------------------

def test_example_runs(capsys):
    spec = importlib.util.spec_from_file_location("transformations_example", ROOT / "examples" / "transformations.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main()
    out = capsys.readouterr().out
    assert "piece -> FLIP -> TRANSPOSE -> worker" in out
    assert "refused at bind_tree" in out
