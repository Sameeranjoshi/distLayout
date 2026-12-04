"""Static checks for Phase 1. No hardware: numpy replay of the per-core body plus text checks on the emitted module."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
np = pytest.importorskip("numpy")    # optional: only the experiments use it
pytest.importorskip("air.api")
from phase1_kernel import SHAPE, herd_name, module_text, variants  # noqa: E402
from spatial_proto import placement_table, spatial_tree  # noqa: E402

DATA = spatial_tree()                       # data decomposition: fixed for every variant
A = np.arange(96, dtype=np.float32).reshape(SHAPE)


def replay(data_tree):
    """What the SPMD body computes, core by core, with the windows the data tree gives."""
    C = np.full(SHAPE, np.nan, np.float32)
    for (seg, h), v in placement_table(data_tree).items():
        for tx in range(2):
            for ty in range(2):
                x, y = v["herd_origin_abs"][0] + tx, v["herd_origin_abs"][1] + ty
                assert np.isnan(C[x, y]), "two cores wrote the same output element"
                C[x, y] = A[x, y] * 2 + 1
    return C


def herd_pins(text):
    return {m.group(1): (int(m.group(2)), int(m.group(3)))
            for m in re.finditer(r"air\.herd @(herd_s\d_h\d)[^\n]*?x_loc = (\d+) : i64, y_loc = (\d+) : i64", text)}


def strip_pins(text):
    return re.sub(r"x_loc = \d+ : i64, y_loc = \d+ : i64", "x_loc = _, y_loc = _", text)


@pytest.fixture(scope="module")
def modules():
    return {k: module_text(DATA, t) for k, t in variants().items()}


def test_logical_result_is_correct_and_complete():
    assert np.array_equal(replay(DATA), A * 2 + 1)          # every element written exactly once


@pytest.mark.parametrize("name", list(variants()))
def test_physical_pins_match_the_layout(modules, name):
    want = {herd_name(v["seg_rank"], v["herd_rank_local"]): v["herd_origin_abs"]
            for v in placement_table(variants()[name]).values()}
    assert herd_pins(modules[name]) == want
    assert len(set(want.values())) == 24                    # footprints are distinct and tile the array


def test_program_is_identical_up_to_placement(modules):
    """Same computation and data ownership: modules differ only in x_loc/y_loc."""
    base = strip_pins(modules["identity"])
    for k, m in modules.items():
        assert strip_pins(m) == base, k


def test_placement_actually_changes(modules):
    ident = herd_pins(modules["identity"])
    for k in ("segments swapped", "herds rotated", "both"):
        assert herd_pins(modules[k]) != ident, k


def test_data_and_spatial_layouts_use_the_same_primitives():
    """One function builds both trees from the same Block cuts; only the bound domain differs."""
    t = spatial_tree()
    assert t.view.decomposition == DATA.view.decomposition and t.layout.inner.cut == DATA.layout.inner.cut
