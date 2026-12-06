"""``viz.visualize``: any bound layout drawn from facts the library resolves (milestone 09).

The principal check is generality: layouts defined here, with a cut rule and a
map the explorer has never seen, are drawn without registering them anywhere.
Every rendered fact is compared with an independent library query (the oracle):
owners and holders of displayed elements, what each worker card holds, plan
entries, problems and diagnostics. The browser checks skip without node,
playwright or a browser, and say which is missing.
"""

import json
import math
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))

import browser  # noqa: E402
from combos import Buf, random_view  # noqa: E402
from distlayout import (AxisRule, Block, Box, DataSource, Decomposition, Domain, Grid, Layout, Map, OwnerMap, Replicate,  # noqa: E402
                        MaterializationPlan, TableMap, TreeView, UnevenBlock, access_plans, bind, bind_tree, compose, output_plans,
                        placement_problems)
from distlayout.mapping import IndexMap  # noqa: E402
from distlayout.viz import _MARKERS, _PAGE, PE_COLORS, visualize  # noqa: E402
from distlayout.viz_facts import FORMAT, LARGE, TREE_LARGE  # noqa: E402

import hierarchy  # noqa: E402


# -- layouts the explorer has never seen ------------------------------------------

class Thirds(AxisRule):
    """An irregular cut: the first part is a third of the axis, the rest is split in two."""

    def __init__(self, axis):
        self.axis = axis

    def num_parts(self, extent):
        return 3

    def bounds(self, part, extent):
        first = extent // 3
        cuts = [0, first, first + (extent - first) // 2, extent]
        return cuts[part], cuts[part + 1]


class SnakeMap(IndexMap):
    """Pieces walk the grid row by row, reversing direction on odd rows (a map the page cannot know)."""

    def __init__(self, grid, width, replicate=()):
        self.grid, self.width, self.replicate = grid, width, tuple(replicate)

    def check(self, num_parts):
        if math.prod(num_parts) > self.grid.shape[0] * self.grid.shape[1]:
            raise ValueError("more pieces than workers")

    def primary(self, pid):
        k = pid[0] * self.width + pid[1]
        row, col = divmod(k, self.grid.shape[1])
        if row % 2:
            col = self.grid.shape[1] - 1 - col
        point = [row, col]
        for g in range(2, self.grid.rank):
            point.append(0)
        return tuple(point)


def custom_view():
    return bind(Buf(9, 6), Decomposition(Thirds(0), Block(1, 2)), SnakeMap(Grid((3, 2)), 2))


def custom_replicated_view():
    return bind(Buf(9, 6), Decomposition(Thirds(0), Block(1, 2)), SnakeMap(Grid((3, 2, 2)), 2, replicate=[2]))


def custom_tree():
    inner = Layout(Decomposition(Thirds(0)), OwnerMap(Grid(3), {0: "2 - t0"}), level="inner")
    outer = Layout(Decomposition(Block(0, 2), Block(1, 2)), OwnerMap(Grid((2, 2)), {0: "t1", 1: "t0"}),
                   level="outer", inner=inner)
    return bind_tree(DataSource(None, (12, 8)), outer)


def flat_cases():
    """Varied flat views: custom, replicated, composed, uneven, owner tables, a 3-D worker grid."""
    out = {
        "custom": custom_view(),
        "custom_replicated": custom_replicated_view(),
        "replicated": bind(Buf(8, 4), Decomposition(Block(0, 4)), Map(Grid((4, 2)), {0: 0}, replicate=[1])),
        "whole": bind(Buf(10), Decomposition(), Replicate(Grid(3))),
        "composed": bind(Buf(8, 8), Decomposition(Block(0, 4), Block(1, 2)),
                         compose(Map(Grid((4, 2)), {0: 0, 1: 1}), OwnerMap(Grid((4, 2)), {0: "3 - t0", 1: "t1"}))),
        "uneven": bind(Buf(11, 5), Decomposition(UnevenBlock(0, parts=3), UnevenBlock(1, sizes=(1, 4))),
                       Map(Grid((3, 2)), {0: 0, 1: 1})),
        "table": bind(Buf(12), Decomposition(Block(0, 6)), TableMap(Grid(3), [2, 0, 1, 1, 0, 2])),
        "grid3d": bind(Buf(8, 6), Decomposition(Block(0, 2), Block(1, 3)),
                       Map(Grid((2, 3, 2)), {0: 0, 1: 1}, replicate=[2])),
        "one_d": bind(Buf(70), Decomposition(UnevenBlock(0, parts=5)), Map(Grid(5), {0: 0})),
    }
    rng = random.Random(909)
    for k in range(6):
        out[f"random{k}"] = random_view(rng)
    return out


# -- oracles: the library's own answers ---------------------------------------------

def doc_of(page):
    m = re.search(r"\nconst DOC=(.*);\n", page)
    return json.loads(m.group(1))


def name(coord):
    return "(" + ",".join(str(c) for c in coord) + ")"


def path_name(path):
    return "/".join(name(c) for c in path)


def rstr(box):
    return "[" + ", ".join(f"{o}:{o + s}" for o, s in zip(box.offset, box.size)) + ")"


def flat_oracle_pieces(view):
    out = []
    for pid in view.partitions():
        primary, holders = view.mapping.pes_of(pid)
        region = view.partition_region(pid)
        out.append({"id": list(pid), "region": {"lo": list(region.offset), "hi": list(region.stop)},
                    "primary": list(primary), "holders": [list(h) for h in holders], "child": None})
    return out


def displayed(shape, raster):
    """The elements the page shows, from the raster geometry (one per cell)."""
    out = []
    for r in range(raster["rows"]):
        for c in range(raster["cols"]):
            if len(shape) == 1:
                k = r * raster["sr"] * raster["wrap"] + c * raster["sc"]
                if k < shape[0]:
                    out.append((k,))
            else:
                out.append((r * raster["sr"], c * raster["sc"]))
    return out


# -- the document ---------------------------------------------------------------------

def test_one_view_is_layer_view_with_every_piece_owner_and_holder():
    for key, view in flat_cases().items():
        doc = doc_of(visualize(view))
        assert doc["format"] == FORMAT
        [layer] = doc["layers"]
        assert layer["id"] == "view" and layer["kind"] == "flat" and layer["shape"] == list(view.shape), key
        assert layer["root"]["pieces"] == flat_oracle_pieces(view), key
        assert layer["root"]["grid"] == list(view.grid.shape)
        cells = layer["raster"]["cells"]
        ids = [p["id"] for p in layer["root"]["pieces"]]
        for index, cell in zip(displayed(view.shape, layer["raster"]), [c for c in cells if c >= 0]):
            assert ids[cell] == list(view.partition_of(index)), (key, index)


def test_a_tree_layer_has_global_regions_paths_and_leaf_owners():
    for tree in [bind_tree(hierarchy.ARRAY, hierarchy.FABRIC), bind_tree(hierarchy.ARRAY, hierarchy.ONE_OVERRIDE),
                 custom_tree()]:
        layer = doc_of(visualize(tree))["layers"][0]
        assert layer["kind"] == "tree"
        assert layer["paths"] == [[list(w) for w in p] for p in tree.paths()]
        leaves = []

        def walk(node, prefix):
            for p in node["pieces"]:
                if p["child"] is None:
                    leaves.append((p, [prefix + [h] for h in p["holders"]]))
                else:
                    walk(p["child"], prefix + [p["primary"]])
        walk(layer["root"], [])
        for path in tree.paths():                     # every worker path holds exactly its leaf pieces
            want = sorted(rstr(b) for b in tree.held_regions(path))
            got = []
            for p, holder_paths in leaves:
                if [list(w) for w in path] in holder_paths:
                    r = p["region"]
                    got.append("[" + ", ".join(f"{a}:{b}" for a, b in zip(r["lo"], r["hi"])) + ")")
            assert sorted(got) == want, path
        for index, cell in zip(displayed(tree.view.shape, layer["raster"]), layer["raster"]["cells"]):
            p, holder_paths = leaves[cell]
            assert holder_paths[0] == [list(w) for w in tree.primary_owner(index)]
            assert all(a <= i < b for i, a, b in zip(index, p["region"]["lo"], p["region"]["hi"]))


def test_the_page_is_the_template_plus_one_data_line():
    page = visualize({"a": custom_view(), "b": custom_tree()}, title="T")
    line = re.search(r"\nconst DOC=.*;\n", page).group(0)
    empty = _MARKERS.sub(lambda m: {"TITLE": "T", "PRESETS": "[]", "COLORS": json.dumps(PE_COLORS),
                                    "DOC": "null"}[m.group(1)], _PAGE)
    assert page.replace(line, "\nconst DOC=null;\n") == empty
    assert "Thirds" not in empty and "SnakeMap" not in empty
    assert not re.search(r"<(script|link)[^>]+(src|href)=", page)


def test_filename_writes_the_returned_page(tmp_path):
    out = tmp_path / "layout.html"
    page = visualize(custom_view(), filename=str(out))
    assert out.read_text(encoding="utf-8") == page


def test_text_is_runnable_only_where_the_generator_is_exact():
    cases = flat_cases()
    flagged = 0
    for key, view in cases.items():
        text = doc_of(visualize(view))["layers"][0]["text"]
        if key != "custom" and key != "custom_replicated":
            assert text["repr"] == repr(view)
        if not text["python_runnable"]:
            assert text["python"] is None
            continue
        flagged += 1
        env = {}
        exec(text["python"], env)
        assert env["view"].to_attr() == view.to_attr(), key
        for pid in view.partitions():
            assert env["view"].mapping.pes_of(pid) == view.mapping.pes_of(pid)
    assert flagged >= 4
    assert not doc_of(visualize(custom_view()))["layers"][0]["text"]["python_runnable"]
    assert not doc_of(visualize(custom_tree()))["layers"][0]["text"]["python_runnable"]


# -- relations ------------------------------------------------------------------------

SHAPE = (8, 4)
OFFSETS = [(0, 0), (-1, 0), (1, 0), (0, 1)]


def role_views():
    a = DataSource(None, SHAPE)
    data = bind(a, Decomposition(Block(0, 4), Block(1, 2)), Map(Grid((4, 2)), {0: 0, 1: 1}))
    compute = bind(a, Decomposition(Block(0, 8)), OwnerMap(Grid((4, 2)), {0: "t0 floordiv 2", 1: "t0 mod 2"}))
    output = bind(a, Decomposition(Block(0, 4), Block(1, 2)), OwnerMap(Grid((4, 2)), {0: "(t0 + 1) mod 4", 1: "t1"}))
    return data, compute, output


def relations_doc():
    data, compute, output = role_views()
    reads = access_plans(data, compute, OFFSETS)
    writes = output_plans(output, compute)
    rels = [{"id": "reads", "plans": reads, "at": "compute", "source": "data", "offsets": OFFSETS},
            {"id": "writes", "plans": writes, "at": "output", "source": "compute", "label": "materialize B"}]
    views = {"data": data, "compute": compute, "output": output}
    return views, reads, writes, visualize(views, relations=rels)


def copies_view():
    """Row blocks held by both workers of a grid row: selecting the replica must light its copy."""
    return bind(DataSource(None, SHAPE), Decomposition(Block(0, 4)), Map(Grid((4, 2)), {0: 0}, replicate=[1]))


def test_relations_keep_every_plan_entry_src_local_and_clipped_none():
    views, reads, writes, page = relations_doc()
    doc = doc_of(page)
    [group] = doc["worker_groups"]
    assert group["layers"] == ["data", "compute", "output"]
    r, w = doc["relations"]
    assert (r["kind"], r["at"], r["source"], r["offsets"]) == ("read", "compute", "data", [list(o) for o in OFFSETS])
    assert (w["kind"], w["at"], w["source"], w["label"], w["offsets"]) == ("output", "output", "compute",
                                                                          "materialize B", None)
    want = []
    for worker, per_box in reads.items():
        for k, per_offset in enumerate(per_box):
            for m, plan in enumerate(per_offset):
                want.append((list(worker), [k, m], plan))
    assert len(r["plans"]) == len(want)
    nones = 0
    for entry, (worker, index, plan) in zip(r["plans"], want):
        assert entry["worker"] == worker and entry["index"] == index
        if plan is None:
            nones += 1
            assert entry["request"] is None and entry["transfers"] == []
            continue
        assert entry["request"] == {"lo": list(plan.request.offset), "hi": list(plan.request.stop)}
        assert len(entry["transfers"]) == len(plan.transfers)
        for t, tr in zip(entry["transfers"], plan.transfers):
            assert t["local"] == tr.local and t["src"] == (None if tr.src_pe is None else list(tr.src_pe))
            assert t["dst_offset"] == list(tr.dst_offset)
            assert t["region"] == {"lo": list(tr.region.offset), "hi": list(tr.region.stop)}
    assert nones == 2               # rows 0 and 7 shifted off the domain
    count = 0
    for owner, plans in writes.items():
        for k, plan in enumerate(plans):
            entry = w["plans"][count]
            assert entry["worker"] == list(owner) and entry["index"] == [k]
            assert [t["src"] for t in entry["transfers"]] == [None if t.src_pe is None else list(t.src_pe)
                                                               for t in plan.transfers]
            count += 1
    assert count == len(w["plans"])


def test_supplied_ids_endpoints_and_metadata_are_validated():
    data, compute, output = role_views()
    reads = access_plans(data, compute)
    views = {"data": data, "compute": compute}
    good = {"id": "r", "plans": reads, "at": "compute", "source": "data"}
    bad = [
        ({**good, "colour": "red"}, ValueError, "unknown keys"),
        ({**good, "at": "nope"}, ValueError, "not a layer id"),
        ({**good, "id": "data"}, ValueError, "already used"),
        ({**good, "id": ""}, ValueError, "non-empty string"),
        ({**good, "label": 3}, ValueError, "'label' must be a string"),
        ({**good, "offsets": [(0, 0), (1, 0)]}, ValueError, "2 offsets given"),
        ({**good, "offsets": [(0,)]}, ValueError, "is not 2 integers"),
        ({k: v for k, v in good.items() if k != "source"}, ValueError, "'source' is required"),
        ({**good, "plans": {(0, 0): (reads[(1, 0)][0],)}}, ValueError, "listed under worker"),
        ({**good, "plans": [1]}, TypeError, "must be the dict"),
        ({**good, "plans": {(0, 0): ((MaterializationPlan((0, 0), Box((0,), (1,)), ()),),)}}, ValueError, "has rank 1"),
        ("reads", TypeError, "give a dict"),
    ]
    for rel, error, text in bad:
        with pytest.raises(error, match=re.escape(text)):
            visualize(views, relations=[rel])
    with pytest.raises(ValueError, match="duplicate|already used"):
        visualize(views, relations=[good, good])
    tree_views = {"data": data, "tree": custom_tree()}
    with pytest.raises(ValueError, match="is a tree"):
        visualize(tree_views, relations=[{**good, "at": "tree"}])
    other = bind(Buf(8, 4), Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}))
    with pytest.raises(ValueError, match="worker domains"):
        visualize({"data": data, "other": other}, relations=[{**good, "at": "other"}])
    for kwargs, error, text in [
        ({"labels": {"nope": "x"}}, ValueError, "not a layer id"),
        ({"labels": {"data": 3}}, ValueError, "must be a string"),
        ({"problems": {"nope": ()}}, ValueError, "not a layer id"),
        ({"problems": {"data": ["x"]}}, TypeError, "PlacementProblem"),
        ({"diagnostics": [("nope", "x")]}, ValueError, "not a layer id"),
        ({"diagnostics": [(1, 2, 3)]}, ValueError, "diagnostic tuple"),
        ({"diagnostics": [3]}, TypeError, "exception or a string"),
        ({"title": 3}, TypeError, "title"),
    ]:
        with pytest.raises(error, match=re.escape(text)):
            visualize(views, **kwargs)
    for wrong, error in [({"": data}, ValueError), ({1: data}, ValueError), ({"x": 3}, TypeError), ({}, ValueError),
                         (3, TypeError)]:
        with pytest.raises(error):
            visualize(wrong)


