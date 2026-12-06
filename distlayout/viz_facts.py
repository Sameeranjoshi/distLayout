"""Resolved facts for drawing bound views: the document behind :func:`distlayout.viz.visualize`.

The library decides everything; this module only asks it and writes down the
answers. For each supplied view it records the pieces (partition id, region in
the view's global coordinates), each piece's primary owner and every holder
(``mapping.pes_of``), and for a tree the same per node with global regions. It
records supplied relations (``access_plans`` / ``output_plans`` results) plan by
plan, placement problems and diagnostics as given. Nothing is decided here:
no cut, map, owner, plan or compatibility rule is evaluated except through the
library's own queries (``shared_workers`` links layers).

The document is plain JSON (``FORMAT``). Layers have stable ids (the dict keys
given by the caller) and free display labels; relations name their endpoints
by layer id, never by label. The picture's sampled raster and collapsed worker
cards are presentation: they never replace a fact (every piece, holder and plan
entry is kept).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .access import shared_workers
from .decomposition import Block, UnevenBlock
from .mapping import as_placement
from .region import Box
from .spatial import PlacementProblem
from .tree import TreeView
from .view import DistributedView, MaterializationPlan

FORMAT = "distlayout.viz/1"
LARGE = 4096          # above this many pieces or workers a layer's worker cards are collapsed (presentation only)
TREE_LARGE = 256      # above this many leaf worker paths a tree layer's tree panel is summarised (presentation only)
RASTER_ROWS = 48      # the picture shows at most RASTER_ROWS x RASTER_COLS sampled elements, as the explorer does
RASTER_COLS = 64
WRAP_1D = 32          # a 1-D tensor is drawn in rows of this many elements

_RELATION_KEYS = ("id", "plans", "at", "source", "label", "offsets")


def _box(region: Box) -> Dict[str, List[int]]:
    return {"lo": list(region.offset), "hi": list(region.stop)}


def _coord(c: Sequence[int]) -> List[int]:
    return list(c)


def _text_of(error: Any) -> Tuple[str, str]:
    if isinstance(error, BaseException):
        return type(error).__name__, str(error)
    if isinstance(error, str):
        return "message", error
    raise TypeError(f"a diagnostic is an exception or a string, got {type(error).__name__}")


# -- one layer --------------------------------------------------------------------

def _runnable_python(view: DistributedView) -> Optional[str]:
    """Python that rebuilds ``view``, only where the generator is known to be exact; else None.

    Supported: a global source, rules that are exactly ``Block`` or ``UnevenBlock``
    and a placement map (``spec_code`` then writes the cut and the map from their
    structure, not from a ``repr``). Everything else is described, not rebuilt.
    """
    from .viz import spec_code

    if not view.source.is_global:
        return None
    for rule in view.decomposition.rules:
        if type(rule) not in (Block, UnevenBlock):
            return None
    try:
        placement = as_placement(view.mapping, view.decomposition.num_parts(view.shape))
    except Exception:          # a map outside the library may not answer the placement queries
        return None
    if placement is None:
        return None
    return (f"from distlayout import *\n"
            f"buf = DataSource(None, {tuple(view.shape)})\n"
            + spec_code(view))


def _describe(view: DistributedView) -> str:
    """``repr(view)``; for a map the attribute form cannot print, the view's parts instead."""
    try:
        return repr(view)
    except Exception:
        return (f"DistributedView(shape={tuple(view.shape)}, decomposition={view.decomposition!r}, "
                f"mapping={view.mapping!r})")


def _attr_or_none(view: DistributedView) -> Optional[str]:
    try:
        return view.to_attr()
    except Exception:          # to_attr covers library maps; a custom map may have no attribute form
        return None


