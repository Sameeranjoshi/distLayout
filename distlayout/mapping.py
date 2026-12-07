"""Processor mapping: where partitions live on a logical PE grid.

The grid is a logical coordinate space -- for AIR, the herd's *iteration*
space, not its physical core count (``air.herd([range(0, n, tile)], shape=(2,))``
has n/tile logical points strip-mined onto 2 cores).

v0 rule set, kept deliberately strict so every PE's role is explicit:

* ``place={k: g}`` puts partition component ``k`` (the k-th decomposition rule)
  on grid axis ``g``. The rule's part count must equal the grid extent there:
  one partition per PE along that axis.
* ``replicate=(g, ...)`` makes every coordinate along grid axis ``g`` hold the
  same data. The primary owner is coordinate 0 on that axis; the others hold
  read-only replicas.
* A grid axis that is neither placed nor replicated is an error.

These rules are for ``Map``. Several partitions per PE (cyclic, overdecomposition) are expressed with
``OwnerMap`` or ``TableMap``.

All three are :class:`IndexMap` s: a total function ``primary`` from piece
coordinates to a grid point, widened to a set of holders by the replicated
axes. They are unbound rules: their source is the partition domain of whatever
decomposition they are bound with. ``m.on(source, destination)`` gives the same
rule with explicit endpoints, and :func:`~distlayout.composition.compose`
chains maps; both live in :mod:`distlayout.composition`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from itertools import product
from typing import Any, Dict, Iterator, List, Mapping as TMapping, Optional, Sequence, Tuple, TYPE_CHECKING

from .region import Index, Order, _coords, as_index, delinearize, linearize

if TYPE_CHECKING:
    from .composition import BoundMap
    from .expr import Expr

Coord = Tuple[int, ...]


@dataclass(frozen=True)
class Grid:
    shape: Tuple[int, ...]
    names: Optional[Tuple[str, ...]] = None

    def __init__(self, shape: int | Sequence[int], names: Optional[Sequence[str]] = None) -> None:
        shape = as_index(shape)
        if not shape or any(s < 1 for s in shape):
            raise ValueError(f"bad grid shape {shape}")
        if names is not None and len(names) != len(shape):
            raise ValueError(f"{len(names)} names for a rank-{len(shape)} grid")
        object.__setattr__(self, "shape", shape)
        object.__setattr__(self, "names", tuple(names) if names is not None else None)

    @property
    def rank(self) -> int:
        return len(self.shape)

    @property
    def size(self) -> int:
        n = 1
        for s in self.shape:
            n *= s
        return n

    def coords(self, order: Order = "C") -> Iterator[Coord]:
        """Every grid point, last axis fastest by default (see :func:`~distlayout.region.linearize`)."""
        return _coords(self.shape, order)

    def linearize(self, coord: Sequence[int], order: Order = "C") -> int:
        """The position of grid point ``coord`` in :meth:`coords` order."""
        return linearize(coord, self.shape, order)

    def delinearize(self, k: int, order: Order = "C") -> Coord:
        """The grid point at position ``k`` in :meth:`coords` order."""
        return delinearize(k, self.shape, order)

    def check(self, pe: Sequence[int]) -> Coord:
        pe = as_index(pe)
        if len(pe) != self.rank or not all(0 <= c < s for c, s in zip(pe, self.shape)):
            raise IndexError(f"PE {pe} outside grid {self.shape}")
        return pe

    def axis_name(self, g: int) -> str:
        return self.names[g] if self.names else f"g{g}"


class IndexMap(ABC):
    """A map: a total function from source coordinates to points of ``grid``, plus replicated axes.

    ``primary(s)`` is the one point that owns source point ``s``; it is 0 on
    every replicated axis. The holders of ``s`` are the points that agree with
    the primary everywhere except on the replicated axes. Partial maps (a
    source point with no owner) and other many-to-many relations are not maps.

    Subclasses provide ``grid``, ``replicate``, ``check(num_parts)`` and
    ``primary``; ``pes_of``, ``is_primary`` and ``on`` are shared.
    """

    @abstractmethod
    def primary(self, pid: Sequence[int]) -> Coord:
        """The grid point that owns source point ``pid``."""

    def pes_of(self, pid: Sequence[int]) -> Tuple[Coord, Tuple[Coord, ...]]:
        """``(primary, holders)`` of source point ``pid``."""
        primary = tuple(self.primary(pid))
        holders = []
        for rep in product(*(range(self.grid.shape[g]) for g in self.replicate)):   # type: ignore[attr-defined]
            c = list(primary)
            for g, r in zip(self.replicate, rep):                                   # type: ignore[attr-defined]
                c[g] = r
            holders.append(tuple(c))
        return primary, tuple(holders)

    def is_primary(self, pe: Coord) -> bool:
        return all(pe[g] == 0 for g in self.replicate)                               # type: ignore[attr-defined]

    def on(self, source: Any, destination: Any = None) -> "BoundMap":
        """This map with explicit endpoints: a :class:`~distlayout.composition.BoundMap`.

        ``source`` and ``destination`` are :class:`~distlayout.region.Domain` s
        or shapes (anonymous domains); the destination defaults to the grid's
        anonymous domain. The map itself is not changed.
        """
        from .composition import BoundMap
        return BoundMap(self, source, destination)


@dataclass(frozen=True)
class Mapping(IndexMap):
    grid: Grid
    place: Tuple[Tuple[int, int], ...]   # (partition component, grid axis)
    replicate: Tuple[int, ...]

    def __init__(self, grid: Grid, place: Optional[TMapping[int, int]] = None,
                 replicate: Sequence[int] = ()) -> None:
        place = dict(place or {})
        replicate = tuple(sorted(set(replicate)))
        used = list(place.values())
        if len(set(used)) != len(used):
            raise ValueError(f"two partition components placed on one grid axis: {place}")
        for g in used + list(replicate):
            if not 0 <= g < grid.rank:
                raise ValueError(f"grid axis {g} outside rank-{grid.rank} grid")
        both = set(used) & set(replicate)
        if both:
            raise ValueError(f"grid axes {sorted(both)} are both placed and replicated")
        missing = set(range(grid.rank)) - set(used) - set(replicate)
        if missing:
            raise ValueError(
                f"grid axes {sorted(missing)} are neither placed nor replicated; "
                f"say which with place= or replicate="
            )
        object.__setattr__(self, "grid", grid)
        object.__setattr__(self, "place", tuple(sorted(place.items())))
        object.__setattr__(self, "replicate", replicate)

    @property
    def place_dict(self) -> Dict[int, int]:
        return dict(self.place)

    def check(self, num_parts: Tuple[int, ...]) -> None:
        """Every partition component placed, and part counts match the grid."""
        placed = self.place_dict
        if set(placed) != set(range(len(num_parts))):
            raise ValueError(
                f"decomposition has {len(num_parts)} components, mapping places {sorted(placed)}"
            )
        for k, g in placed.items():
            if num_parts[k] != self.grid.shape[g]:
                raise ValueError(
                    f"component {k} has {num_parts[k]} parts but grid axis {g} has "
                    f"{self.grid.shape[g]} PEs (v0 needs one partition per PE)"
                )

    def partition_at(self, pe: Coord, ncomp: int) -> Tuple[int, ...]:
        placed = self.place_dict
        return tuple(pe[placed[k]] for k in range(ncomp))

    def primary(self, pid: Sequence[int]) -> Coord:
        base = [0] * self.grid.rank
        for k, g in self.place:
            base[g] = pid[k]
        return tuple(base)

    def exprs(self) -> Dict[int, "Expr"]:
        """This placement as owner-map expressions: grid axis g = t_k."""
        from .expr import Var
        return {g: Var(k) for k, g in self.place}


@dataclass(frozen=True)
class OwnerMap(IndexMap):
    """Owner map: each grid coordinate is a quasi-affine expression in the piece coordinates.

    ``OwnerMap(Grid(4), {0: "t0 mod 4"})`` sends piece ``(t0,)`` to PE
    ``t0 mod 4`` -- with ``Decomposition(Block(0, n))`` that is the cyclic
    layout. Several pieces may land on one PE; a PE may hold none. Grid axes
    without an expression are replicated (primary owner at coordinate 0), and
    must be listed in ``replicate=`` so the choice is explicit.
    """

    grid: Grid
    exprs_: Tuple[Tuple[int, "Expr"], ...]
    replicate: Tuple[int, ...]

    def __init__(self, grid: Grid, exprs: Optional[TMapping[int, Any]] = None, replicate: Sequence[int] = (),
                 *, exprs_: Optional[Sequence[Tuple[int, Any]]] = None) -> None:
        from .expr import parse
        # ``exprs_`` is the stored field's name; dataclasses.replace passes it by keyword.
        if (exprs is None) == (exprs_ is None):
            raise TypeError("OwnerMap takes exactly one of exprs= or exprs_=")
        if exprs is None:
            exprs = dict(exprs_)
        parsed = {int(g): parse(e) for g, e in dict(exprs).items()}
        replicate = tuple(sorted(set(replicate)))
        for g in list(parsed) + list(replicate):
            if not 0 <= g < grid.rank:
                raise ValueError(f"grid axis {g} outside rank-{grid.rank} grid")
        if set(parsed) & set(replicate):
            raise ValueError(f"grid axes {sorted(set(parsed) & set(replicate))} have an expression and are replicated")
        missing = set(range(grid.rank)) - set(parsed) - set(replicate)
        if missing:
            raise ValueError(f"grid axes {sorted(missing)} have no expression; give one or list them in replicate=")
        object.__setattr__(self, "grid", grid)
        object.__setattr__(self, "exprs_", tuple(sorted(parsed.items())))
        object.__setattr__(self, "replicate", replicate)

    def exprs(self) -> Dict[int, "Expr"]:
        return dict(self.exprs_)

    def check(self, num_parts: Tuple[int, ...]) -> None:
        """Every expression uses existing piece coordinates and lands inside the grid."""
        for g, e in self.exprs_:
            bad = [k for k in e.vars() if k >= len(num_parts)]
            if bad:
                raise ValueError(f"g{g} = {e} uses t{bad[0]}, but pieces have {len(num_parts)} coordinates")
        for pid in product(*(range(n) for n in num_parts)):
            for g, e in self.exprs_:
                v = e.eval(pid)
                if not 0 <= v < self.grid.shape[g]:
                    raise ValueError(f"piece {pid}: g{g} = {e} = {v}, outside grid axis of {self.grid.shape[g]} PEs")

    def primary(self, pid: Sequence[int]) -> Coord:
        base = [0] * self.grid.rank
        for g, e in self.exprs_:
            base[g] = e.eval(pid)
        return tuple(base)

    def __repr__(self) -> str:
        ex = "{" + ", ".join(f"{g}: {str(e)!r}" for g, e in self.exprs_) + "}"
        rep = f", replicate={list(self.replicate)}" if self.replicate else ""
        grid = f"Grid({tuple(self.grid.shape) if self.grid.rank > 1 else self.grid.shape[0]})"
        return f"OwnerMap({grid}, {ex}{rep})"


@dataclass(frozen=True)
class TableMap(IndexMap):
    """Irregular mapping: piece ``k`` (row-major piece order) goes to PE ``table[k]``.

    Entries are linear PE indices (row-major over the grid) or coordinate
    tuples. Replicated grid axes work as for the other mappings: the table names
    the primary (coordinate 0 there), every coordinate along them holds a copy.
    Built from an owner array by :func:`distlayout.irregular.owner_array`.
    """

    grid: Grid
    table: Tuple[Coord, ...]
    replicate: Tuple[int, ...]

    def __init__(self, grid: Grid, table: Sequence[Any], replicate: Sequence[int] = ()) -> None:
        replicate = tuple(sorted(set(replicate)))
        coords = []
        for e in table:
            c = grid.delinearize(int(e)) if isinstance(e, int) else tuple(int(v) for v in e)
            grid.check(c)
            if any(c[g] != 0 for g in replicate):
                raise ValueError(f"table entry {e}: coordinate on replicated axis must be 0 (the primary)")
            coords.append(c)
        for g in replicate:
            if not 0 <= g < grid.rank:
                raise ValueError(f"grid axis {g} outside rank-{grid.rank} grid")
        object.__setattr__(self, "grid", grid)
        object.__setattr__(self, "table", tuple(coords))
        object.__setattr__(self, "replicate", replicate)

    def check(self, num_parts: Tuple[int, ...]) -> None:
        n = 1
        for p in num_parts:
            n *= p
        if len(self.table) != n:
            raise ValueError(f"table has {len(self.table)} entries for {n} pieces")

    def _index(self, pid: Tuple[int, ...], num_parts: Optional[Tuple[int, ...]] = None) -> int:
        if len(pid) == 1:
            return pid[0]
        raise NotImplementedError("TableMap with multi-component pieces: give pieces of one cut")

    def primary(self, pid: Sequence[int]) -> Coord:
        return tuple(self.table[self._index(pid)])

    def exprs(self) -> Dict[int, "Expr"]:
        raise NotImplementedError("a TableMap has no owner expressions (it is a lookup table)")

    def linear(self) -> List[int]:
        """The table as linear PE indices (``Grid.linearize``, "C" order)."""
        out = []
        for c in self.table:
            out.append(self.grid.linearize(c))
        return out

    def __repr__(self) -> str:
        rep = f", replicate={list(self.replicate)}" if self.replicate else ""
        grid = f"Grid({tuple(self.grid.shape) if self.grid.rank > 1 else self.grid.shape[0]})"
        return f"TableMap({grid}, {self.linear()}{rep})"


def _flat(mapping: Any, num_parts: Optional[Sequence[int]] = None) -> Any:
    """The plain map behind a bound or composed map (its ``flat()``); any other map as it is.

    Consumers that read a map's representation (owner expressions, a table)
    call this first; ``num_parts`` supplies the source a composition may need.
    """
    flat = getattr(mapping, "flat", None)
    return mapping if flat is None else flat(num_parts)


def as_placement(mapping: Any, num_parts: Sequence[int]) -> Optional[Mapping]:
    """``mapping`` as a plain placement ``Map`` when it is one.

    An ``OwnerMap`` whose expressions are distinct bare coordinates
    (``g = t_k``), covering every piece coordinate, with as many pieces as PEs
    along each axis, *is* a placement; printing it as ``Map`` keeps text short
    and lets the AIR backend take it. A bound or composed map is judged by
    its flat form.
    """
    mapping = _flat(mapping, num_parts)
    if isinstance(mapping, Mapping):
        return mapping
    if isinstance(mapping, TableMap):           # identity table on one axis = a placement
        free = [g for g in range(mapping.grid.rank) if g not in mapping.replicate]
        if len(num_parts) != 1 or len(free) != 1 or mapping.grid.shape[free[0]] != num_parts[0]:
            return None
        g = free[0]
        if all(c[g] == k for k, c in enumerate(mapping.table)):
            return Mapping(mapping.grid, {0: g}, mapping.replicate)
        return None
    from .expr import Var
    ex = mapping.exprs()
    if not all(isinstance(e, Var) for e in ex.values()):
        return None
    ks = [e.k for e in ex.values()]
    if sorted(ks) != list(range(len(num_parts))):
        return None
    if any(num_parts[e.k] != mapping.grid.shape[g] for g, e in ex.items()):
        return None
    return Mapping(mapping.grid, {e.k: g for g, e in ex.items()}, mapping.replicate)


def Map(grid: Grid, place: Optional[TMapping[int, int]] = None, replicate: Sequence[int] = ()) -> Mapping:
    """Shorthand: ``Map(grid, {0: 0}, replicate=[1])``."""
    return Mapping(grid, place, replicate)


def Replicate(grid: Grid) -> Mapping:
    """Every PE holds the whole tensor; the primary owner is the origin PE."""
    return Mapping(grid, {}, tuple(range(grid.rank)))