# -- diagnostics, limits, linking ----------------------------------------------------------

def test_renderer_limits_are_diagnostics_and_library_refusals_are_kept_apart():
    cube = bind(Buf(4, 4, 4), Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}))
    rep_tree = bind_tree(DataSource(None, (8, 8)),
                         Layout(Decomposition(Block(0, 2)), Map(Grid((2, 2)), {0: 0}, replicate=[1]),
                                inner=Layout(Decomposition(Block(1, 2)), Map(Grid(2), {0: 0}))))
    data, compute, _ = role_views()
    try:
        access_plans(data, bind(DataSource(None, SHAPE), Decomposition(Block(0, 4)),
                                Map(Grid((4, 2)), {0: 0}, replicate=[1])))
    except NotImplementedError as error:
        refused = error
    doc = doc_of(visualize({"cube": cube, "rep_tree": rep_tree, "data": data}, diagnostics=[("data", refused)]))
    assert [layer["id"] for layer in doc["layers"]] == ["data"]
    by_layer = {d["layer"]: d for d in doc["diagnostics"]}
    assert by_layer["data"] == {"layer": "data", "origin": "caller", "type": "NotImplementedError",
                                "text": str(refused)}
    assert by_layer["cube"]["origin"] == "renderer" and "rank 3" in by_layer["cube"]["text"]
    assert by_layer["rep_tree"]["origin"] == "renderer" and "replicated subtrees" in by_layer["rep_tree"]["text"]


