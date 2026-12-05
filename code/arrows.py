"""Arrowheads for journal figures.

Import this file. Do not reimplement the head with FancyArrowPatch or with a
triangle whose length and width are both in data coordinates.

The head is a filled isosceles triangle sized in points, so a vertical arrow
and a horizontal arrow have the same head on the page.
"""

# Measured from the accepted PRISMA flowcharts and the BioRender plate:
# shaft : head width : head length ≈ 1 : 5 : 5. Straight sides, flat base, sharp tip.
SHAFT_PT = 1.15
HEAD_LENGTH_PT = 6.0
HEAD_HALF_WIDTH_PT = 3.0  # full base = 6.0 pt
BAR_PT = 4.6               # inhibition bar, perpendicular to the shaft


def draw_arrow(ax, p1, p2, color, lw=SHAFT_PT, dashed=False, z=4):
    """Straight connector. Tip is p2. Shaft ends inside the triangle."""
    return _draw(ax, p1, p2, color, lw=lw, dashed=dashed, head=True, z=z)


def draw_inhibition(ax, p1, p2, color, lw=SHAFT_PT, dashed=False, z=4):
    """Same shaft, no triangle. Ends in a perpendicular bar."""
    return _draw(ax, p1, p2, color, lw=lw, dashed=dashed, head=False, z=z)


def _to_inch(ax, x, y):
    w, h = ax.figure.get_size_inches()
    box = ax.get_position()
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    return (
        box.x0 * w + (x - xmin) / (xmax - xmin) * box.width * w,
        box.y0 * h + (y - ymin) / (ymax - ymin) * box.height * h,
    )


def _to_data(ax, ix, iy):
    w, h = ax.figure.get_size_inches()
    box = ax.get_position()
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    return (
        xmin + (ix / w - box.x0) / box.width * (xmax - xmin),
        ymin + (iy / h - box.y0) / box.height * (ymax - ymin),
    )


def _draw(ax, p1, p2, color, lw, dashed, head, z):
    from matplotlib.patches import Polygon

    ix1, iy1 = _to_inch(ax, *p1)
    ix2, iy2 = _to_inch(ax, *p2)
    dx, dy = ix2 - ix1, iy2 - iy1
    length = (dx * dx + dy * dy) ** 0.5
    if length < 1e-9:
        return
    ux, uy = dx / length, dy / length
    hl = min(HEAD_LENGTH_PT, max(length * 72.0 * 0.42, 2.4)) / 72.0
    overlap = min(1.1 / 72.0, hl * 0.22)
    if head:
        sex, sey = ix2 - ux * (hl - overlap), iy2 - uy * (hl - overlap)
    else:
        sex, sey = ix2, iy2
    sx, sy = _to_data(ax, sex, sey)
    ax.plot(
        [p1[0], sx], [p1[1], sy],
        color=color, lw=lw, solid_capstyle="butt",
        linestyle=(0, (3.2, 1.8)) if dashed else "-",
        zorder=z, clip_on=False,
    )
    if head:
        bcx, bcy = ix2 - ux * hl, iy2 - uy * hl
        px, py = -uy * (HEAD_HALF_WIDTH_PT / 72.0), ux * (HEAD_HALF_WIDTH_PT / 72.0)
        scale = hl / (HEAD_LENGTH_PT / 72.0)
        px, py = px * scale, py * scale
        ax.add_patch(Polygon(
            [p2, _to_data(ax, bcx + px, bcy + py), _to_data(ax, bcx - px, bcy - py)],
            closed=True, facecolor=color, edgecolor="none", linewidth=0,
            joinstyle="miter", zorder=z + 0.2, clip_on=False,
        ))
    else:
        half = (BAR_PT / 72.0) / 2.0
        px, py = -uy * half, ux * half
        a = _to_data(ax, ix2 + px, iy2 + py)
        b = _to_data(ax, ix2 - px, iy2 - py)
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=lw,
                solid_capstyle="butt", zorder=z + 0.2, clip_on=False)
    return None
