import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from distlayout import *
from distlayout.backends.schedule import solve
ARRAY = DataSource(None, (12, 8))
G = lambda *s: Grid(s)
# two-level tree: segment then herd; the herd leaf holds a 2x2 box of PEs
two = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="segment",
             inner=Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), {0: 0, 1: 1}), level="herd"))
t2 = bind_tree(ARRAY, two); t2.validate()
p = t2.primary_owner((7, 5)); print("2-level owner", p, "herd-local PE", t2.local_index((7, 5), p), "footprint", t2.held_regions(p))
f2 = t2.flatten(); print(f2.to_attr())
s = solve(f2); print("solve 2-level: loops", s.loops, "recipes", s.recipes, "checks", s.checks, "scanned", s.scanned)
# 3-level flatten solve details
three = Layout(two.cut, two.map, inner=Layout(two.inner.cut, two.inner.map, inner=Layout(Decomposition(Block(0,2),Block(1,2)), Map(Grid((2,2)),{0:0,1:1}))))
f3 = bind_tree(ARRAY, three).flatten(); s3 = solve(f3)
print("solve 3-level: loops", s3.loops, "checks", [(g, str(e)) for g, e in s3.checks], "scanned", s3.scanned)
print("max pieces per leaf PE", f3.max_pieces)

# Option B: logical rank space (seg, herd, pe) = (4, 6, 4) -> physical grid 12x8 by an owner map
logical = DataSource(None, (4, 6, 4))
place = OwnerMap(Grid((12, 8), names=("x", "y")), {
    0: "(t0 floordiv 2) * 6 + (t1 floordiv 2) * 2 + t2 floordiv 2",
    1: "(t0 mod 2) * 4 + (t1 mod 2) * 2 + t2 mod 2"})
vb = bind(logical, Decomposition(Block(0, 4), Block(1, 6), Block(2, 4)), place); vb.validate()
print("B: physical PE of (seg 3, herd 0, pe 3):", vb.primary_owner((3, 0, 3)))
print("B: max pieces per physical PE", vb.max_pieces, "PEs with none:", sum(1 for pe in vb.grid.coords() if not vb.pieces_at(pe)))
sb = solve(vb); print("B solve loops", sb.loops, "recipes", sb.recipes, "checks", [(g, str(e)) for g, e in sb.checks], "scanned", sb.scanned)
# arbitrary permutation of 4 segments by a table: needs one piece coordinate
try:
    bind(ARRAY, Decomposition(Block(0, 2), Block(1, 2)), TableMap(Grid(4), [2, 0, 3, 1])).validate()
except Exception as e:
    print("TableMap 2-D:", type(e).__name__, e)
# snake herd order inside a segment: product of variables is refused
try:
    OwnerMap(Grid(6), {0: "t0 * 2 + (t0 mod 2) * t1"})
except Exception as e:
    print("snake:", type(e).__name__, e)
# reserved row (e.g. a memtile row) that belongs to no segment: every piece must have an owner
try:
    bind(DataSource(None, (12, 9)), Decomposition(Block(0, 2), UnevenBlock(1, sizes=(1, 4, 4))), Map(Grid((2, 2)), {0: 0, 1: 1}))
except Exception as e:
    print("reserved row:", type(e).__name__, e)
# Grid linearisation: only via coords() order / TableMap.linear
print("rank of seg (1,0):", list(Grid((2,2)).coords()).index((1, 0)))