def test_linking_tells_unsupported_trees_from_incompatible_domains():
    data, compute, output = role_views()
    other = bind(Buf(8, 4), Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}))
    named = bind(Buf(8, 4), Decomposition(Block(0, 4), Block(1, 2)), Map(Grid((4, 2)), {0: 0, 1: 1}).on((4, 2), Domain((4, 2), "W")))
    doc = doc_of(visualize({"data": data, "tree": custom_tree(), "other": other, "named": named,
                            "compute": compute}))
    assert doc["worker_groups"] == [{"id": "workers0", "domain": "Domain((4, 2))", "layers": ["data", "compute"]}]
    texts = {d["layer"]: d for d in doc["diagnostics"]}
    assert texts["tree"]["origin"] == "renderer" and "not an incompatibility" in texts["tree"]["text"]
    for key in ("other", "named"):
        assert texts[key]["origin"] == "library" and "shared_workers" in texts[key]["text"], key


def test_problems_are_kept_with_their_fields_and_text():
    tree = bind_tree(hierarchy.ARRAY, hierarchy.FABRIC)
    crowded = bind(Buf(8), Decomposition(Block(0, 4)), OwnerMap(Grid(4), {0: "t0 floordiv 2"}))
    found = placement_problems(crowded, require_occupied=True)
    assert found
    doc = doc_of(visualize({"tree": tree, "crowded": crowded}, problems={"crowded": found, "tree": ()}))
    assert [p["text"] for p in doc["problems"]] == [str(p) for p in found]
    assert doc["problems"][0]["rule"] == found[0].rule and doc["problems"][0]["level"] == found[0].level


