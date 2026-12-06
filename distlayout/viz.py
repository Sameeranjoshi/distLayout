"""Layout explorer: one interactive HTML page for picturing layouts.

    from distlayout.viz import render_html
    open("explorer.html", "w").write(render_html(view, title="My layout"))

or, for several views as presets::

    render_explorer([("Block", view1, {}), ("Halo", view2, {"halo": 1})])

The page is a small workbench:

* **presets** across the top;
* a **builder** on the left, in the same two steps as the library:
  *cut* (per tensor axis: whole, block or uneven, and how many pieces) and
  *map* (per grid axis, an owner expression over piece coordinates such as
  ``t0`` or ``(t0 + t1) mod 4``; blank = replicated), plus halo radius,
  element size and PE memory;
* **one picture** on the right: ① the decomposition as a neutral cutter,
  ② the tensor with the same cuts, colored by owner PE, ③ the PE grid --
  pieces held, memory-fit bar, red arrows for halo imports;
* **code tabs**: Python, ``#dist.layout``, ``air.api`` (placements only), MLIR;
* **pin** to compare bytes/PE, **export** the picture as SVG.

The layout rules run in the page (a port of the Python algebra) so the
builder updates live; ``tests/test_viz.py`` checks the port against Python in a
headless browser. No network, fonts or libraries are needed.
"""

from __future__ import annotations

import html
import json
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .decomposition import Block, UnevenBlock
from .expr import Var, substitute_all
from .mapping import as_placement
from .region import Box
from .tree import TreeView
from .view import DistributedView

PE_COLORS = ["#3978CF", "#E59B38", "#249A82", "#A36BC6", "#D95455", "#52657B",
             "#2FA7C9", "#C58B1E", "#5E9E4A", "#7A5BC7", "#C2577F", "#3E8E8A",
             "#8C6A4A", "#4867B8", "#B8743A", "#6B7F99"]


# -- Python-side text, also used by tests -------------------------------------

class _Sym:
    """A tiny affine form (``tx*25 + 3``) for printing the backend's offsets."""

    def __init__(self, terms: Optional[Dict[str, int]] = None, const: int = 0) -> None:
        self.terms = {k: v for k, v in (terms or {}).items() if v}
        self.const = const

    @staticmethod
    def of(name: str) -> "_Sym":
        return _Sym({name: 1})

    def _lift(self, o: Any) -> "_Sym":
        return o if isinstance(o, _Sym) else _Sym({}, int(o))

    def __add__(self, o: Any) -> "_Sym":
        o = self._lift(o)
        t = dict(self.terms)
        for k, v in o.terms.items():
            t[k] = t.get(k, 0) + v
        return _Sym(t, self.const + o.const)

    __radd__ = __add__

    def __mul__(self, o: Any) -> "_Sym":
        o = self._lift(o)
        if self.terms and o.terms:
            raise TypeError("non-affine")
        a, k = (self, o.const) if not o.terms else (o, self.const)
        return _Sym({n: c * k for n, c in a.terms.items()}, a.const * k)

    __rmul__ = __mul__

    def __str__(self) -> str:
        parts = [n if c == 1 else f"{n}*{c}" for n, c in self.terms.items()]
        if self.const or not parts:
            parts.append(str(self.const))
        return " + ".join(parts).replace("+ -", "- ")


def _grid_repr(shape: Sequence[int]) -> str:
    return f"Grid({tuple(shape)})" if len(shape) > 1 else f"Grid({shape[0]})"


def spec_code(view: DistributedView, src: str = "buf") -> str:
    """Python that rebuilds ``view``'s layout over a handle named ``src``."""
    rules = ", ".join(repr(r) for r in view.decomposition.rules)
    m = as_placement(view.mapping, view.decomposition.num_parts(view.shape))
    grid = _grid_repr(view.grid.shape)
    if m is None:
        mapping = repr(view.mapping)
    elif not m.place and len(m.replicate) == m.grid.rank:
        mapping = f"Replicate({grid})"
    else:
        rep = f", replicate={list(m.replicate)}" if m.replicate else ""
        mapping = f"Map({grid}, {m.place_dict}{rep})"
    return f"view = bind({src}, Decomposition({rules}), {mapping})"


def air_code(view: DistributedView, src: str = "l2", dtype: str = "f32",
             halo: int = 0) -> Tuple[str, List[Tuple[Tuple[int, ...], Tuple[slice, ...]]]]:
    """(``air.api`` herd body, per-PE slices). The slices are given for uniform placements without halo."""
    from .backends import air as backend

    names = ["tx", "ty", "tz"][: view.grid.rank]
    if (halo or not view.is_uniform()
            or as_placement(view.mapping, view.decomposition.num_parts(view.shape)) is None):
        return _traced_code(view, names, src, dtype, halo), []
    key = backend.slice_key(view, [_Sym.of(n) for n in names])
    sub = ", ".join(f"{k.start} : {k.stop}" for k in key)
    herd = ", ".join(f"range({r.start}, {r.stop}, {r.step})" if r.step != 1 else f"range({r.stop})"
                     for r in backend.herd_space(view))
    code = (f"with air.herd([{herd}]) as h:\n"
            f"  @h.body\n"
            f"  def _({', '.join(names)}):\n"
            f"    a = air.alloc({list(view.max_local_shape())}, {dtype}, scope=h.private())\n"
            f"    air.ops.load(a, {src}[{sub}])")
    return code, [(pe, backend.slice_key(view, pe)) for pe in view.grid.coords()]


class _TextAir:
    """A stand-in for ``air.api`` that writes the calls it receives as Python source."""

    def __init__(self, indent: str = "    ") -> None:
        self.lines: List[str] = []
        self.ind = indent
        self.nb = 0
        outer = self

        class ops:
            @staticmethod
            def load(dst, src, pad_before=None, pad_after=None):
                pads = (f", pad_before={pad_before}" if pad_before else "") + (f", pad_after={pad_after}" if pad_after else "")
                outer.emit(f"air.ops.load({dst}, {src}{pads})")

            @staticmethod
            def store(src, dst):
                outer.emit(f"air.ops.store({src}, {dst})")

            @staticmethod
            def fill(buf, value):
                outer.emit(f"air.ops.fill({buf}, {value})               # ghost cells outside the tensor")

            @staticmethod
            def branch(cond):
                return outer._branch(cond)

        self.ops = ops

    def emit(self, line: str) -> None:
        self.lines.append(self.ind + line)

    def sequential(self, lo, hi):
        from .backends.schedule import Text
        name = f"s{sum(l.strip().startswith('for ') for l in self.lines)}"
        self.emit(f"for {name} in air.sequential({lo}, {hi}):")
        self.ind += "  "
        yield Text.var(name)
        self.ind = self.ind[:-2]

    def _branch(self, cond):
        outer = self
        name = f"b{self.nb}"
        self.nb += 1

        class B:
            def __enter__(self):
                outer.emit(f"with air.ops.branch({cond}) as {name}:")
                outer.ind += "  "
                return self

            def __exit__(self, *exc):
                outer.ind = outer.ind[:-2]
                return False

            def otherwise(self):
                class O:
                    def __enter__(self_inner):
                        outer.emit(f"with {name}.otherwise():")
                        outer.ind += "  "

                    def __exit__(self_inner, *exc):
                        outer.ind = outer.ind[:-2]
                        return False
                return O()

        return B()


class _TextBuf:
    def __init__(self, name: str, shape: Sequence[int]) -> None:
        self.name, self.shape = name, tuple(shape)

    def __getitem__(self, key):
        key = key if isinstance(key, tuple) else (key,)
        return _TextBuf(self.name + "[" + ", ".join(f"{k.start} : {k.stop}" if isinstance(k, slice) else str(k)
                                                    for k in key) + "]", ())

    def __str__(self) -> str:
        return self.name


def _ghost_code(sched: Any, src: str) -> str:
    """The ghost-gather herd body for an irregular schedule, traced into text."""
    from .backends import air as backend
    from .backends.schedule import Text
    w = _TextAir()
    F = backend.ghost_footprint(sched)
    pe0 = next(iter(sched))
    names = ["tx", "ty", "tz"][: len(pe0)]
    backend.ghost_load(sched, _TextBuf("x_local", [F]), [Text.var(n) for n in names], _TextBuf(src, [0]), air=w)
    runs = sum(len(backend.gather_runs(p)) for p in sched.values())
    grid = [max(pe[g] for pe in sched) + 1 for g in range(len(pe0))]
    head = [f"with air.herd([{', '.join(f'range({n})' for n in grid)}]) as h:", "  @h.body", f"  def _({', '.join(names)}):",
            f"    x_local = air.alloc([{F}], f32, scope=h.private())    # owned, then ghosts (local CSR order)"]
    return "\n".join(head + w.lines + ["    ...                                   # local SpMV on x_local", "",
                                        f"# one branch per PE, one static DMA per run of ids: {runs} DMAs in total",
                                        "# air_backend.ghost_load(sched, x_local, coords, l2_x)"])


def _traced_code(view: DistributedView, names: List[str], src: str, dtype: str, halo: int) -> str:
    """The herd body the AIR backend emits for ``view``, traced into text."""
    from .backends import air as backend
    from .backends.schedule import Text
    coords = [Text.var(n) for n in names]
    w = _TextAir()
    l2 = _TextBuf(src, view.shape)
    placement = as_placement(view.mapping, view.decomposition.num_parts(view.shape)) is not None
    try:
        if placement:
            tile = list(backend.region_shape(view, halo))
            a = _TextBuf("a", tile)
            backend.halo_load(view, a, coords, halo, src=l2, air=w)
            w.emit("...                                   # compute on a")
            backend.store_owned(view, a, coords, halo, dst=_TextBuf(src + "_out", view.shape), air=w)
            note = (f"# {len(backend.size_classes(view, halo)[0])} size class(es) per cut axis; "
                    f"each branch has static sizes" + (f"; halo {halo} read from {src}, zeros outside the tensor"
                                                       if halo else ""))
        else:
            tile = list(view.partition_region(next(view.partitions())).size)
            a = _TextBuf("a", tile)

            def piece(slot, key):
                w.ops.load(a, l2[key])
                w.emit("  ...                                 # compute on piece a"[2:])
                w.ops.store(a, _TextBuf(src + "_out", view.shape)[key])
            backend.for_each_piece(view, coords, piece, air=w)
            pieces = len(view.pieces_at(next(view.grid.coords())))
            note = (f"# {pieces} pieces per PE; owner map inverted by distlayout.backends.schedule: "
                    + ", ".join(f"g{g} = {e}" for g, e in sorted(view.mapping.exprs().items())))
    except NotImplementedError as e:
        return f"# not emitted: {e}"
    herd = ", ".join(f"range({r.start}, {r.stop}, {r.step})" if r.step != 1 else f"range({r.stop})"
                     for r in backend.herd_space(view))
    head = [f"with air.herd([{herd}]) as h:", "  @h.body", f"  def _({', '.join(names)}):",
            f"    a = air.alloc({tile}, {dtype}, scope=h.private())"]
    return "\n".join(head + w.lines + ["", note])


# -- view -> page spec -------------------------------------------------------------

