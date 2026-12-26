"""anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(74, 74, 68, 0.28)" if THEME == "light" else "rgba(184, 183, 176, 0.28)"

# Imprint sequential ramp for marks (see prompts/default-style-guide.md "Continuous Data"), (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names, rows in path order
X = "x"  # role: x
Y = "y"  # role: y
Z = "z"  # role: z
TIME = "Position along the knot, t"  # role: color

# Data: trefoil knot, a closed curve sampled at 1,200 points (deterministic, no randomness);
# replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
t = np.linspace(0.0, 1.0, 1200)
a = 2 * np.pi * t
df = pd.DataFrame({X: np.sin(a) + 2 * np.sin(2 * a), Y: np.cos(a) - 2 * np.cos(2 * a), Z: -np.sin(3 * a), TIME: t})

# Plot: orthographic view from elevation 45°, azimuth -45° (world x, y, z → screen u, v), so the
# knot's crossings open up; pygal has no 3D chart type, so axes, ticks and grid are projected the same way
trajectory = df[[X, Y, Z]].to_numpy(dtype=float)
elapsed = df[TIME].to_numpy(dtype=float)
num_points = len(df)
ELEV, AZIM = np.radians(45), np.radians(-45)
PROJ = np.array(
    [[np.cos(AZIM), -np.sin(AZIM), 0.0], [np.sin(AZIM) * np.sin(ELEV), np.cos(AZIM) * np.sin(ELEV), np.cos(ELEV)]]
)
TOWARD_VIEWER = np.cross(PROJ[0], PROJ[1])  # world direction pointing at the viewer: larger means nearer
screen = trajectory @ PROJ.T  # a row with a missing value projects to NaN and breaks the line there

# Box around the path in world units; X and Y run along its front floor edges, Z up its left corner.
# One shared tick step (1, 2 or 5 × 10^k) for at most eight ticks on the longest axis keeps the box at equal scale
lo_world, hi_world = np.nanmin(trajectory, axis=0), np.nanmax(trajectory, axis=0)
span = (hi_world - lo_world).max()
raw_step = (span if span > 0 else 1.0) / 8  # a single point still gets a unit box
magnitude = 10 ** np.floor(np.log10(raw_step))
TICK = magnitude * min((m for m in (1, 2, 5, 10) if m * magnitude >= raw_step))
(x0, y0, z0), (x1, y1, z1) = np.floor(lo_world / TICK) * TICK, np.ceil(hi_world / TICK) * TICK
tick_len = 0.03 * (x1 - x0 + y1 - y0)
out_x, out_y = np.array([0.0, -1.0, 0.0]), np.array([1.0, 0.0, 0.0])  # outward from the X and Y edges
out_z = np.array([-1.0, -1.0, 0.0]) / np.sqrt(2)  # outward from the left corner, straight left on screen
x_ticks, y_ticks, z_ticks = (np.arange(a_, b_ + TICK / 2, TICK) for a_, b_ in ((x0, x1), (y0, y1), (z0, z1)))

axis_world = [[(x0, y0, z0), (x1, y0, z0)], [(x1, y0, z0), (x1, y1, z0)], [(x0, y0, z0), (x0, y0, z1)]]
grid_world = [[(t_, y0, z0), (t_, y1, z0)] for t_ in x_ticks] + [[(x0, t_, z0), (x1, t_, z0)] for t_ in y_ticks]
tick_world = (
    [[(t_, y0, z0), np.array((t_, y0, z0)) + tick_len * out_x] for t_ in x_ticks]
    + [[(x1, t_, z0), np.array((x1, t_, z0)) + tick_len * out_y] for t_ in y_ticks]
    + [[(x0, y0, t_), np.array((x0, y0, t_)) + tick_len * out_z] for t_ in z_ticks]
)
grid, axes, ticks = [], [], []
for segments, series in ((grid_world, grid), (axis_world, axes), (tick_world, ticks)):
    for segment in segments:
        series += [tuple(p) for p in np.array(segment, dtype=float) @ PROJ.T] + [None]

# Canvas: equal screen units per pixel on both axes so the projection is not stretched.
# pygal reserves `margin` on every side and `spacing + title_font_size` for the title, and pads
# the plot box by 2% of each range
WIDTH, HEIGHT, MARGIN, SPACING = 3200, 1800, 60, 30
TITLE_FS, LABEL_FS = 66, 44
view_w, view_h = WIDTH - 2 * MARGIN, HEIGHT - 2 * MARGIN - (SPACING + TITLE_FS)
LABEL_GAP = 12  # px between the end of a tick and the near edge of its number
GLYPH_W, GLYPH_H = 0.58 * LABEL_FS, 0.74 * LABEL_FS  # digit advance and height of the tick font

# Tick numbers and axis names: each anchor is the text centre, placed so the text's near edge sits
# LABEL_GAP px from the tick's end along the tick's own screen direction. The scale depends on the
# labels and the labels on the scale, so two passes settle it
tick_ends = [(np.array((t_, y0, z0)) + tick_len * out_x, out_x, f"{t_:g}", 1.0) for t_ in x_ticks] + [
    (np.array((x1, t_, z0)) + tick_len * out_y, out_y, f"{t_:g}", 1.0) for t_ in y_ticks
]
tick_ends += [(np.array((x0, y0, t_)) + tick_len * out_z, out_z, f"{t_:g}", 1.0) for t_ in z_ticks]
widest = max(len(text) for _, _, text, _ in tick_ends) * GLYPH_W
name_ends = [
    (np.array(((x0 + x1) / 2, y0, z0)) + tick_len * out_x, out_x, X, 1.0),
    (np.array((x1, (y0 + y1) / 2, z0)) + tick_len * out_y, out_y, Y, 1.0),
    (np.array((x0, y0, z1)), np.array([0.0, 0.0, 1.0]), Z, 1.0),
]
px_per_unit = 100.0
for _ in range(2):
    text_screen, text_labels = [], []
    for k, (end, direction, text, _) in enumerate(tick_ends + name_ends):
        is_name = k >= len(tick_ends)
        d = direction @ PROJ.T
        d = d / np.linalg.norm(d) if np.linalg.norm(d) > 0 else np.array([1.0, 0.0])
        w, h = (GLYPH_W * len(text), GLYPH_H) if not is_name else (GLYPH_W, GLYPH_H)
        # the name stands beyond the number column: skip over the widest number as well
        skip = (abs(d[0]) * widest + abs(d[1]) * GLYPH_H + LABEL_GAP) if is_name else 0.0
        reach = LABEL_GAP + skip + abs(d[0]) * w / 2 + abs(d[1]) * h / 2
        text_screen.append(end @ PROJ.T + d * reach / px_per_unit)
        text_labels.append(text)
    text_screen = np.array(text_screen)
    extent = np.vstack([screen, text_screen, np.array(grid_world[0] + grid_world[-1]) @ PROJ.T])
    pad = 0.5 * LABEL_FS / px_per_unit
    lo, hi = np.nanmin(extent, axis=0) - pad, np.nanmax(extent, axis=0) + pad
    px_per_unit = min(view_w / (hi[0] - lo[0]), view_h / (hi[1] - lo[1])) / 1.04
center = (lo + hi) / 2
half = np.array([view_w, view_h]) / px_per_unit / 2 / 1.04

# Time key in the top right corner: a bar drawn in the line's own ramp, with its end values
num_key = 40
key_len, key_top = 0.16 * 2 * half[0], center[1] + 0.9 * half[1]
key_x = np.linspace(center[0] + 0.85 * half[0] - key_len, center[0] + 0.85 * half[0], num_key + 1)
key_text = [
    ((key_x[0] + key_x[-1]) / 2, key_top, TIME),
    (key_x[0], key_top - 2 * LABEL_FS / px_per_unit, f"{np.nanmin(elapsed):.3g}"),
    (key_x[-1], key_top - 2 * LABEL_FS / px_per_unit, f"{np.nanmax(elapsed):.3g}"),
]
key_y = key_top - 1.0 * LABEL_FS / px_per_unit

# pygal prints a point's label value_font_size px right of it and 4/3 value_font_size px below it;
# with value_font_size at 0.26 x the label size the centred text sits on its anchor
shift = np.array([-0.26 * LABEL_FS, 0.0]) / px_per_unit
labels = [{"value": tuple(p + shift), "label": text} for p, text in zip(text_screen, text_labels, strict=True)]
labels += [{"value": (x + shift[0], y), "label": text} for x, y, text in key_text]


def ramp_hex(share):
    """Hex colour at share (0 to 1) along the Imprint marks ramp, blended linearly in sRGB."""
    pos = [p for p, _ in SEQ_MARKS]
    rgb = [np.interp(share, pos, [int(h[i : i + 2], 16) for _, h in SEQ_MARKS]) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c):02X}" for c in rgb)


# The path is split into short pieces that share their end points, so the line stays continuous and
# each piece takes its colour from t. Pieces are added far to near, so the nearer strand lies on top
# at every crossing. Each point carries a tooltip with t, x, y and z to two decimals
num_segments = 120
bounds = np.linspace(0, num_points - 1, num_segments + 1).round().astype(int)
t_min, t_max = np.nanmin(elapsed), np.nanmax(elapsed)
depth = trajectory @ TOWARD_VIEWER
order = np.argsort([np.nanmean(depth[bounds[i] : bounds[i + 1] + 1]) for i in range(num_segments)], kind="stable")
pieces, piece_colors = [], []
for i in order:
    rows = range(bounds[i], bounds[i + 1] + 1)
    piece_colors.append(ramp_hex((np.nanmean(elapsed[list(rows)]) - t_min) / (t_max - t_min or 1.0)))
    pieces.append(
        [
            {
                "value": tuple(screen[r]) if np.isfinite(screen[r]).all() else None,
                "formatter": lambda _, r=r: (
                    f"t {elapsed[r]:.2f}, x {trajectory[r, 0]:.2f}, y {trajectory[r, 1]:.2f}, z {trajectory[r, 2]:.2f}"
                ),
            }
            for r in rows
        ]
    )
key_colors = [ramp_hex((j + 0.5) / num_key) for j in range(num_key)]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
    colors=(INK, GRID, INK_SOFT, INK_SOFT, *key_colors, *piece_colors),
    value_colors=(INK,) * (4 + num_key + num_segments),
    opacity=1,
    stroke_opacity=1,
    stroke_opacity_hover=1,
    dot_opacity=0,
    stroke_width=14,  # the knot and the key bar; grid, axes and ticks are set in the css below
    title_font_size=TITLE_FS,
    label_font_size=LABEL_FS,
    major_label_font_size=LABEL_FS,
    value_font_size=round(0.26 * LABEL_FS),
    value_label_font_size=LABEL_FS,
    tooltip_font_size=36,
)

chart = pygal.XY(
    title="line-3d-trajectory · python · pygal · anyplot.ai",
    width=WIDTH,
    height=HEIGHT,
    style=custom_style,
    margin=MARGIN,
    spacing=SPACING,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(center[0] - half[0], center[0] + half[0]),
    range=(center[1] - half[1], center[1] + half[1]),
    print_labels=True,
    print_values=False,
    css=(
        "file://style.css",
        "file://graph.css",
        "inline:.text-overlay text.label { text-anchor: middle; }",
        "inline:.serie-1 .line { stroke-width: 3px !important; }",
        "inline:.serie-2 .line, .serie-3 .line { stroke-width: 2.5px !important; }",
        "inline:.plot_title { font-weight: bold; }",
    ),
)

# Labels first, so their index is fixed for the css above; text is always drawn above the marks
chart.add("Labels", labels, stroke=False, dots_size=0)
chart.add("Floor grid", grid, show_dots=False, allow_interruptions=True)
chart.add("Axes", axes, show_dots=False, allow_interruptions=True)
chart.add("Ticks", ticks, show_dots=False, allow_interruptions=True)
for j in range(num_key):
    chart.add(f"key {j}", [(key_x[j], key_y), (key_x[j + 1], key_y)], show_dots=False)
for i, piece in zip(order, pieces, strict=True):
    chart.add(
        f"t = {elapsed[bounds[i]]:.2f}–{elapsed[bounds[i + 1]]:.2f}", piece, dots_size=9, allow_interruptions=True
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