def test_embedded_text_cannot_end_the_script():
    hostile = "</script><script>window.__owned=1</script><img src=x onerror=\"window.__owned=2\">& "
    page = visualize({"data": custom_view()}, labels={"data": hostile}, title=hostile,
                     diagnostics=[hostile, ("data", ValueError(hostile))])
    assert page.count("<script>") == 1 and page.count("</script>") == 1
    assert "<img" not in page
    line = re.search(r"\nconst DOC=(.*);\n", page).group(1)
    assert not re.search(r"[<>&\u2028\u2029]", line)
    doc = doc_of(page)
    assert doc["layers"][0]["label"] == hostile and doc["diagnostics"][0]["text"] == hostile


# -- large layouts: presentation only ---------------------------------------------------

def test_sampling_and_collapsing_change_the_picture_not_the_facts():
    big = bind(Buf(1000, 1000), Decomposition(Block(0, 8), Block(1, 8)), Map(Grid((8, 8)), {0: 0, 1: 1}))
    layer = doc_of(visualize(big))["layers"][0]
    r = layer["raster"]
    assert (r["rows"], r["cols"], r["sr"], r["sc"]) == (48, 63, 21, 16) and not layer["collapsed"]
    assert layer["root"]["pieces"] == flat_oracle_pieces(big)
    many = bind(Buf(LARGE + 4), Decomposition(Block(0, LARGE + 4)), Map(Grid(LARGE + 4), {0: 0}))
    layer = doc_of(visualize(many))["layers"][0]
    assert layer["collapsed"] and len(layer["root"]["pieces"]) == LARGE + 4
    assert layer["root"]["pieces"] == flat_oracle_pieces(many)
    small = bind(Buf(LARGE), Decomposition(Block(0, 16)), Map(Grid(16), {0: 0}))
    assert not doc_of(visualize(small))["layers"][0]["collapsed"]