def to_spec(view: DistributedView, title: str = "", note: str = "", halo: int = 0,
            mlir: Optional[str] = None, src: str = "l2", elem_bytes: int = 4,
            pe_kib: float = 48, pattern: Any = None, positions: Optional[Sequence[Tuple[int, int]]] = None,
            group: str = "", names: Optional[Dict[Any, str]] = None,
            capacity: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    """The JSON the page understands. Raises for layouts the page cannot draw.

    Cuts are listed in tensor-axis order (as the builder shows them); owner
    expressions are renumbered to match.
    """
    if isinstance(view, TreeView):
        return _tree_spec(view, title, note, group, elem_bytes, pe_kib, names, capacity)
    if len(view.shape) > 2:
        raise NotImplementedError("the explorer draws rank-1 and rank-2 tensors")
    if not view.source.is_global:
        raise NotImplementedError("the explorer draws global sources")
    cuts, mapping, table = _cuts_map(view)
    spec = {"title": title, "group": group, "note": note, "shape": list(view.shape), "grid": list(view.grid.shape),
            "cuts": cuts, "map": mapping, "halo": halo, "bytes": elem_bytes, "kib": pe_kib, "src": src}
    if table is not None:
        spec["table"], spec["rep"] = table, list(view.mapping.replicate)
    if pattern is not None:                      # irregular access: ghosts and imports from the inspector
        from .irregular import inspect
        sched = inspect(view, pattern)
        ix = {pe: k for k, pe in enumerate(view.grid.coords())}
        spec["ghosts"] = [len(sched[pe].ghosts) for pe in view.grid.coords()]
        spec["imports"] = [[ix[pe], ix[src], len(ids)] for pe, pl in sched.items() for src, ids in pl.imports.items()]
        spec["air"] = _ghost_code(sched, src)
        if positions is not None:
            spec["graph"] = {"pos": [list(map(int, q)) for q in positions],
                             "edges": [[i, j] for i in range(pattern.nrows) for j in pattern.row(i) if i < j]}
    if mlir:
        spec["mlir"] = mlir
    if "air" not in spec and (halo or not view.is_uniform()
            or as_placement(view.mapping, view.decomposition.num_parts(view.shape)) is None):
        spec["air"] = air_code(view, src, halo=halo)[0]
    return spec


def _cuts_map(view: DistributedView) -> Tuple[List[Dict[str, Any]], List[Optional[str]], Optional[List[int]]]:
    """A view's cuts in tensor-axis order, its owner expressions renumbered to match, and its table if any."""
    rules = list(view.decomposition.rules)
    order = sorted(range(len(rules)), key=lambda k: rules[k].axis)
    new_of = {old: new for new, old in enumerate(order)}
    cuts = []
    for k in order:
        r = rules[k]
        if isinstance(r, Block):
            cuts.append({"axis": r.axis, "kind": "block", "parts": r.parts})
        elif isinstance(r, UnevenBlock):
            c = {"axis": r.axis, "kind": "uneven", "parts": r.num_parts(view.shape[r.axis]), "policy": r.policy}
            if r.sizes_ is not None:
                c["sizes"] = list(r.sizes_)
            cuts.append(c)
        else:
            raise NotImplementedError(f"the explorer cannot draw {r!r}")
    from .mapping import TableMap, _flat
    m = _flat(view.mapping, view.decomposition.num_parts(view.shape))   # a composition is drawn flat
    table = isinstance(m, TableMap)
    exprs = {} if table else m.exprs()
    mapping: List[Optional[str]] = [None] * view.grid.rank
    for g, e in exprs.items():
        mapping[g] = str(substitute_all(e, {old: Var(new_of[old]) for old in range(len(rules))}))
    return cuts, mapping, m.linear() if table else None


def tree_pes(tree: TreeView) -> Tuple[Dict[Any, int], List[int]]:
    """Number a tree's leaf PEs for drawing: one row of the grid per parent, ``({path: PE}, grid)``."""
    rows: Dict[Any, List[Any]] = {}
    for path in tree.paths():
        rows.setdefault(path[:-1], []).append(path)
    width = max(map(len, rows.values()))
    return {p: r * width + c for r, row in enumerate(rows.values()) for c, p in enumerate(row)}, [len(rows), width]


def _tree_spec(tree: TreeView, title: str, note: str, group: str, elem_bytes: int, pe_kib: float,
               names: Optional[Dict[Any, str]] = None, capacity: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    """A tree for the page: the root as a flat spec, plus a library of named inner layouts and which piece gets which.

    The page composes the tree itself, so the tree can be edited there. ``names``
    gives each inner ``Layout`` its name in the code tab.
    """
    if len(tree.view.shape) > 2:
        raise NotImplementedError("the explorer draws rank-1 and rank-2 tensors")
    names = dict(names or {})
    library: Dict[str, Dict[str, Any]] = {}

    def name_of(layout) -> str:
        if layout not in names:
            names[layout] = f"inner{len(library) + 1}"
        return names[layout]

    def fragment(node: TreeView) -> Dict[str, Any]:
        if node.view.max_pieces > 1 and node.children:
            raise NotImplementedError("the explorer cannot draw a tree whose PE holds several pieces")
        if any(len(node.view.mapping.pes_of(pid)[1]) > 1 for pid in node.view.partitions()) and node.children:
            raise NotImplementedError("the explorer cannot draw replicas in a tree yet")
        cuts, mapping, table = _cuts_map(node.view)
        if table is not None:
            raise NotImplementedError("the explorer cannot draw owner tables in a tree yet")
        out: Dict[str, Any] = {"cuts": cuts, "map": mapping, "grid": list(node.view.grid.shape), "level": node.layout.level}
        if node.layout.inner is not None:
            out["default"] = register(node.layout.inner, node.children[next(iter(node.children))])
        out["inner"] = {",".join(map(str, pid)): register(child.layout, child)
                        for pid, child in node.children.items() if child.layout != node.layout.inner}
        return out

    def register(layout, child: TreeView) -> str:
        name = name_of(layout)
        if name not in library:
            library[name] = fragment(child)
        return name

    root = fragment(tree)
    root.update({"title": title, "group": group, "note": note, "shape": list(tree.view.shape), "halo": 0,
                 "bytes": elem_bytes, "kib": pe_kib, "src": "matrix", "library": library,
                 "capacity": capacity or {}})
    return root


def render_explorer(entries: Sequence[Tuple[str, DistributedView, Dict[str, Any]]],
                    title: str = "distlayout explorer") -> str:
    """A page whose presets are ``[(name, view, to_spec kwargs), ...]``."""
    presets = [to_spec(v, title=name, **kw) for name, v, kw in entries]
    return (_PAGE.replace("%DOC%", "null").replace("%TITLE%", html.escape(title))
            .replace("%PRESETS%", json.dumps(presets).replace("</", "<\\/"))
            .replace("%COLORS%", json.dumps(PE_COLORS)))


def render_html(view: DistributedView, title: str = "Data layout", **kw: Any) -> str:
    """One view as an explorer page (it is the only preset; the builder still edits it)."""
    return render_explorer([(title, view, kw)], title=title)


_MARKERS = re.compile(r"%(TITLE|PRESETS|COLORS|DOC)%")


def embed_json(value: Any) -> str:
    """``value`` as JSON that is safe inside an HTML ``<script>``: no ``<``, ``>``, ``&`` or line separators."""
    text = json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def visualize(views: Any, *, relations: Sequence[Any] = (), problems: Optional[Dict[str, Any]] = None,
              diagnostics: Sequence[Any] = (), labels: Optional[Dict[str, str]] = None,
              title: str = "distlayout", filename: Optional[str] = None) -> str:
    """Draw bound views as one self-contained HTML page; return it (and write it to ``filename``).

    ``views`` is a ``DistributedView`` or ``TreeView`` (layer id ``"view"``), or a
    dict ``{layer id: view}``; the ids are stable names, ``labels`` optional
    display names. Python resolves every fact with the library's own queries
    (pieces, regions, primary owners, holders, tree paths) and the page only
    draws them, so any layout the library can bind is drawn without changing
    the page. Flat layers whose worker domains ``shared_workers`` accepts are
    linked: selecting a worker selects it in each.

    Optional facts are drawn as given, never recomputed:

    * ``relations``: dicts ``{"id", "plans", "at", "source", "label"?, "offsets"?}``.
      ``plans`` is an ``access_plans`` or ``output_plans`` result (told apart by
      its structure), ``at`` the layer whose workers request (``plan.pe``),
      ``source`` the layer the plans are made on (``src_pe``, regions).
    * ``problems``: ``{layer id: placement_problems(...)}``.
    * ``diagnostics``: exceptions or strings, or ``(layer id, exception or string)``.

    The document format is ``distlayout.viz_facts.FORMAT``. A layer the renderer
    cannot draw (rank above 2, a replicated subtree) is listed as a renderer
    diagnostic instead. Invalid ids, endpoints or plans raise ``ValueError`` or
    ``TypeError``.
    """
    from .viz_facts import document

    doc = document(views, relations=relations, problems=problems, diagnostics=diagnostics, labels=labels,
                   title=title)
    values = {"TITLE": html.escape(title), "PRESETS": "[]", "COLORS": json.dumps(PE_COLORS), "DOC": embed_json(doc)}
    page = _MARKERS.sub(lambda m: values[m.group(1)], _PAGE)
    if filename is not None:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(page)
    return page


# -- the page -------------------------------------------------------------------------

_PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>%TITLE%</title>
<style>
:root{--ink:#17253C;--muted:#52657B;--faint:#8896A8;--card:#F6F9FD;--line:#DDE7F2;--bg:#FFFFFF;
--ghost:#A8C9F1;--comm:#D95455;--code:#F4F7FB;--accent:#3978CF;--ok:#249A82}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--ink:#E8EEF6;--muted:#A9B7C8;--faint:#7D8FA3;
--card:#18222F;--line:#2A3747;--bg:#0F1722;--ghost:#3C5A80;--code:#141D29}}
:root[data-theme="dark"]{--ink:#E8EEF6;--muted:#A9B7C8;--faint:#7D8FA3;--card:#18222F;--line:#2A3747;--bg:#0F1722;--ghost:#3C5A80;--code:#141D29}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:Aptos,"Segoe UI",Inter,system-ui,-apple-system,sans-serif;font-size:14px}
.wrap{margin:0 auto;padding:20px 28px 32px}
h1{font-size:24px;margin:0 0 12px;font-weight:700}
.presets{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}
.presets button,.btn{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--card);color:var(--ink);
border-radius:8px;padding:6px 12px;cursor:pointer}
.presets button.on{background:var(--accent);border-color:var(--accent);color:#fff}
.presets{flex-direction:column;align-items:stretch;gap:10px}
.pgroup{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.pgroup .lbl{font-size:13px;font-weight:600;color:var(--muted);min-width:230px}
.main{display:grid;grid-template-columns:360px 1fr;gap:18px;align-items:start}
@media(max-width:860px){.main{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;min-width:0}
.card h2{font-size:15px;margin:0 0 4px}
h3{font-size:12.5px;margin:14px 0 2px;color:var(--ink)}
label{display:block;color:var(--muted);font-size:12px;margin:8px 0 4px}
input,select{font:inherit;font-size:13px;width:100%;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink)}
input.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12.5px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:8px}.row3{display:grid;grid-template-columns:1.3fr 1fr;gap:8px}
.help{color:var(--faint);font-size:11.5px;margin:2px 0 0}
.err{color:var(--comm);font-size:12.5px;min-height:18px;margin-top:8px}
.tabs{display:flex;gap:4px;margin:0;border-bottom:1px solid var(--line)}
.tabs button{font:inherit;font-size:14px;border:0;background:none;color:var(--muted);padding:6px 10px;cursor:pointer;border-bottom:2px solid transparent}
.tabs button.on{color:var(--ink);border-bottom-color:var(--accent)}
pre{background:var(--code);border:1px solid var(--line);border-top:0;border-radius:0 0 8px 8px;margin:0;padding:10px 12px;
font:14px/1.55 ui-monospace,Menlo,Consolas,monospace;white-space:pre;max-height:560px;overflow:auto}
.codecard{margin-top:18px}
.note{color:var(--muted);font-size:13px;margin:0 0 10px}
.formula{font:12.5px ui-monospace,Menlo,Consolas,monospace;color:var(--muted);min-height:20px;margin:8px 0 0}
.bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:12px}
.stat{font-size:12.5px;color:var(--muted)}.stat b{color:var(--ink)}
svg text{font-family:Aptos,"Segoe UI",Inter,system-ui,sans-serif}
.legend{display:flex;flex-wrap:wrap;gap:12px;color:var(--muted);font-size:12px;margin-top:8px}
.sw{display:inline-block;width:11px;height:11px;border-radius:2px;vertical-align:-1px;margin-right:5px}
#doc .card{margin-bottom:14px}.dctl{display:flex;flex-wrap:wrap;gap:10px;align-items:center}.dctl .lbl{font-size:13px;font-weight:600;color:var(--muted)}
.chk{display:inline-flex;gap:5px;align-items:center;margin:0;font-size:13px;color:var(--ink)}.chk input{width:auto}#dsearch{max-width:320px}
.dlist{font-size:13px}.diag,.prob,.rel{margin:6px 0}.prob{cursor:pointer}.dtext,.dcode{border-top:1px solid var(--line);border-radius:8px;font-size:12.5px;white-space:pre-wrap;max-height:260px}
.dsel,.relsel{font-size:12.5px;margin:6px 0 0}
</style></head><body><div class="wrap">
<h1>%TITLE%</h1>
<div id="doc" hidden></div>
<div class="presets" id="presets"></div>
<div class="main">
 <div class="card">
  <h2>Layout</h2>
  <div class="row"><div><label>Tensor shape</label><input id="shape"></div><div><label>PE grid</label><input id="grid"></div></div>
  <h3>① Decomposition layout</h3>
  <div id="cuts"></div>
  <h3>③ Mapping layout</h3>
  <div id="maps"></div>
  <div class="row"><div><label>Halo radius</label><input id="halo" type="number" min="0" value="0"></div>
   <div><label>Bytes / element · PE KiB</label><div class="row"><input id="bytes" type="number" min="1"><input id="kib" type="number" min="1"></div></div></div>
  <div class="err" id="err"></div>
 </div>
 <div class="card">
  <div id="pic"></div>
  <div class="formula" id="formula"></div>
  <div class="bar"><button class="btn" id="pin">Pin as A</button><button class="btn" id="svg">Export SVG</button><span class="stat" id="stat"></span></div>
 </div>
</div>
<div class="card codecard"><div class="tabs" id="tabs"></div><pre id="code"></pre></div>
</div>
<script>
const PRESETS=%PRESETS%, COLORS=%COLORS%;
const DOC=%DOC%;
const $=id=>document.getElementById(id);
let cur=null, pinned=null, tab="python";

// ---------- owner-map expressions (same grammar and printing as distlayout.expr) ----------
const E={var:k=>({t:"var",k}),con:k=>({t:"con",k}),add:(a,b)=>({t:"add",a,b}),mul:(a,k)=>({t:"mul",a,k}),fdiv:(a,k)=>({t:"fdiv",a,k}),mod:(a,k)=>({t:"mod",a,k})};
function esub(a,b){return E.add(a,b.t==="con"?E.con(-b.k):E.mul(b,-1))}
function emul(a,b){if(b.t==="con")return E.mul(a,b.k);if(a.t==="con")return E.mul(b,a.k);throw new Error("non-affine: multiply by a constant only")}
function parseExpr(text){
  const toks=[],re=/\s*(?:(\d+)|(t\d+)|(floordiv|mod|\/\/|[%*+()-]))/y;let s=text.trim(),m;re.lastIndex=0;
  while(re.lastIndex<s.length){const p=re.lastIndex;m=re.exec(s);if(!m||re.lastIndex===p)throw new Error(`cannot parse "${text}" at "${s.slice(p)}"`);toks.push(m[1]||m[2]||m[3])}
  let i=0;const peek=()=>toks[i],take=()=>{if(i>=toks.length)throw new Error(`unexpected end of "${text}"`);return toks[i++]};
  function add(){let e=mul();while(peek()==="+"||peek()==="-"){const op=take(),r=mul();e=op==="+"?E.add(e,r):esub(e,r)}return e}
  function mul(){let e=un();while(["*","floordiv","//","mod","%"].includes(peek())){const op=take(),r=un();
    if(op==="*")e=emul(e,r);else{if(r.t!=="con"||r.k<=0)throw new Error(`${op} needs a positive constant in "${text}"`);e=(op==="floordiv"||op==="//")?E.fdiv(e,r.k):E.mod(e,r.k)}}return e}
  function un(){if(peek()==="-"){take();return E.mul(un(),-1)}return atom()}
  function atom(){const t=take();if(t==="("){const e=add();if(take()!==")")throw new Error(`missing ")" in "${text}"`);return e}
    if(/^\d+$/.test(t))return E.con(+t);if(/^t\d+$/.test(t))return E.var(+t.slice(1));throw new Error(`unexpected "${t}" in "${text}"`)}
  const e=add();if(i!==toks.length)throw new Error(`trailing input in "${text}"`);return e}
function evalE(e,t){switch(e.t){case"var":return t[e.k];case"con":return e.k;case"add":return evalE(e.a,t)+evalE(e.b,t);
  case"mul":return evalE(e.a,t)*e.k;case"fdiv":return Math.floor(evalE(e.a,t)/e.k);case"mod":{const v=evalE(e.a,t);return((v%e.k)+e.k)%e.k}}}
function varsE(e){return e.t==="var"?[e.k]:e.t==="con"?[]:e.t==="add"?varsE(e.a).concat(varsE(e.b)):varsE(e.a)}
function atomS(e){return e.t==="var"||e.t==="con"?strE(e):`(${strE(e)})`}
function strE(e){switch(e.t){case"var":return "t"+e.k;case"con":return String(e.k);
  case"add":{const b=e.b;if(b.t==="con"&&b.k<0)return `${strE(e.a)} - ${-b.k}`;if(b.t==="mul"&&b.k<0)return `${strE(e.a)} - ${strE(E.mul(b.a,-b.k))}`;return `${strE(e.a)} + ${strE(b)}`}
  case"mul":return e.k===1?strE(e.a):e.k===-1?`-${atomS(e.a)}`:`${atomS(e.a)} * ${e.k}`;
  case"fdiv":return `${atomS(e.a)} floordiv ${e.k}`;case"mod":return `${atomS(e.a)} mod ${e.k}`}}

// ---------- layout algebra (port of distlayout) ----------
function sizesOf(c,extent){const parts=c.parts;
  if(!(parts>=1))throw new Error(`axis ${c.axis}: needs at least 1 piece`);
  if(c.kind==="block"){if(extent%parts)throw new Error(`axis ${c.axis} of ${extent} is not divisible into ${parts} blocks (${extent} % ${parts} = ${extent%parts}); choose uneven`);return Array(parts).fill(extent/parts)}
  if(c.sizes){const s=c.sizes.reduce((a,b)=>a+b,0);if(c.sizes.some(v=>!(v>=1)||!Number.isInteger(v)))throw new Error(`axis ${c.axis}: sizes must be positive integers`);
    if(s!==extent)throw new Error(`axis ${c.axis}: sizes ${c.sizes.join(", ")} sum to ${s}, axis has ${extent}`);return c.sizes.slice()}
  if((c.policy||"balanced")==="balanced"){const q=Math.floor(extent/parts),r=extent%parts;return Array.from({length:parts},(_,k)=>k<r?q+1:q)}
  const b=Math.ceil(extent/parts);let left=extent;return Array.from({length:parts},()=>{const v=Math.min(b,left);left-=v;return v})}
function prod(lists){return lists.reduce((acc,l)=>acc.flatMap(a=>l.map(x=>a.concat([x]))),[[]])}
// ---------- layout trees: the page composes the tree, so it can edit it ----------
function treeNode(spec,shape,lib,depth){  // {L, pieces:[{pid,box,pe,child}]} for one node; child is a treeNode or null
  const L=build(Object.assign({},spec,{shape,boxes:null,table:null,library:null,inner:null,default:null}));
  const inner=spec.inner||{};
  const pieces=L.pids.map(pid=>{const key=pid.join(","),name=key in inner?inner[key]:spec.default;
    const hs=L.holdersOf(pid);if(hs.length>1&&name)throw new Error("a replicated piece cannot have an inner layout yet");
    const box=L.region(pid),child=name?treeNode(lib[name],box.hi.map((h,i)=>h-box.lo[i]),lib,depth+1):null;
    if(name&&!lib[name])throw new Error(`no layout named ${name}`);
    return {pid,box,pe:hs[0],name,child}});
  return {L,spec,pieces,depth};
}
function treeLeaves(node,off,path){  // every leaf piece: {box (global), path, level}
  const out=[];node.pieces.forEach(p=>{const lo=p.box.lo.map((v,i)=>v+off[i]),hi=p.box.hi.map((v,i)=>v+off[i]),pth=path.concat([p.pe]);
    if(p.child)out.push(...treeLeaves(p.child,lo,pth));else out.push({box:{lo,hi},path:pth,level:node.spec.level})});return out}
function treeLevels(node,bytes,acc){  // per level name, the fullest PE's bytes
  const lv=node.spec.level;if(lv){const on={};node.pieces.forEach(p=>on[p.pe.join()]=(on[p.pe.join()]||0)+vol(p.box));acc[lv]=Math.max(acc[lv]||0,...Object.values(on).map(v=>v*bytes))}
  node.pieces.forEach(p=>p.child&&treeLevels(p.child,bytes,acc));return acc}
function fillInner(spec){  // after an edit: drop pieces that are gone, name the new ones
  const L=build(Object.assign({},spec,{boxes:null,table:null,library:null})),keys=L.pids.map(p=>p.join(","));
  Object.keys(spec.inner).forEach(k=>{if(!keys.includes(k))delete spec.inner[k]});
  if(!spec.default)keys.forEach(k=>{if(!(k in spec.inner))spec.inner[k]=Object.keys(spec.library)[0]})}
function composeTree(spec){
  const root=treeNode(spec,spec.shape,spec.library,0),leaves=treeLeaves(root,spec.shape.map(()=>0),[]);
  const rows=[];const rowIx={};leaves.forEach(l=>{const k=l.path.slice(0,-1).join("/");if(!(k in rowIx)){rowIx[k]=rows.length;rows.push([])}
    const r=rows[rowIx[k]];if(!r.some(x=>x.join()===l.path.join()))r.push(l.path)});
  const width=Math.max(...rows.map(r=>r.length));const peOf={};rows.forEach((r,i)=>r.forEach((p,j)=>peOf[p.join()]=i*width+j));
  const flat=Object.assign({},spec,{tree:spec,grid:[rows.length,width],cuts:[],map:[null,null],boxes:leaves.map(l=>l.box),table:leaves.map(l=>peOf[l.path.join()]),
    paths:leaves.map(l=>l.path.map(pe=>"("+pe.join(", ")+")").join(" → ")),outer:root.pieces.map(p=>p.box)});
  return {flat,root,leaves};
}
function build(spec){
  const shape=spec.shape, grid=spec.grid, rank=shape.length, G=grid.length;
  if(!rank||rank>2)throw new Error("tensor must be 1-D or 2-D");
  if(!G||G>3)throw new Error("grid must be 1-D to 3-D");
  if(shape.concat(grid).some(v=>!(v>=1)||!Number.isInteger(v)))throw new Error("shapes must be positive integers");
  const rules=spec.cuts.map(c=>{if(!(c.axis>=0&&c.axis<rank))throw new Error(`cut on axis ${c.axis}: tensor has rank ${rank}`);
    const sz=sizesOf(c,shape[c.axis]);if(sz.some(s=>s<1))throw new Error(`axis ${c.axis}: ${c.parts} pieces leave an empty piece`);
    const st=[0];sz.forEach(s=>st.push(st[st.length-1]+s));return {axis:c.axis,c,sizes:sz,starts:st}});
  const boxes=spec.boxes||null, counts=boxes?[boxes.length]:rules.map(r=>r.sizes.length), ncomp=rules.length;
  const table=spec.table||null;
  if(boxes&&boxes.reduce((a,b)=>a+vol(b),0)!==shape.reduce((a,b)=>a*b,1))throw new Error("the tree's pieces do not cover the tensor");
  const exprs=grid.map((n,g)=>{const s=table?"":(spec.map[g]||"").trim();if(!s)return null;
    let e;try{e=parseExpr(s)}catch(err){throw new Error(`g${g}: ${err.message}`)}
    const bad=varsE(e).filter(k=>k>=ncomp);if(bad.length)throw new Error(`g${g} = ${strE(e)} uses t${bad[0]}, but pieces have ${ncomp} coordinate${ncomp===1?"":"s"}`);return e});
  const replicate=table?(spec.rep||[]).slice():[...Array(G).keys()].filter(g=>!exprs[g]);
  const pids=prod(counts.map(n=>[...Array(n).keys()]));
  const npe=grid.reduce((a,b)=>a*b,1);
  if(table){if(ncomp!==1&&!boxes)throw new Error("an owner table needs a single cut (pieces = runs of ids)");
    if(table.length!==pids.length)throw new Error(`the owner table has ${table.length} entries for ${pids.length} pieces: it came from an owner array in Python (owner_array), so edit it there`);
    if(table.some(t=>!(t>=0&&t<npe)))throw new Error("owner table names a PE outside the grid")}
  pids.forEach(pid=>exprs.forEach((e,g)=>{if(!e)return;const v=evalE(e,pid);if(!(v>=0&&v<grid[g]))throw new Error(`piece (${pid}): g${g} = ${strE(e)} = ${v}, outside grid axis of ${grid[g]} PEs`)}));
  const region=pid=>{if(boxes)return boxes[pid[0]];const lo=shape.map(()=>0),hi=shape.slice();rules.forEach((r,k)=>{lo[r.axis]=r.starts[pid[k]];hi[r.axis]=r.starts[pid[k]+1]});return{lo,hi}};
  const partOf=idx=>boxes?[boxes.findIndex(b=>contains(b,{lo:idx,hi:idx.map(v=>v+1)}))]:rules.map(r=>{let p=0;while(idx[r.axis]>=r.starts[p+1])p++;return p});
  const pidIx=pid=>pid.reduce((a,p,k)=>a*counts[k]+p,0);
  const peIx=c=>c.reduce((a,v,g)=>a*grid[g]+v,0);
  const pes=prod(grid.map(n=>[...Array(n).keys()]));
  const unl=ix=>{const c=[];for(let g=G-1;g>=0;g--){c.unshift(ix%grid[g]);ix=Math.floor(ix/grid[g])}return c};
  const primaryOf=pid=>table?unl(table[pidIx(pid)]):grid.map((n,g)=>exprs[g]?evalE(exprs[g],pid):0);
  const holdersOf=pid=>{const b=primaryOf(pid);return pes.filter(pe=>pe.every((v,g)=>replicate.includes(g)?true:v===b[g]))};
  const isPrimary=pe=>replicate.every(g=>pe[g]===0);
  const at={};pes.forEach(pe=>at[peIx(pe)]=[]);pids.forEach(pid=>holdersOf(pid).forEach(h=>at[peIx(h)].push(pid)));
  const piecesAt=pe=>at[peIx(pe)];
  const maxPieces=Math.max(0,...Object.values(at).map(v=>v.length));
  const uniform=rules.every(r=>new Set(r.sizes).size===1);
  // placement-shaped owner map? (each expr a distinct bare t_k, one piece per PE along it)
  let place=null;
  if(table){const free=[...Array(G).keys()].filter(g=>!replicate.includes(g));
    if(ncomp===1&&free.length===1&&grid[free[0]]===counts[0]&&table.every((t,k)=>unl(t)[free[0]]===k))place=[[0,free[0]]]}
  else{const bare=exprs.filter(Boolean);
    if(bare.every(e=>e.t==="var")&&bare.map(e=>e.k).sort().join()===[...Array(ncomp).keys()].join()&&exprs.every((e,g)=>!e||counts[e.k]===grid[g]))
      place=exprs.map((e,g)=>e?[e.k,g]:null).filter(Boolean).sort((a,b)=>a[0]-b[0])}
  const placement=!!place;
  // owner-PE colors: distinct primaries in PE order
  const prim=[...new Set(pids.map(pid=>peIx(primaryOf(pid))))].sort((a,b)=>a-b), primRank={};prim.forEach((p,i)=>primRank[p]=i);
  return {spec,shape,grid,rules,counts,exprs,table,replicate,pids,region,partOf,pidIx,peIx,pes,primaryOf,holdersOf,isPrimary,piecesAt,maxPieces,uniform,placement,place,prim,primRank};
}
function inter(a,b){const lo=a.lo.map((v,i)=>Math.max(v,b.lo[i])),hi=a.hi.map((v,i)=>Math.min(v,b.hi[i]));return hi.every((v,i)=>v>lo[i])?{lo,hi}:null}
function contains(a,b){return b.lo.every((v,i)=>v>=a.lo[i]&&b.hi[i]<=a.hi[i])}
function vol(r){return r.lo.reduce((a,v,i)=>a*(r.hi[i]-v),1)}
function rstr(r){return "["+r.lo.map((v,i)=>v+":"+r.hi[i]).join(", ")+")"}
function plan(L,pe,h){  // halo plan for a single-piece PE (own piece grown by h)
  const held=L.piecesAt(pe).map(L.region);if(held.length!==1)return null;
  const req={lo:held[0].lo.map(v=>Math.max(0,v-h)),hi:held[0].hi.map((v,i)=>Math.min(L.shape[i],v+h))};
  const pieces=[];L.pids.forEach(pid=>{const p=inter(L.region(pid),req);if(p)pieces.push({r:p,local:held.some(m=>contains(m,p)),src:L.peIx(L.primaryOf(pid))})});
  return {held:held[0],req,pieces};
}
function pname(pid){if(pid.name)return pid.name;return pid.length===0?"P":pid.length===1?`P${pid[0]}`:`P(${pid.join(",")})`}
function mix(hex,t){const n=parseInt(hex.slice(1),16),c=[n>>16,(n>>8)&255,n&255].map(v=>Math.round(v+(255-v)*t));return "#"+c.map(v=>v.toString(16).padStart(2,"0")).join("")}
function peColor(L,ix){  // color of an owner PE
  const r=L.primRank[ix];if(r===undefined)return "#8896A8";
  if(L.prim.length<=COLORS.length)return COLORS[r];
  const c=[];let k=ix;for(let g=L.grid.length-1;g>=0;g--){c.unshift(k%L.grid[g]);k=Math.floor(k/L.grid[g])}
  const rest=c.slice(1),rc=L.grid.slice(1),ri=rest.reduce((a,v,g)=>a*rc[g]+v,0),rn=rc.reduce((a,b)=>a*b,1);
  return mix(COLORS[c[0]%COLORS.length],rn>1?ri/(rn-1)*0.5:0)}
function primaryIxOfPe(L,pe){if(L.primaryIx)return L.primaryIx(pe);return L.peIx(pe.map((v,g)=>L.replicate.includes(g)?0:v))}

// ---------- text ----------
function brief(a){return a.length>12?`${a.slice(0,8).join(", ")}, … (${a.length} sizes)`:a.join(", ")}
function pyTuple(a){return a.length===1?`(${a[0]},)`:`(${a.join(", ")})`}
function ruleRepr(r){const c=r.c;if(c.kind==="block")return `Block(axis=${r.axis}, parts=${r.sizes.length})`;
  if(c.sizes)return `UnevenBlock(axis=${r.axis}, sizes=${pyTuple(c.sizes)})`;
  return `UnevenBlock(axis=${r.axis}, parts=${r.sizes.length}, policy='${c.policy||"balanced"}')`}
function gridRepr(g){return g.length>1?`Grid(${pyTuple(g)})`:`Grid(${g[0]})`}
function mappingRepr(L){
  const rep=L.replicate.length?`, replicate=[${L.replicate.join(", ")}]`:"";
  if(L.placement){if(!L.rules.length&&L.replicate.length===L.grid.length)return `Replicate(${gridRepr(L.grid)})`;
    return `Map(${gridRepr(L.grid)}, {${L.place.map(([k,g])=>`${k}: ${g}`).join(", ")}}${rep})`}
  if(L.table)return `TableMap(${gridRepr(L.grid)}, [${L.table.join(", ")}]${rep})`;
  return `OwnerMap(${gridRepr(L.grid)}, {${L.exprs.map((e,g)=>e?`${g}: '${strE(e)}'`:null).filter(Boolean).join(", ")}}${rep})`}
function layoutRepr(entry,shape,lib,sep=" "){const L=build(Object.assign({},entry,{shape,library:null,boxes:null,table:null}));
  const extra=(entry.level?`, level="${entry.level}"`:"")+(entry.default?`, inner=${entry.default}`:"")+
    (Object.keys(entry.inner||{}).length?`, overrides={${Object.entries(entry.inner).map(([k,v])=>`${pyTuple(k.split(","))}: ${v}`).join(", ")}}`:"");
  return `Layout(${sep==" "?"":sep}Decomposition(${L.rules.map(ruleRepr).join(", ")}),${sep}${mappingRepr(L)}${extra.replace(/^, /,","+sep)})`}
function treePyText(spec){  // the library entries this tree uses, then the tree itself
  const lib=spec.library,used=[],shapes={};const visit=(entry,shape)=>{const L=build(Object.assign({},entry,{shape,library:null,boxes:null,table:null}));
    L.pids.forEach(pid=>{const key=pid.join(","),name=key in (entry.inner||{})?entry.inner[key]:entry.default;if(!name)return;
      const b=L.region(pid),sh=b.hi.map((h,i)=>h-b.lo[i]);if(!used.includes(name)){used.push(name);shapes[name]=sh;visit(lib[name],sh)}})};
  visit(spec,spec.shape);
  return used.slice().reverse().map(n=>`${n} = ${layoutRepr(lib[n],shapes[n],lib)}`).join("\n")+(used.length?"\n\n":"")+
    `tree = bind_tree(${spec.src||"matrix"}, ${layoutRepr(spec,spec.shape,lib,"\n    ")})`}
function treeAttrText(T){const lines=[`# whole tensor: ${attrText(T.root.L)}`],seen={};
  const walk=n=>n.pieces.forEach(p=>{if(!p.child||seen[p.name])return;seen[p.name]=1;lines.push(`# ${p.name}: ${attrText(p.child.L)}`);walk(p.child)});
  walk(T.root);return lines.join("\n")}
function pyText(L){return L.spec.library?treePyText(L.spec.tree||L.spec):`view = bind(${L.spec.src||"l2"}, Decomposition(${L.rules.map(ruleRepr).join(", ")}), ${mappingRepr(L)})`}
function attrText(L){
  if(L.spec.library&&window.__tree&&L.spec.boxes)return treeAttrText(window.__tree);
  const rr=L.rules.map(r=>r.c.kind==="block"?`block<axis = ${r.axis}, parts = ${r.sizes.length}>`:
    r.c.sizes?`uneven<axis = ${r.axis}, sizes = [${r.c.sizes.join(", ")}]>`:`uneven<axis = ${r.axis}, parts = ${r.sizes.length}, policy = ${r.c.policy||"balanced"}>`).join(", ");
  const head=`#dist.layout<shape = [${L.shape.join(", ")}], grid = [${L.grid.join(", ")}], decomp = [${rr}], `, rep=`replicate = [${L.replicate.map(g=>"g"+g).join(", ")}]>`;
  if(L.placement)return head+`place = [${L.place.map(([k,g])=>`${k} -> g${g}`).join(", ")}], `+rep;
  if(L.table)return head+`owner = table<[${L.table.join(", ")}]>, `+rep;
  return head+`owner = [${L.exprs.map((e,g)=>e?`g${g} = ${strE(e)}`:null).filter(Boolean).join(", ")}], `+rep}
function airText(L){
  if(L.spec.library)return "# A layout tree is not emitted to AIR yet. flatten() gives the nest view when every piece has the same inner layout.";
  if(L.spec.imports&&cur.air)return cur.air;          // irregular access: the ghost gather
  if(!L.placement||!L.uniform||(+L.spec.halo||0)>0)return cur.air||"# This layout is emitted with loops (owner maps) or one branch per size class\n# (uneven, halo), which the Python backend computes: air_backend.for_each_piece /\n# halo_load. python3 examples/gallery.py embeds the emitted code for each preset;\n# editing the layout here drops it.";
  const names=["tx","ty","tz"].slice(0,L.grid.length), src=L.spec.src||"l2", gOf=k=>(L.place.find(p=>p[0]===k)||[0,-1])[1];
  const sub=L.shape.map((n,a)=>{const k=L.rules.findIndex(r=>r.axis===a);if(k<0)return `0 : ${n}`;const b=L.rules[k].sizes[0],c=names[gOf(k)];return `${c}*${b} : ${c}*${b} + ${b}`}).join(", ");
  const herd=L.grid.map((n,g)=>{const p=L.place.find(p=>p[1]===g);if(!p)return `range(${n})`;const r=L.rules[p[0]];return `range(0, ${L.shape[r.axis]}, ${r.sizes[0]})`}).join(", ");
  const loc=L.shape.map((n,a)=>{const r=L.rules.find(r=>r.axis===a);return r?r.sizes[0]:n});
  const rep=L.replicate.filter(g=>L.grid[g]>1).map(g=>names[g]);
  return `with air.herd([${herd}]) as h:\n  @h.body\n  def _(${names.join(", ")}):\n    a = air.alloc([${loc.join(", ")}], f32, scope=h.private())\n    air.ops.load(a, ${src}[${sub}])`+
    (rep.length?`\n    # ${rep.join(", ")} not in the offset: every PE along it reads the same region (broadcast)`:"")+
    `\n\n# with distlayout:\n#   a = air_backend.alloc_local(view, f32, scope=h.private())\n#   air_backend.load_local(view, a, (${names.join(", ")}${names.length===1?",":""}))`}
function formula(L,idx,pi){
  if(L.describe)return L.describe(idx,pi);
  const pid=L.partOf(idx);
  if(L.spec.paths)return `element (${idx.join(", ")}) is on PE ${L.table[pid[0]]}: the path ${L.spec.paths[pid[0]]}, one PE coordinate per level.`;
  const pe=L.primaryOf(pid), hs=L.holdersOf(pid);
  const cut=L.rules.map((r,k)=>r.c.kind==="block"?`t${k} = ${idx[r.axis]} // ${r.sizes[0]} = ${pid[k]}`:`t${k} = ${pid[k]} (axis ${r.axis} cut at ${brief(r.sizes)})`);
  const map=L.table?[`table[${L.pidIx(pid)}] = ${L.table[L.pidIx(pid)]}`]:L.exprs.map((e,g)=>e?`g${g} = ${strE(e)} = ${evalE(e,pid)}`:null).filter(Boolean);
  return `element (${idx.join(", ")}) is in piece ${pname(pid)}, held by PE ${L.peIx(pe)}`+(hs.length>1?` and ${hs.length-1} replica${hs.length>2?"s":""}`:"")+
    `.  Piece: ${cut.join(", ")||"the whole tensor"}.  PE: ${map.join(", ")||"replicated, owner at 0"}.`;
}
function hint(L){return ""}

function fmtB(b){return b>=1024?(b/1024).toFixed(b%1024?1:0)+" KiB":b+" B"}

// ---------- drawing (SVG) ----------
function draw(L,el){  // el: {pic, stat, formula}; the playground's own elements by default
  el=el||{pic:$("pic"),stat:$("stat"),formula:$("formula")};
  const W=Math.min(1600,el.pic.clientWidth||1100), h=+L.spec.halo||0, bytes=+L.spec.bytes||4, budget=(+L.spec.kib||48)*1024;
  const rank=L.shape.length, ink="var(--ink)", muted="var(--muted)";
  const cap=(x,y,t)=>`<text x="${x}" y="${y}" font-size="12" font-weight="600" fill="${ink}">${t}</text>`;
  const sub=(x,y,t)=>`<text x="${x}" y="${y}" font-size="11.5" fill="${muted}">${t}</text>`;
  let s="";
  // the tensor's drawing grid (1-D tensors wrap into rows); the decomposition layout uses the same grid
  let rows,cols,at0;
  if(rank===1){const n=L.shape[0],b=L.rules.length?Math.max(...L.rules[0].sizes):n;const w=(b>=4&&b<=64)?b:b>64?64:Math.min(n,32);cols=Math.min(n,w);rows=Math.ceil(n/cols);at0=(r,c)=>r*cols+c<n?[r*cols+c]:null}
  else{rows=L.shape[0];cols=L.shape[1];at0=(r,c)=>[r,c]}
  let sr=Math.ceil(rows/48), sc=Math.ceil(cols/64);
  if(L.raster){const R=L.raster;sr=R.sr;sc=R.sc;if(rank===1){const n=L.shape[0],w0=R.wrap;at0=(r,c)=>r*w0+c<n?[r*w0+c]:null}rows=R.rows;cols=R.cols}  // sampled in Python
  else{rows=Math.ceil(rows/sr);cols=Math.ceil(cols/sc)}
  const at=(r,c)=>at0(r*sr,c*sc);
  const pidAt=[], bc={};
  for(let r=0;r<rows;r++){pidAt.push([]);for(let c=0;c<cols;c++){const idx=at(r,c);if(!idx){pidAt[r].push(-1);continue}
    const pi=L.raster?L.raster.cells[r*cols+c]:L.pidIx(L.partOf(idx));pidAt[r].push(pi);const q=bc[pi]=bc[pi]||[c,r,c+1,r+1];q[0]=Math.min(q[0],c);q[1]=Math.min(q[1],r);q[2]=Math.max(q[2],c+1);q[3]=Math.max(q[3],r+1)}}
  const cutPath=(x0,y0,sx,sy,gap)=>{let d="";for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){const p0=pidAt[r][c];if(p0<0)continue;
    if(c+1<cols&&pidAt[r][c+1]>=0&&pidAt[r][c+1]!==p0){const x=x0+(c+1)*sx-gap/2;d+=`M${x},${y0+r*sy-gap/2}v${sy}`}
    if(r+1<rows&&pidAt[r+1][c]>=0&&pidAt[r+1][c]!==p0){const y=y0+(r+1)*sy-gap/2;d+=`M${x0+c*sx-gap/2},${y}h${sx}`}}return d};
  // ① decomposition layout: a scaled outline of the tensor with the cut lines, so it can be laid on the tensor
  const ty0=30, cc=Math.max(2,Math.min(18,Math.floor(320/cols),Math.floor(220/rows)));
  const ch=rank===1?Math.max(cc,Math.min(28,Math.floor(160/rows))):cc, tw0=cols*cc, th0=rows*ch;   // 1-D rows are not a real aspect: give them room
  s+=cap(0,14,"① Decomposition layout")+`<rect x="0.5" y="${ty0+.5}" width="${tw0}" height="${th0}" fill="var(--bg)" stroke="${ink}" stroke-width="1.2" rx="3"/>`;
  s+=`<path d="${cutPath(.5,ty0+.5,cc,ch,0)}" fill="none" stroke="${ink}" stroke-width="${cc>=6?1.4:.8}" stroke-dasharray="${cc>=6?"5 3":"2 2"}"/>`;
  Object.entries(bc).forEach(([pi,[c0,r0,c1,r1]])=>{const lab=pname(L.pids[+pi]);
    const fs=(r1-r0)*ch>=16?11:9.5;if((c1-c0)*cc>=lab.length*fs*0.62+4&&(r1-r0)*ch>=12)s+=`<text x="${(c0+c1)/2*cc}" y="${ty0+(r0+r1)/2*ch+fs*0.36}" font-size="${fs}" fill="${muted}" text-anchor="middle">${lab}</text>`});
  const outerLines=(x0,y0,sx,sy)=>rank<2?"":(L.spec.outer||[]).map(b=>`<rect x="${x0+b.lo[1]/sc*sx}" y="${y0+b.lo[0]/sr*sy}" width="${(b.hi[1]-b.lo[1])/sc*sx}" height="${(b.hi[0]-b.lo[0])/sr*sy}" fill="none" stroke="${ink}" stroke-width="2.4" pointer-events="none"/>`).join("");
  s+=outerLines(.5,ty0+.5,cc,ch);
  const T=L.tree||window.__tree;
  const rulesTxt=L.rulesTxt?L.rulesTxt:T?[`${T.root.pieces.length} outer pieces (solid lines)${T.root.spec.level?" in "+T.root.spec.level:""}`,`${[...new Set(T.leaves.map(l=>l.level).filter(Boolean))].join(", ")||"inner"}: ${new Set(T.root.pieces.map(p=>p.name)).size} inner layout${new Set(T.root.pieces.map(p=>p.name)).size===1?"":"s"} (dashed lines)`]:(L.rules.length?L.rules.map((r,k)=>r.c.sizes&&r.c.sizes.length>12?`t${k}: UnevenBlock(axis=${r.axis}, ${r.c.sizes.length} runs)`:`t${k}: ${ruleRepr(r)}`):["one piece"]);
  rulesTxt.forEach((t,k)=>s+=sub(0,ty0+th0+18+k*15,t));
  const tBottom=ty0+th0+18+(rulesTxt.length-1)*15;
  // ② the tensor: same cuts, colored by the owner PE of each piece; kept well apart from ①
  const TW=Math.max(tw0,200), X0=TW+130, AW=W-X0;
  const cs=Math.max(4,Math.min(30,Math.floor(AW/cols)-2)), gap=cs>8?2:1, step=cs+gap, tw=cols*step, th=rows*step;
  const y0=ty0, box={};
  s+=`<path d="M${tw0+28},${ty0+Math.min(th0,th)/2} H${X0-28}" stroke="${muted}" stroke-width="1.5" marker-end="url(#ahm)"/>`;
  const capT=`② Tensor ${L.shape.join(" × ")}`, axes=rank===1?"axis 0 →, in rows":"axis 0 ↓ · axis 1 →";
  s+=cap(X0,14,capT)+sub(X0+capT.length*7.4+10,14,axes+(sr>1||sc>1?` · sampled 1/${rank===1?sr*sc:[sr,sc].join(" × 1/")}`:""));
  for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){const idx=at(r,c);if(!idx)continue;
    const pi=pidAt[r][c],pid=L.pids[pi],own=L.peIx(L.primaryOf(pid));
    const x=X0+c*step,y=y0+r*step;const bb=box[pi]=box[pi]||[x,y,x,y];bb[0]=Math.min(bb[0],x);bb[1]=Math.min(bb[1],y);bb[2]=Math.max(bb[2],x+cs);bb[3]=Math.max(bb[3],y+cs);
    s+=`<rect class="el" data-i="${idx}" data-p="${pi}" data-o="${own}" x="${x}" y="${y}" width="${cs}" height="${cs}" rx="${cs>10?3:1}" fill="${peColor(L,own)}"/>`}
  if(cs>=8)s+=`<path d="${cutPath(X0,y0,step,step,gap)}" fill="none" stroke="${ink}" stroke-width="1.4" stroke-dasharray="5 3" pointer-events="none"/>`;
  s+=outerLines(X0-gap/2,y0-gap/2,step,step);
  Object.entries(box).forEach(([pi,[x1,y1,x2,y2]])=>{const lab=pname(L.pids[+pi]),lw=lab.length*7+10;if(x2-x1>=lw+4&&y2-y1>=16){
    const cx=(x1+x2)/2,cy=(y1+y2)/2;
    s+=`<g pointer-events="none"><rect x="${cx-lw/2}" y="${cy-9}" width="${lw}" height="18" rx="9" fill="rgba(23,37,60,.78)"/><text x="${cx}" y="${cy+4}" font-size="11.5" font-weight="700" fill="#fff" text-anchor="middle">${lab}</text></g>`}});
  // ③ PE grid
  const coll=!!L.collapsed, units=L.spec.kib===null, fmtV=units?(b=>`${b} el`):fmtB;   // a document counts elements, no budget
  const G=L.grid, gr=coll?0:G.length>1?G.slice(0,-1).reduce((a,b)=>a*b,1):1, gc=G[G.length-1], halo=h&&L.maxPieces<=1;
  const bw=Math.max(104,Math.min(160,Math.floor((W-8)/gc)-12)), bh=58, bg=halo?34:12, py=Math.max(y0+th,tBottom)+48;
  const rr=L.replicate.filter(g=>L.grid[g]>1);
  if(coll)s+=sub(0,py+4,`${L.pes.length} workers: cards collapsed (more than ${L.collapsed}); select a worker by search or in the tensor`);
  s+=cap(0,py-14,`③ Mapping layout · grid ${G.join(" × ")}`)+sub(220,py-14,[halo?`halo ${h}`:"",rr.length?`replicated over ${rr.map(g=>"g"+g).join(", ")}`:""].filter(Boolean).join(" · "));
  const pos={};let maxB=0,over=0;
  (coll?[]:L.pes).forEach(pe=>{const i=L.peIx(pe),row=G.length>1?Math.floor(i/gc):0,col=i%gc,x=col*(bw+bg),y=py+row*(bh+bg);pos[i]=[x+bw/2,y+bh/2];
    const gh=L.spec.ghosts?L.spec.ghosts[i]:0;
    const ps=L.piecesAt(pe),pl=halo?plan(L,pe,h):null,b=((pl?vol(pl.req):ps.reduce((a,p)=>a+vol(L.region(p)),0))+gh)*bytes;maxB=Math.max(maxB,b);if(!units&&b>budget)over++;
    const frac=units?0:Math.min(1,b/budget),own=primaryIxOfPe(L,pe),col2=ps.length?peColor(L,own):"#B9C4D2";
    const label=ps.length===0?"empty":ps.length===1?pname(ps[0]):ps.length<=3?ps.map(pname).join(" "):`${ps.length} pieces`;
    const owned=ps.reduce((a,p)=>a+vol(L.region(p)),0);
    const regs=gh||ps.length>3?`${owned} owned${gh?` + ${gh} ghosts`:""}`:ps.length===0?"—":ps.length===1?rstr(L.region(ps[0])):ps.slice(0,2).map(p=>rstr(L.region(p))).join(" ")+(ps.length>2?" …":"");
    s+=`<g class="pe" data-o="${own}" data-pe="${i}"><rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="7" fill="${col2}" ${L.isPrimary(pe)?"":`fill-opacity=".55"`}/>`+
      `<text x="${x+8}" y="${y+16}" font-size="12" font-weight="700" fill="#fff">${L.cardName?L.cardName(pe):"PE "+i} ← ${label}${L.isPrimary(pe)?"":" · replica"}</text>`+
      `<text x="${x+8}" y="${y+31}" font-size="10.5" fill="#fff">${regs}</text>`+
      `<rect x="${x+8}" y="${y+40}" width="${bw-52}" height="8" rx="3" fill="rgba(255,255,255,.35)"/>`+
      `<rect x="${x+8}" y="${y+40}" width="${(bw-52)*frac}" height="8" rx="3" fill="${b>budget?"#17253C":"#fff"}"/>`+
      `<text x="${x+bw-8}" y="${y+48}" font-size="10" font-weight="${b>budget?700:400}" fill="#fff" text-anchor="end">${!units&&b>budget?"✕ ":""}${fmtV(b)}</text>`+
      `<title>${L.wname?L.wname(i):`PE ${i} (${pe})`} holds ${ps.map(p=>pname(p)+" "+rstr(L.region(p))).join(", ")||"nothing"}${pl?`, needs ${rstr(pl.req)}`:""}: ${fmtV(b)}${units?"":" of "+fmtB(budget)}</title></g>`});
  let arrows="";const pair={},wn=i=>L.wname?L.wname(i):"PE "+i;
  if(halo)L.pes.forEach(pe=>{const dst=L.peIx(pe),pl=plan(L,pe,h);if(!pl)return;pl.pieces.filter(p=>!p.local).forEach(p=>{const a=Math.min(p.src,dst),b=Math.max(p.src,dst),k=a+"-"+b;
    pair[k]=pair[k]||{a,b,n:0,dirs:new Set()};pair[k].n+=vol(p.r);pair[k].dirs.add(p.src===a?"ab":"ba")})});
  if(!halo&&!coll&&L.spec.imports)L.spec.imports.forEach(([dst,src,n])=>{const a=Math.min(src,dst),b=Math.max(src,dst),k=a+"-"+b;
    pair[k]=pair[k]||{a,b,n:0,dirs:new Set()};pair[k].n+=n;pair[k].dirs.add(src===a?"ab":"ba")});
  const edge=(x,y,dx,dy)=>{const t=Math.min(Math.abs(dx)>1e-9?(bw/2+4)/Math.abs(dx):1e9,Math.abs(dy)>1e-9?(bh/2+4)/Math.abs(dy):1e9);return [x+dx*t,y+dy*t]};
  const arcs=!halo&&!!L.spec.imports&&G.length===1;let arcDepth=0;
  if(arcs)Object.values(pair).forEach(({a,b,n,dirs})=>{const [x1,y1]=pos[a],[x2]=pos[b],yb=y1+bh/2+3,d=14+12*Math.abs(b-a);arcDepth=Math.max(arcDepth,d);
    arrows+=`<path d="M${x1},${yb} Q${(x1+x2)/2},${yb+2*d} ${x2},${yb}" fill="none" stroke="#D95455" stroke-width="${Math.min(3,1+n/12)}" ${dirs.has("ab")?'marker-end="url(#ah)"':""} ${dirs.has("ba")?'marker-start="url(#ah2)"':""}><title>${wn(a)} ⇄ ${wn(b)}: ${n} ${L.spec.importsWord||"ghost"} elements</title></path>`});
  else Object.values(pair).forEach(({a,b,n,dirs})=>{const [x1,y1]=pos[a],[x2,y2]=pos[b],dx=x2-x1,dy=y2-y1;
    const [sx,sy]=edge(x1,y1,dx,dy),[ex,ey]=edge(x2,y2,-dx,-dy),diag=Math.abs(dx)>1&&Math.abs(dy)>1;
    arrows+=`<line x1="${sx}" y1="${sy}" x2="${ex}" y2="${ey}" stroke="#D95455" stroke-width="${diag?1.2:2.2}" ${diag?'stroke-dasharray="4 3"':""} ${dirs.has("ab")?'marker-end="url(#ah)"':""} ${dirs.has("ba")?'marker-start="url(#ah2)"':""}><title>${wn(a)} ⇄ ${wn(b)}: ${n} ${halo?"halo":L.spec.importsWord||"ghost"} elements</title></line>`});
  let H=py+gr*(bh+bg)+4+arcDepth+(coll?16:0), PW=Math.max(X0+tw,X0+330,gc*(bw+bg),TW);   // room for the captions
  // ④ graph view: mesh nodes at their positions, colored by owner; cut edges dashed red
  const gv=L.spec.graph;
  if(gv&&rank===1){const P=gv.pos,mx=Math.max(...P.map(p=>p[0])),my=Math.max(...P.map(p=>p[1])),sp=Math.max(14,Math.min(34,Math.floor((W-20)/(my+1)))),gy=H+46;
    const own=P.map((_,id)=>L.peIx(L.primaryOf(L.partOf([id])))),X=id=>10+P[id][1]*sp,Y=id=>gy+P[id][0]*sp;
    let cutN=0,es="";gv.edges.forEach(([u,v])=>{const cut=own[u]!==own[v];if(cut)cutN++;
      es+=`<line x1="${X(u)}" y1="${Y(u)}" x2="${X(v)}" y2="${Y(v)}" stroke="${cut?"#D95455":"var(--line)"}" stroke-width="${cut?1.6:1.2}" ${cut?'stroke-dasharray="4 3"':""}/>`});
    s+=cap(0,gy-24,"④ Graph")+sub(80,gy-24,`${cutN} cut edges`)+es;
    P.forEach((_,id)=>{s+=`<circle class="el" data-i="${id}" data-o="${own[id]}" cx="${X(id)}" cy="${Y(id)}" r="${Math.max(4,sp*0.28)}" fill="${peColor(L,own[id])}" stroke="var(--bg)" stroke-width="1.2"><title>id ${id} → PE ${own[id]}</title></circle>`});
    H=gy+mx*sp+20;PW=Math.max(PW,20+my*sp)}
  // ④ tree: the tensor, then each level's pieces, then the leaf PEs; hover a leaf to see its elements
  if(T){const leaves=[...new Map(T.leaves.map(l=>[l.path.join(),l])).values()],nl=leaves.length,gy=H+46,cw=Math.min(90,Math.max(44,Math.floor((W-20)/nl))),depth=Math.max(...leaves.map(l=>l.path.length));
    const rowY=d=>gy+d*54,xs={};leaves.forEach((l,i)=>xs[l.path.join()]=10+i*cw+cw/2);
    const xOf=path=>{const ks=leaves.filter(l=>l.path.slice(0,path.length).join()===path.join());return (xs[ks[0].path.join()]+xs[ks[ks.length-1].path.join()])/2};
    const node=(x,y,w,txt,fill,own,title)=>`<g class="${own!==null?"pe":""}" data-o="${own===null?"":own}"><rect x="${x-w/2}" y="${y-11}" width="${w}" height="22" rx="6" fill="${fill}" stroke="var(--line)"/><text x="${x}" y="${y+4}" font-size="10.5" font-weight="600" fill="${own!==null?"#fff":ink}" text-anchor="middle">${txt}</text>${title?`<title>${title}</title>`:""}</g>`;
    s+=cap(0,gy-24,"④ Tree")+sub(60,gy-24,`a PE is a path of ${depth} coordinates`);
    let t="";const rootX=xOf([]);t+=node(rootX,rowY(0),130,`tensor ${L.shape.join(" × ")}`,"var(--bg)",null,"");
    const drawn={},walk=(n,path,off)=>n.pieces.forEach(p=>{const pth=path.concat([p.pe]),y=rowY(pth.length),x=xOf(pth),px=xOf(path),py=rowY(path.length);
      t+=`<line x1="${px}" y1="${py+11}" x2="${x}" y2="${y-11}" stroke="var(--line)"/>`;
      const lo=p.box.lo.map((v,i)=>v+off[i]),hi=p.box.hi.map((v,i)=>v+off[i]);
      if(p.child){t+=node(x,y,Math.max(60,cw*Math.max(1,leaves.filter(l=>l.path.slice(0,pth.length).join()===pth.join()).length)-8),(()=>{const full=`${pname(p.pid)} · ${p.name}`,room=cw*leaves.filter(l=>l.path.slice(0,pth.length).join()===pth.join()).length-8;return full.length*6.2<=room?full:pname(p.pid)})(),"var(--bg)",null,`${p.name}, PE (${p.pe.join(",")}): ${rstr({lo,hi})}`);walk(p.child,pth,T.global?off:lo)}
      else if(!drawn[pth.join()]){drawn[pth.join()]=1;const ix=L.table[T.leaves.findIndex(l=>l.path.join()===pth.join())];t+=node(x,y,cw-6,`PE ${ix}`,peColor(L,ix),ix,`${pth.map(pe=>"("+pe.join(",")+")").join(" → ")}: ${rstr({lo,hi})}`)}});
    walk(T.root,[],L.shape.map(()=>0));s+=t;H=rowY(depth)+24;PW=Math.max(PW,20+nl*cw)}
  else if(L.treeSummary){const S=L.treeSummary,gy=H+46;   // a large tree: a labelled summary instead of the panel; every fact stays in the document
    s+=cap(0,gy-24,"④ Tree")+sub(60,gy-24,`summarised: ${S.paths} leaf worker paths (more than ${S.over}); the tree panel is not drawn`);
    S.levels.forEach((t,k)=>s+=sub(0,gy+k*15,t));s+=sub(0,gy+S.levels.length*15,"select a worker by search or in the tensor to see its path");H=gy+S.levels.length*15+24}
  const mk=(id,d,rx)=>`<marker id="${id}" viewBox="0 0 10 10" refX="${rx}" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="${d}" fill="${id==="ahm"?"#52657B":"#D95455"}"/></marker>`;
  el.pic.innerHTML=`<div style="overflow-x:auto"><svg xmlns="http://www.w3.org/2000/svg" width="${PW}" height="${H}" viewBox="0 0 ${PW} ${H}"><defs>${mk("ah","M0,0L10,5L0,10z",8)}${mk("ah2","M10,0L0,5L10,10z",2)}${mk("ahm","M0,0L10,5L0,10z",8)}</defs>${s}${arrows}</svg></div>`;
  L.maxB=maxB;
  const fit=over?`<b style="color:var(--comm)">${over} PE${over>1?"s":""} over budget</b>`:`<b style="color:var(--ok)">fits</b>`;
  const cap_=Object.assign({},L.spec.capacity||{},{L1:budget});
  if(units)el.stat.innerHTML=`${L.pes.length} worker${L.pes.length===1?"":"s"} · fullest holds ${maxB} element${maxB===1?"":"s"}`+(coll?" · cards collapsed":"");
  else if(T)el.stat.innerHTML=Object.entries(treeLevels(T.root,bytes,{})).map(([lv,b])=>{const c=cap_[lv];return `${lv}: fullest ${fmtB(b)}`+(c?` of ${fmtB(c)} · `+(b<=c?`<b style="color:var(--ok)">fits</b>`:`<b style="color:var(--comm)">needs a split of ${Math.ceil(b/c)}</b>`):"")}).join(" &nbsp; ");
  else  el.stat.innerHTML=`max ${fmtB(maxB)} / PE of ${fmtB(budget)} · ${fit}`+(pinned?` · vs A (${pinned.name}): ${fmtB(pinned.maxB)} / PE → ${maxB<=pinned.maxB?(pinned.maxB/maxB).toFixed(2)+"× less":(maxB/pinned.maxB).toFixed(2)+"× more"}`:"");
  const svgEl=el.pic.querySelector("svg");
  const over_=e=>el.hover?el.hover(e):hl(+e.dataset.o), out_=()=>el.leave?el.leave():unhl();   // a document links several pictures
  svgEl.querySelectorAll(".el").forEach(e=>{e.onmouseenter=()=>{over_(e);el.formula.textContent=formula(L,e.dataset.i.split(",").map(Number),+e.dataset.p)};e.onmouseleave=out_});
  svgEl.querySelectorAll(".pe").forEach(e=>{e.onmouseenter=()=>over_(e);e.onmouseleave=out_});
  function hl(o){svgEl.querySelectorAll(".el,.pe").forEach(e=>e.style.opacity=+e.dataset.o===o?1:.2)}
  function unhl(){svgEl.querySelectorAll(".el,.pe").forEach(e=>e.style.opacity="");el.formula.textContent=hint(L)}
  el.formula.textContent=hint(L);
  return svgEl;
}
function svgFile(s,name){  // download one picture as a standalone SVG
  const css=getComputedStyle(document.documentElement),v=(n,d)=>css.getPropertyValue(n).trim()||d;
  const txt=new XMLSerializer().serializeToString(s).replace(/var\(--muted\)/g,v("--muted","#52657B")).replace(/var\(--ink\)/g,v("--ink","#17253C")).replace(/var\(--bg\)/g,v("--bg","#FFFFFF"));
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([txt],{type:"image/svg+xml"}));a.download=String(name).replace(/\W+/g,"_")+".svg";a.click()}

