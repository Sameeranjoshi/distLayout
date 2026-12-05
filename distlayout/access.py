"""What a computation needs from independently bound views (milestone 07).

A data layout, a compute layout and an output layout are ordinary bound views
(:func:`~distlayout.view.bind`). Nothing here groups them or changes them. Three
functions connect them through existing objects::

    shared_workers(data, compute, ...)          -> Domain   the worker domain they all name
    access_plans(data, compute, offsets)        -> {worker: ((plan per offset) per compute box)}
    output_plans(output, compute)               -> {owner: (plan per owned region)}

Every plan is an ordinary :meth:`DistributedView.plan`, with its usual meaning:
how a requested region becomes available at a worker, split at piece
boundaries, each part ``local`` or from ``src_pe`` (the primary holder). For
reads the plans are made on the data view, requested by the executing worker;
for outputs they are made on the compute view, requested by the output owner,
so ``src_pe`` is the worker that computed those values.

Compatibility is not locality. ``shared_workers`` only checks that the views
name one worker domain. A remote part of a plan is a requirement, not an error:
it says nothing about whether a layout is legal, how memory is reached, or what
moving it costs.

Only flat views are taken. A :class:`~distlayout.tree.TreeView` is refused; a
uniform tree without overrides can be flattened explicitly with
``tree.flatten()``, whose maps are flat, so their worker domain is the
anonymous concatenated grid (named endpoints stay on the tree).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from .composition import _destination, _match
from .mapping import Coord
from .region import Box, Domain, Index, as_index
from .tree import TreeView
from .view import DistributedView, MaterializationPlan, _shared_pieces

ReadPlans = Dict[Coord, Tuple[Tuple[Optional[MaterializationPlan], ...], ...]]
OutputPlans = Dict[Coord, Tuple[MaterializationPlan, ...]]

_BOTH_OR_NEITHER = ("name the worker domain of every view, or of none: map.on(source, destination) names a "
                    "map's destination")


def _flat_view(view: Any, what: str) -> DistributedView:
    if isinstance(view, DistributedView):
        return view
    if isinstance(view, TreeView):
        raise TypeError(f"{what} is a TreeView; these functions take flat views. For a uniform tree without "
                        f"overrides pass tree.flatten() explicitly (its worker coordinate is the concatenated "
                        f"path, and named endpoints are not carried); planning across a tree is not supported")
    raise TypeError(f"{what} must be a DistributedView, got {type(view).__name__}")


def shared_workers(first: DistributedView, second: DistributedView, *more: DistributedView) -> Domain:
    """The one logical worker domain that every view's map sends its pieces to.

    A view's worker domain is its map's destination: the named or anonymous
    domain of a bound or composed map, and the anonymous ``Domain(grid.shape)`` of
    a plain map (grid axis names are ignored). A placement view (physical domain
    -> logical workers) is compared on its destination, like any other.

    Two views agree when the existing endpoint rules accept each as the other's:
    equal shapes, and both anonymous or both named with the same name. A named
    and an anonymous domain do not agree. ``ValueError`` names the views and the
    rule; nothing else is checked (not coverage, idle workers, spatial legality,
    access legality or memory accessibility).
    """
    views = [first, second]
    for view in more:
        views.append(view)
    domains = []
    for position in range(len(views)):
        view = _flat_view(views[position], f"shared_workers: view {position}")
        domains.append(_destination(view.mapping))
    for position in range(1, len(views)):
        where = f"shared_workers: the worker domains of view 0 and view {position} differ"
        _match(domains[0], domains[position], where, _BOTH_OR_NEITHER)
        _match(domains[position], domains[0], where, _BOTH_OR_NEITHER)
    return domains[0]


def _same_shape(view: DistributedView, compute: DistributedView, function: str, role: str) -> None:
    if view.shape != compute.shape:
        raise ValueError(f"{function}: the iteration domain has shape {compute.shape} and the {role} has shape "
                         f"{view.shape}; they must be equal (an iteration reads or writes the element at its own "
                         f"index, moved by a constant offset)")


def _held_once(view: DistributedView, function: str, role: str, reason: str) -> None:
    shared, nonempty, holders = _shared_pieces(view)
    if shared:
        first = shared[0]
        names = ", ".join(str(w) for w in holders[first])
        raise NotImplementedError(f"{function}: {len(shared)} of {nonempty} {role} pieces are held by several "
                                  f"workers (piece {first} by {names}); {reason}")


_COMPUTE_ONCE = ("each iteration would be executed more than once; replicated computation is not supported "
                 "(open decision O24)")


def access_plans(data: DistributedView, compute: DistributedView, offsets: Optional[Sequence[Any]] = None, *,
                 boundary: str = "clip") -> ReadPlans:
    """Each worker's reads of ``data`` for the iterations ``compute`` gives it, as existing plans.

    Iteration ``i`` reads ``data[i + offset]`` for every offset. ``offsets=None``
    means one identity offset; an empty sequence is refused.
    ``result[w][k][m]`` is ``data.plan(w, request)`` for the compute box
    ``compute.held_regions(w)[k]`` read at ``offsets[m]``: ``request`` is that box shifted by the offset and clipped to the domain, and
    the entry is ``None`` when nothing of it is inside. Every worker of the grid
    is a key, in C order; a worker with no iterations maps to ``()``.

    ``boundary="clip"`` decides the requested regions only: an access position
    outside the domain requests nothing and is not a reference. The value the
    program uses there (zero padding, say) is the program's, not the plan's. Counts:
    access positions are ``box volume x len(offsets)``; in-domain references are
    the request volumes; local and remote references split the transfers on
    ``local``. A replica of ``data`` reads its own copy; a remote part comes from
    the primary owner.

    Checks: flat views on one worker domain (:func:`shared_workers`), equal
    shapes, one offset per call at least and every offset of the data's rank,
    and each iteration executed by one worker.
    """
    function = "access_plans"
    data = _flat_view(data, f"{function}: data")
    compute = _flat_view(compute, f"{function}: compute")
    shared_workers(data, compute)
    if boundary != "clip":
        raise NotImplementedError(f"{function}: boundary {boundary!r} is not supported; only 'clip' (out-of-domain "
                                  f"positions request nothing). A periodic boundary would need each shifted box "
                                  f"split into its wrapped parts")
    _same_shape(data, compute, function, "data")
    rank = len(data.shape)
    if offsets is None:
        offsets = [(0,) * rank]
    checked: List[Index] = []
    for offset in offsets:
        offset = as_index(offset)
        if len(offset) != rank:
            raise ValueError(f"{function}: offset {offset} has {len(offset)} coordinates, the data has rank {rank}")
        checked.append(offset)
    if not checked:
        raise ValueError(f"{function}: give at least one offset, or none for the identity")
    _held_once(compute, function, "compute", _COMPUTE_ONCE)
    domain = Box.full(data.shape)
    result: ReadPlans = {}
    for worker in compute.grid.coords():
        per_box = []
        for box in compute.held_regions(worker):
            per_offset = []
            for offset in checked:
                request = box.shift(offset).intersect(domain)
                if request is None:
                    per_offset.append(None)
                else:
                    per_offset.append(data.plan(worker, request))
            per_box.append(tuple(per_offset))
        result[worker] = tuple(per_box)
    return result


def output_plans(output: DistributedView, compute: DistributedView) -> OutputPlans:
    """How each output owner gets the values it owns from the workers that computed them, as existing plans.

    Iteration ``i`` produces ``output[i]``. ``result[o][k]`` is
    ``compute.plan(o, output.owned_regions(o)[k])``: a plan on the compute view,
    with its usual meaning. A ``local`` part was computed by ``o`` itself; any
    other part comes from ``src_pe``, the worker that computed it. Every worker
    of the grid is a key, in C order; a worker owning nothing maps to ``()``.

    Checks: flat views on one worker domain (:func:`shared_workers`), equal
    shapes, each iteration executed by one worker, and each output element owned
    by one worker. Replicated outputs (keeping replicas consistent), routing and
    redistribution are not handled.
    """
    function = "output_plans"
    output = _flat_view(output, f"{function}: output")
    compute = _flat_view(compute, f"{function}: compute")
    shared_workers(output, compute)
    _same_shape(output, compute, function, "output")
    _held_once(compute, function, "compute", _COMPUTE_ONCE)
    _held_once(output, function, "output", "a replicated output would need every holder updated and kept "
                                           "consistent, which is not supported")
    result: OutputPlans = {}
    for owner in output.grid.coords():
        plans = []
        for region in output.owned_regions(owner):
            plans.append(compute.plan(owner, region))
        result[owner] = tuple(plans)
    return result
