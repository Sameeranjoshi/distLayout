"""distlayout: distributed data layouts over existing tensors and buffers.

    Data source + Layout(Decomposition, Mapping)  --bind-->  DistributedView
    DistributedView + requested region     --plan-->  MaterializationPlan
    data, compute, output views + offsets  --access_plans / output_plans-->  plans per worker

The core has no dependencies. ``distlayout.backends.air`` lowers a view to
``air.api`` calls and imports MLIR-AIR only when used.
"""

from .access import access_plans, output_plans, shared_workers
from .composition import BoundMap, Composed, compose
from .decomposition import AxisRule, Block, Decomposition, UnevenBlock
from .expr import parse, t
from .irregular import (CSRPattern, GhostSchedule, bfs_partition, block_partition, exchange, gather, grid_graph,
                        inspect, owner_array, random_partition, rectangle_fetch, renumber, scatter, spmv)
from .layouts import block_cyclic, cyclic, nest, refine, skew
from .mapping import Grid, IndexMap, Map, Mapping, OwnerMap, Replicate, TableMap
from .region import Box, Domain, IndexSet, delinearize, linearize
from .spatial import PlacementProblem, check_placement, placement_problems
from .tree import Fit, Layout, TreeView, bind_tree
from .view import DataSource, DistributedView, MaterializationPlan, Transfer, bind

__all__ = [
    "AxisRule", "Block", "UnevenBlock", "Decomposition",
    "Grid", "IndexMap", "Mapping", "Map", "Replicate", "OwnerMap", "t", "parse",
    "BoundMap", "Composed", "compose",
    "cyclic", "block_cyclic", "skew", "refine", "nest",
    "TableMap", "owner_array", "CSRPattern", "GhostSchedule", "inspect",
    "block_partition", "random_partition", "bfs_partition", "renumber", "grid_graph",
    "scatter", "gather", "exchange", "spmv", "rectangle_fetch",
    "Layout", "TreeView", "Fit", "bind_tree",
    "PlacementProblem", "placement_problems", "check_placement",
    "shared_workers", "access_plans", "output_plans",
    "Box", "IndexSet", "Domain", "linearize", "delinearize",
    "DataSource", "DistributedView", "MaterializationPlan", "Transfer", "bind",
]

# Which names in ``__all__`` a user needs, and how. Every name is in exactly one group
# (tests/test_api_groups.py). ``__all__`` itself is unchanged.
API_GROUPS = {
    # You call these: they build a description, or answer a question about one.
    "call": (
        "Domain", "Box", "IndexSet", "linearize", "delinearize",
        "Block", "UnevenBlock", "Decomposition",
        "Grid", "Map", "Replicate", "OwnerMap", "TableMap", "t", "parse",
        "cyclic", "block_cyclic", "skew", "refine", "nest", "compose",
        "Layout", "DataSource", "bind", "bind_tree",
        "placement_problems", "check_placement",
        "shared_workers", "access_plans", "output_plans",
        "owner_array", "CSRPattern", "grid_graph", "inspect", "block_partition", "random_partition",
        "bfs_partition", "renumber", "scatter", "gather", "exchange", "spmv", "rectangle_fetch",
    ),
    # You never construct these: a function returns them and you call their methods.
    "receive": (
        "DistributedView", "TreeView", "MaterializationPlan", "Transfer", "Fit",
        "PlacementProblem", "GhostSchedule", "IndexMap", "BoundMap", "Composed",
    ),
    # Base classes and building blocks, for isinstance checks and extension. Most users never name them.
    "plumbing": ("AxisRule", "Mapping"),
}

# For each name in ``receive``: the call that gives you one.
API_RETURNED_BY = {
    "DistributedView": "bind(...)",
    "TreeView": "bind_tree(...)",
    "MaterializationPlan": "view.plan(...)",
    "Transfer": "view.plan(...).transfers",
    "Fit": "tree.fit(...)",
    "PlacementProblem": "placement_problems(...)",
    "GhostSchedule": "inspect(...)",
    "IndexMap": "Map(...)",
    "BoundMap": "index_map.on(...)",
    "Composed": "compose(...)",
}
