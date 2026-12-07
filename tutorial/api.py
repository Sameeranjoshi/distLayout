"""The "API at a glance" section at the bottom of every chapter page.

For each chapter, ``CHAPTER_API`` names the library objects the chapter
introduces. ``api_section`` lists every public member of each one, a line per
member (signature and the first line of its docstring), read from the library
itself, so the list is always the library's real public surface.
"""

from __future__ import annotations

import importlib
import inspect
from typing import List

CHAPTER_API = {
    "01_plate": ["Domain", "Box", "IndexSet"],
    "02_cuts": ["Block", "UnevenBlock", "Decomposition"],
    "03_maps": ["Grid", "Map", "Replicate", "OwnerMap", "TableMap", "cyclic", "skew"],
    "04_bind": ["Layout", "DataSource", "DistributedView", "bind"],
    "05_plan": ["MaterializationPlan", "Transfer"],
    "06_compose": ["compose", "Composed"],
    "07_hierarchy": ["bind_tree", "TreeView", "Fit"],
    "08_placement": ["placement_problems", "check_placement", "PlacementProblem"],
    "09_transform": ["refine", "nest"],
    "10_access": ["shared_workers", "access_plans", "output_plans"],
    "11_final": ["viz.visualize"],
    "e1_air": ["backends.schedule.solve", "backends.air"],
    "e2_irregular": ["owner_array", "CSRPattern", "GhostSchedule", "inspect", "exchange", "spmv",
                     "scatter", "gather"],
}


def resolve(name: str):
    """The object called ``name`` inside the ``distlayout`` package."""
    parts = name.split(".")
    if len(parts) == 1:
        return getattr(importlib.import_module("distlayout"), name)
    module = importlib.import_module("distlayout." + ".".join(parts[:-1]))
    try:
        return getattr(module, parts[-1])
    except AttributeError:
        return importlib.import_module("distlayout." + name)


def summary(obj) -> str:
    doc = inspect.getdoc(obj) or ""
    for line in doc.splitlines():
        if line.strip():
            text = line.strip().replace("``", "").replace(":meth:", "").replace("`", "")
            if len(text) > 90:
                text = text[:87].rstrip() + "..."
            return text
    return ""


def signature(obj) -> str:
    try:
        text = str(inspect.signature(obj))
    except (TypeError, ValueError):
        return "(...)"
    text = text.replace("self, ", "").replace("(self)", "()")
    text = text.replace('"', "").replace("'", "")
    return text.split(" -> ")[0]            # the call shape; return types are in the docstrings


def entries_for(name: str):
    """``(member, text, doc)`` for the object ``name``; ``member`` is None for the constructor line."""
    import dataclasses
    obj = resolve(name)
    short = name.split(".")[-1]
    entries = []
    if inspect.isclass(obj):
        doc = summary(obj)
        if doc.startswith(short + "("):
            doc = ""                            # the automatic docstring of a dataclass
        entries.append((None, f"{short}{signature(obj)}", doc))
        members = set(n for n in dir(obj) if not n.startswith("_"))
        if dataclasses.is_dataclass(obj):
            for field in dataclasses.fields(obj):
                members.add(field.name)
        for member in sorted(members):
            try:
                static = inspect.getattr_static(obj, member)
            except AttributeError:
                static = None                   # a dataclass field without a default
            if isinstance(static, property):
                entries.append((member, f"{short}.{member}", summary(static.fget)))
            elif isinstance(static, (staticmethod, classmethod)):
                func = static.__func__
                entries.append((member, f"{short}.{member}{signature(func)}", summary(func)))
            elif inspect.isfunction(static):
                entries.append((member, f"{short}.{member}{signature(static)}", summary(static)))
            else:
                entries.append((member, f"{short}.{member}", ""))
    elif inspect.ismodule(obj):
        for member in sorted(n for n in dir(obj) if not n.startswith("_")):
            value = getattr(obj, member)
            if inspect.isfunction(value) and value.__module__ == obj.__name__:
                entries.append((member, f"{short}.{member}{signature(value)}", summary(value)))
    else:
        entries.append((None, f"{short}{signature(obj)}", summary(obj)))
    return entries


def format_lines(entries) -> List[str]:
    """Aligned ``text  # doc`` lines; a summary too wide for its line goes on the line above."""
    width = max(len(text) for _, text, _ in entries) if entries else 0
    width = min(width, 64)
    lines = []
    for _, text, doc in entries:
        if doc and len(text) > width:
            lines.append(f"# {doc}")
            lines.append(text)
        elif doc:
            lines.append(f"{text.ljust(width)}  # {doc}")
        else:
            lines.append(text)
    return lines


def lines_for(name: str) -> List[str]:
    """Every public member of ``name``, one line each (the full list)."""
    return format_lines(entries_for(name))


def split_members(name: str, with_constructor: bool):
    """``(main, helpers)`` line lists: the members ``API_MEMBERS`` names, in its order, and the rest."""
    import distlayout
    entries = entries_for(name)
    wanted = distlayout.API_MEMBERS.get(name.split(".")[-1])
    constructor = [e for e in entries if e[0] is None]
    members = [e for e in entries if e[0] is not None]
    if wanted is None:
        return format_lines((constructor if with_constructor else []) + members), []
    by_name = {}
    for entry in members:
        by_name[entry[0]] = entry
    main = []
    for member in wanted:
        main.append(by_name[member])
    helpers = [e for e in members if e[0] not in wanted]
    return format_lines((constructor if with_constructor else []) + main), format_lines(helpers)


ROLE_TITLES = {
    "call": "You call these",
    "receive": "You receive these, then query them",
    "plumbing": "Building blocks (most users never name these)",
}


def role_of(name: str) -> str:
    """``call``, ``receive`` or ``plumbing``, from the library's own ``API_GROUPS``."""
    import distlayout
    for role, names in distlayout.API_GROUPS.items():
        if name in names:
            return role
    return "call"                       # modules and helpers outside the top-level API


def api_section(chapter: str) -> str:
    """Markdown for the chapter's "API at a glance" section ('' if it has none)."""
    import distlayout
    names = CHAPTER_API.get(chapter, [])
    if not names:
        return ""
    out = ["", "## API at a glance", "",
           "What this chapter introduced, grouped by how you use it. The list is read from the "
           "library when the site was built: one line per member, its call shape, then what it does. "
           "The [API reference](../api/index.md) has the full descriptions.", ""]
    for role in ("call", "receive", "plumbing"):
        chosen = [n for n in names if role_of(n.split(".")[-1]) == role]
        if not chosen:
            continue
        out.append(f"### {ROLE_TITLES[role]}")
        out.append("")
        for name in chosen:
            short = name.split(".")[-1]
            main, helpers = split_members(name, with_constructor=(role != "receive"))
            if role == "receive":
                title = f"{short}  ·  you get one from {distlayout.API_RETURNED_BY[short]}"
            else:
                title = short
            marker = "???" if role == "plumbing" else "???+"
            out.append(f'{marker} abstract "{title}"')
            out.append("")
            out.append("    ```text")
            for line in main:
                out.append("    " + line)
            out.append("    ```")
            out.append("")
            if helpers:
                out.append(f'??? note "{short}: other public members (helpers library code calls)"')
                out.append("")
                out.append("    ```text")
                for line in helpers:
                    out.append("    " + line)
                out.append("    ```")
                out.append("")
    return "\n".join(out)