// ---------- documents: facts resolved in Python (distlayout.viz.visualize); the page only looks them up ----------
function esc(t){return String(t).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c])}
function cstr(c){return "("+c.join(",")+")"}
function pathKey(path){return path.map(c=>c.join(",")).join("/")}
function pathName(path){return path.map(cstr).join("/")}
function idName(id){return id.length===1?String(id[0]):cstr(id)}
function docLayout(Lr,large,treeLarge){  // one layer of the document as the drawing's layout object
  const flat=Lr.kind==="flat", leaves=[];
  if(flat)Lr.root.pieces.forEach(p=>leaves.push({name:pname(p.id),region:p.region,primary:[p.primary],holders:p.holders.map(h=>[h])}));
  else{const walk=(node,prefix,name)=>node.pieces.forEach(p=>{const nm=name?name+"/"+idName(p.id):pname(p.id);
      if(p.child)walk(p.child,prefix.concat([p.primary]),nm);
      else leaves.push({name:nm,region:p.region,primary:prefix.concat([p.primary]),holders:p.holders.map(h=>prefix.concat([h]))})});
    walk(Lr.root,[],"")}
  const grid=flat?Lr.root.grid:Lr.card_grid, peIx=c=>c.reduce((a,v,g)=>a*grid[g]+v,0);
  const unl=ix=>{const c=[];for(let g=grid.length-1;g>=0;g--){c.unshift(ix%grid[g]);ix=Math.floor(ix/grid[g])}return c};
  const ixOfKey={}, nameOfIx={};
  let pes;
  if(flat){pes=prod(grid.map(n=>[...Array(n).keys()]));pes.forEach(pe=>{ixOfKey[pathKey([pe])]=peIx(pe);nameOfIx[peIx(pe)]=cstr(pe)})}
  else{pes=Lr.card_cells.map(unl);Lr.paths.forEach((pth,k)=>{ixOfKey[pathKey(pth)]=Lr.card_cells[k];nameOfIx[Lr.card_cells[k]]=pathName(pth)})}
  const ixOf=path=>ixOfKey[pathKey(path)];
  const pids=leaves.map((l,k)=>{const a=[k];a.name=l.name;return a});
  const primIx=leaves.map(l=>ixOf(l.primary)), holdIx=leaves.map(l=>l.holders.map(ixOf)), at={}, primaryAt={};
  pes.forEach(pe=>at[peIx(pe)]=[]);
  leaves.forEach((l,k)=>{holdIx[k].forEach(ix=>at[ix].push(pids[k]));primaryAt[primIx[k]]=true});
  const prim=[...new Set(primIx)].sort((a,b)=>a-b), primRank={};prim.forEach((p,i)=>primRank[p]=i);
  let tree=null;
  if(!flat){const conv=node=>({spec:{level:node.level===null?"":esc(node.level)},pieces:[].concat(...node.pieces.map(p=>{const pid=[0];pid.name=pname(p.id);
      return p.child?[{pid,box:p.region,pe:p.primary,child:conv(p.child),name:esc(p.child.level===null?"":p.child.level)}]:p.holders.map(h=>({pid,box:p.region,pe:h,child:null,name:""}))}))});
    if(!Lr.tree_collapsed)tree={root:conv(Lr.root),leaves:Lr.paths.map(p=>({path:p,level:""})),global:true}}
  const levels=[];if(!flat){let n=Lr.root;while(n){levels.push(n.level===null?"·":n.level);const c=n.pieces.find(p=>p.child);n=c?c.child:null}}
  const perDepth=[];if(!flat){const cnt=(node,d)=>{perDepth[d]=(perDepth[d]||0)+node.pieces.length;node.pieces.forEach(p=>p.child&&cnt(p.child,d+1))};cnt(Lr.root,0)}
  const rep=flat?Lr.root.replicate.filter(g=>grid[g]>1):[];
  const L={spec:{halo:0,bytes:1,kib:null,outer:flat?[]:Lr.root.pieces.map(p=>p.region),imports:null,importsWord:"moved"},
    shape:Lr.shape,grid,rules:[],counts:[leaves.length],exprs:[],table:flat?null:Lr.card_cells,replicate:flat?Lr.root.replicate:[],pids,
    region:pid=>leaves[pid[0]].region,partOf:null,pidIx:pid=>pid[0],peIx,pes,primaryOf:pid=>unl(primIx[pid[0]]),
    holdersOf:pid=>holdIx[pid[0]].map(unl),isPrimary:pe=>{const ix=peIx(pe);return !!primaryAt[ix]||at[ix].length===0},
    piecesAt:pe=>at[peIx(pe)]||[],maxPieces:Math.max(0,...Object.values(at).map(v=>v.length)),uniform:false,placement:false,place:null,prim,primRank,
    raster:Lr.raster,collapsed:Lr.collapsed?large:0,tree,
    treeSummary:!flat&&Lr.tree_collapsed?{over:treeLarge,paths:Lr.paths.length,levels:levels.map((lv,d)=>`${esc(lv)}: ${perDepth[d]||0} piece${perDepth[d]===1?"":"s"}`)}:null,
    rulesTxt:flat?[esc(`${leaves.length} piece${leaves.length===1?"":"s"} on worker grid ${grid.join(" × ")}`+(rep.length?` · replicated over ${rep.map(g=>"g"+g).join(", ")}`:"")),"cut and map evaluated in Python"]
      :[esc(`${levels.length} levels: ${levels.join(" → ")}`),esc(`${leaves.length} leaf pieces · ${Lr.paths.length} leaf workers (paths)`)],
    describe:(idx,pi)=>{const l=leaves[pi];return `element (${idx.join(", ")}) · piece ${l.name} ${rstr(l.region)} · primary ${pathName(l.primary)}`+(l.holders.length>1?` · holders ${l.holders.map(pathName).join(" ")}`:"")},
    wname:ix=>nameOfIx[ix]===undefined?"worker "+ix:nameOfIx[ix],cardName:pe=>nameOfIx[peIx(pe)],
    primaryIx:pe=>{const ix=peIx(pe);if(primaryAt[ix]||!at[ix].length)return ix;return primIx[at[ix][0][0]]}};
  return {L,leaves,primIx,holdIx,ixOf,nameOfIx,flat};
}
function docMode(D){
  document.querySelector(".main").style.display="none";document.querySelector(".codecard").style.display="none";$("presets").style.display="none";
  const root=$("doc");root.hidden=false;
  const large=(D.limits||{}).large||4096, treeLarge=(D.limits||{}).tree||256, byId={}, groupOf={}, layers={}, outlines={};
  D.worker_groups.forEach(g=>g.layers.forEach(id=>groupOf[id]=g.id));
  D.layers.forEach(Lr=>{byId[Lr.id]=Lr;if(!groupOf[Lr.id])groupOf[Lr.id]="own:"+Lr.id});
  let sel=null;   // {kind:"worker",group,ix,layer} or {kind:"piece",layer,pi}
  // --- page skeleton: controls, diagnostics, layers, relations ---
  let h=`<div class="card dctl"><span class="lbl">Layers</span>`+D.layers.map(Lr=>`<label class="chk"><input type="checkbox" checked data-show="${esc(Lr.id)}">${esc(Lr.label)}</label>`).join("")+
    `<input id="dsearch" class="mono" placeholder="search a worker (1,0) or a piece P(1,0)"><span class="stat" id="dfound"></span></div>`;
  if(D.diagnostics.length)h+=`<div class="card dlist" id="ddiag"><h2>Diagnostics</h2>`+D.diagnostics.map(d=>`<div class="diag"><b>${esc(d.origin)}</b> · ${esc(d.type)}${d.layer!==null?` · layer ${esc(d.layer)}`:""}<pre class="dtext">${esc(d.text)}</pre></div>`).join("")+`</div>`;
  if(D.worker_groups.length)h+=`<p class="note">Linked worker domains (shared_workers): `+D.worker_groups.map(g=>`${esc(g.domain)}: ${g.layers.map(id=>esc(byId[id].label)).join(", ")}`).join(" · ")+`. Selecting a worker selects it in every linked layer.</p>`;
  D.layers.forEach(Lr=>{const pr=D.problems.filter(p=>p.layer===Lr.id),t=Lr.text;
    h+=`<div class="card dlayer" data-layer="${esc(Lr.id)}"><h2>${esc(Lr.label)} <span class="stat">${esc(Lr.kind)} · id ${esc(Lr.id)}</span></h2>`+
      `<div class="dpic"></div><div class="formula dformula"></div><div class="bar"><button class="btn dsvg">Export SVG</button><span class="stat dstat"></span></div>`+
      `<div class="dsel note"></div>`+
      (pr.length?`<div class="dlist"><h3>Placement problems (${pr.length})</h3>`+pr.map((p,k)=>`<div class="prob" data-k="${k}">${esc(p.text)}</div>`).join("")+`</div>`:"")+
      `<details><summary>Text</summary>`+(t.python_runnable?`<h3>Python (runnable: rebuilds this layout)</h3><pre class="dcode">${esc(t.python)}</pre>`:`<h3>Description (not runnable Python)</h3><pre class="dcode">${esc(t.repr)}</pre>`)+
      (t.attr!==null?`<h3>#dist.layout</h3><pre class="dcode">${esc(t.attr)}</pre>`:"")+`</details></div>`});
  if(D.relations.length)h+=`<div class="card dlist" id="drel"><h2>Relations</h2>`+D.relations.map(r=>{const remote=r.plans.reduce((a,e)=>a+e.transfers.filter(t=>!t.local).length,0),local=r.plans.reduce((a,e)=>a+e.transfers.filter(t=>t.local).length,0),none=r.plans.filter(e=>e.request===null).length;
      return `<div class="rel" data-rel="${esc(r.id)}"><label class="chk"><input type="checkbox" data-arrows="${esc(r.id)}">arrows</label> <b>${esc(r.label)}</b> <span class="stat">${esc(r.kind||"no plans")} · requested at ${esc(byId[r.at].label)} · made on ${esc(byId[r.source].label)} · ${r.plans.length} plan entries (${none} clipped to nothing) · ${local} local and ${remote} remote parts</span><div class="relsel note"></div></div>`}).join("")+
      `<p class="note">Arrows are drawn on the layer the plans are made on: from the holder (src) to the requesting worker, summed per pair over remote parts. Select a worker to see its plans; its requests are outlined.</p></div>`;
  root.innerHTML=h;
  D.layers.forEach(Lr=>{const card=root.querySelector(`.dlayer[data-layer="${CSS.escape(Lr.id)}"]`),X=docLayout(Lr,large,treeLarge);
    layers[Lr.id]=Object.assign(X,{Lr,card,el:{pic:card.querySelector(".dpic"),stat:card.querySelector(".dstat"),formula:card.querySelector(".dformula"),
      hover:e=>show(targetOf(Lr.id,e)),leave:()=>show(sel)}});
    card.querySelector(".dsvg").onclick=()=>{const s=card.querySelector(".dpic svg");if(s)svgFile(s,Lr.label)};
    card.querySelectorAll(".prob").forEach(div=>div.onclick=()=>{const p=D.problems.filter(q=>q.layer===Lr.id)[+div.dataset.k],ix=layers[Lr.id].ixOf(p.path);
      if(ix!==undefined)select({kind:"worker",group:groupOf[Lr.id],ix,layer:Lr.id})})});
  root.querySelectorAll("input[data-show]").forEach(c=>c.onchange=()=>{layers[c.dataset.show].card.style.display=c.checked?"":"none"});
  root.querySelectorAll("input[data-arrows]").forEach(c=>c.onchange=()=>{const r=D.relations.find(x=>x.id===c.dataset.arrows);paint(r.source)});
  $("dsearch").onchange=$("dsearch").oninput=()=>{const q=$("dsearch").value.replace(/\s+/g,"");if(!q){$("dfound").textContent="";select(null);return}
    for(const Lr of D.layers){const X=layers[Lr.id];
      for(const ix in X.nameOfIx)if(X.nameOfIx[ix]===q){$("dfound").textContent=`worker ${q} in ${Lr.label}`;select({kind:"worker",group:groupOf[Lr.id],ix:+ix,layer:Lr.id});return}
      const pi=X.leaves.findIndex(l=>l.name===q);if(pi>=0){$("dfound").textContent=`piece ${q} in ${Lr.label}`;select({kind:"piece",layer:Lr.id,pi});return}}
    $("dfound").textContent="no worker or piece named "+q};
  function targetOf(id,e){const d=e.dataset;if(d.pe!==undefined)return {kind:"worker",group:groupOf[id],ix:+d.pe,layer:id};
    if(d.p!==undefined)return {kind:"worker",group:groupOf[id],ix:+d.o,layer:id};
    return d.o!==undefined&&d.o!==""?{kind:"worker",group:groupOf[id],ix:+d.o,layer:id}:null}
  function show(t){  // highlight a worker in its linked layers, or one piece and its holders
    Object.values(layers).forEach(X=>{const s=X.el.pic.querySelector("svg");if(!s)return;const id=X.Lr.id;
      const on=!t?null:t.kind==="worker"?(groupOf[id]===t.group?t.ix:undefined):(t.layer===id?t:undefined);
      s.querySelectorAll(".el,.pe").forEach(e=>{if(on===null){e.style.opacity="";return}if(on===undefined){e.style.opacity="";return}
        const d=e.dataset;let lit;
        if(t.kind==="worker")lit=d.pe!==undefined?+d.pe===on:d.p!==undefined?X.holdIx[+d.p].includes(on):+d.o===on;
        else lit=d.p!==undefined?+d.p===t.pi:d.pe!==undefined?X.holdIx[t.pi].includes(+d.pe):X.holdIx[t.pi].includes(+d.o);
        e.style.opacity=lit?1:.2})})}
  function select(t){if(t&&sel&&t.kind===sel.kind&&t.ix===sel.ix&&t.pi===sel.pi&&(t.kind==="worker"?t.group===sel.group:t.layer===sel.layer))t=null;
    sel=t;details();D.relations.forEach(r=>outlines[r.source]=null);relDetails();Object.keys(layers).forEach(paint);show(sel)}
  function details(){Object.values(layers).forEach(X=>{const box=X.card.querySelector(".dsel"),id=X.Lr.id;box.textContent="";if(!sel)return;
    if(sel.kind==="worker"&&groupOf[id]===sel.group){const name=X.nameOfIx[sel.ix];if(name===undefined)return;
      const held=X.leaves.map((l,k)=>[l,k]).filter(([,k])=>X.holdIx[k].includes(sel.ix));
      box.textContent=`worker ${name} holds `+(held.length?held.map(([l,k])=>`${l.name} ${rstr(l.region)} (${X.primIx[k]===sel.ix?"primary":"replica"})`).join(", "):"nothing")}
    else if(sel.kind==="piece"&&sel.layer===id){const l=X.leaves[sel.pi];box.textContent=`piece ${l.name} ${rstr(l.region)}: primary ${pathName(l.primary)}, holders ${l.holders.map(pathName).join(" ")}`}})}
  function relDetails(){D.relations.forEach(r=>{const box=root.querySelector(`.rel[data-rel="${CSS.escape(r.id)}"] .relsel`);box.textContent="";
    if(!sel||sel.kind!=="worker"||groupOf[r.at]!==sel.group)return;const X=layers[r.at],w=X.nameOfIx[sel.ix];if(w===undefined)return;
    const mine=r.plans.filter(e=>X.ixOf([e.worker])===sel.ix);
    const line=e=>{const where=r.kind==="read"?`box ${e.index[0]}, offset ${e.index[1]}`+(r.offsets?` ${cstr(r.offsets[e.index[1]])}`:""):`owned region ${e.index[0]}`;
      if(e.request===null)return `${where}: nothing inside the domain (None)`;
      return `${where}: request ${rstr(e.request)} ← `+e.transfers.map(t=>`${rstr(t.region)} at ${cstr(t.dst_offset)} ${t.local?"local":"from "+cstr(t.src)}`).join("; ")};
    box.textContent=`worker ${w}: `+(mine.length?"":"no plans");mine.forEach(e=>{const d=document.createElement("div");d.textContent=line(e);box.appendChild(d)});
    const reqs=mine.filter(e=>e.request!==null).map(e=>e.request);outlines[r.source]=(outlines[r.source]||[]).concat(reqs)})}
  function paint(id){const X=layers[id],L=X.L;
    if(X.flat){L.spec.outer=outlines[id]||[];const pairs=[];
      D.relations.forEach(r=>{const c=root.querySelector(`input[data-arrows="${CSS.escape(r.id)}"]`);if(r.source!==id||!c||!c.checked)return;
        const A=layers[r.at];r.plans.forEach(e=>e.transfers.forEach(t=>{if(!t.local)pairs.push([A.ixOf([e.worker]),X.ixOf([t.src]),vol(t.region)])}))});
      L.spec.imports=pairs.length?pairs:null}
    draw(L,X.el);const s=X.el.pic.querySelector("svg");
    s.querySelectorAll(".el,.pe").forEach(e=>e.onclick=()=>{const t=targetOf(id,e);if(t)select(t)})}
  window.__doc={D,layers,select,show:()=>sel,paint};
  Object.keys(layers).forEach(paint);
}

