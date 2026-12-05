"""Placement checks: is a bound layout, read as a spatial placement, exclusive, rectangular, occupied?

**Reading.** A layout is read as a placement when its bound domain is physical
resources (PEs) and its map's grid is logical workers (execution groups): the
decomposition cuts physical regions and the map assigns them to workers (D30
H6). The same objects read as data are checked by ``validate()`` alone, where
replication, stacking and idle workers are all legal. Nothing here changes a
layout; the caller chooses the reading and the constraints::

    generic layout validity        constructors, bind, validate()
            |
    selected spatial constraints   placement_problems / check_placement (here)
            |
    target-specific legality       AIR limits, milestone 08 (not checked here)

Passing these checks says nothing about AIR legality, capacity or routing.

**Rules** (stable ids, the ``rule`` of a :class:`PlacementProblem`):

* ``"exclusive"``: no physical element is held by two worker paths. Checked on
  every node of a tree: a nonempty piece with two holders there is a problem of
  that node (``path`` names the node: ``()`` the root, else the worker whose
  subtree it is). Pieces are disjoint and children lie inside their piece, so
  one holder per nonempty piece at every node is exactly one holder path per
  element.
* ``"rectangular"``: the elements a worker holds form one box. With several
  pieces (stacking) their union must be a box; pieces are disjoint (every
  ``AxisRule`` partitions its axis, ``validate()`` checks it), so it is one
  exactly when the hull's volume is the summed volume. Empty pieces are left
  out; a worker holding nothing is not a rectangularity problem.
* ``"occupied"``: every worker holds at least one element.

``path`` of a footprint problem names the worker itself, and its boxes are in
the root frame. The defaults (exclusive and rectangular required, idle workers
allowed) are the current placement convention, not laws of spatial layouts.

A replicated worker shares its piece's subtree with the other copies, so a
shared subtree is checked once and reported under the primary holder of its
piece: a representative path, not every affected path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from .region import Box, Index
from .tree import Path, TreeView
from .view import DistributedView

RULES = ("exclusive", "rectangular", "occupied")


@dataclass(frozen=True)
class PlacementProblem:
    """One broken placement rule: ``rule`` (see the module), where (``path``, ``level``) and why (``detail``)."""

    rule: str
    path: Path
    level: Optional[str]
    detail: str

    def __str__(self) -> str:
        return f"{self.rule} at {self.path} (level {self.level!r}): {self.detail}"


def placement_problems(layout: Any, *, require_exclusive: bool = True, require_rectangular: bool = True,
                       require_occupied: bool = False) -> Tuple[PlacementProblem, ...]:
    """The selected rules a bound ``TreeView`` or ``DistributedView`` breaks, read as a placement; ``()`` if none.

    Root first, then each piece's subtree in piece order. No physical element
    is enumerated. Each distinct node is visited once, at a cost linear in its
    workers plus its piece-to-worker holder associations (one per piece and
    holder, so replicas count), plus one holder lookup per piece with a subtree.
    """
    if isinstance(layout, TreeView):
        tree = layout
    elif isinstance(layout, DistributedView):
        tree = TreeView(layout, layout.layout)            # a leaf layout: a one-level tree
    else:
        raise TypeError(f"placement_problems takes a bound TreeView or DistributedView, got "
                        f"{type(layout).__name__}; bind it first")
    selected = (require_exclusive, require_rectangular, require_occupied)
    problems: List[PlacementProblem] = []
    _check(tree, (), (0,) * len(tree.view.shape), selected, problems)
    return tuple(problems)


def check_placement(layout: Any, *, require_exclusive: bool = True, require_rectangular: bool = True,
                    require_occupied: bool = False) -> None:
    """:func:`placement_problems`, raising ``ValueError`` that lists every problem."""
    problems = placement_problems(layout, require_exclusive=require_exclusive,
                                  require_rectangular=require_rectangular, require_occupied=require_occupied)
    if problems:
        lines = [f"{len(problems)} placement problems:"]
        for p in problems:
            lines.append(f"  {p}")
        raise ValueError("\n".join(lines))


def _check(node: TreeView, path: Path, origin: Index, selected: Tuple[bool, bool, bool],
           problems: List[PlacementProblem]) -> None:
    exclusive, rectangular, occupied = selected
    view, level = node.view, node.layout.level
    if exclusive:
        shared = _shared_piece(view)
        if shared is not None:
            problems.append(PlacementProblem("exclusive", path, level, shared))
    for worker in view.grid.coords():
        boxes = []
        for box in view.held_regions(worker):
            if not box.empty:
                boxes.append(box.shift(origin))
        if occupied and not boxes:
            problems.append(PlacementProblem("occupied", path + (worker,), level, "holds no physical element"))
        if rectangular and boxes and not _one_box(boxes):
            names = " and ".join(str(b) for b in boxes)
            problems.append(PlacementProblem("rectangular", path + (worker,), level,
                                             f"holds {names}, which do not form one box"))
    for pid, child in node.children.items():
        primary = view.mapping.pes_of(pid)[0]
        offset = view.partition_region(pid).offset
        child_origin = tuple(o + s for o, s in zip(origin, offset))
        _check(child, path + (primary,), child_origin, selected, problems)


def _shared_piece(view: DistributedView) -> Optional[str]:
    """Why the nonempty pieces of ``view`` are not held once each, from the view's own holder relation."""
    holders: Dict[Tuple[int, ...], List[Tuple[int, ...]]] = {}
    for worker in view.grid.coords():
        for pid in view.pieces_at(worker):
            holders.setdefault(pid, []).append(worker)
    shared = []
    nonempty = 0
    for pid in view.partitions():
        if view.partition_region(pid).empty:
            continue
        nonempty += 1
        if len(holders.get(pid, [])) > 1:
            shared.append(pid)
    if not shared:
        return None
    first = shared[0]
    names = ", ".join(str(w) for w in holders[first])
    return f"{len(shared)} of {nonempty} pieces have several holders; piece {first} is held by {names}"


def _one_box(boxes: List[Box]) -> bool:
    """Do these disjoint, nonempty boxes cover exactly their hull?"""
    low = list(boxes[0].offset)
    high = list(boxes[0].stop)
    total = 0
    for box in boxes:
        total += box.volume
        for axis in range(len(low)):
            low[axis] = min(low[axis], box.offset[axis])
            high[axis] = max(high[axis], box.stop[axis])
    return Box.from_bounds(low, high).volume == total
