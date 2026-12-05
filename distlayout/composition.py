"""Maps with explicit endpoints, and composition that keeps its parts.

``Map``, ``OwnerMap`` and ``TableMap`` are unbound rules: their source is the
partition domain of the decomposition they are bound with. Two objects add
explicit endpoints and chaining without changing those rules::

    m.on(source, destination=None)  -> BoundMap    the rule between two named or anonymous domains
    compose(a, b, ...)              -> Composed    apply a, then b, ...; every part is kept

Endpoint rules, applied wherever one map's endpoint must accept a domain given
by something else (``compose``, re-specializing with ``.on``, ``bind``):

* R1: the shapes are equal.
* R2: two named domains match only when the names are equal, whatever the shapes.
* R3: an anonymous required endpoint accepts a named one and is specialized to it.
* R4: a named required endpoint never accepts an anonymous one; name the
  provider explicitly (``.on`` for a map; ``Layout(..., pieces=)`` for the
  decomposition's partition domain, which is anonymous otherwise).
* R5: specialization only narrows: a name is never dropped, and two different
  names never meet, directly or through an anonymous intermediate.

A :class:`Composed` is itself a map, so ``bind`` takes it unchanged. Consumers
that read a representation (owner expressions, tables: ``as_placement``,
``to_attr``, ``nest``, the explorer, AIR) use its :meth:`Composed.flat` form;
their output is flat. Reverse queries (``preimage``, ``inverse``,
``is_bijective``) need a known source and enumerate it: their cost is the
number of source points. There is no symbolic solver.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence, Tuple

from .expr import substitute_all
from .mapping import Coord, Grid, IndexMap, Mapping, OwnerMap, TableMap, as_placement
from .region import Domain, as_index


def _domain(d: Any) -> Domain:
    return d if isinstance(d, Domain) else Domain(d)


def _match(required: Domain, provided: Domain, where: str,
           hint: str = "name the provided domain explicitly with .on(...)") -> Domain:
    """The endpoint both sides agree on (rules R1–R5), or a ``ValueError`` naming the broken rule."""
    if required.shape != provided.shape:
        raise ValueError(f"{where}: {provided!r} does not fit {required!r}: the shapes differ (R1)")
    if required.name is None:
        return provided
    if provided.name is None:
        raise ValueError(f"{where}: {required!r} is named and {provided!r} is anonymous (R4); {hint}")
    if required.name != provided.name:
        raise ValueError(f"{where}: {provided!r} is not {required!r}: the names differ (R2)")
    return required


def _source(m: Any) -> Optional[Domain]:
    """The declared source of ``m``, or ``None`` for an unbound rule."""
    if isinstance(m, (BoundMap, Composed)):
        return m.source
    return None


def _destination(m: Any) -> Domain:
    """The declared destination of ``m``; an unbound rule's is its grid's anonymous domain."""
    if isinstance(m, (BoundMap, Composed)):
        return m.destination
    return Domain(m.grid.shape)


def _primary(m: Any, s: Coord) -> Coord:
    if isinstance(m, IndexMap):
        return tuple(m.primary(s))
    return tuple(m.pes_of(s)[0])                       # a duck-typed map that binds but is not an IndexMap


def _has_table(m: Any) -> bool:
    if isinstance(m, BoundMap):
        return _has_table(m.map)
    if isinstance(m, Composed):
        return any(_has_table(p) for p in m.parts)
    return isinstance(m, TableMap)


_NAME_THE_PIECES = 'name the pieces with Layout(cut, map, pieces="<name>")'


def _check_pieces(m: Any, pieces: Domain) -> None:
    """``bind``'s check of map ``m`` against the decomposition's piece domain, which a ``Layout`` may name."""
    if isinstance(m, BoundMap):
        _match(m.source, pieces, "map source", _NAME_THE_PIECES)
    elif isinstance(m, Composed):
        _check_pieces(m.parts[0], pieces)
    else:
        m.check(pieces.shape)
        return
    _no_multi_coordinate_table(m, pieces.shape)


def _no_multi_coordinate_table(m: Any, num_parts: Sequence[int]) -> None:
    if _has_table(m) and len(num_parts) != 1:
        raise NotImplementedError(f"a table over pieces with {len(num_parts)} coordinates cannot be bound: views, "
                                  f"AIR and the explorer read tables over one coordinate; use it for map queries "
                                  f"and composition only")


class _ReverseQueries:
    """Queries that need the source: answered by enumerating it."""

    def _known_source(self, what: str) -> Domain:
        source = self.source                                           # type: ignore[attr-defined]
        if source is None:
            raise ValueError(f"{what} needs a known source: give the first map one with .on(source)")
        return source

    def preimage(self, coord: Sequence[int]) -> Tuple[Coord, ...]:
        """Every source point held at ``coord`` (replicas included), in "C" order of the source."""
        source = self._known_source("preimage")
        coord = self.grid.check(coord)                                 # type: ignore[attr-defined]
        out = []
        for s in source.coords():
            if coord in self.pes_of(s)[1]:                             # type: ignore[attr-defined]
                out.append(s)
        return tuple(out)

    def is_bijective(self) -> bool:
        """Every grid point is the primary of exactly one source point, and nothing is replicated."""
        source = self._known_source("is_bijective")
        if self.replicate:                                             # type: ignore[attr-defined]
            return False
        images = set()
        for s in source.coords():
            images.add(self.primary(s))                                # type: ignore[attr-defined]
        return len(images) == source.size == self.grid.size           # type: ignore[attr-defined]

    def inverse(self) -> "BoundMap":
        """The inverse map, from this destination to this source; ``ValueError`` saying why there is none.

        A placement (bare coordinates, ``as_placement``) inverts to a placement
        ``Mapping``; any other bijection to a ``TableMap`` (no closed form is
        derived).
        """
        source = self._known_source("inverse")
        grid, replicate = self.grid, self.replicate                    # type: ignore[attr-defined]
        if replicate:
            raise ValueError(f"no inverse: grid axes {list(replicate)} are replicated, so a source point has "
                             f"several holders")
        back = {}
        for s in source.coords():
            y = self.primary(s)                                        # type: ignore[attr-defined]
            if y in back:
                raise ValueError(f"no inverse: {back[y]} and {s} both go to {y}")
            back[y] = s
        for y in grid.coords():
            if y not in back:
                raise ValueError(f"no inverse: {y} receives nothing")
        if source.rank == 0:
            raise NotImplementedError("the inverse would map onto a rank-0 grid; a Grid needs at least one axis")
        try:
            placement = as_placement(self, source.shape)
        except NotImplementedError:                                    # no flat form: not a placement
            placement = None
        if placement is not None:
            place = {}
            for k, g in placement.place:
                place[g] = k
            rule: IndexMap = Mapping(Grid(source.shape), place)
        else:
            table = []
            for y in grid.coords():
                table.append(back[y])
            rule = TableMap(Grid(source.shape), table)
        return BoundMap(rule, self.destination, source)                # type: ignore[attr-defined]


@dataclass(frozen=True)
class BoundMap(_ReverseQueries, IndexMap):
    """An unbound rule ``map`` between explicit ``source`` and ``destination`` domains.

    Built by ``m.on(source, destination)``. The rule is checked on the source
    once, here; queries outside the source raise ``IndexError``. ``.on`` on a
    bound map specializes it again (R5: names only narrow). A ``TableMap`` over
    a source with several coordinates is looked up in "C" order of the source.
    """

    map: Any
    source: Domain
    destination: Domain

    def __init__(self, map: Any, source: Any, destination: Any = None) -> None:
        source = _domain(source)
        if destination is None:                        # keep what the map declares (anonymous for a rule)
            destination = _destination(map)
        else:
            destination = _match(_destination(map), _domain(destination), "destination")
        known = _source(map)
        if known is not None:
            source = _match(known, source, "source")
        elif isinstance(map, Composed):
            map.parts[0].check(source.shape)           # not Composed.check, which adds bind's table limit
        else:
            map.check(source.shape)
        if isinstance(map, BoundMap):
            map = map.map
        object.__setattr__(self, "map", map)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "destination", destination)

    @property
    def grid(self) -> Grid:
        return self.map.grid

    @property
    def replicate(self) -> Tuple[int, ...]:
        return self.map.replicate

    def primary(self, pid: Sequence[int]) -> Coord:
        pid = self.source.check(pid)
        if isinstance(self.map, TableMap) and self.source.rank != 1:
            return tuple(self.map.table[self.source.linearize(pid)])
        return _primary(self.map, pid)

    def check(self, num_parts: Sequence[int]) -> None:
        """An anonymous piece domain of this shape must fit the source (R1, R4)."""
        _check_pieces(self, Domain(num_parts))

    def exprs(self):
        return self.map.exprs()

    def flat(self, num_parts: Optional[Sequence[int]] = None) -> Any:
        """The unbound rule, flattened if it is a composition."""
        if isinstance(self.map, Composed):
            return self.map.flat(self.source.shape)
        if isinstance(self.map, TableMap) and self.source.rank != 1:
            raise NotImplementedError("a TableMap over pieces with several coordinates has no flat form")
        return self.map

    def __repr__(self) -> str:
        return f"{self.map!r}.on({self.source!r}, {self.destination!r})"


@dataclass(frozen=True)
class Composed(_ReverseQueries, IndexMap):
    """``parts`` applied in order: ``Composed(a, b)(s) = b(a(s))``. Built by :func:`compose`.

    The parts are kept as given, so each can be inspected and replaced
    (:meth:`replace`). ``domains`` are the endpoints between them after the
    endpoint rules: ``domains[0]`` is the source (``None`` when the first part
    is unbound), ``domains[-1]`` the destination. An unbound part between two
    named endpoints is specialized there, not changed. Only the last part may
    replicate. Nested compositions are merged into one list of parts.
    """

    parts: Tuple[Any, ...]
    domains: Tuple[Optional[Domain], ...]

    def __init__(self, *parts: Any) -> None:
        merged = []
        for p in parts:
            if isinstance(p, Composed):
                merged.extend(p.parts)
            else:
                merged.append(p)
        if len(merged) < 2:
            raise ValueError(f"a composition needs at least two maps, got {len(merged)}")
        for i, p in enumerate(merged[:-1]):
            if p.replicate:
                raise NotImplementedError(f"part {i} replicates grid axes {list(p.replicate)}; composing after a "
                                          f"replicated map composes relations, which is not supported. Only the "
                                          f"last map may replicate")
        domains = [_source(merged[0])]
        for i in range(1, len(merged)):
            provided = _destination(merged[i - 1])
            required = _source(merged[i])
            where = f"compose, between part {i - 1} and part {i}"
            if required is not None:
                domains.append(_match(required, provided, where))
                continue
            try:
                merged[i].check(provided.shape)
            except ValueError as e:
                raise ValueError(f"{where}: {e}") from None
            domains.append(provided)
        domains.append(_destination(merged[-1]))
        object.__setattr__(self, "parts", tuple(merged))
        object.__setattr__(self, "domains", tuple(domains))

    @property
    def grid(self) -> Grid:
        return self.parts[-1].grid

    @property
    def replicate(self) -> Tuple[int, ...]:
        return self.parts[-1].replicate

    @property
    def source(self) -> Optional[Domain]:
        return self.domains[0]

    @property
    def destination(self) -> Domain:
        destination = self.domains[-1]
        assert destination is not None                 # the last part always has one
        return destination

    def primary(self, pid: Sequence[int]) -> Coord:
        x = self.source.check(pid) if self.source is not None else as_index(pid)
        for p in self.parts:
            x = _primary(p, x)
        return x

    def check(self, num_parts: Sequence[int]) -> None:
        """``bind``'s check: the first part must accept the decomposition's pieces."""
        self.parts[0].check(num_parts)
        _no_multi_coordinate_table(self, num_parts)

    def replace(self, i: int, part: Any) -> "Composed":
        """The same composition with part ``i`` replaced; every other part is kept as it is."""
        if not 0 <= i < len(self.parts):
            raise IndexError(f"part {i} outside a composition of {len(self.parts)}")
        parts = list(self.parts)
        parts[i] = part
        return Composed(*parts)

    def exprs(self):
        """The flat owner expressions; ``NotImplementedError`` when a part is a table, as for ``TableMap``."""
        if _has_table(self):
            raise NotImplementedError("a composition with a TableMap has no owner expressions (it is a lookup table)")
        return self.flat().exprs()

    def flat(self, num_parts: Optional[Sequence[int]] = None) -> Any:
        """One plain map with the same holders, for consumers that read a representation.

        Quasi-affine parts substitute into one ``OwnerMap``. With a table, the
        composition is tabulated over its source (``num_parts`` when the first
        part is unbound) into a ``TableMap``, which takes one piece coordinate.
        """
        if not _has_table(self):
            exprs = dict(self.parts[0].exprs())
            for p in self.parts[1:]:
                composed = {}
                for g, e in p.exprs().items():
                    composed[g] = substitute_all(e, exprs)
                exprs = composed
            return OwnerMap(self.grid, exprs, self.replicate)
        source = self.source
        if num_parts is not None:
            given = Domain(num_parts)
            if source is not None and source.shape != given.shape:
                raise ValueError(f"flat: {given!r} does not fit the source {source!r}")
            source = source or given
        if source is None and isinstance(self.parts[0], TableMap):
            source = Domain(len(self.parts[0].table))
        if source is None:
            raise ValueError("flat: a composition with a table needs its source; pass num_parts or give the first "
                             "map one with .on(source)")
        if source.rank != 1:
            raise NotImplementedError("a TableMap over pieces with several coordinates has no flat form")
        table = []
        for s in source.coords():
            table.append(self.primary(s))
        return TableMap(self.grid, table, self.replicate)

    def __repr__(self) -> str:
        return "compose(" + ", ".join(repr(p) for p in self.parts) + ")"


def compose(first: Any, second: Any, *more: Any) -> Composed:
    """Apply ``first``, then ``second``, then each of ``more``: ``compose(a, b)(s) = b(a(s))``.

    Adjacent endpoints must match (rules in the module docstring); the result's
    source is the first map's, its destination the last map's. The parts are
    kept. ``compose(a, b).flat()`` is the single equivalent owner map or table.
    """
    return Composed(first, second, *more)