// ---------- UI ----------
function parseList(v){return v.split(/[x×,\s]+/).filter(Boolean).map(Number)}
function syncForm(){
  const box=$("cuts");box.innerHTML="";
  cur.shape.forEach((n,a)=>{const c=cur.cuts.find(c=>c.axis===a),kind=c?c.kind:"whole";
    box.insertAdjacentHTML("beforeend",`<div class="row3"><div><label>Tensor axis ${a} (${n})</label><select data-a="${a}">${["whole","block","uneven"].map(k=>`<option ${k===kind?"selected":""}>${k}</option>`).join("")}</select></div>`+
      `<div><label>pieces</label><input type="number" min="1" data-p="${a}" value="${c?c.parts:1}" ${c?"":"disabled"}></div></div>`+
      (kind==="uneven"?`<div class="row3"><div><label>sizes</label><input class="mono" data-s="${a}" placeholder="e.g. 3, 7" value="${c&&c.sizes?c.sizes.join(", "):""}"></div>`+
        `<div><label>policy</label><select data-pol="${a}" ${c&&c.sizes?"disabled":""}>${["balanced","tail"].map(k=>`<option ${k===(c.policy||"balanced")?"selected":""}>${k}</option>`).join("")}</select></div></div>`:""))});
  box.querySelectorAll("select").forEach(sel=>sel.onchange=()=>{const a=+sel.dataset.a,k=sel.value;cur.cuts=cur.cuts.filter(c=>c.axis!==a);
    if(k!=="whole"){const ncut=cur.cuts.length;cur.cuts.push({axis:a,kind:k,parts:cur.grid[Math.min(ncut,cur.grid.length-1)]||2,policy:"balanced"});cur.cuts.sort((x,y)=>x.axis-y.axis);
      const k2=cur.cuts.findIndex(c=>c.axis===a),g=Math.min(k2,cur.grid.length-1);if(!(cur.map[g]||"").trim())cur.map[g]="t"+k2}
    delete cur.mlir;delete cur.air;delete cur.imports;delete cur.ghosts;syncForm();render()});
  box.querySelectorAll("input[data-p]").forEach(inp=>inp.oninput=()=>{const c=cur.cuts.find(c=>c.axis===+inp.dataset.p);if(c){c.parts=+inp.value;delete c.sizes;
    const si=box.querySelector(`input[data-s="${c.axis}"]`);if(si)si.value="";const ps=box.querySelector(`select[data-pol="${c.axis}"]`);if(ps)ps.disabled=false;delete cur.mlir;delete cur.air;render()}});
  box.querySelectorAll("input[data-s]").forEach(inp=>inp.oninput=()=>{const c=cur.cuts.find(c=>c.axis===+inp.dataset.s);if(!c)return;
    const v=inp.value.split(/[,\s]+/).filter(Boolean).map(Number);const ps=box.querySelector(`select[data-pol="${c.axis}"]`);
    if(v.length){c.sizes=v;c.parts=v.length;const pi=box.querySelector(`input[data-p="${c.axis}"]`);if(pi)pi.value=v.length;if(ps)ps.disabled=true}else{delete c.sizes;if(ps)ps.disabled=false}
    delete cur.mlir;delete cur.air;render()});
  box.querySelectorAll("select[data-pol]").forEach(sel=>sel.onchange=()=>{const c=cur.cuts.find(c=>c.axis===+sel.dataset.pol);if(c){c.policy=sel.value;delete cur.mlir;delete cur.air;render()}});
  const mb=$("maps");mb.innerHTML="";
  if(cur.table){mb.innerHTML=`<label>Owner table: ${cur.table.length} runs</label>`;return}
  cur.grid.forEach((n,g)=>mb.insertAdjacentHTML("beforeend",`<label>Grid axis g${g} (${n} PEs)</label><input class="mono" data-g="${g}" value="${(cur.map[g]||"").replace(/"/g,"&quot;")}" placeholder="replicated">`));
  mb.querySelectorAll("input").forEach(inp=>inp.oninput=()=>{cur.map[+inp.dataset.g]=inp.value;delete cur.mlir;delete cur.air;render()});
  if(cur.library)innerForm();
}
function innerForm(){  // one select per outer piece: which inner layout goes inside it
  const mb=$("maps"),names=Object.keys(cur.library);let L;try{L=build(Object.assign({},cur,{boxes:null,table:null,library:null}))}catch(e){return}
  mb.insertAdjacentHTML("beforeend",`<h3 style="margin-top:14px">Inside each piece</h3>`);
  L.pids.forEach(pid=>{const key=pid.join(","),v=key in cur.inner?cur.inner[key]:(cur.default||"");
    mb.insertAdjacentHTML("beforeend",`<div class="row"><label style="align-self:center">${pname(pid)}</label><select data-pid="${key}">${names.map(n=>`<option value="${n}" ${n===v?"selected":""}>${n}</option>`).join("")}</select></div>`)});
  mb.querySelectorAll("select[data-pid]").forEach(sel=>sel.onchange=()=>{cur.inner[sel.dataset.pid]=sel.value;render()});
}
function load(spec){cur=JSON.parse(JSON.stringify(spec));$("shape").value=cur.shape.join(" × ");$("grid").value=cur.grid.join(" × ");
  $("halo").value=cur.halo||0;$("bytes").value=cur.bytes||4;$("kib").value=cur.kib||48;syncForm();render()}
