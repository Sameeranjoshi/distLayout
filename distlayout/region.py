"""Logical index spaces and rectangular regions of them.

A :class:`Domain` is an integer coordinate space ``[0, shape)`` with an
optional name: a tensor's index space, an iteration space, a grid of workers or
of physical PEs. :func:`linearize` and :func:`delinearize` number its points in
an explicit order.

A :class:`Box` is a half-open hyper-rectangle ``[offset, offset + size)``. It is
the only region kind in v0: every block, uneven-block and replicated layout
produces boxes. Strided regions (cyclic) and index sets (irregular) come later
and will implement the same small interface.
"""

from __future__ import annotations

import operator
from dataclasses import dataclass
from itertools import product
from typing import Iterator, List, Optional, Sequence, Tuple, Union

Index = Tuple[int, ...]
Order = Union[str, Sequence[int]]


def as_index(index: int | Sequence[int]) -> Index:
    """Normalise ``5`` and ``(5,)`` and ``[5]`` to ``(5,)``."""
    if isinstance(index, int):
        return (index,)
    return tuple(int(i) for i in index)


# -- enumeration ------------------------------------------------------------------

def _ints(value: int | Sequence[int], what: str) -> Index:
    """Like :func:`as_index`, but refuses non-integers instead of truncating them."""
    try:
        if isinstance(value, int):
            return (operator.index(value),)
        return tuple(operator.index(v) for v in value)
    except TypeError:
        raise TypeError(f"{what} must be integers, got {value!r}") from None


def _shape(shape: int | Sequence[int]) -> Index:
    shape = _ints(shape, "a shape")
    if any(s < 0 for s in shape):
        raise ValueError(f"shape {shape} has a negative extent")
    return shape


def _volume(shape: Index) -> int:
    n = 1
    for s in shape:
        n *= s
    return n


def _axes(order: Order, rank: int) -> Index:
    """The axes from slowest to fastest."""
    if isinstance(order, str):
        if order == "C":
            return tuple(range(rank))
        if order == "F":
            return tuple(range(rank - 1, -1, -1))
        raise ValueError(f"unknown order {order!r}; use 'C', 'F' or a permutation of the axes")
    axes = _ints(order, "an axis order")
    if sorted(axes) != list(range(rank)):
        raise ValueError(f"order {axes} is not a permutation of the {rank} axes")
    return axes


def linearize(coord: int | Sequence[int], shape: int | Sequence[int], order: Order = "C") -> int:
    """The position of ``coord`` when the points of ``shape`` are numbered in ``order``.

    ``order`` lists the axes from slowest to fastest, as loops are nested:
    ``"C"`` is ``(0, 1, ..., n-1)``, the last axis fastest (the order of
    :meth:`Grid.coords` and of ``Decomposition.partitions``); ``"F"`` is the
    reverse, the first axis fastest. ``linearize((1, 1), (2, 3))`` is 4;
    with ``order="F"`` it is 3.

    Rank 0: the one point ``()`` is 0. A shape with a zero extent has no
    points, so every coordinate is outside it. Raises ``ValueError`` for a bad
    shape, order or coordinate rank, ``IndexError`` for a coordinate outside
    the shape, ``TypeError`` for non-integers.
    """
    shape = _shape(shape)
    coord = _ints(coord, "a coordinate")
    axes = _axes(order, len(shape))
    if len(coord) != len(shape):
        raise ValueError(f"coordinate {coord} has rank {len(coord)}, shape {shape} has rank {len(shape)}")
    if not all(0 <= c < s for c, s in zip(coord, shape)):
        raise IndexError(f"coordinate {coord} outside shape {shape}")
    k = 0
    for a in axes:
        k = k * shape[a] + coord[a]
    return k


def delinearize(k: int, shape: int | Sequence[int], order: Order = "C") -> Index:
    """The inverse of :func:`linearize`: the coordinate numbered ``k``.

    Raises ``IndexError`` unless ``0 <= k < size`` (so always, for a shape with
    a zero extent; rank 0 has the single index 0).
    """
    shape = _shape(shape)
    axes = _axes(order, len(shape))
    try:
        k = operator.index(k)
    except TypeError:
        raise TypeError(f"a linear index must be an integer, got {k!r}") from None
    size = _volume(shape)
    if not 0 <= k < size:
        raise IndexError(f"linear index {k} outside [0, {size}) for shape {shape}")
    out = [0] * len(shape)
    for a in reversed(axes):
        k, out[a] = divmod(k, shape[a])
    return tuple(out)


