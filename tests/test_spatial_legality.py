"""Spatial placement checks (milestone 05): exclusive, rectangular and occupied placements.

Every layout here is read as a placement: the bound domain is a 12x8 PE array,
the map's grid are logical workers (D30 H6). Each invalid spatial example is
also checked to be a valid generic layout, because the same objects are legal
data layouts. The oracle enumerates PEs with ``holders``; the library does not.
"""

import random
import subprocess
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap, PlacementProblem, TableMap,
                        UnevenBlock, bind, bind_tree, check_placement, compose, placement_problems)

ROOT = Path(__file__).resolve().parents[1]
ARRAY = DataSource(None, (12, 8))

SEG_CUT = Decomposition(Block(0, 2), Block(1, 2))           # four 6x4 pieces
HERD_CUT = Decomposition(Block(0, 3), Block(1, 2))          # six 2x2 pieces of a 6x4 segment
SEG_ID = Map(Grid((2, 2)), {0: 0, 1: 1})
HERD_ID = Map(Grid((3, 2)), {0: 0, 1: 1})
SEG_SWAP = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})
REPLICATED = Map(Grid((2, 2, 2)), {0: 0, 1: 1}, replicate=[2])        # two workers per piece
EXTENT_ONE = Map(Grid((2, 2, 1)), {0: 0, 1: 1}, replicate=[2])        # a replicated axis holding no copy
ROW_STACK = OwnerMap(Grid(2), {0: "t1"})                              # two pieces side by side: one box
DIAGONAL = OwnerMap(Grid(2), {0: "(t0 + t1) mod 2"})                  # two pieces corner to corner
IDLE = OwnerMap(Grid((3, 2)), {0: "t0", 1: "t1"})                     # workers (2, 0) and (2, 1) hold nothing
HERD_DIAGONAL = OwnerMap(Grid(3), {0: "(t0 + t1) mod 3"})
HERD_REPLICATED = Map(Grid((3, 2, 2)), {0: 0, 1: 1}, replicate=[2])

ALL_RULES = {"exclusive", "rectangular", "occupied"}


def flat(mapping, cut=SEG_CUT):
    return bind(ARRAY, Layout(cut, mapping, level="segment"))


def fabric(seg_map=SEG_ID, herd_map=HERD_ID, overrides=None):
    herds = Layout(HERD_CUT, herd_map, level="herd")
    if overrides is None:
        return bind_tree(ARRAY, Layout(SEG_CUT, seg_map, level="segment", inner=herds))
    every = {}
    for piece in [(0, 0), (0, 1), (1, 0), (1, 1)]:
        every[piece] = overrides.get(piece, herds)
    return bind_tree(ARRAY, Layout(SEG_CUT, seg_map, level="segment", overrides=every))


def found(problems):
    out = set()
    for p in problems:
        out.add((p.rule, p.path))
    return out


def every_option(**selected):
    options = {"require_exclusive": False, "require_rectangular": False, "require_occupied": False}
    options.update(selected)
    return options


# -- the independent oracle: enumerate every PE ---------------------------------------------------

def worker_paths(tree, prefix=()):
    """Every worker path at every level, idle workers included."""
    out = []
    for worker in tree.view.grid.coords():
        path = prefix + (worker,)
        out.append(path)
        if tree.children and tree.view.pieces_at(worker):
            out.extend(worker_paths(tree.subtree((worker,)), path))
    return out


