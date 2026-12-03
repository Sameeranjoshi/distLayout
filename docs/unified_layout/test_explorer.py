"""The explorer page agrees with the Python library.

A headless browser (node + playwright, skipped if absent) computes, for 10 layouts, the page's segment and herd
origins, ranks and data regions, and the Python it shows. Python then executes that text with the real
``bind_tree`` and compares every number. Each teaching step's code is also run, and every ``# ->`` comment
in it must equal what the line returns.
"""

import itertools
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
from spatial_proto import placement_table  # noqa: E402

CFGS = [  # (physical, data, segment shape, herd shape, segment map, herd map)
    ((12, 8), (12, 8), (6, 4), (2, 2), "id", "id"),
    ((12, 8), (12, 8), (6, 4), (2, 2), "revx", "id"),
    ((12, 8), (12, 8), (6, 4), (2, 2), "id", "rotx"),
    ((12, 8), (12, 8), (6, 4), (2, 2), "revx", "rotx"),
    ((12, 8), (24, 16), (6, 4), (2, 2), "revxy", "revy"),
    ((16, 8), (16, 8), (8, 4), (2, 2), "revy", "rotx"),
    ((8, 8), (8, 8), (4, 4), (2, 2), "transpose", "transpose"),
    ((8, 8), (16, 24), (4, 4), (2, 2), "transpose", "revxy"),
    ((12, 8), (12, 8), (4, 4), (2, 4), "rotx", "id"),
    ((12, 8), (36, 8), (12, 8), (3, 2), "id", "rotx"),
]

SCRIPT = """
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({executablePath: process.env.CHROMIUM || undefined}); const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + process.argv[2]);
  const cfgs = JSON.parse(process.argv[3]);
  const out = await p.evaluate(cfgs => cfgs.map(c => {
    const cfg = {phys: c[0], data: c[1], seg: c[2], herd: c[3], segMap: c[4], herdMap: c[5]};
    const R = UL.compute(cfg); if (R.err) return {err: R.err};
    return {spec: UL.shortCode(R, true), herds: R.herds.map(h => ({seg: h.seg, herd: h.herd, segRank: h.segRank, herdRank: h.herdRank,
      gRank: h.gRank, segOrigin: h.segOrigin, origin: h.origin, data: h.data}))};
  }), cfgs);
  const steps = await p.evaluate(() => UL.STEPS.map(st => {
    const R = UL.compute(Object.assign({segMap: "id", herdMap: "id"}, st.cfg));
    return R.err ? {err: R.err} : {title: st.t, code: UL.shortCode(R, st.show.includes("data"))};
  }));
  console.log(JSON.stringify({out, steps, errs})); await b.close();
})();
"""


def _table(tree):
    """placement_table, also for a one-level tree (herds only: the page then shows one segment (0, 0))."""
    if tree.children:
        return placement_table(tree)
    g = tree.view.grid
    out = {}
    for r, h in enumerate(g.coords()):
        box = tree.view.held_region(h)
        out[((0, 0), h)] = dict(seg_origin=(0, 0), seg_rank=0, herd_rank_local=r, herd_rank_global=r,
                                herd_origin_abs=box.offset, herd_size=box.size)
    return out


def _have_playwright():
    return bool(shutil.which("node")) and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _have_playwright(), reason="needs node + playwright (set NODE_PATH)")