def large_tree(outer=8, inner=4):
    """outer x outer segments, each cut over inner x inner workers: (outer * inner)**2 leaf paths."""
    leaf = Layout(Decomposition(Block(0, inner), Block(1, inner)), Map(Grid((inner, inner)), {0: 0, 1: 1}), level="in")
    top = Layout(Decomposition(Block(0, outer), Block(1, outer)), Map(Grid((outer, outer)), {0: 0, 1: 1}),
                 level="out", inner=leaf)
    n = outer * inner * 2
    return bind_tree(DataSource(None, (n, n)), top)


def test_a_large_tree_summarises_its_panel_and_keeps_every_fact():
    doc = doc_of(visualize({"big": large_tree(), "small": custom_tree()}))
    assert doc["limits"]["tree"] == TREE_LARGE
    big, small = doc["layers"]
    assert big["tree_collapsed"] and len(big["paths"]) == 1024 > TREE_LARGE and not big["collapsed"]
    assert not small["tree_collapsed"]
    tree = large_tree()
    assert big["paths"] == [[list(w) for w in p] for p in tree.paths()]
    leaves = []
    for piece in big["root"]["pieces"]:
        leaves.extend(piece["child"]["pieces"])
    covered = 0
    for q in leaves:
        covered += math.prod(h - l for l, h in zip(q["region"]["lo"], q["region"]["hi"]))
    assert len(leaves) == 1024 and covered == 64 * 64


