"""Lightweight checks for the stencil experiment: NumPy reference, plan agreement, a few invariants."""

import itertools
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
np = pytest.importorskip("numpy")    # optional: only the experiments use it
from stencil import OFFSETS, plan_report, reference, report, run  # noqa: E402
from three_maps import COMPUTE, DATA, PLACE, SHAPE, pe_of, report as elementwise_report, views  # noqa: E402

A = np.arange(SHAPE[0] * SHAPE[1], dtype=float).reshape(SHAPE) * 1.5 - 7


def test_every_mapping_gives_the_reference_result():
    for prog, d, c in itertools.product(OFFSETS, DATA, COMPUTE):
        assert np.array_equal(run(A, prog, d, c), reference(A, prog)), (prog, d, c)


def test_mappings_are_valid():
    for d, c, p in itertools.product(DATA, COMPUTE, PLACE):
        dv, cv, pv = views(d, c, p)
        for v in (dv, cv, pv):
            v.validate()                                          # every element / iteration / PE has one owner
        assert sorted(pe_of(pv)) == sorted(itertools.product(range(4), range(2)))   # one worker per PE


def test_existing_plan_gives_the_same_communication():
    for prog, d, c in itertools.product(OFFSETS, DATA, COMPUTE):
        r = report(prog, d, c)
        assert plan_report(prog, d, c) == (r["local"], r["remote"], r["unique_remote"]), (prog, d, c)


def test_elementwise_matches_the_earlier_experiment():
    for d, c, p in itertools.product(DATA, COMPUTE, PLACE):
        a, b = report("elementwise", d, c, p), elementwise_report(d, c, p)
        assert (a["local"], a["remote"], a["hops"]) == (b["local"], b["remote"], b["hops"]), (d, c, p)


def test_placement_changes_distance_only():
    for d, c in itertools.product(DATA, COMPUTE):
        logical = {tuple(report("stencil", d, c, p)[k] for k in ("local", "remote", "unique_remote", "pairs"))
                   for p in PLACE}
        assert len(logical) == 1, (d, c)
    assert report("stencil", place="identity")["hops"] == 40
    assert report("stencil", place="interleave")["hops"] == 56


def test_hand_counts():
    """Worked by hand: 2x2 owner-computes blocks read 2 halo cells per interior-facing cell; 136 in-domain reads."""
    r = report("stencil")
    assert (r["accesses"], r["remote"], r["unique_remote"]) == (136, 40, 40)
    r = report("stencil", "row strips")                           # each row reads its upper and lower row: 6*8 + 2*4
    assert (r["remote"], r["pairs"]) == (56, 14)
