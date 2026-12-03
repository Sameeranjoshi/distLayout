"""Phase 1: one SPMD kernel whose data ownership and physical placement come from two layouts.

    data layout    spatial_tree(...)  bound to the (12, 8) data tensor   -> who owns which output element
    spatial layout spatial_tree(...)  bound to the (12, 8) PE array      -> where each logical herd sits

Both are built by the same function from the same Block cuts. The kernel is written once;
only the spatial tree changes between variants. Computation: C = 2 * A + 1, one element per core.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from spatial_proto import Grid, OwnerMap, placement_table, spatial_tree  # noqa: E402

SHAPE = (12, 8)


def herd_name(seg_rank, herd_rank):
    return f"herd_s{seg_rank}_h{herd_rank}"


def build(data_tree, place_tree, name="phase1"):
    """AIR launch. ``data_tree`` fixes the windows each herd reads and writes; ``place_tree`` only pins herds."""
    from air import api as air
    from air.api.types import f32
    data, place = placement_table(data_tree), placement_table(place_tree)
    A, C = air.tensor(list(SHAPE), f32), air.tensor(list(SHAPE), f32)
    with air.launch(name=name) as launch:
        @launch.body
        def _():
            for seg in data_tree.view.grid.coords():
                herds = [(h, v) for (s, h), v in data.items() if s == seg]
                x0, y0 = herds[0][1]["seg_origin"]
                sx, sy = herds[0][1]["seg_size"]
                with air.segment(name=f"seg_{seg[0]}_{seg[1]}") as sg:
                    @sg.body
                    def _():
                        l2_a = air.alloc([sx, sy], f32, scope=sg.private())
                        l2_c = air.alloc([sx, sy], f32, scope=sg.private())
                        air.ops.load(l2_a, A[x0:x0 + sx, y0:y0 + sy])
                        for h, v in herds:
                            ox, oy = v["herd_origin_rel"]                      # data window: from the data tree
                            px, py = place[(seg, h)]["herd_origin_abs"]        # physical pin: from the spatial tree
                            with air.herd([range(2), range(2)], name=herd_name(v["seg_rank"], v["herd_rank_local"]),
                                          at=(px, py)) as hd:
                                @hd.body
                                def _(tx, ty):
                                    a = air.alloc([1, 1], f32, scope=hd.private())
                                    c = air.alloc([1, 1], f32, scope=hd.private())
                                    air.ops.load(a, l2_a[ox + tx:ox + tx + 1, oy + ty:oy + ty + 1])
                                    c[:] = a[:] + a[:] + 1.0
                                    air.ops.store(c, l2_c[ox + tx:ox + tx + 1, oy + ty:oy + ty + 1])
                        air.ops.store(l2_c, C[x0:x0 + sx, y0:y0 + sy])
    return launch


def module_text(data_tree, place_tree):
    return str(build(data_tree, place_tree).build(target="wse"))


def variants():
    ident = spatial_tree()
    return {
        "identity": ident,
        "segments swapped": spatial_tree(seg_map=OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"})),
        "herds rotated": spatial_tree(herd_map=OwnerMap(Grid((3, 2)), {0: "(t0 + 1) mod 3", 1: "t1"})),
        "both": spatial_tree(seg_map=OwnerMap(Grid((2, 2)), {0: "1 - t0", 1: "t1"}),
                             herd_map=OwnerMap(Grid((3, 2)), {0: "(t0 + 1) mod 3", 1: "t1"})),
    }
