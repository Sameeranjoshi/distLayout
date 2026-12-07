"""The "API reference" pages of the tutorial site, written for mkdocstrings.

Every public name of ``distlayout`` goes on one topic page. On each page names
are grouped by how a user meets them (``distlayout.API_GROUPS``): called,
returned, or a building block. A class shows only the members a user needs
(``distlayout.API_MEMBERS``); its other public members are named in one line.
The text of each entry (signature, bases, docstring) is read from the code by
mkdocstrings when the site is built; nothing here repeats it.
"""

from __future__ import annotations

import inspect
from pathlib import Path
from typing import Dict, List

import distlayout

# (file name, title, one-line intro, names). Every name in distlayout.__all__ appears once.
TOPICS = [
    ("index_spaces", "Index spaces", "Coordinates, boxes and linear order (chapter 1).",
     ["Domain", "Box", "IndexSet", "linearize", "delinearize"]),
    ("cuts", "Cuts", "How a tensor is cut into pieces (chapter 2).",
     ["Block", "UnevenBlock", "Decomposition", "AxisRule"]),
    ("maps", "Maps", "Which worker gets each piece (chapters 3 and 6).",
     ["Grid", "Map", "Replicate", "OwnerMap", "TableMap", "cyclic", "block_cyclic", "skew", "t", "parse",
      "compose", "IndexMap", "BoundMap", "Composed", "Mapping"]),
    ("binding", "Binding and views",
     "Attaching a layout to data, and what you can ask the result (chapters 4, 5 and 7).",
     ["DataSource", "Layout", "bind", "bind_tree", "refine", "nest", "DistributedView", "TreeView",
      "MaterializationPlan", "Transfer", "Fit"]),
    ("checks", "Placement and access", "Legality checks and what a computation needs (chapters 8 and 10).",
     ["placement_problems", "check_placement", "PlacementProblem", "shared_workers", "access_plans",
      "output_plans"]),
    ("irregular", "Irregular partitions", "Owner arrays, ghosts and sparse products (extension E2).",
     ["owner_array", "CSRPattern", "grid_graph", "block_partition", "random_partition", "bfs_partition",
      "renumber", "inspect", "GhostSchedule", "scatter", "gather", "exchange", "spmv", "rectangle_fetch"]),
]

SECTION = {
    "call": "## You call these",
    "receive": "## Returned to you, then queried",
    "plumbing": "## Building blocks (most users never name these)",
}
ROLE_ORDER = ["call", "receive", "plumbing"]


def role_of(name: str) -> str:
    for role, names in distlayout.API_GROUPS.items():
        if name in names:
            return role
    raise KeyError(f"{name} is in no API group")


def entry(name: str) -> List[str]:
    """The markdown for one name: a mkdocstrings block, then notes."""
    obj = getattr(distlayout, name)
    role = role_of(name)
    lines = [f"::: distlayout.{name}"]
    helpers: List[str] = []
    if inspect.isclass(obj) and name in distlayout.API_MEMBERS:
        wanted = distlayout.API_MEMBERS[name]
        lines.append("    options:")
        lines.append("      members:")
        for member in wanted:
            lines.append(f"        - {member}")
        for member in sorted(dir(obj)):
            if not member.startswith("_") and member not in wanted:
                helpers.append(member)
    elif inspect.isclass(obj):
        lines.append("    options:")
        lines.append("      members: false")
    lines.append("")
    if role == "receive":
        lines.append(f"*You get one from `{distlayout.API_RETURNED_BY[name]}`.*")
        lines.append("")
    if helpers:
        quoted = []
        for helper in helpers:
            quoted.append(f"`{helper}`")
        lines.append(f"<small>Also public, used by the library itself: {', '.join(quoted)}</small>")
        lines.append("")
    return lines


def topic_page(title: str, intro: str, names: List[str]) -> str:
    by_role: Dict[str, List[str]] = {}
    for name in names:
        by_role.setdefault(role_of(name), []).append(name)
    lines = [f"# {title}", "", intro, ""]
    for role in ROLE_ORDER:
        if role not in by_role:
            continue
        lines.append(SECTION[role])
        lines.append("")
        for name in by_role[role]:
            lines.extend(entry(name))
    return "\n".join(lines)


def overview_page() -> str:
    lines = [
        "# API reference", "",
        "Every public name of `distlayout`, by topic. On each page the names are grouped by how you use them:", "",
        "- **you call these**: you build a description or ask a question with them;",
        "- **returned to you**: a function gives you one, and you call its methods;",
        "- **building blocks**: base classes most users never name.", "",
        "A class shows only the members a user needs; the rest are named under it. "
        "Signatures and descriptions are read from the code when the site is built.", "",
        "| Topic | Names |", "|---|---|",
    ]
    for slug, title, _, names in TOPICS:
        quoted = []
        for name in names:
            quoted.append(f"`{name}`")
        lines.append(f"| [{title}]({slug}.md) | {', '.join(quoted)} |")
    return "\n".join(lines) + "\n"


def write_pages(directory: Path) -> None:
    """Write ``index.md`` and one page per topic into ``directory`` (the staged ``api/`` folder)."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "index.md").write_text(overview_page(), encoding="utf-8")
    for slug, title, intro, names in TOPICS:
        (directory / f"{slug}.md").write_text(topic_page(title, intro, names), encoding="utf-8")


def listed_names() -> List[str]:
    names: List[str] = []
    for _, _, _, topic_names in TOPICS:
        names.extend(topic_names)
    return names
