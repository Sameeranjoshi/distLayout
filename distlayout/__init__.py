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

# For each class in the ``call`` and ``receive`` groups: the members a user needs, in reading order.
# Everything else public on the class is a helper that other library code calls. Listed members
# are checked to exist (tests/test_api_groups.py).
API_MEMBERS = {
    "Domain": ("rank", "size", "name", "contains", "linearize", "delinearize", "coords", "box"),
    "Box": ("from_bounds", "full", "volume", "stop", "rank", "contains", "contains_box", "intersect",
            "shift", "indices", "empty"),
    "IndexSet": ("from_ids", "from_boxes", "ids", "runs", "union", "intersect", "difference", "boxes"),
    "Block": ("bounds", "part_of", "sizes"),
    "UnevenBlock": ("parts", "policy", "bounds", "part_of", "sizes"),
    "Decomposition": ("region", "partitions", "partition_of", "partition_domain", "local_index",
                      "global_index"),
    "Grid": ("rank", "size", "names", "coords", "linearize", "delinearize"),
    "OwnerMap": ("on", "primary", "pes_of"),
    "TableMap": ("on", "primary", "pes_of", "linear"),
    "Layout": ("cut", "map", "level", "inner", "overrides", "pieces"),
    "DataSource": ("handle", "global_shape", "origin", "extent", "window", "is_global"),
    "CSRPattern": ("rowptr", "colidx", "ncols", "nrows", "nnz", "row", "needed", "permute", "cut_edges",
                   "from_rows"),
    "DistributedView": ("shape", "grid", "primary_owner", "holders", "owned_region", "owned_regions",
                        "held_region", "held_regions", "local_index", "global_index", "local_shape",
                        "max_local_shape", "is_local", "is_primary", "partition_of", "partitions",
                        "source_region", "plan", "table", "validate", "to_attr"),
    "TreeView": ("primary_owner", "holders", "held_regions", "local_index", "global_index",
                 "local_shape", "paths", "classes", "subtree", "flatten", "fit", "validate"),
    "MaterializationPlan": ("pe", "request", "transfers", "local", "remote", "is_local"),
    "Transfer": ("region", "dst_offset", "src_pe", "local"),
    "Fit": ("level", "needed", "available", "where", "fits", "split"),
    "PlacementProblem": ("rule", "path", "level", "detail"),
    "GhostSchedule": ("summary", "messages", "volume", "values", "items"),
    "IndexMap": ("on", "primary", "pes_of"),
    "BoundMap": ("inverse", "preimage", "is_bijective", "primary", "pes_of", "grid", "flat"),
    "Composed": ("source", "destination", "inverse", "preimage", "is_bijective", "replace", "primary",
                 "pes_of", "grid", "flat"),
}