function render(){
  try{window.__tree=null;let spec=cur;if(cur.library){fillInner(cur);const T=composeTree(cur);window.__tree=T;spec=T.flat}
    const L=build(spec);$("err").textContent="";draw(L);showCode(L);window.__last=L}
  catch(e){$("err").textContent=e.message}}
function showCode(L){
  const t={python:["Python",pyText(L)],attr:["#dist.layout",attrText(L)],air:["air.api",airText(L)],mlir:["MLIR",L.spec.library?airText(L):cur.mlir||"# MLIR is embedded when the page is rendered with MLIR-AIR installed\n# (python3 examples/gallery.py). Editing the layout drops it."]};
  $("tabs").innerHTML=Object.entries(t).map(([k,[n]])=>`<button data-t="${k}" class="${k===tab?"on":""}">${n}</button>`).join("");
  $("tabs").querySelectorAll("button").forEach(b=>b.onclick=()=>{tab=b.dataset.t;showCode(L)});$("code").textContent=t[tab][1]}
$("shape").onchange=()=>{cur.shape=parseList($("shape").value);cur.cuts=cur.cuts.filter(c=>c.axis<cur.shape.length).map(c=>{const d=Object.assign({},c);delete d.sizes;return d});delete cur.mlir;delete cur.air;syncForm();render()};
$("grid").onchange=()=>{cur.grid=parseList($("grid").value);cur.map=cur.grid.map((_,g)=>cur.map[g]||"");delete cur.mlir;delete cur.air;syncForm();render()};
["halo","bytes","kib"].forEach(id=>$(id).oninput=()=>{cur[id]=+$(id).value;if(id==="halo"){delete cur.air;delete cur.mlir}render()});
$("pin").onclick=()=>{if(window.__last){pinned={name:`${cur.title||"layout"} on ${cur.grid.join("×")}`,maxB:window.__last.maxB};render()}};
$("svg").onclick=()=>{const s=$("pic").querySelector("svg");if(s)svgFile(s,cur.title||"layout")};
const P=$("presets"), rowsByGroup={};
PRESETS.forEach((p,i)=>{const g=p.group||"";let row=rowsByGroup[g];
  if(!row){row=rowsByGroup[g]=document.createElement("div");row.className="pgroup";
    if(g){const l=document.createElement("span");l.className="lbl";l.textContent=g;row.appendChild(l)}P.appendChild(row)}
  const b=document.createElement("button");b.textContent=p.title||`Layout ${i+1}`;
  b.onclick=()=>{P.querySelectorAll("button").forEach(x=>x.classList.remove("on"));b.classList.add("on");load(p)};row.appendChild(b)});
if(PRESETS.length<2)P.style.display="none";
if(DOC){docMode(DOC);window.addEventListener("resize",()=>Object.keys(window.__doc.layers).forEach(window.__doc.paint))}
else{const first=P.querySelector("button");first&&first.classList.add("on");load(PRESETS[0]);window.addEventListener("resize",()=>render())}
window.distlayout={build,composeTree,levels:s=>treeLevels(composeTree(s).root,4,{}),pyText,attrText,airText,plan,parseExpr,strE};
</script></body></html>"""