def oracle(tree, shape=(12, 8)):
    """(some PE has two holder paths, non-box worker paths, empty worker paths), by enumeration."""
    held = {}
    for path in worker_paths(tree):
        held[path] = set()
    doubly_held = False
    for x in range(shape[0]):
        for y in range(shape[1]):
            holders = tree.holders((x, y))
            if len(holders) > 1:
                doubly_held = True
            for leaf in holders:
                for depth in range(1, len(leaf) + 1):
                    held[leaf[:depth]].add((x, y))
    not_a_box = set()
    empty = set()
    for path, elements in held.items():
        if not elements:
            empty.add(path)
            continue
        xs = []
        ys = []
        for x, y in elements:
            xs.append(x)
            ys.append(y)
        hull = (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
        if hull != len(elements):
            not_a_box.add(path)
    return doubly_held, not_a_box, empty


def as_tree(view):
    return bind_tree(ARRAY, view.layout)


# -- 1. exclusive rectangular placement ------------------------------------------------------------

def test_exclusive_rectangular_placements_have_no_problems():
    for layout in [flat(SEG_ID), flat(SEG_SWAP), fabric(), fabric(SEG_SWAP, OwnerMap(Grid((3, 2)), {0: "(t0 + 1) mod 3", 1: "t1"}))]:
        assert placement_problems(layout) == ()
        assert placement_problems(layout, require_occupied=True) == ()
        assert check_placement(layout) is None


# -- 2. exclusivity --------------------------------------------------------------------------------

def test_data_replication_is_a_valid_layout_but_not_an_exclusive_placement():
    view = flat(REPLICATED)
    view.validate()                                          # a legal data layout: every piece has two copies
    assert view.holders((0, 0)) == ((0, 0, 0), (0, 0, 1))
    (problem,) = placement_problems(view)
    assert (problem.rule, problem.path, problem.level) == ("exclusive", (), "segment")
    assert "piece (0, 0) is held by (0, 0, 0), (0, 0, 1)" in problem.detail
    assert "4 of 4 pieces" in problem.detail
    assert placement_problems(view, require_exclusive=False) == ()


def test_a_replicated_axis_of_extent_one_is_exclusive():
    view = flat(EXTENT_ONE)
    assert view.mapping.replicate == (2,)
    assert placement_problems(view) == ()


def test_exclusivity_is_judged_on_the_effective_holders_of_every_map_representation():
    one_cut = Decomposition(Block(0, 4))                          # tables take pieces of one cut
    cases = [
        (SEG_CUT, SEG_ID, True),
        (SEG_CUT, OwnerMap(Grid((2, 2, 2)), {0: "t0", 1: "t1"}, replicate=[2]), False),
        (SEG_CUT, REPLICATED.on((2, 2)), False),                  # bound
        (SEG_CUT, EXTENT_ONE.on((2, 2)), True),
        (SEG_CUT, compose(SEG_SWAP, SEG_ID), True),               # composed, no replication
        (SEG_CUT, compose(SEG_SWAP, REPLICATED), False),          # composed, the last part replicates
        (SEG_CUT, compose(SEG_SWAP, EXTENT_ONE), True),
        (SEG_CUT, compose(SEG_SWAP.on((2, 2)), REPLICATED), False),
        (one_cut, TableMap(Grid(4), [3, 2, 1, 0]), True),
        (one_cut, TableMap(Grid((4, 2)), [(0, 0), (1, 0), (2, 0), (3, 0)], replicate=[1]), False),
        (one_cut, TableMap(Grid((4, 1)), [(0, 0), (1, 0), (2, 0), (3, 0)], replicate=[1]), True),
    ]
    for cut, mapping, exclusive in cases:
        view = flat(mapping, cut)
        view.validate()
        copies = 1
        for g in mapping.replicate:
            copies *= mapping.grid.shape[g]
        assert (copies == 1) == exclusive, mapping                # the structural reading agrees ...
        doubly_held, _, _ = oracle(as_tree(view))
        assert doubly_held == (not exclusive), mapping            # ... with enumeration ...
        rules = found(placement_problems(view, **every_option(require_exclusive=True)))
        assert (rules == set()) == exclusive, mapping             # ... and with the check


# -- 3. rectangular footprints ---------------------------------------------------------------------

def test_rectangular_stacking_is_accepted():
    view = flat(ROW_STACK)
    assert view.stacked
    assert view.held_regions((0,)) == (view.partition_region((0, 0)), view.partition_region((1, 0)))
    assert placement_problems(view) == ()


def test_non_rectangular_stacking_is_rejected_only_when_rectangularity_is_required():
    view = flat(DIAGONAL)
    view.validate()
    assert found(placement_problems(view)) == {("rectangular", ((0,),)), ("rectangular", ((1,),))}
    first = placement_problems(view)[0]
    assert first.level == "segment"
    assert first.detail == "holds [0:6, 0:4) and [6:12, 4:8), which do not form one box"
    assert placement_problems(view, require_rectangular=False) == ()


def test_empty_footprints_are_not_rectangularity_problems():
    idle = flat(IDLE)
    assert idle.held_regions((2, 0)) == ()
    assert placement_problems(idle) == ()
    empty_piece = flat(Map(Grid((3, 2)), {0: 0, 1: 1}), Decomposition(UnevenBlock(0, sizes=(0, 6, 6)), Block(1, 2)))
    assert empty_piece.held_regions((0, 0))[0].volume == 0
    assert placement_problems(empty_piece) == ()
    stacked_with_empty = flat(OwnerMap(Grid((2, 2)), {0: "t0 floordiv 2", 1: "t1"}),
                              Decomposition(UnevenBlock(0, sizes=(6, 0, 6)), Block(1, 2)))
    assert len(stacked_with_empty.held_regions((0, 0))) == 2       # [0:6) and the empty [6:6): one box
    assert placement_problems(stacked_with_empty) == ()


# -- 4. occupancy ----------------------------------------------------------------------------------

def test_idle_workers_are_allowed_by_default_and_rejected_when_occupancy_is_required():
    view = flat(IDLE)
    view.validate()
    assert placement_problems(view) == ()
    problems = placement_problems(view, require_occupied=True)
    assert found(problems) == {("occupied", ((2, 0),)), ("occupied", ((2, 1),))}
    assert problems[0].detail == "holds no physical element"


def test_a_worker_holding_only_an_empty_piece_is_not_occupied():
    view = flat(Map(Grid((3, 2)), {0: 0, 1: 1}), Decomposition(UnevenBlock(0, sizes=(0, 6, 6)), Block(1, 2)))
    assert found(placement_problems(view, require_occupied=True)) == {("occupied", ((0, 0),)), ("occupied", ((0, 1),))}


# -- 5. independent selection ----------------------------------------------------------------------

def test_constraints_are_selected_independently():
    # replicated along axis 1, diagonal stacking along axis 0, and worker column x = 2 idle
    view = flat(OwnerMap(Grid((3, 2)), {0: "(t0 + t1) mod 2"}, replicate=[1]))
    view.validate()
    by_rule = {
        "require_exclusive": {"exclusive"},
        "require_rectangular": {"rectangular"},
        "require_occupied": {"occupied"},
    }
    for exclusive in (False, True):
        for rectangular in (False, True):
            for occupied in (False, True):
                options = {"require_exclusive": exclusive, "require_rectangular": rectangular,
                           "require_occupied": occupied}
                expected = set()
                for option, chosen in options.items():
                    if chosen:
                        expected |= by_rule[option]
                rules = set()
                for p in placement_problems(view, **options):
                    rules.add(p.rule)
                assert rules == expected, options


# -- 6. hierarchy ----------------------------------------------------------------------------------

def test_a_replicated_parent_is_one_problem_at_the_root():
    tree = fabric(seg_map=REPLICATED)
    tree.validate()
    assert tree.holders((0, 0)) == (((0, 0, 0), (0, 0)), ((0, 0, 1), (0, 0)))
    assert found(placement_problems(tree)) == {("exclusive", ())}
    assert placement_problems(tree)[0].level == "segment"


def test_a_replicated_child_level_is_a_problem_at_every_segment_node():
    tree = fabric(herd_map=HERD_REPLICATED)
    tree.validate()
    problems = placement_problems(tree)
    assert found(problems) == {("exclusive", ((0, 0),)), ("exclusive", ((0, 1),)),
                               ("exclusive", ((1, 0),)), ("exclusive", ((1, 1),))}
    for p in problems:
        assert p.level == "herd"


def test_a_problem_at_one_level_is_reported_at_that_node_only():
    tree = fabric(overrides={(1, 0): Layout(HERD_CUT, HERD_DIAGONAL, level="herd")})
    tree.validate()
    problems = placement_problems(tree)
    assert found(problems) == {("rectangular", ((1, 0), (0,))), ("rectangular", ((1, 0), (1,))),
                               ("rectangular", ((1, 0), (2,)))}
    assert problems[0].level == "herd"
    # boxes in root-global coordinates: herd pieces (0, 0) and (2, 1) of segment piece (1, 0)
    assert problems[0].detail == "holds [6:8, 0:2) and [10:12, 2:4), which do not form one box"


def test_a_shared_subtree_is_reported_once_under_its_primary_path():
    tree = fabric(seg_map=REPLICATED, herd_map=HERD_DIAGONAL)
    problems = placement_problems(tree, require_exclusive=False)
    _, not_a_box, _ = oracle(tree)
    assert ((0, 0, 1), (0,)) in not_a_box                     # the replica's herds are not boxes either ...
    reported = set()
    for p in problems:
        reported.add(p.path)
    assert ((0, 0, 0), (0,)) in reported                      # ... but the shared subtree is reported once,
    assert ((0, 0, 1), (0,)) not in reported                  # under the primary holder of its piece
    assert reported <= not_a_box


def test_interior_workers_are_checked_like_leaf_workers():
    idle_segments = bind_tree(ARRAY, Layout(SEG_CUT, IDLE, level="segment", inner=Layout(HERD_CUT, HERD_ID, level="herd")))
    assert found(placement_problems(idle_segments, require_occupied=True)) == {("occupied", ((2, 0),)),
                                                                               ("occupied", ((2, 1),))}
    idle_herds = fabric(herd_map=OwnerMap(Grid((4, 2)), {0: "t0", 1: "t1"}))
    assert len(placement_problems(idle_herds, require_occupied=True)) == 8          # (3, *) in four segments


def test_the_reserved_row_representation_is_an_exclusive_rectangular_placement():
    seg9 = Decomposition(Block(0, 2), UnevenBlock(1, sizes=(1, 4, 4)))
    reserved = Layout(Decomposition(Block(0, 1), Block(1, 1)), Map(Grid((1, 1)), {0: 0, 1: 1}), level="reserved")
    herds = Layout(HERD_CUT, HERD_ID, level="herd")
    overrides = {}
    for b0 in range(2):
        overrides[(b0, 0)] = reserved
        overrides[(b0, 1)] = herds
        overrides[(b0, 2)] = herds
    tree = bind_tree(DataSource(None, (12, 9)), Layout(seg9, Map(Grid((2, 3)), {0: 0, 1: 1}), level="segment",
                                                        overrides=overrides))
    assert placement_problems(tree, require_occupied=True) == ()


# -- 7. consistency with generic validity, flat views and bijectivity -------------------------------

INVALID_SPATIAL = [
    lambda: flat(REPLICATED),
    lambda: flat(DIAGONAL),
    lambda: flat(IDLE),
    lambda: fabric(seg_map=REPLICATED),
    lambda: fabric(herd_map=HERD_REPLICATED),
    lambda: fabric(herd_map=HERD_DIAGONAL),
    lambda: fabric(seg_map=IDLE),
]


def test_every_spatially_invalid_example_is_a_valid_generic_layout():
    for make in INVALID_SPATIAL:
        layout = make()
        layout.validate()
        assert placement_problems(layout, require_occupied=True) != ()


FLAT_MAPS = [SEG_ID, SEG_SWAP, REPLICATED, EXTENT_ONE, ROW_STACK, DIAGONAL, IDLE,
             compose(SEG_SWAP, REPLICATED), REPLICATED.on((2, 2))]


def test_a_flat_view_and_its_one_level_tree_agree():
    for mapping in FLAT_MAPS:
        view = flat(mapping)
        for occupied in (False, True):
            assert placement_problems(view, require_occupied=occupied) == \
                placement_problems(as_tree(view), require_occupied=occupied), mapping


def test_bijectivity_equals_exclusive_occupied_and_unstacked_without_replicated_axes():
    for mapping in [SEG_ID, SEG_SWAP, ROW_STACK, DIAGONAL, IDLE, compose(SEG_SWAP, SEG_ID)]:
        assert mapping.replicate == ()                        # the precondition of the equivalence
        view = flat(mapping)
        clean = placement_problems(view, **every_option(require_exclusive=True, require_occupied=True)) == ()
        assert mapping.on((2, 2)).is_bijective() == (clean and not view.stacked), mapping
    # not a definition of legality: rectangular stacking and idle workers pass, an extent-one axis differs
    assert not ROW_STACK.on((2, 2)).is_bijective() and placement_problems(flat(ROW_STACK)) == ()
    assert not IDLE.on((2, 2)).is_bijective() and placement_problems(flat(IDLE)) == ()
    assert not EXTENT_ONE.on((2, 2)).is_bijective() and placement_problems(flat(EXTENT_ONE), require_occupied=True) == ()


# -- 8. random trees against the oracle --------------------------------------------------------------

PARENT_MAPS = [SEG_ID, SEG_SWAP, REPLICATED, EXTENT_ONE, IDLE, compose(SEG_SWAP, REPLICATED),
               REPLICATED.on((2, 2)), compose(SEG_SWAP, SEG_ID)]
CHILD_MAPS = [SEG_ID, SEG_SWAP, REPLICATED, EXTENT_ONE, ROW_STACK, DIAGONAL, IDLE, compose(SEG_SWAP, REPLICATED)]
PARENT_CUTS = [SEG_CUT, Decomposition(UnevenBlock(0, sizes=(4, 8)), Block(1, 2))]   # 6x4 pieces, or 4x4 and 8x4
CHILD_CUT = Decomposition(Block(0, 2), Block(1, 2))                                 # fits every piece above


def random_tree(rng):
    children = Layout(CHILD_CUT, rng.choice(CHILD_MAPS), level="child")
    parent_cut = rng.choice(PARENT_CUTS)
    parent_map = rng.choice(PARENT_MAPS)
    if rng.random() < 0.5:
        return bind_tree(ARRAY, Layout(parent_cut, parent_map, level="parent", inner=children))
    overrides = {}
    for piece in [(0, 0), (0, 1), (1, 0), (1, 1)]:
        overrides[piece] = children
    overrides[rng.choice(list(overrides))] = Layout(CHILD_CUT, rng.choice(CHILD_MAPS), level="child")
    return bind_tree(ARRAY, Layout(parent_cut, parent_map, level="parent", overrides=overrides))


def test_random_trees_agree_with_the_enumeration_oracle():
    rng = random.Random(5)
    for _ in range(60):
        tree = random_tree(rng)
        tree.validate()
        doubly_held, not_a_box, empty = oracle(tree)
        exclusive_problems = placement_problems(tree, **every_option(require_exclusive=True))
        assert (exclusive_problems != ()) == doubly_held, tree.layout
        box_paths = set()
        for p in placement_problems(tree, **every_option(require_rectangular=True)):
            box_paths.add(p.path)
        empty_paths = set()
        for p in placement_problems(tree, **every_option(require_occupied=True)):
            empty_paths.add(p.path)
        assert (box_paths != set()) == (not_a_box != set()), tree.layout
        assert (empty_paths != set()) == (empty != set()), tree.layout
        if doubly_held:
            assert box_paths <= not_a_box and empty_paths <= empty      # a shared subtree: one representative path
        else:
            assert box_paths == not_a_box and empty_paths == empty, tree.layout


# -- 9. the record, the raising form, refusals ---------------------------------------------------------

def test_problem_records_are_frozen_and_printable():
    problem = PlacementProblem("occupied", ((2, 0),), "segment", "holds no physical element")
    with pytest.raises(FrozenInstanceError):
        problem.rule = "exclusive"
    assert str(problem) == "occupied at ((2, 0),) (level 'segment'): holds no physical element"


def test_check_placement_raises_with_every_problem_and_takes_the_same_options():
    view = flat(OwnerMap(Grid((3, 2)), {0: "(t0 + t1) mod 2"}, replicate=[1]))
    with pytest.raises(ValueError) as error:
        check_placement(view, require_occupied=True)
    message = str(error.value)
    assert message.startswith(f"{len(placement_problems(view, require_occupied=True))} placement problems:")
    for rule in ALL_RULES:
        assert rule in message
    assert check_placement(view, require_exclusive=False, require_rectangular=False) is None


def test_placement_problems_refuses_an_unbound_layout():
    with pytest.raises(TypeError, match="bind it first"):
        placement_problems(Layout(SEG_CUT, SEG_ID))


def test_example_runs():
    out = subprocess.run([sys.executable, str(ROOT / "examples" / "spatial_legality.py")],
                         capture_output=True, text=True, check=True).stdout
    assert "exclusive at ()" in out
    assert "rectangular at ((0,),)" in out
    assert "no problems" in out
