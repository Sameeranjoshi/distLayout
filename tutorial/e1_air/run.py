"""Extension E1, generating AIR: the plate's data layout as an MLIR-AIR module.

    python3 tutorial/e1_air/run.py [figure directory]
    python3 tutorial/e1_air/run.py --record          (with MLIR-AIR: rewrite recorded_output.txt)

Sections 1 to 3 need only distlayout: what the backend reads from the layout
(herd shape, windows, size classes, the inverted owner map) and what it
refuses. Section 4 builds the module with MLIR-AIR's ``air.api`` when it can be
imported; otherwise it prints the recorded output of a live run
(``recorded_output.txt``) and says so. Nothing is compiled for or run on an NPU.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))      # the repository, for distlayout

from distlayout import (Block, Box, DataSource, Decomposition, Grid, Map, OwnerMap, UnevenBlock,  # noqa: E402
                        access_plans, bind)
from distlayout.backends import air as air_backend  # noqa: E402
from distlayout.backends.schedule import Text, solve  # noqa: E402
from distlayout.viz import visualize  # noqa: E402

RECORDED = HERE / "recorded_output.txt"


def short(coord):
    """Worker (1, 0) printed as 10."""
    text = ""
    for c in coord:
        text += str(c)
    return text


def halo_request(view, worker, radius):
    """The worker's block grown by ``radius`` and clipped to the plate (chapter 5's request box)."""
    block = view.held_region(pe=worker)
    lo = []
    hi = []
    for a in range(len(view.shape)):
        lo.append(max(0, block.offset[a] - radius))
        hi.append(min(view.shape[a], block.offset[a] + block.size[a] + radius))
    return Box.from_bounds(start=tuple(lo), stop=tuple(hi))


def air_available():
    try:
        from air import api  # noqa: F401
    except ImportError:
        return False
    return True


def air_commit():
    source = os.environ.get("MLIR_AIR_SRC")
    if not source:
        return "unknown (MLIR_AIR_SRC not set)"
    result = subprocess.run(["git", "-C", source, "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return result.stdout.strip() or "unknown"


def dma_operands(line):
    """``dst[offsets] [sizes] [strides], src[...]`` of one ``air.dma_memcpy_nd`` line."""
    return line.split("air.dma_memcpy_nd (", 1)[1].split(") :", 1)[0]


def build_section(data, compute):
    """Section 4: build the modules with air.api and pick out the lines the page discusses."""
    lines = []
    module = str(air_backend.copy_kernel(view=data, halo=1).build(target="npu2"))
    text = module.splitlines()
    lines.append(f"   copy_kernel(data, halo=1).build(target='npu2'): {len(text)} lines of MLIR")
    for line in text:
        if line.startswith("#map"):              # the affine offsets the DMAs use
            lines.append("   " + line)
    herd = [line for line in text if "air.herd @" in line][0]
    lines.append("   " + herd.strip().split(" args(")[0])
    strip = [line for line in text if "scf.for" in line][0]
    lines.append("   " + strip.strip())
    tile = sorted(set(re.findall(r"memref<\d+x\d+xf32, 2 : i32>", module)))
    lines.append(f"   L1 tile per core (memory space 2): {', '.join(tile)}")
    loads = []
    stores = []
    for line in text:
        if "air.dma_memcpy_nd" not in line or "memref<12x8xf32>" in line:
            continue                               # skip the two L3 <-> L2 copies
        if "%alloc_5[" in line.split(",")[0]:      # destination first: into the L1 tile
            loads.append(dma_operands(line))
        else:
            stores.append(dma_operands(line))
    lines.append(f"   L2 -> L1 loads, one per size class ({len(loads)}):  dst[offsets] [sizes] [strides], src[...]")
    for operands in loads:
        lines.append(f"     {operands}")
    lines.append(f"   L1 -> L2 stores of the owned 3x4 block ({len(stores)}), e.g.")
    lines.append(f"     {stores[0]}")
    lines.append(f"   zero fills of edge tiles (memref.store of 0.0): {module.count('memref.store %cst')}")

    module = str(air_backend.copy_kernel(view=data, halo=1, cores=(4, 2)).build(target="npu2"))
    herd = [line for line in module.splitlines() if "air.herd @" in line][0]
    lines.append("   with cores=(4, 2):")
    lines.append("   " + herd.strip().split(" args(")[0])

    module = str(air_backend.copy_kernel(view=compute, name="shifted").build(target="npu2"))
    lines.append("   copy_kernel(compute) for the shifted owner map: the inverted map reaches the DMA offset")
    lines.append("   " + [line for line in module.splitlines() if line.startswith("#map =")][0])

    v3 = bind(
        source=DataSource(handle=None, global_shape=(12, 8, 4)),
        decomposition=Decomposition(
            Block(axis=0, parts=4),
            Block(axis=1, parts=2),
            Block(axis=2, parts=2),
        ),
        mapping=Map(grid=Grid(shape=(4, 2, 2)), place={0: 0, 1: 1, 2: 2}),
    )
    attempts = [
        ("copy_kernel(3-D grid (4, 2, 2))",
         lambda: air_backend.copy_kernel(view=v3).build(target="npu2")),
        ("copy_kernel(data, halo=1, boundary='pad')",
         lambda: air_backend.copy_kernel(view=data, halo=1, boundary="pad").build(target="npu2")),
    ]
    for what, attempt in attempts:
        try:
            attempt()
        except NotImplementedError as e:
            lines.append(f"   {what}: NotImplementedError: {e}")
        else:
            raise AssertionError(f"{what} was accepted")
    return lines


def check_section(lines):
    """The facts the page quotes from section 4, live or recorded."""
    text = "\n".join(lines)
    assert "in (%arg12=%c2, %arg13=%c2_2)" in text            # 4x2 workers strip-mined onto 2x2 cores
    assert "in (%arg12=%c4, %arg13=%c2)" in text              # one core per worker with cores=(4, 2)
    assert "memref<5x6xf32, 2 : i32>" in text                 # region_shape(data, halo=1)
    assert "L2 -> L1 loads, one per size class (6)" in text
    assert "#map2 = affine_map<()[s0, s1] -> (s0 * 6 + s1 * 3 - 1)>" in text
    assert "%arg14[%8, 0] [5, 5] [8, 1]" in text              # interior on axis 0, first on axis 1: [2:7, 0:5), worker 10
    assert "L1 -> L2 stores of the owned 3x4 block (6)" in text
    assert "(((s0 * 2 + s1 - 1) mod 4) * 3)" in text          # axis-0 offset of piece (tx - 1) mod 4
    assert "air.api supports 1-D and 2-D herd grids; got 3-D" in text
    assert "pad_before/pad_after are not supported by air.api yet" in text


def main(argv):
    record = "--record" in argv
    paths = [a for a in argv if not a.startswith("--")]
    out = paths[0] if paths else None

    # --8<-- [start:views]
    WORKERS = Grid(shape=(4, 2))
    BLOCKS = Decomposition(
        Block(axis=0, parts=4),
        Block(axis=1, parts=2),
    )
    A = DataSource(
        handle=None,                   # stands in for an L2 buffer; inside a kernel, bind the air.alloc instead
        global_shape=(12, 8),
    )
    data = bind(
        source=A,
        decomposition=BLOCKS,
        mapping=Map(grid=WORKERS, place={0: 0, 1: 1}),
    )
    compute = bind(
        source=A,
        decomposition=BLOCKS,
        mapping=OwnerMap(grid=WORKERS, exprs={0: "(t0 + 1) mod 4", 1: "t1"}),
    )
    # --8<-- [end:views]

    # --8<-- [start:windows]
    print("== 1. What the backend reads from the data layout (no AIR needed)")
    print(f"   herd_space(data) = {air_backend.herd_space(view=data)}")
    print(f"   worker 10: offsets {air_backend.offsets(view=data, coords=(1, 0))}, "
          f"slice_key {air_backend.slice_key(view=data, coords=(1, 0))}")
    print(f"   region_shape(data, halo=1) = {air_backend.region_shape(view=data, halo=1)}: a 3x4 block plus one cell per side")
    classes = air_backend.size_classes(view=data, halo=1)
    print(f"   size classes: {len(classes[0])} on axis 0 (first, interior, last), {len(classes[1])} on axis 1 "
          f"-> {len(classes[0]) * len(classes[1])} static branches")
    print("   per worker: owned block, halo window loaded from L2 (chapter 5's request box)")
    for worker in WORKERS.coords():
        window = halo_request(data, worker, 1)
        print(f"     {short(worker)}: owns {data.held_region(pe=worker)}, loads {window} ({window.size[0]}x{window.size[1]})")
    # --8<-- [end:windows]
    assert [len(r) for r in air_backend.herd_space(view=data)] == [4, 2]
    assert air_backend.offsets(view=data, coords=(1, 0)) == (3, 0)
    assert air_backend.region_shape(view=data, halo=1) == (5, 6)
    assert (len(classes[0]), len(classes[1])) == (3, 2)
    assert str(halo_request(data, (1, 0), 1)) == "[2:7, 0:5)"
    assert data.plan(pe=(1, 0), request=halo_request(data, (1, 0), 1)).request == Box((2, 0), (5, 5))

    # --8<-- [start:solve]
    print("\n== 2. The compute layout is an owner map: the backend inverts it")
    schedule = solve(view=compute)
    tx = Text.var(name="tx")           # symbolic herd coordinates and loop index
    ty = Text.var(name="ty")
    s0 = Text.var(name="s0")
    piece = schedule.pieces(x=(tx, ty), s=(s0,))
    print(f"   solve(compute): {schedule.slots} piece per worker, loop s0 over range({schedule.loops[0]}); "
          f"worker (tx, ty) holds piece ({piece[0]}, {piece[1]})")
    for i in range(4):
        print(f"     worker {i}0 holds piece {schedule.concrete(pe=(i, 0))[0][1]}, "
              f"the block {compute.held_region(pe=(i, 0))}")
    # --8<-- [end:solve]
    assert schedule.loops == [1] and schedule.slots == 1 and str(piece[0]) == "(tx - 1) % 4 + s0*4" and str(piece[1]) == "ty"
    assert schedule.concrete(pe=(1, 0)) == [(0, (0, 0))] and schedule.concrete(pe=(0, 0)) == [(0, (3, 0))]

    print("\n== 3. What distlayout refuses before any AIR is involved")
    uneven = bind(
        source=A,
        decomposition=Decomposition(
            UnevenBlock(axis=0, parts=5),
            Block(axis=1, parts=2),
        ),
        mapping=OwnerMap(grid=WORKERS, exprs={0: "t0 mod 4", 1: "t1"}),
    )
    attempts = [
        ("offsets(compute, (1, 0))", lambda: air_backend.offsets(view=compute, coords=(1, 0))),
        ("schedule(uneven owner map)", lambda: air_backend.schedule(view=uneven)),
    ]
    for what, attempt in attempts:
        try:
            attempt()
        except NotImplementedError as e:
            print(f"   {what}: NotImplementedError: {e}")
        else:
            raise AssertionError(f"{what} was accepted")

    # --8<-- [start:build]
    print("\n== 4. The module (MLIR-AIR air.api; built as text, not compiled, not run)")
    if air_available():
        lines = build_section(data, compute)
        print(f"   live: MLIR-AIR commit {air_commit()}")
        if record:
            RECORDED.write_text(f"MLIR-AIR commit {air_commit()}\n" + "\n".join(lines) + "\n", encoding="utf-8")
    else:
        recorded = RECORDED.read_text(encoding="utf-8").splitlines()
        print(f"   MLIR-AIR is not importable here. Recorded output of a live run, {recorded[0]}:")
        lines = recorded[1:]
    for line in lines:
        print(line)
    # --8<-- [end:build]
    check_section(lines)

    # --8<-- [start:figure]
    neighbourhood = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            neighbourhood.append((dx, dy))
    reads = access_plans(               # the halo box, as 9 shifted copies of each block
        data=data,
        compute=data,
        offsets=neighbourhood,
    )
    if out is not None:
        visualize(
            views={"data": data},
            relations=[
                {"id": "halo", "label": "halo of radius 1 (what halo_load brings into L1)",
                 "plans": reads, "at": "data", "source": "data", "offsets": neighbourhood},
            ],
            labels={"data": "A in L2 (blocks, one per herd point)"},
            title="E1: the layout the AIR backend reads",
            filename=f"{out}/figure.html",
        )
    # --8<-- [end:figure]
    print("\nAll checks passed.")


if __name__ == "__main__":
    main(sys.argv[1:])