def _node(view: DistributedView, level: Optional[str], origin: Sequence[int],
          children: Dict[Any, TreeView]) -> Dict[str, Any]:
    """One level: every piece with its global region, primary owner, holders and subtree."""
    pieces = []
    for pid in view.partitions():
        primary, holders = view.mapping.pes_of(pid)
        region = view.partition_region(pid).shift(tuple(origin))
        holder_list = []
        for h in holders:
            holder_list.append(_coord(h))
        child = None
        if pid in children:
            sub = children[pid]
            child = _node(sub.view, sub.layout.level, region.offset, sub.children)
        pieces.append({"id": _coord(pid), "region": _box(region), "primary": _coord(primary),
                       "holders": holder_list, "child": child})
    return {"grid": list(view.grid.shape), "level": level, "replicate": list(view.mapping.replicate),
            "pieces": pieces}


def _replicated_subtree(node: Dict[str, Any]) -> Optional[List[int]]:
    for piece in node["pieces"]:
        if piece["child"] is not None:
            if len(piece["holders"]) > 1:
                return piece["id"]
            found = _replicated_subtree(piece["child"])
            if found is not None:
                return found
    return None


def _raster_geometry(shape: Sequence[int]) -> Dict[str, Any]:
    """Which elements the picture shows: one per cell, every ``sr``-th row and ``sc``-th column."""
    if len(shape) == 1:
        wrap = min(shape[0], WRAP_1D)
        rows, cols = math.ceil(shape[0] / wrap), wrap
    else:
        wrap = 0
        rows, cols = shape[0], shape[1]
    sr = math.ceil(rows / RASTER_ROWS)
    sc = math.ceil(cols / RASTER_COLS)
    return {"rows": math.ceil(rows / sr), "cols": math.ceil(cols / sc), "sr": sr, "sc": sc, "wrap": wrap}


def _cell_index(shape: Sequence[int], geo: Dict[str, Any], r: int, c: int) -> Optional[Tuple[int, ...]]:
    if len(shape) == 1:
        k = r * geo["sr"] * geo["wrap"] + c * geo["sc"]
        return (k,) if k < shape[0] else None
    return (r * geo["sr"], c * geo["sc"])


def _leaf_of(tree: TreeView, index: Tuple[int, ...]) -> Tuple[Tuple[int, ...], ...]:
    """The chain of piece ids from the root to the leaf piece holding ``index`` (library queries only)."""
    chain = []
    node = tree
    local = index
    while True:
        pid = node.view.partition_of(local)
        chain.append(tuple(pid))
        if pid not in node.children:
            return tuple(chain)
        offset = node.view.partition_region(pid).offset
        shifted = []
        for i, o in zip(local, offset):
            shifted.append(i - o)
        local = tuple(shifted)
        node = node.children[pid]


def _leaf_pieces(node: Dict[str, Any], chain: Tuple[Tuple[int, ...], ...], out: List[Dict[str, Any]]) -> None:
    for piece in node["pieces"]:
        here = chain + (tuple(piece["id"]),)
        if piece["child"] is None:
            out.append({"chain": here, "piece": piece})
        else:
            _leaf_pieces(piece["child"], here, out)


def _raster(view: Any, shape: Sequence[int], piece_index: Dict[Any, int]) -> Dict[str, Any]:
    geo = _raster_geometry(shape)
    cells = []
    for r in range(geo["rows"]):
        for c in range(geo["cols"]):
            index = _cell_index(shape, geo, r, c)
            if index is None:
                cells.append(-1)
            elif isinstance(view, TreeView):
                cells.append(piece_index[_leaf_of(view, index)])
            else:
                cells.append(piece_index[tuple(view.partition_of(index))])
    geo["cells"] = cells
    return geo