# -- the browser draws what Python says ---------------------------------------------------

JS = r"""
const {chromium} = require('playwright');
(async () => {
  const b = await """ + browser.LAUNCH + r""";
  const p = await b.newPage({viewport: {width: 1300, height: 900}});
  const errors = [];
  p.on('pageerror', e => errors.push(String(e)));
  p.on('dialog', d => { errors.push('dialog ' + d.message()); d.dismiss(); });
  const out = [];
  for (const file of process.argv.slice(2)) {
    await p.goto('file://' + file);
    out.push(await p.evaluate(() => {
      const res = {layers: {}, diagnostics: [...document.querySelectorAll('#ddiag .dtext')].map(e => e.textContent),
                   problems: [...document.querySelectorAll('.prob')].map(e => e.textContent),
                   labels: [...document.querySelectorAll('.dlayer h2')].map(e => e.firstChild.textContent.trim()),
                   title: document.querySelector('h1').textContent, owned: window.__owned || 0,
                   imgs: document.querySelectorAll('img').length};
      for (const [id, X] of Object.entries(window.__doc.layers)) {
        const svg = X.el.pic.querySelector('svg');
        res.layers[id] = {
          cells: [...svg.querySelectorAll('rect.el')].map(e => [e.dataset.i, X.nameOfIx[+e.dataset.o],
                   X.holdIx[+e.dataset.p].map(ix => X.nameOfIx[ix])]),
          cards: [...svg.querySelectorAll('g.pe[data-pe] title')].map(e => e.textContent),
          caption: [...svg.querySelectorAll('text')].map(e => e.textContent).join(' | '),
          python: [...X.card.querySelectorAll('h3')].map(e => e.textContent)};
      }
      return res;
    }));
  }
  console.log(JSON.stringify({out, errors}));
  await b.close();
})();
"""


