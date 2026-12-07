"""Small SVG pictures of a 2-D domain, drawn from values the library computed.

Chapters before ``bind`` (1 to 3) and the irregular chapter have no bound view
for ``distlayout.viz.visualize`` to draw, so they use this helper instead. It
draws only what the caller passes in: a label and a colour key per cell, and
the positions of the cut lines. It computes nothing about layouts itself.

Orientation, the same as ``distlayout.viz.visualize``: axis 0 runs top to
bottom (rows), axis 1 left to right (columns), so cell ``(a0, a1)`` is drawn at
row ``a0``, column ``a1``.
"""

from __future__ import annotations

import html
from typing import Callable, Dict, Hashable, Optional, Sequence, Tuple

from distlayout.viz import PE_COLORS

CELL = 34
MARGIN = 28
LEGEND_W = 150


def color_of(key: Hashable, keys: Sequence[Hashable]) -> str:
    """A stable colour for ``key``: its position in ``keys``, cycled through the explorer palette."""
    return PE_COLORS[list(keys).index(key) % len(PE_COLORS)]


def grid_svg(shape: Tuple[int, int],
             label: Callable[[Tuple[int, int]], str],
             color: Optional[Callable[[Tuple[int, int]], Optional[str]]] = None,
             cuts: Tuple[Sequence[int], Sequence[int]] = ((), ()),
             title: str = "",
             legend: Optional[Dict[str, str]] = None) -> str:
    """An SVG of a grid with ``shape[0]`` rows and ``shape[1]`` columns.

    ``label(cell)`` is the text in a cell; ``color(cell)`` its fill (``None``
    for none); ``cuts`` the positions of thick cut lines on axis 0 (drawn
    horizontally) and on axis 1 (drawn vertically); ``legend`` maps a text to
    a colour, drawn under the grid.
    """
    height, width = shape
    top = MARGIN + (22 if title else 0)
    svg_w = MARGIN * 2 + width * CELL
    svg_w = max(svg_w, MARGIN * 2 + len(title) * 8)          # room for the title
    per_row = max(1, (svg_w - MARGIN) // LEGEND_W)
    legend_rows = 0
    if legend:
        legend_rows = (len(legend) + per_row - 1) // per_row
    svg_h = top + height * CELL + MARGIN + legend_rows * 22
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" '
           f'width="{svg_w}" height="{svg_h}" font-family="system-ui, sans-serif" font-size="11">']
    if title:
        out.append(f'<text x="{MARGIN}" y="{MARGIN + 4}" font-size="14" font-weight="600" '
                   f'fill="#17253C">{html.escape(title)}</text>')
    for col in range(width):
        out.append(f'<text x="{MARGIN + col * CELL + CELL / 2}" y="{top - 6}" text-anchor="middle" '
                   f'fill="#8896A8">{col}</text>')
    for row in range(height):
        out.append(f'<text x="{MARGIN - 8}" y="{top + row * CELL + CELL / 2 + 4}" text-anchor="end" '
                   f'fill="#8896A8">{row}</text>')
    for row in range(height):
        for col in range(width):
            cell = (row, col)
            fill = color(cell) if color else None
            px = MARGIN + col * CELL
            py = top + row * CELL
            out.append(f'<rect x="{px}" y="{py}" width="{CELL}" height="{CELL}" '
                       f'fill="{fill or "#F6F9FD"}" fill-opacity="{0.85 if fill else 1}" '
                       f'stroke="#DDE7F2" stroke-width="1"/>')
            text_fill = "#FFFFFF" if fill else "#17253C"
            out.append(f'<text x="{px + CELL / 2}" y="{py + CELL / 2 + 4}" text-anchor="middle" '
                       f'fill="{text_fill}">{html.escape(label(cell))}</text>')
    for c1 in cuts[1]:
        px = MARGIN + c1 * CELL
        out.append(f'<line x1="{px}" y1="{top}" x2="{px}" y2="{top + height * CELL}" '
                   f'stroke="#17253C" stroke-width="2.5"/>')
    for c0 in cuts[0]:
        py = top + c0 * CELL
        out.append(f'<line x1="{MARGIN}" y1="{py}" x2="{MARGIN + width * CELL}" y2="{py}" '
                   f'stroke="#17253C" stroke-width="2.5"/>')
    out.append(f'<rect x="{MARGIN}" y="{top}" width="{width * CELL}" height="{height * CELL}" '
               f'fill="none" stroke="#17253C" stroke-width="2.5"/>')
    if legend:
        k = 0
        for text, fill in legend.items():
            lx = MARGIN + (k % per_row) * LEGEND_W
            ly = top + height * CELL + 18 + (k // per_row) * 22
            out.append(f'<rect x="{lx}" y="{ly - 10}" width="14" height="14" fill="{fill}"/>')
            out.append(f'<text x="{lx + 20}" y="{ly + 1}" fill="#17253C">{html.escape(text)}</text>')
            k += 1
    out.append("</svg>")
    return "\n".join(out)


def write(directory: Optional[str], name: str, svg: str) -> None:
    """Write ``svg`` as ``directory/name`` when a directory was given on the command line."""
    if directory is None:
        return
    with open(f"{directory}/{name}", "w", encoding="utf-8") as f:
        f.write(svg)