def _coords(shape: Index, order: Order = "C") -> Iterator[Index]:
    """Every point of ``shape``, in ``order`` (the order of :func:`linearize`)."""
    axes = _axes(order, len(shape))
    if axes == tuple(range(len(shape))):
        return product(*(range(s) for s in shape))
    return _loops_in_axis_order(shape, axes)


def _loops_in_axis_order(shape: Index, axes: Index) -> Iterator[Index]:
    """Nested loops over ``axes`` (slowest first), yielding each point in its original axis order."""
    for loop in product(*[range(shape[a]) for a in axes]):
        point = [0] * len(shape)
        for axis, value in zip(axes, loop):
            point[axis] = value
        yield tuple(point)


@dataclass(frozen=True)
class Box:
    offset: Index
    size: Index

    def __post_init__(self) -> None:
        object.__setattr__(self, "offset", as_index(self.offset))
        object.__setattr__(self, "size", as_index(self.size))
        if len(self.offset) != len(self.size):
            raise ValueError(f"rank mismatch: offset {self.offset} size {self.size}")
        if any(s < 0 for s in self.size):
            raise ValueError(f"negative size {self.size}")

    @staticmethod
    def full(shape: Sequence[int]) -> "Box":
        shape = as_index(shape)
        return Box((0,) * len(shape), shape)

    @staticmethod
    def from_bounds(start: Sequence[int], stop: Sequence[int]) -> "Box":
        start, stop = as_index(start), as_index(stop)
        return Box(start, tuple(b - a for a, b in zip(start, stop)))

    @property
    def rank(self) -> int:
        return len(self.offset)

    @property
    def stop(self) -> Index:
        return tuple(o + s for o, s in zip(self.offset, self.size))

    @property
    def volume(self) -> int:
        v = 1
        for s in self.size:
            v *= s
        return v

    @property
    def empty(self) -> bool:
        return self.volume == 0

    def contains(self, index: int | Sequence[int]) -> bool:
        index = as_index(index)
        if len(index) != self.rank:
            raise ValueError(f"index {index} has rank {len(index)}, box has {self.rank}")
        return all(o <= i < o + s for i, o, s in zip(index, self.offset, self.size))

    def contains_box(self, other: "Box") -> bool:
        return other.empty or all(
            a0 <= b0 and b1 <= a1
            for a0, a1, b0, b1 in zip(self.offset, self.stop, other.offset, other.stop)
        )

    def intersect(self, other: "Box") -> Optional["Box"]:
        """The overlap of two boxes, or ``None`` if they are disjoint."""
        lo = tuple(max(a, b) for a, b in zip(self.offset, other.offset))
        hi = tuple(min(a, b) for a, b in zip(self.stop, other.stop))
        if any(h <= l for l, h in zip(lo, hi)):
            return None
        return Box.from_bounds(lo, hi)

    def shift(self, delta: Sequence[int]) -> "Box":
        """Translate by ``delta`` (e.g. global -> local coordinates with ``-origin``)."""
        return Box(tuple(o + d for o, d in zip(self.offset, as_index(delta))), self.size)

    def indices(self) -> Iterator[Index]:
        """Every index in the box, row-major. Intended for tests and small shapes."""
        return product(*(range(o, o + s) for o, s in zip(self.offset, self.size)))

    def __str__(self) -> str:
        return "[" + ", ".join(f"{a}:{b}" for a, b in zip(self.offset, self.stop)) + ")"