def run_pages(tmp_path, pages):
    if browser.unavailable():
        pytest.skip(browser.unavailable())
    files = []
    for k, page in enumerate(pages):
        f = tmp_path / f"page{k}.html"
        f.write_text(page, encoding="utf-8")
        files.append(str(f))
    script = tmp_path / "check.js"
    script.write_text(JS)
    res = subprocess.run(["node", str(script)] + files, capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stderr
    got = json.loads(res.stdout)
    assert got["errors"] == []
    return got["out"]


def held_names(view, key):
    out = []
    if isinstance(view, TreeView):
        for path in view.paths():
            out.append((path_name(path), sorted(rstr(b) for b in view.held_regions(path))))
    else:
        for pe in view.grid.coords():
            out.append((name(pe), sorted(rstr(b) for b in view.held_regions(pe))))
    return out


def card_regions(title):
    head, _, rest = title.partition(" holds ")
    regions = re.findall(r"\[[^)]*\)", rest)
    return head, sorted(regions)


def check_layer(view, got, key):
    shape = view.view.shape if isinstance(view, TreeView) else view.shape
    for index_text, owner, holders in got["cells"]:
        index = tuple(int(v) for v in index_text.split(","))
        if isinstance(view, TreeView):
            assert owner == path_name(view.primary_owner(index)), (key, index)
            assert holders == [path_name(h) for h in view.holders(index)], (key, index)
        else:
            assert owner == name(view.primary_owner(index)), (key, index)
            assert sorted(holders) == sorted(name(h) for h in view.holders(index)), (key, index)
    assert len(got["cells"]) == len(displayed(shape, doc_of(visualize(view))["layers"][0]["raster"]))
    want = dict(held_names(view, key))
    cards = dict(card_regions(t) for t in got["cards"])
    assert cards == want, key


def test_unknown_layouts_render_as_the_library_resolves_them(tmp_path):
    """The principal acceptance test: layouts never registered with the explorer, drawn and checked."""
    cases = dict(flat_cases())
    cases["tree_custom"] = custom_tree()
    cases["tree_fabric"] = bind_tree(hierarchy.ARRAY, hierarchy.FABRIC)
    cases["tree_override"] = bind_tree(hierarchy.ARRAY, hierarchy.ONE_OVERRIDE)
    cases["tree_large"] = large_tree()
    keys = list(cases)
    pages = [visualize({key: cases[key]}) for key in keys]
    for key, got in zip(keys, run_pages(tmp_path, pages)):
        check_layer(cases[key], got["layers"][key], key)
        if key.startswith("tree"):
            assert "Description (not runnable Python)" in got["layers"][key]["python"]
            caption = got["layers"][key]["caption"]
            if key == "tree_large":                      # summarised panel, labelled; the facts above still match
                assert "summarised: 1024 leaf worker paths (more than 256)" in caption
                assert "out: 64 pieces" in caption and "in: 1024 pieces" in caption
                assert "a PE is a path" not in caption
            else:
                assert "a PE is a path" in caption and "summarised" not in caption
    assert "axis 0 ↓ · axis 1 →" in got["layers"][key]["caption"]


def test_several_layers_problems_diagnostics_and_hostile_text_render(tmp_path):
    views, reads, writes, page = relations_doc()
    crowded = bind(Buf(8), Decomposition(Block(0, 4)), OwnerMap(Grid(4), {0: "t0 floordiv 2"}))
    found = placement_problems(crowded, require_occupied=True)
    hostile = "</script><script>window.__owned=1</script><img src=x onerror=\"window.__owned=2\">"
    second = visualize({"crowded": crowded, "custom": custom_replicated_view()}, problems={"crowded": found},
                       labels={"custom": hostile}, title=hostile, diagnostics=[ValueError(hostile)])
    first, other = run_pages(tmp_path, [page, second])
    for key, view in views.items():
        check_layer(view, first["layers"][key], key)
    assert other["problems"] == [str(p) for p in found]
    assert other["diagnostics"][0] == hostile and "shared_workers" in other["diagnostics"][1]   # (4,) vs (3, 2, 2)
    assert other["labels"] == ["crowded", hostile] and other["title"] == hostile
    assert other["owned"] == 0 and other["imgs"] == 0
    check_layer(custom_replicated_view(), other["layers"]["custom"], "custom")


INTERACT = r"""
const {chromium} = require('playwright');
(async () => {
  const b = await """ + browser.LAUNCH + r""";
  const p = await b.newPage({viewport: {width: 1300, height: 900}});
  const errors = [];
  p.on('pageerror', e => errors.push(String(e)));
  await p.goto('file://' + process.argv[2]);
  const lit = id => p.evaluate(id => {
    const X = window.__doc.layers[id], svg = X.el.pic.querySelector('svg');
    return {cells: [...svg.querySelectorAll('rect.el')].filter(e => e.style.opacity === '1').map(e => e.dataset.i),
            cards: [...svg.querySelectorAll('g.pe[data-pe]')].filter(e => e.style.opacity === '1').map(e => X.nameOfIx[+e.dataset.pe]),
            outlines: [...svg.querySelectorAll('rect[stroke-width="2.4"]')].length,
            arrows: [...svg.querySelectorAll('[stroke="#D95455"]')].length,
            shown: X.card.style.display !== 'none',
            sel: X.card.querySelector('.dsel').textContent};
  }, id);
  const out = {};
  await p.fill('#dsearch', '(1,0)');
  out.found = await p.textContent('#dfound');
  out.search = {data: await lit('data'), compute: await lit('compute'), output: await lit('output')};
  await p.fill('#dsearch', '(1,1)');
  out.replica = await lit('copies');
  out.rel = await p.evaluate(() => [...document.querySelectorAll('.relsel')].map(e => [...e.querySelectorAll('div')].map(d => d.textContent)));
  await p.fill('#dsearch', 'P(2,1)');
  out.piece = {found: await p.textContent('#dfound'), data: await lit('data')};
  await p.fill('#dsearch', 'nothing');
  out.none = await p.textContent('#dfound');
  await p.fill('#dsearch', '');
  await p.mouse.move(0, 0);
  await p.check('input[data-arrows="reads"]');
  await p.mouse.move(0, 0);
  out.arrows = (await lit('data')).arrows;
  await p.uncheck('input[data-show="output"]');
  out.hidden = (await lit('output')).shown;
  await p.click('.dlayer[data-layer="compute"] g.pe[data-pe="5"]');
  await p.mouse.move(0, 0);
  out.click = {compute: await lit('compute'), data: await lit('data')};
  console.log(JSON.stringify({out, errors}));
  await b.close();
})();
"""


def test_selection_search_relations_and_visibility(tmp_path):
    if browser.unavailable():
        pytest.skip(browser.unavailable())
    views, reads, writes, _ = relations_doc()
    rels = [{"id": "reads", "plans": reads, "at": "compute", "source": "data", "offsets": OFFSETS},
            {"id": "writes", "plans": writes, "at": "output", "source": "compute"}]
    page = visualize({**views, "copies": copies_view()}, relations=rels)
    f = tmp_path / "doc.html"
    f.write_text(page, encoding="utf-8")
    script = tmp_path / "interact.js"
    script.write_text(INTERACT)
    res = subprocess.run(["node", str(script), str(f)], capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    got = json.loads(res.stdout)
    assert got["errors"] == []
    out = got["out"]
    data, compute, output = views["data"], views["compute"], views["output"]

    def held_cells(view, pe):
        cells = set()
        for box in view.held_regions(pe):
            for index in box.indices():
                cells.add(",".join(map(str, index)))
        return sorted(cells)

    assert out["found"] == "worker (1,0) in data"
    for key, view in views.items():                  # one selection, every linked layer
        assert sorted(out["search"][key]["cells"]) == held_cells(view, (1, 0)), key
        assert out["search"][key]["cards"] == ["(1,0)"], key
    assert sorted(out["replica"]["cells"]) == held_cells(copies_view(), (1, 1))
    assert out["replica"]["cards"] == ["(1,1)"]
    reads_lines, writes_lines = out["rel"]
    want = 0
    for per_offset in reads[(1, 0)]:
        want += len(per_offset)
    assert len(reads_lines) == want and len(writes_lines) == len(writes[(1, 0)])
    assert any("nothing inside the domain (None)" in line for line in reads_lines) is False
    assert out["search"]["data"]["outlines"] == 2 * want  # each request of (1, 0) outlined on both data panels
    assert out["piece"]["found"] == "piece P(2,1) in data"
    assert sorted(out["piece"]["data"]["cells"]) == held_cells(data, (2, 1))
    assert out["none"] == "no worker or piece named nothing"
    pairs = set()
    for worker, per_box in reads.items():
        for per_offset in per_box:
            for plan in per_offset:
                if plan is None:
                    continue
                for t in plan.remote:
                    pairs.add(tuple(sorted((compute.grid.linearize(worker), data.grid.linearize(t.src_pe)))))
    assert out["arrows"] == len(pairs)
    assert out["hidden"] is False
    worker = compute.grid.delinearize(5)
    assert out["click"]["compute"]["cards"] == [name(worker)]
    assert sorted(out["click"]["data"]["cells"]) == held_cells(data, worker)
    lines = [line for line in out["click"]["compute"]["sel"].split(", ")]
    assert lines[0].startswith(f"worker {name(worker)} holds")


def test_the_example_writes_three_pages(tmp_path, capsys):
    import visualize as example                       # examples/visualize.py, a client of the interface
    example.main([str(tmp_path)])
    for page in ("one_layout", "roles", "hierarchy"):
        doc = doc_of((tmp_path / f"{page}.html").read_text(encoding="utf-8"))
        assert doc["format"] == FORMAT and doc["layers"], page
    assert [r["id"] for r in doc_of((tmp_path / "roles.html").read_text())["relations"]] == ["reads", "writes"]
