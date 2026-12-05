"""Layout trees: a layout inside each piece of another, with the levels kept.

:func:`~distlayout.layouts.nest` flattens two layouts into one view, so every
piece must get the same inner layout and the levels are lost. A tree keeps them:
each node is an ordinary :class:`DistributedView` over its parent's piece, in
that piece's own coordinates, so any cut or mapping works at any node and each
piece can have its own inner layout.

A worker is named by its path, one worker coordinate per level from the root:
``((0, 1), (3,))`` is worker 3 of the piece at outer worker (0, 1), and
``((0, 1),)`` is that outer worker itself. Coordinate systems are listed in
:class:`TreeView`.

    Layout(cut, map, level, inner)                  a value, tied to no data
    bind(data, layout)       -->  DistributedView   a leaf layout on a real shape
    bind_tree(data, layout)  -->  TreeView          a tree on real shapes
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

from .composition import _match, _source
from .decomposition import Block, Decomposition, PartitionId, UnevenBlock
from .layouts import nest
from .mapping import Coord, _flat
from .region import Box, Domain, Index, as_index
from .view import DataSource, DistributedView, bind

Path = Tuple[Coord, ...]


@dataclass(frozen=True)
class Layout:
    """How to cut one region and place the pieces, and what goes inside each piece.

    ``inner`` goes inside every piece, and ``overrides`` ``{piece: Layout}`` replaces
    it in the pieces it names; without ``inner`` it must name them all. With neither,
    this node is a leaf. ``level`` is a label for this level, which consumers may
    interpret: :meth:`TreeView.fit` reads it as the key of a capacity (a memory
    such as ``"L2"``, or any name such as ``"segment"``); nothing else reads it.

    ``overrides`` are keyed by piece (the coordinates of ``cut``), not by worker:
    an override belongs to a piece id and follows it when ``map`` changes. A new
    ``cut`` redefines the piece ids, so an existing key then names whatever piece
    has that id in the new cut. The layout owns its overrides container: the dict
    is copied when the layout is built, so the caller's dict (or a ``replace``
    copy's) does not alias it. The child layouts are shared, the dict stays
    mutable, and immutability is not enforced.

    ``pieces`` names the partition domain of ``cut`` (not the cut, not the map),
    so a map with a named source can be used. Construction checks what needs no
    shape: a map's declared source against that name, against the number of cut
    rules, and, when every rule is a ``Block`` or ``UnevenBlock``, against the
    part counts. Everything that depends on a shape is checked at binding.
    """

    cut: Decomposition
    map: Any
    level: Optional[str] = None
    inner: Optional["Layout"] = None
    overrides: Optional[Dict[Any, "Layout"]] = None
    pieces: Optional[str] = None

    def __post_init__(self) -> None:
        if self.overrides is not None:
            # A layout owns its overrides container: later edits to the caller's dict, or to the dict
            # of a replace() copy, do not reach it. The child layouts are not copied.
            own = {}
            for piece, child in self.overrides.items():
                own[piece] = child
            object.__setattr__(self, "overrides", own)
        Domain((), self.pieces)                        # validates the name
        source = _source(self.map)
        if source is None:                             # an unbound rule declares nothing to check yet
            return
        rules = self.cut.rules
        where = f"Layout: map source does not match the pieces of {self.cut!r}"
        if source.rank != len(rules):
            raise ValueError(f"{where}: {source!r} has rank {source.rank}, the pieces have rank {len(rules)}")
        shape = source.shape
        # exact types: a subclass or a custom rule may derive its part count from the extent
        if all(type(r) in (Block, UnevenBlock) for r in rules):
            shape = tuple(r.num_parts(0) for r in rules)
        _match(source, Domain(shape, self.pieces), where, 'pass pieces="<name>"')


@dataclass(frozen=True)
class Fit:
    """One memory level: the fullest memory on it, and what it would take to fit."""

    level: str
    needed: int             # bytes in the fullest memory
    available: int
    where: Path

    @property
    def fits(self) -> bool:
        return self.needed <= self.available

    @property
    def split(self) -> int:
        """The fewest equal parts that would fit, ignoring how the data can be cut."""
        return -(-self.needed // self.available)


class TreeView:
    """A :class:`Layout` bound to shapes. ``view`` is this node, ``children`` its pieces' trees.

    ``layout`` is the tree's own :class:`Layout`, the exact object given to
    :func:`bind_tree`. ``view.layout`` is the leaf layout of this node alone: the
    same object for a leaf, and for a node with ``inner`` / ``overrides`` a copy
    without them, so it can be bound again with :func:`~distlayout.view.bind`.

    Coordinate systems (equal numbers in two of them mean nothing):

    1. *Element coordinates of this tree's frame*: the domain bound at the root
       ("root-global"), or, for a :meth:`subtree`, the piece it was bound to.
    2. *Piece-local element coordinates*: offsets inside one piece; a child is
       bound to its parent piece's size, zero-based, so these are the child's frame.
    3. *Piece coordinates* of a level: the ids of its ``cut``; ``children`` and
       ``overrides`` are keyed by them.
    4. *Worker coordinates* of a level: points of its map's grid. A path is one
       worker coordinate per level, from the root; it may stop at any level.
    5. *Flat coordinates* (:meth:`flatten`): the merged cuts and the concatenated
       grid. For a uniform tree a leaf path concatenated is the flat worker
       coordinate, and :meth:`paths` follows the flat grid's C order (last
       coordinate fastest), so a linear id is mixed radix in C order. Flat piece
       coordinates are not the per-level piece coordinates.

    Path queries (``held_regions``, ``local_shape``, ``local_index``,
    ``global_index``) answer for the worker the path ends at, at that worker's
    level, whatever the levels below it do: what it holds, in this tree's frame,
    and offsets inside it. A replicated worker shares its piece, and so its
    subtree, with the other copies. A worker holding nothing answers like a leaf
    worker holding nothing, and no path continues through it.
    """

    def __init__(self, view: DistributedView, layout: Layout) -> None:
        self.view, self.layout = view, layout
        self.children: Dict[PartitionId, TreeView] = {}
        if layout.inner is None and layout.overrides is None:
            return
        pieces = list(view.partitions())
        inner = {} if layout.inner is None else dict.fromkeys(pieces, layout.inner)
        overrides = {as_index(k): v for k, v in (layout.overrides or {}).items()}
        if not set(overrides) <= set(pieces):
            raise ValueError(f"overrides name {sorted(overrides)}, but the pieces are {pieces}")
        inner.update(overrides)
        if len(inner) != len(pieces):
            raise ValueError(f"with no inner layout, overrides must name all the pieces {pieces}")
        # shortcut: a PE holds one piece when it has inner layouts, else two pieces share its leaf
        # coordinates; to support it, add the slot to the path.
        if view.max_pieces > 1:
            raise NotImplementedError("a PE with several pieces cannot have inner layouts yet")
        for pid, child in inner.items():
            self.children[pid] = bind_tree(DataSource(None, view.partition_region(pid).size), child)

    # -- ownership ----------------------------------------------------------

    def _child_of(self, index: Index) -> Tuple["TreeView", Index]:
        pid = self.view.partition_of(index)
        offset = self.view.partition_region(pid).offset
        return self.children[pid], tuple(i - o for i, o in zip(index, offset))

    def primary_owner(self, index: int | Sequence[int]) -> Path:
        index = as_index(index)
        pe = self.view.primary_owner(index)
        if not self.children:
            return (pe,)
        child, sub = self._child_of(index)
        return (pe,) + child.primary_owner(sub)

    def holders(self, index: int | Sequence[int]) -> Tuple[Path, ...]:
        """Every leaf PE with a copy, the primary owner first."""
        index = as_index(index)
        here = self.view.holders(index)
        if not self.children:
            return tuple((pe,) for pe in here)
        child, sub = self._child_of(index)
        return tuple((pe,) + rest for pe in here for rest in child.holders(sub))

    def paths(self) -> Iterator[Path]:
        """Every leaf PE, in order. An inner PE holding no piece has no leaves."""
        for pe in self.view.grid.coords():
            if not self.children:
                yield (pe,)
            for pid in self.view.pieces_at(pe) if self.children else ():
                for rest in self.children[pid].paths():
                    yield (pe,) + rest

    # -- one worker, at any level ------------------------------------------

    def _below(self, worker: Coord, path: Path, depth: int) -> "TreeView":
        """The child tree inside ``worker`` of this node, reached at ``depth`` of ``path``."""
        if not self.children:
            raise ValueError(f"path {path} goes below a leaf: worker {worker} at depth {depth} has no subtree")
        pieces = self.view.pieces_at(worker)
        if not pieces:
            raise ValueError(f"path {path}: worker {worker} at depth {depth} holds no piece, so nothing lies below it")
        return self.children[pieces[0]]            # one piece: a node with children is never stacked

    def _walk(self, path: Path) -> Tuple["TreeView", Coord, Index]:
        """The node the last worker of ``path`` belongs to, that worker, and the node's origin in this frame."""
        if len(path) == 0:
            raise ValueError("a path names at least one worker, one coordinate per level; use subtree(()) for the root")
        node = self
        offset = (0,) * len(self.view.shape)
        for depth in range(len(path) - 1):
            worker = node.view.grid.check(path[depth])
            child = node._below(worker, path, depth)
            shift = node.view.partition_region(node.view.partition_at(worker)).offset
            offset = tuple(o + s for o, s in zip(offset, shift))
            node = child
        return node, node.view.grid.check(path[-1]), offset

    def subtree(self, path: Path) -> "TreeView":
        """The tree inside the worker ``path`` ends at; ``subtree(())`` is this tree.

        Its frame is that worker's piece, zero-based (coordinate system 2), and
        its paths start at the next level. Replicated workers share one subtree.
        ``ValueError`` when the worker is at a leaf level or holds no piece.
        """
        node = self
        for depth in range(len(path)):
            worker = node.view.grid.check(path[depth])
            node = node._below(worker, path, depth)
        return node

    def held_regions(self, path: Path) -> Tuple[Box, ...]:
        """What the worker ``path`` ends at holds, at its level, in this tree's frame."""
        node, worker, offset = self._walk(path)
        out = []
        for region in node.view.held_regions(worker):
            out.append(region.shift(offset))
        return tuple(out)

    def local_shape(self, path: Path) -> Index:
        node, worker, _ = self._walk(path)
        return node.view.local_shape(worker)

    def local_index(self, index: int | Sequence[int], path: Path) -> Index:
        """Where element ``index`` (this tree's frame) is inside the worker ``path`` ends at."""
        node, worker, offset = self._walk(path)
        inside = tuple(i - o for i, o in zip(as_index(index), offset))
        return node.view.local_index(inside, worker)

    def global_index(self, local: int | Sequence[int], path: Path) -> Index:
        """The element (this tree's frame) at offset ``local`` of the worker ``path`` ends at."""
        node, worker, offset = self._walk(path)
        inside = node.view.global_index(local, worker)
        return tuple(i + o for i, o in zip(inside, offset))

    # -- the tree as a whole ------------------------------------------------

    def flatten(self) -> DistributedView:
        """This tree as one view, for code that takes views. Needs one inner layout per level.

        The result is flat, as :func:`~distlayout.layouts.nest` output is: owners
        are the same, but maps are flattened and endpoint names stay on the tree.
        """
        view, layout = self.view, self.layout
        while True:
            if layout.overrides:
                raise ValueError("a tree with different inner layouts per piece has no single view")
            if layout.inner is None:
                return view
            layout = layout.inner
            mapping = layout.map
            if _source(mapping) is not None:           # its endpoints were checked at bind; the result is flat
                mapping = _flat(mapping)
            view = nest(view, layout.cut, mapping)

    def validate(self) -> None:
        """Check every node, by enumeration. For tests and small shapes."""
        self.view.validate()
        for child in self.children.values():
            child.validate()

    def classes(self) -> List[Tuple[Layout, Index, List[PartitionId]]]:
        """Pieces grouped by ``(inner layout, piece shape)``, as ``(layout, shape, pieces)``.

        Backends pay per class, not per piece: on AIR each one is a segment or a branch.
        """
        out: List[Tuple[Layout, Index, List[PartitionId]]] = []
        for pid, child in self.children.items():
            for layout, shape, pieces in out:
                if layout == child.layout and shape == child.view.shape:
                    pieces.append(pid)
                    break
            else:
                out.append((child.layout, child.view.shape, [pid]))
        return out

    def fit(self, capacity: Dict[str, int], element_bytes: int, depth: int = 1) -> Tuple[Fit, ...]:
        """For each named level, does its fullest memory fit in ``capacity[level]`` bytes?

        ``capacity`` is what is usable, so take off stacks and anything else stored
        there first. ``depth`` is the buffers per piece (2 for ping-pong). Replicas
        count, since each holds a copy.

        shortcut: counts this tensor without halos, per PE; pass a smaller capacity for
        the rest until the tree knows its other tensors.
        """
        if element_bytes < 1 or depth < 1:
            raise ValueError(f"need element_bytes >= 1 and depth >= 1, got {element_bytes}, {depth}")
        fullest: Dict[str, Tuple[int, Path]] = {}
        self._measure((), fullest)
        fits = []
        for level, (elements, where) in fullest.items():
            if capacity.get(level, 0) < 1:
                raise ValueError(f"no capacity given for level {level!r}")
            fits.append(Fit(level, elements * element_bytes * depth, capacity[level], where))
        return tuple(fits)

    def _measure(self, prefix: Path, fullest: Dict[str, Tuple[int, Path]]) -> None:
        for pe in self.view.grid.coords():
            level = self.layout.level
            n = sum(r.volume for r in self.view.held_regions(pe))
            if level is not None and n > fullest.get(level, (-1,))[0]:
                fullest[level] = (n, prefix + (pe,))
            for pid in self.view.pieces_at(pe) if self.children else ():
                self.children[pid]._measure(prefix + (pe,), fullest)


def bind_tree(source: Any, layout: Layout, global_shape: Optional[Sequence[int]] = None) -> TreeView:
    """Attach a layout tree to existing data, as :func:`bind` does. Nothing is copied.

    Each node's ``pieces`` names that node's partition domain. ``TreeView.layout``
    is ``layout`` itself; a node's ``view.layout`` is its leaf layout (see :class:`TreeView`).
    """
    leaf = layout
    if layout.inner is not None or layout.overrides is not None:
        leaf = replace(layout, inner=None, overrides=None)     # a node's own view holds a leaf layout
    return TreeView(bind(source, leaf, global_shape=global_shape), layout)