@dataclass(frozen=True)
class Domain:
    """An integer coordinate space ``[0, shape)``, with an optional name.

    A domain says which coordinates exist: a tensor's index space, an iteration
    space, a grid of logical workers or of physical PEs. It holds no storage
    (that is :class:`~distlayout.view.DataSource`) and no cut or placement.

    Three relations are kept apart:

    * geometric equality, ``a.box == b.box``: the same coordinates;
    * shape compatibility, ``a.shape == b.shape``; a decomposition applies to a
      domain when ``decomposition.check(a.shape)`` passes;
    * identity, ``a == b``: the same shape and the same name. Anonymous domains
      (``name=None``) are equal when their shapes are; a named domain never
      equals one with another name, or with none, whatever the shapes.

    Rank 0: ``Domain(())`` has one point, ``()``, numbered 0. Zero extents:
    ``Domain((3, 0))`` has no points; every coordinate and linear index is
    outside it.
    """

    shape: Index
    name: Optional[str] = None

    def __init__(self, shape: int | Sequence[int], name: Optional[str] = None) -> None:
        shape = _shape(shape)
        if name is not None:
            if not isinstance(name, str):
                raise TypeError(f"a domain name is a string or None, got {name!r}")
            if not name:
                raise ValueError("a domain name cannot be empty; use None for an anonymous domain")
        object.__setattr__(self, "shape", shape)
        object.__setattr__(self, "name", name)

    @property
    def rank(self) -> int:
        """The number of axes (dimensionality)."""
        return len(self.shape)

    @property
    def size(self) -> int:
        """The number of points."""
        return _volume(self.shape)

    @property
    def box(self) -> Box:
        return Box.full(self.shape)

    def contains(self, coord: int | Sequence[int]) -> bool:
        """Raises ``ValueError`` on a rank mismatch, as :meth:`Box.contains`."""
        return self.box.contains(_ints(coord, "a coordinate"))

    def check(self, coord: int | Sequence[int]) -> Index:
        """``coord`` as a tuple; ``IndexError`` unless it is a point of this domain, as ``Grid.check``."""
        coord = _ints(coord, "a coordinate")
        if len(coord) != self.rank or not self.box.contains(coord):
            raise IndexError(f"coordinate {coord} outside {self!r}")
        return coord

    def coords(self, order: Order = "C") -> Iterator[Index]:
        return _coords(self.shape, order)

    def linearize(self, coord: int | Sequence[int], order: Order = "C") -> int:
        return linearize(coord, self.shape, order)

    def delinearize(self, k: int, order: Order = "C") -> Index:
        return delinearize(k, self.shape, order)

    def __repr__(self) -> str:
        name = f", name={self.name!r}" if self.name is not None else ""
        return f"Domain({self.shape}{name})"


class IndexSet:
    """A set of ids on one axis, kept as sorted, merged half-open runs ``[(start, stop), ...]``.

    The region kind of irregular layouts: owned ids, ghost ids, import lists.
    Mostly-contiguous sets (a renumbered partition) stay a few runs long.
    """

    __slots__ = ("runs",)

    def __init__(self, runs: Sequence[Tuple[int, int]] = ()) -> None:
        merged: list = []
        for a, b in sorted((int(a), int(b)) for a, b in runs if b > a):
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        self.runs = tuple(merged)

    @staticmethod
    def from_ids(ids) -> "IndexSet":
        ids = sorted(set(int(i) for i in ids))
        runs, start, prev = [], None, None
        for i in ids:
            if start is None:
                start = prev = i
            elif i == prev + 1:
                prev = i
            else:
                runs.append((start, prev + 1))
                start = prev = i
        if start is not None:
            runs.append((start, prev + 1))
        return IndexSet(runs)

    @staticmethod
    def from_boxes(boxes, axis: int = 0) -> "IndexSet":
        return IndexSet([(b.offset[axis], b.stop[axis]) for b in boxes])

    def ids(self) -> List[int]:
        return [i for a, b in self.runs for i in range(a, b)]

    def __iter__(self):
        return iter(self.ids())

    def __len__(self) -> int:
        return sum(b - a for a, b in self.runs)

    def __bool__(self) -> bool:
        return bool(self.runs)

    def __contains__(self, i: int) -> bool:
        return any(a <= i < b for a, b in self.runs)

    def union(self, o: "IndexSet") -> "IndexSet":
        return IndexSet(self.runs + o.runs)

    def intersect(self, o: "IndexSet") -> "IndexSet":
        out, i, j = [], 0, 0
        while i < len(self.runs) and j < len(o.runs):
            (a, b), (c, d) = self.runs[i], o.runs[j]
            lo, hi = max(a, c), min(b, d)
            if lo < hi:
                out.append((lo, hi))
            if b < d:
                i += 1
            else:
                j += 1
        return IndexSet(out)

    def difference(self, o: "IndexSet") -> "IndexSet":
        out = []
        for a, b in self.runs:
            cur = a
            for c, d in o.runs:
                if d <= cur or c >= b:
                    continue
                if c > cur:
                    out.append((cur, c))
                cur = max(cur, d)
            if cur < b:
                out.append((cur, b))
        return IndexSet(out)

    __or__, __and__, __sub__ = union, intersect, difference

    def boxes(self) -> List[Box]:
        return [Box((a,), (b - a,)) for a, b in self.runs]

    def __eq__(self, o: object) -> bool:
        return isinstance(o, IndexSet) and self.runs == o.runs

    def __hash__(self) -> int:
        return hash(self.runs)

    def __repr__(self) -> str:
        return "IndexSet{" + ", ".join(f"{a}" if b == a + 1 else f"{a}:{b}" for a, b in self.runs) + "}"
