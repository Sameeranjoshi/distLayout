import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from distlayout import *
from distlayout.backends.schedule import solve

ARRAY = DataSource(None, (12, 8))         # axis 0 = x (columns), axis 1 = y (rows); one element = one PE
SEG = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2), names=("sx","sy")), {0: 0, 1: 1}), level="segment",
      inner=Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2), names=("hx","hy")), {0: 0, 1: 1}), level="herd",
      inner=Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2), names=("px","py")), {0: 0, 1: 1}), level="pe")))
tree = bind_tree(ARRAY, SEG)
tree.validate()
print("owner of PE (7,5):", tree.primary_owner((7, 5)))
print("segments:")
for s in tree.view.grid.coords():
    print("  ", s, tree.view.held_region(s))
print("herds in segment (1,0):")
child = tree.children[(1, 0)]
for h in child.view.grid.coords():
    print("  ", h, child.view.held_region(h), "-> global", tree.held_regions(((1,0), h, (0,0))))
print("local_index (7,5) at its leaf:", tree.local_index((7,5), tree.primary_owner((7,5))))
print("global_index (0,) of ((1,1),(0,0),(1,1)):", tree.global_index((0,0), ((1,1),(0,0),(1,1))))
flat = tree.flatten()
print(flat.to_attr())
print(flat.table().splitlines()[:3])
sch = solve(flat)
print("solve loops", sch.loops, "recipes", sch.recipes)
# permuted placement: swap segment rows
perm = Layout(Decomposition(Block(0, 2), Block(1, 2)), OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"}), level="segment", inner=SEG.inner)
pt = bind_tree(ARRAY, perm); pt.validate()
print("permuted owner of PE (7,5):", pt.primary_owner((7, 5)))
print("permuted seg (0,0) footprint:", pt.view.held_region((0, 0)))
pf = pt.flatten(); print(pf.to_attr())
print("solve perm", solve(pf).recipes)
