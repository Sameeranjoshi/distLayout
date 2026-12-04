"""Embed pre-generated AIR excerpts into explorer_src/spatial_tab.js (needs air.api; run with the AIR build on PYTHONPATH).

Then run ``examples/gallery.py`` to rebuild ``docs/explorer.html``, which is generated and never edited directly.

For each Phase 1 placement variant it builds the real module with phase1_kernel.py and keeps the
first segment header and its first herd, which is where x_loc/y_loc appear.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from phase1_kernel import module_text  # noqa: E402
from spatial_proto import Grid, OwnerMap, spatial_tree  # noqa: E402

DATA = spatial_tree()
SEG = OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})
HERD = OwnerMap(Grid((3, 2)), {0: "(t0 + 1) mod 3", 1: "t1"})
KEYS = {"id|id": {}, "revx|id": dict(seg_map=SEG), "id|rotx": dict(herd_map=HERD), "revx|rotx": dict(seg_map=SEG, herd_map=HERD)}


def excerpt(text):
    lines = text.splitlines()
    seg = next(i for i, l in enumerate(lines) if "air.segment @seg_0_0" in l)
    start = next(i for i, l in enumerate(lines) if "air.herd @herd_s0_h0" in l)
    indent = len(lines[start]) - len(lines[start].lstrip())
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == "}" and len(lines[i]) - len(lines[i].lstrip()) == indent)
    out = [lines[seg].strip().split("  args")[0] + "  { ...", "  ..."] + [l[indent - 2:] for l in lines[start:end + 1]] + ["  ...  (5 more herds, then 3 more segments)"]
    out[2] = re.sub(r"(air\.herd @\S+).*?(attributes \{[^}]*\})", r"\1  tile (...) in (2, 2) ... \2", out[2])
    return "\n".join(out)


art = {k: excerpt(module_text(DATA, spatial_tree(**kw))) for k, kw in KEYS.items()}
page = HERE / "explorer_src" / "spatial_tab.js"
html = page.read_text()
html = re.sub(r"/\*ARTIFACTS\*/.*?/\*END\*/", lambda m: "/*ARTIFACTS*/ const ARTIFACTS = " + json.dumps(art, indent=1) + "; /*END*/", html, flags=re.S)
page.write_text(html)
print({k: v.splitlines()[2][-60:] for k, v in art.items()})
