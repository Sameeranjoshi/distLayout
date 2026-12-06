"""Draw your own layouts with ``distlayout.viz.visualize`` (milestone 09).

    python3 examples/visualize.py [output directory]

Writes three self-contained pages (open them in any browser; no server, no AIR):

    one_layout.html      one bound view
    roles.html           data, compute and output views with their access and output plans
    hierarchy.html       a two-level tree with its placement problems

Nothing here is registered with the explorer: the page draws whatever facts
Python resolves, so any layout the library can bind works the same way.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distlayout import (Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap, access_plans,  # noqa: E402
                        bind, bind_tree, output_plans, placement_problems)
from distlayout.viz import visualize  # noqa: E402

A = DataSource(None, (8, 4))
WORKERS = Grid((4, 2))
STENCIL = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]


def one_layout(out: Path) -> str:
    """A single view: four row blocks, each held by both workers of its grid row (axis 1 replicated)."""
    view = bind(A, Decomposition(Block(0, 4)), Map(WORKERS, {0: 0}, replicate=[1]))
    return visualize(view, title="One layout", filename=str(out / "one_layout.html"))


def roles(out: Path) -> str:
    """Three independently bound views and the plans that relate them."""
    data = bind(A, Decomposition(Block(0, 4), Block(1, 2)), Map(WORKERS, {0: 0, 1: 1}))
    compute = bind(A, Decomposition(Block(0, 4), Block(1, 2)), OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"}))
    output = bind(A, Decomposition(Block(0, 8)), OwnerMap(WORKERS, {0: "t0 floordiv 2", 1: "t0 mod 2"}))
    relations = [
        {"id": "reads", "label": "stencil reads of A", "plans": access_plans(data, compute, STENCIL),
         "at": "compute", "source": "data", "offsets": STENCIL},
        {"id": "writes", "label": "B to its owners", "plans": output_plans(output, compute),
         "at": "output", "source": "compute"},
    ]
    return visualize({"data": data, "compute": compute, "output": output}, relations=relations,
                     labels={"data": "A (data)", "compute": "iterations", "output": "B (output)"},
                     title="Data, compute and output", filename=str(out / "roles.html"))


def hierarchy(out: Path) -> str:
    """A 12x8 array in four segments, each cut over a 3x2 group of workers."""
    inner = Layout(Decomposition(Block(0, 3), Block(1, 2)), Map(Grid((3, 2)), {0: 0, 1: 1}), level="herd")
    outer = Layout(Decomposition(Block(0, 2), Block(1, 2)), Map(Grid((2, 2)), {0: 0, 1: 1}), level="segment",
                   inner=inner)
    tree = bind_tree(DataSource(None, (12, 8)), outer)
    return visualize(tree, problems={"view": placement_problems(tree, require_occupied=True)},
                     title="Two levels", filename=str(out / "hierarchy.html"))


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    out = Path(argv[0]) if argv else Path.cwd()
    out.mkdir(parents=True, exist_ok=True)
    for make in (one_layout, roles, hierarchy):
        make(out)
        print(f"  wrote {out / (make.__name__ + '.html')}")


if __name__ == "__main__":
    main()
