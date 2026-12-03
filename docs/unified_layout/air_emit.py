"""Emit 4 segments x 6 herds with every herd pinned (at=) from the distlayout tree."""
import sys
from spatial_proto import OwnerMap, Grid, placement_table, spatial_tree
from air import api as air
from air.api.types import f32


def build(tree, name="spatial"):
    tab = placement_table(tree)
    A = air.tensor([4], f32)
    with air.launch(name=name) as launch:
        @launch.body
        def _():
            for seg in tree.view.grid.coords():
                herds = [(h, v) for (s, h), v in tab.items() if s == seg]
                with air.segment(name=f"seg_{seg[0]}_{seg[1]}") as sg:
                    @sg.body
                    def _():
                        l2 = air.alloc([4], f32, scope=sg.private())
                        for h, v in herds:
                            with air.herd([range(2), range(2)], name=f"herd_s{v['seg_rank']}_h{v['herd_rank_local']}",
                                          at=v["herd_origin_abs"]) as hd:
                                @hd.body
                                def _(tx, ty):
                                    a = air.alloc([4], f32, scope=hd.private())
                                    air.ops.fill(a, 0.0)
                                    air.ops.store(a, l2)
                        air.ops.store(l2, A)
    return launch


if __name__ == "__main__":
    perm = len(sys.argv) > 1 and sys.argv[1] == "swap"
    tree = spatial_tree(seg_map=OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"}) if perm else None)
    print(build(tree).build(target="wse"))
