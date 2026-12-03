"""Basic checks for the three-mapping demo (a feasibility study: a few controlled cases, not exhaustive)."""

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from three_maps import COMPUTE, DATA, PLACE, SHAPE, pe_of, plan_join, report, run, views  # noqa: E402

A = [[i * 10 + j for j in range(SHAPE[1])] for i in range(SHAPE[0])]
WANT = [[2 * v + 1 for v in row] for row in A]
ALL = list(itertools.product(DATA, COMPUTE, PLACE))


def test_result_never_depends_on_the_mappings():
    for d, c, p in ALL:
        C, remote = run(A, d, c, p)
        assert C == WANT, (d, c, p)
        assert remote == 2 * report(d, c, p)["remote"]


def test_owner_computes_is_all_local_under_any_placement():
    for p in PLACE:
        r = report("blocks", "owner computes", p)
        assert (r["remote"], r["hops"]) == (0, 0)
        assert report("blocks, x flip", "owner computes", p)["remote"] == 0          # compute follows data


def test_placement_changes_distance_but_not_locality():
    base = report("blocks", "shifted by one", "identity")
    far = report("blocks", "shifted by one", "interleave")
    assert (base["local"], base["remote"]) == (far["local"], far["remote"]) == (0, 32)
    assert (base["hops"], far["hops"]) == (48, 64)                # worked by hand: rows of 6 vs 8 hops, 8 rows


def test_each_mapping_changes_only_its_own_view():
    key = lambda rows, f: [r[f] for r in rows]                    # noqa: E731
    base = report()["rows"]
    assert key(report(place="reverse x")["rows"], "owner") == key(base, "owner")
    assert key(report(place="reverse x")["rows"], "worker") == key(base, "worker")
    assert key(report(compute="row strips")["rows"], "owner") == key(base, "owner")
    assert key(report(data="blocks, x flip", compute="blocks")["rows"], "worker") == key(base, "worker")


def test_placement_is_one_worker_per_pe():
    for p in PLACE:
        assert len(pe_of(views(place=p)[2])) == 8


def test_existing_plan_gives_the_same_locality():
    for d, c in itertools.product(DATA, COMPUTE):
        r = report(d, c)
        assert plan_join(d, c) == (r["local"], r["remote"]), (d, c)