def _layer(layer_id: str, label: str, view: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """The layer's facts, or (None, why the renderer cannot draw it)."""
    flat = view.view if isinstance(view, TreeView) else view
    shape = list(flat.shape)
    if len(shape) not in (1, 2):
        return None, (f"layer {layer_id!r}: the renderer draws rank-1 and rank-2 tensors; this one has rank "
                      f"{len(shape)} (shape {tuple(shape)}). Its layout is valid; drawing it would need another "
                      f"projection")
    if isinstance(view, TreeView):
        root = _node(view.view, view.layout.level, (0,) * len(shape), view.children)
        rep = _replicated_subtree(root)
        if rep is not None:
            return None, (f"layer {layer_id!r}: piece {tuple(rep)} has a subtree and several holders; the renderer "
                          f"does not draw replicated subtrees")
        leaves = []
        _leaf_pieces(root, (), leaves)
        piece_index = {}
        for k in range(len(leaves)):
            piece_index[leaves[k]["chain"]] = k
        from .viz import tree_pes

        cell_of, card_grid = tree_pes(view)          # one row of cards per parent, as the explorer draws trees
        paths = []
        cells = []
        for path in view.paths():
            row = []
            for w in path:
                row.append(_coord(w))
            paths.append(row)
            cells.append(cell_of[path])
        text = {"repr": repr(view.layout), "attr": None, "python": None, "python_runnable": False}
        out = {"id": layer_id, "label": label, "kind": "tree", "shape": shape, "text": text, "root": root,
               "paths": paths, "card_grid": card_grid, "card_cells": cells}
        workers, pieces = len(paths), len(leaves)
        out["tree_collapsed"] = workers > TREE_LARGE
    else:
        root = _node(view, view.layout.level, (0,) * len(shape), {})
        piece_index = {}
        k = 0
        for piece in root["pieces"]:
            piece_index[tuple(piece["id"])] = k
            k += 1
        python = _runnable_python(view)
        text = {"repr": _describe(view), "attr": _attr_or_none(view), "python": python,
                "python_runnable": python is not None}
        out = {"id": layer_id, "label": label, "kind": "flat", "shape": shape, "text": text, "root": root}
        workers, pieces = math.prod(view.grid.shape), len(root["pieces"])
    out["raster"] = _raster(view, shape, piece_index)
    out["collapsed"] = workers > LARGE or pieces > LARGE
    return out, None


# -- relations ----------------------------------------------------------------------

def _plan_entry(plan: Optional[MaterializationPlan], worker: Tuple[int, ...], index: List[int],
                source: DistributedView, where: str) -> Dict[str, Any]:
    if plan is None:
        return {"worker": _coord(worker), "index": index, "request": None, "transfers": []}
    if not isinstance(plan, MaterializationPlan):
        raise TypeError(f"{where}: expected a MaterializationPlan or None, got {type(plan).__name__}")
    if tuple(plan.pe) != tuple(worker):
        raise ValueError(f"{where}: the plan is for worker {plan.pe}, but it is listed under worker {worker}")
    full = Box.full(source.shape)
    if plan.request.rank != len(source.shape):          # Box.contains_box does not check ranks
        raise ValueError(f"{where}: request {plan.request} has rank {plan.request.rank}, the source tensor "
                         f"{len(source.shape)}")
    if not full.contains_box(plan.request):
        raise ValueError(f"{where}: request {plan.request} is outside the source tensor of shape {source.shape}")
    transfers = []
    for t in plan.transfers:
        if t.region.rank != plan.request.rank or not plan.request.contains_box(t.region):
            raise ValueError(f"{where}: transfer region {t.region} is outside its request {plan.request}")
        src = None
        if t.src_pe is not None:
            source.grid.check(t.src_pe)
            src = _coord(t.src_pe)
        transfers.append({"region": _box(t.region), "dst_offset": list(t.dst_offset), "src": src,
                          "local": bool(t.local)})
    return {"worker": _coord(worker), "index": index, "request": _box(plan.request), "transfers": transfers}


def _relation(k: int, rel: Any, views: Dict[str, Any], layer_ids: set, used: set) -> Dict[str, Any]:
    if not isinstance(rel, Mapping):
        raise TypeError(f"relation {k}: give a dict with keys {', '.join(_RELATION_KEYS)}, got {type(rel).__name__}")
    unknown = []
    for key in rel:
        if key not in _RELATION_KEYS:
            unknown.append(repr(key))
    if unknown:
        raise ValueError(f"relation {k}: unknown keys {', '.join(unknown)}; the keys are {', '.join(_RELATION_KEYS)}")
    rid = rel.get("id", f"relation{k}")
    if not isinstance(rid, str) or not rid:
        raise ValueError(f"relation {k}: 'id' must be a non-empty string, got {rid!r}")
    if rid in used or rid in layer_ids:
        raise ValueError(f"relation {k}: id {rid!r} is already used by a layer or another relation")
    for key in ("plans", "at", "source"):
        if key not in rel:
            raise ValueError(f"relation {rid!r}: {key!r} is required (plans from access_plans or output_plans, "
                             f"'at': the layer whose workers request, 'source': the layer the plans are made on)")
    ends = {}
    for key in ("at", "source"):
        name = rel[key]
        if name not in views:
            raise ValueError(f"relation {rid!r}: {key} names {name!r}, which is not a layer id "
                             f"({', '.join(map(repr, views))})")
        if not isinstance(views[name], DistributedView):
            raise ValueError(f"relation {rid!r}: {key} layer {name!r} is a tree; plans are made on flat views")
        ends[key] = views[name]
    shared_workers(ends["at"], ends["source"])        # the library's own check; raises with its reason
    label = rel.get("label")
    if label is not None and not isinstance(label, str):
        raise ValueError(f"relation {rid!r}: 'label' must be a string, got {type(label).__name__}")
    plans = rel["plans"]
    if not isinstance(plans, Mapping):
        raise TypeError(f"relation {rid!r}: 'plans' must be the dict returned by access_plans or output_plans")
    kind = None
    entries = []
    width = None
    for worker, value in plans.items():
        worker = ends["at"].grid.check(worker)
        if not isinstance(value, tuple):
            raise TypeError(f"relation {rid!r}: worker {worker} maps to {type(value).__name__}, expected a tuple")
        for k_box in range(len(value)):
            item = value[k_box]
            here = "read" if isinstance(item, tuple) else "output"
            if kind is not None and here != kind:
                raise ValueError(f"relation {rid!r}: mixes access_plans entries (a tuple per compute box) with "
                                 f"output_plans entries (a plan per owned region)")
            kind = here
            where = f"relation {rid!r}, worker {worker}, entry {k_box}"
            if kind == "output":
                entries.append(_plan_entry(item, worker, [k_box], ends["source"], where))
                continue
            if width is None:
                width = len(item)
            elif len(item) != width:
                raise ValueError(f"{where}: {len(item)} offsets here, {width} elsewhere")
            for m in range(len(item)):
                entries.append(_plan_entry(item[m], worker, [k_box, m], ends["source"], f"{where}, offset {m}"))
    offsets = rel.get("offsets")
    if offsets is not None:
        if kind == "output":
            raise ValueError(f"relation {rid!r}: 'offsets' describe access_plans entries; these are output plans")
        rank = len(ends["source"].shape)
        checked = []
        for off in offsets:
            off = tuple(off)
            if len(off) != rank or not all(isinstance(v, int) for v in off):
                raise ValueError(f"relation {rid!r}: offset {off!r} is not {rank} integers")
            checked.append(list(off))
        if width is not None and len(checked) != width:
            raise ValueError(f"relation {rid!r}: {len(checked)} offsets given, the plans have {width} per box")
        offsets = checked
    used.add(rid)
    return {"id": rid, "label": label if label is not None else rid, "kind": kind, "at": rel["at"],
            "source": rel["source"], "offsets": offsets, "plans": entries}


# -- the document ---------------------------------------------------------------------

def _named_views(views: Any) -> Dict[str, Any]:
    if isinstance(views, (DistributedView, TreeView)):
        return {"view": views}
    if not isinstance(views, Mapping):
        raise TypeError(f"visualize takes a DistributedView, a TreeView or a dict of them, got {type(views).__name__}")
    if not views:
        raise ValueError("visualize: give at least one view")
    out = {}
    for name, view in views.items():
        if not isinstance(name, str) or not name:
            raise ValueError(f"layer ids are non-empty strings, got {name!r}")
        if not isinstance(view, (DistributedView, TreeView)):
            raise TypeError(f"layer {name!r}: expected a bound DistributedView or TreeView, got "
                            f"{type(view).__name__}; bind it first")
        out[name] = view
    return out


def _groups(views: Dict[str, Any], diagnostics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flat layers that ``shared_workers`` accepts together; trees and refused pairs stay unlinked, with the reason."""
    groups: List[Dict[str, Any]] = []
    for name, view in views.items():
        if isinstance(view, TreeView):
            if len(views) > 1:
                diagnostics.append({"layer": name, "origin": "renderer", "type": "unsupported",
                                    "text": f"layer {name!r} is a tree: linking a tree's worker paths with other "
                                            f"layers is not supported (shared_workers takes flat views), so its "
                                            f"selection is not linked. This is not an incompatibility."})
            continue
        joined = False
        refusals = []
        for group in groups:
            try:
                shared_workers(views[group["layers"][0]], view)
            except ValueError as error:
                refusals.append(str(error))
                continue
            group["layers"].append(name)
            joined = True
            break
        if not joined:
            if refusals:
                diagnostics.append({"layer": name, "origin": "library", "type": "ValueError",
                                    "text": f"layer {name!r} is not linked with earlier layers: "
                                            + "; ".join(refusals)})
            groups.append({"id": f"workers{len(groups)}", "domain": repr(shared_workers(view, view)),
                           "layers": [name]})
    linked = []
    for group in groups:
        if len(group["layers"]) > 1:
            linked.append(group)
    return linked


def document(views: Any, *, relations: Sequence[Any] = (), problems: Optional[Mapping[str, Any]] = None,
             diagnostics: Sequence[Any] = (), labels: Optional[Mapping[str, str]] = None,
             title: str = "distlayout") -> Dict[str, Any]:
    """The resolved-facts document (``FORMAT``) for :func:`distlayout.viz.visualize`; see that function."""
    named = _named_views(views)
    if not isinstance(title, str):
        raise TypeError(f"title must be a string, got {type(title).__name__}")
    labels = dict(labels or {})
    for name, text in labels.items():
        if name not in named:
            raise ValueError(f"labels names {name!r}, which is not a layer id ({', '.join(map(repr, named))})")
        if not isinstance(text, str):
            raise ValueError(f"label of {name!r} must be a string, got {type(text).__name__}")
    diags: List[Dict[str, Any]] = []
    for item in diagnostics:
        layer = None
        if isinstance(item, tuple):
            if len(item) != 2:
                raise ValueError(f"a diagnostic tuple is (layer id or None, exception or string), got {item!r}")
            layer, item = item
            if layer is not None and layer not in named:
                raise ValueError(f"a diagnostic names layer {layer!r}, which is not a layer id")
        kind, text = _text_of(item)
        diags.append({"layer": layer, "origin": "caller", "type": kind, "text": text})
    layers = []
    drawn = {}
    for name, view in named.items():
        layer, why = _layer(name, labels.get(name, name), view)
        if layer is None:
            diags.append({"layer": name, "origin": "renderer", "type": "NotImplementedError", "text": why})
            continue
        layers.append(layer)
        drawn[name] = view
    groups = _groups(drawn, diags)
    rels = []
    used: set = set()
    for k in range(len(relations)):
        rel = _relation(k, relations[k], named, set(named), used)
        missing = []
        for end in (rel["at"], rel["source"]):
            if end not in drawn:
                missing.append(end)
        if missing:
            diags.append({"layer": None, "origin": "renderer", "type": "NotImplementedError",
                          "text": f"relation {rel['id']!r} is not drawn: layer {missing[0]!r} cannot be drawn"})
            continue
        rels.append(rel)
    probs = []
    for name, found in (problems or {}).items():
        if name not in named:
            raise ValueError(f"problems names {name!r}, which is not a layer id")
        for p in found:
            if not isinstance(p, PlacementProblem):
                raise TypeError(f"problems of {name!r}: expected PlacementProblem items (placement_problems), "
                                f"got {type(p).__name__}")
            path = []
            for w in p.path:
                path.append(_coord(w))
            probs.append({"layer": name, "rule": p.rule, "path": path, "level": p.level, "detail": p.detail,
                          "text": str(p)})
    limits = {"large": LARGE, "tree": TREE_LARGE, "raster": [RASTER_ROWS, RASTER_COLS]}
    return {"format": FORMAT, "title": title, "limits": limits,
            "layers": layers, "worker_groups": groups, "relations": rels,
            "problems": probs, "diagnostics": diags}