def test_page_agrees_with_python(tmp_path):
    script = tmp_path / "run.js"
    script.write_text(SCRIPT)
    r = subprocess.run(["node", str(script), str(HERE.parent / "explorer.html"), json.dumps(CFGS)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    res = json.loads(r.stdout)
    assert res["errs"] == []
    for cfg, got in zip(CFGS, res["out"]):
        assert "err" not in got, (cfg, got)
        ns = {}
        exec(got["spec"], ns)                                  # the text the page shows must run
        table, data = _table(ns["pes"]), _table(ns["data"])
        assert len(got["herds"]) == len(table)
        for h in got["herds"]:
            key = (tuple(h["seg"]), tuple(h["herd"]))
            t, d = table[key], data[key]
            assert tuple(h["segOrigin"]) == t["seg_origin"], (cfg, key)
            assert tuple(h["origin"]) == t["herd_origin_abs"], (cfg, key)
            assert (h["segRank"], h["herdRank"], h["gRank"]) == (t["seg_rank"], t["herd_rank_local"], t["herd_rank_global"]), (cfg, key)
            assert (tuple(h["data"]["o"]), tuple(h["data"]["s"])) == (d["herd_origin_abs"], d["herd_size"]), (cfg, key)
    for st in res["steps"]:
        assert "err" not in st, st
        ns = {}
        exec(st["code"], ns)                                   # every step's code runs
        for line in st["code"].splitlines():
            if "# -> " in line:
                expr, want = line.split("# -> ")
                assert repr(eval(expr, ns)) == want.split("   ")[0].strip(), (st["title"], line)


def test_artifacts_match_the_emitted_modules():
    """The embedded AIR excerpts carry the same herd pins as mlir/ (built by phase1_kernel.py)."""
    import re
    html = (HERE.parent / "explorer.html").read_text()
    pins = {k: tuple(map(int, re.search(r"x_loc = (\d+) : i64, y_loc = (\d+)", v).groups()))
            for k, v in json.loads(re.search(r"const ARTIFACTS = (\{.*?\}); /\*END", html, re.S).group(1)).items()}
    assert pins == {"id|id": (0, 0), "revx|id": (6, 0), "id|rotx": (4, 0), "revx|rotx": (10, 0)}
    both = (HERE / "mlir" / "phase1_both.mlir").read_text()
    assert re.search(r"air\.herd @herd_s0_h0[^\n]*x_loc = 10 : i64, y_loc = 0", both)


TM_SCRIPT = """
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({executablePath: process.env.CHROMIUM || undefined}); const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + process.argv[2] + '#maps');
  const out = await p.evaluate(() => {
    const r = [];
    for (const prog of ['elementwise', 'stencil']) for (const data in TM.DATA) for (const compute in TM.COMPUTE) for (const place in TM.PLACE) {
      const cfg = {prog, data, compute, place}, M = TM.model(cfg);
      r.push({cfg, stats: M.stats, code: TM.pyCode(cfg),
              owners: M.iters.map(t => ({ij: t.ij, w: t.w, o: TM.DATA[data](t.ij[0], t.ij[1])}))});
    }
    return r;
  });
  console.log(JSON.stringify({out, errs})); await b.close();
})();
"""


@pytest.mark.skipif(not _have_playwright(), reason="needs node + playwright (set NODE_PATH)")
def test_three_mappings_tab_agrees_with_python(tmp_path):
    """The 'Data · compute · placement' tab: its numbers equal stencil.report, and its Python text runs."""
    from stencil import report
    from three_maps import views
    script = tmp_path / "tm.js"
    script.write_text(TM_SCRIPT)
    r = subprocess.run(["node", str(script), str(HERE.parent / "explorer.html"), "[]"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    res = json.loads(r.stdout)
    assert res["errs"] == [] and len(res["out"]) == 72
    for got in res["out"]:
        c = got["cfg"]
        want = report(c["prog"], c["data"], c["compute"], c["place"])
        assert all(got["stats"][k] == want[k] for k in got["stats"]), (c, got["stats"])
        ns = {}
        exec(got["code"], ns)                                      # the Python the page shows runs
        assert ns["remote"] == want["remote"], c
        d, cv, p = views(c["data"], c["compute"], c["place"])
        for row in got["owners"]:
            ij = tuple(row["ij"])
            assert tuple(ns["data"].primary_owner(ij)) == tuple(d.primary_owner(ij)) == tuple(row["o"]), (c, ij)
            assert tuple(ns["compute"].primary_owner(ij)) == tuple(cv.primary_owner(ij)) == tuple(row["w"]), (c, ij)
        for pe in itertools.product(range(4), range(2)):
            assert tuple(ns["place"].primary_owner(pe)) == tuple(p.primary_owner(pe)), (c, pe)
