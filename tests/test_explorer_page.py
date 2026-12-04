"""docs/explorer.html is generated: regenerating it must keep every tab and preset.

No browser or MLIR-AIR needed. The embedded MLIR depends on the AIR build, so it is compared only
for presence; everything else must match the committed page exactly.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from distlayout import DistributedView, TreeView

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "docs" / "explorer.html"


def _gallery():
    spec = importlib.util.spec_from_file_location("gallery", ROOT / "examples" / "gallery.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _split(text):
    """(every line but the preset data, the presets without their MLIR)."""
    lines = text.split("\n")
    (i,) = [k for k, line in enumerate(lines) if line.startswith("const PRESETS=")]
    data = lines[i][len("const PRESETS="):]
    presets, end = json.JSONDecoder().raw_decode(data)       # the rest of the line is the colour list
    for p in presets:
        p.pop("mlir", None)
    return lines[:i] + [data[end:]] + lines[i + 1:], presets


@pytest.fixture(scope="module")
def regenerated(tmp_path_factory):
    out = tmp_path_factory.mktemp("explorer") / "explorer.html"
    with pytest.MonkeyPatch.context() as mp:          # preset validation has its own tests and takes ~30 s
        mp.setattr(DistributedView, "validate", lambda self: None)
        mp.setattr(TreeView, "validate", lambda self: None)
        _gallery().main(out)
    return out.read_text()


def test_regeneration_matches_the_committed_page(regenerated):
    """Fails if the page was edited by hand, or a source changed without regenerating it."""
    page, presets = _split(regenerated)
    committed_page, committed_presets = _split(COMMITTED.read_text())
    assert page == committed_page
    assert presets == committed_presets


@pytest.mark.parametrize("marker", ['data-v="data"', 'data-v="spatial"', 'data-v="maps"', 'id="view-data"',
                                    'id="view-spatial"', 'id="view-maps"', 'id="presets"', 'id="sp-segMap"',
                                    'id="sp-herdMap"', 'id="tm-data"', 'id="tm-compute"', 'id="tm-place"',
                                    'value="stencil"', "window.distlayout=", "window.UL=", "window.TM=",
                                    "const ARTIFACTS ="])
def test_regenerated_page_has_every_tab_and_control(regenerated, marker):
    assert marker in regenerated


def test_committed_page_carries_real_mlir():
    assert "air.herd" in COMMITTED.read_text().split("const PRESETS=")[1].split("\n")[0]
