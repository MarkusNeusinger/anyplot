"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import math
import os
import re
from itertools import pairwise

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks (position, hex), low to high t
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
T = "Parameter t (rad)"  # role: t
X = "x(t)"  # role: x
Y = "y(t)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
n_points = 800
t_lissajous = np.linspace(0, 2 * np.pi, n_points)
t_spiral = np.linspace(0, 4 * np.pi, n_points)
df = pd.concat(
    [
        # Lissajous (3, 2): a closed curve
        pd.DataFrame(
            {
                CURVE: "Lissajous · x = sin(3t), y = sin(2t)",
                T: t_lissajous,
                X: np.sin(3 * t_lissajous),
                Y: np.sin(2 * t_lissajous),
            }
        ),
        # Archimedean spiral, unscaled: two turns, radius t
        pd.DataFrame(
            {
                CURVE: "Spiral · x = t·cos(t), y = t·sin(t)",
                T: t_spiral,
                X: t_spiral * np.cos(t_spiral),
                Y: t_spiral * np.sin(t_spiral),
            }
        ),
    ],
    ignore_index=True,
)

# Plot
CANVAS_W, CANVAS_H = 3200, 1800
N_STEPS = 64  # solid color steps along each curve
TOP = 130  # room for the page title
df = df.dropna(subset=[T, X, Y])  # a missing value draws nothing
curves = list(dict.fromkeys(df[CURVE]))
cols = min(2, len(curves))
rows = math.ceil(len(curves) / cols)
cell_w, cell_h = CANVAS_W / cols, (CANVAS_H - TOP) / rows
scale = min(1.0, cell_h / 1670)  # text and marks shrink when curves are laid out in more rows
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
pi_label = lambda v: "0" if abs(v) < 1e-9 else f"{round(v / np.pi, 2):g}π"  # noqa: E731

step_colors = [ramp_color(SEQ_MARKS, (k + 0.5) / N_STEPS) for k in range(N_STEPS)]
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*step_colors, INK, INK, INK, INK),  # ramp steps, then the start disc, end ring and their words
    value_colors=(*step_colors, INK, INK, INK, INK),
    font_family=font,
    title_font_family=font,
    value_font_family=font,
    title_font_size=round(58 * scale),
    label_font_size=round(44 * scale),
    major_label_font_size=round(44 * scale),
    legend_font_size=round(44 * scale),
    value_font_size=round(48 * scale),
    value_label_font_size=round(48 * scale),
    value_label_font_family=font,
    tooltip_font_size=36,
    tooltip_font_family=font,
    opacity=1.0,
    stroke_opacity=1.0,
    stroke_width=round(11 * scale, 1),
)

panels, extras = [], []
for i, curve in enumerate(curves):
    rows_c = df[df[CURVE] == curve].reset_index(drop=True)
    t, x, y = rows_c[T].to_numpy(), rows_c[X].to_numpy(), rows_c[Y].to_numpy()

    # Square axes with a round tick step; one unit is equally long on x and y
    raw_step = np.abs(np.r_[x, y]).max() / 3
    step = next(
        m * 10 ** math.floor(math.log10(raw_step))
        for m in (1, 2, 2.5, 5, 10)
        if m * 10 ** math.floor(math.log10(raw_step)) >= raw_step
    )
    limit = math.ceil(1.1 * np.abs(np.r_[x, y]).max() / step) * step
    ticks = [round(v, 6) + 0.0 for v in np.arange(-limit, limit + step / 2, step)]

    # Free spot for the words "start" and "end": the direction whose nearby curve points lie farthest away
    pts = np.column_stack([x, y])
    first, last = pts[0], pts[-1]
    height = round(cell_h - 250 * scale)
    units_per_px = 2 * limit / (0.75 * height)
    word_w, word_h = 0.6 * 48 * scale * 5 * units_per_px, 48 * scale * units_per_px  # a five-letter word
    offsets = np.array(
        [
            [r * limit * math.cos(a), r * limit * math.sin(a)]
            for r in (0.08, 0.14, 0.2)
            for a in np.deg2rad(np.arange(0, 360, 15))
        ]
    )
    # the words run to the right of their anchor: sample the box they fill and keep the spot farthest from the curve
    box = np.array([[dx, dy] for dx in np.linspace(0, word_w, 7) for dy in (-word_h / 2, 0, word_h / 2)])

    gaps = []
    for point in (first, last):
        spot = point + offsets
        fits = (spot[:, 0] + word_w < 0.97 * limit) & (np.abs(spot[:, 1]) < 0.93 * limit)
        samples = spot[:, None, :] + box[None]
        gap = np.linalg.norm(samples[:, :, None, :] - pts[None, None], axis=3).min(axis=(1, 2))
        gaps.append(np.where(fits, gap, -1.0))
    start_gap, end_gap = gaps
    start_at = offsets[start_gap.argmax()]
    # when both markers share a point, the two words take different spots
    apart = np.linalg.norm((first + start_at) - (last + offsets), axis=1) > 2 * word_h
    end_at = offsets[np.where(apart, end_gap, -1.0).argmax()]

    width = round(cell_w)
    for _ in range(3):  # calibrate the width until the plot area is square
        chart = pygal.XY(
            width=width,
            height=height,
            style=style,
            title=curve,
            x_title=X,
            y_title=Y,
            show_legend=False,
            stroke=True,
            show_dots=False,
            show_x_guides=True,
            show_y_guides=True,
            x_labels=ticks,
            y_labels=ticks,
            x_value_formatter=lambda v: f"{v + 0:g}",
            value_formatter=lambda v: f"{v + 0:g}",
            xrange=(-limit, limit),
            range=(-limit, limit),
            print_values=False,
            print_labels=True,
            disable_xml_declaration=True,
            truncate_label=-1,
            margin=round(20 * scale),
            spacing=round(40 * scale),
            css=[
                "file://style.css",
                "file://graph.css",
                f"inline:.axis.x text {{ transform: translate(0, {26 * scale}px); }}",
                f"inline:.axis.y text {{ transform: translate({-14 * scale}px, 0); }}",
            ],
        )
        edges = np.linspace(0, len(t) - 1, N_STEPS + 1).astype(int)
        for k in range(N_STEPS):
            seg = slice(edges[k], edges[k + 1] + 1)
            chart.add(
                f"t = {pi_label(t[seg][0])} to {pi_label(t[seg][-1])}",
                [
                    {"value": (px, py), "tooltip": f"t = {pt:.2f} rad", "node": {"r": 9 * scale, "opacity": 0}}
                    for px, py, pt in zip(x[seg], y[seg], t[seg], strict=True)
                ],
                show_dots=True,
                dots_size=9 * scale,
                formatter=lambda p: f"({p[0]:.2f}, {p[1]:.2f})",
            )
        # Start disc and end ring on the true first and last points, each with its word beside it
        disc = {"value": tuple(first), "style": f"fill: {INK}; stroke: {INK}"}
        ring = {"value": tuple(last), "style": f"fill: none; stroke: {INK}; stroke-width: {14 * scale}px"}
        chart.add("start", [disc], show_dots=True, dots_size=16 * scale)
        chart.add("end", [ring], show_dots=True, dots_size=30 * scale)
        # pygal prints a label a font size right of and below its point: shift the anchor back by that
        shift = np.array([1.0, -1.0]) * style.value_font_size / (width / (2 * limit))
        for word, spot in (("start", first + start_at), ("end", last + end_at)):
            chart.add(
                word, [{"value": tuple(spot - shift), "label": word, "node": {"r": 0}}], show_dots=True, dots_size=0
            )
        svg = chart.render(is_unicode=True)
        left, top, plot_w, plot_h = map(
            float,
            re.search(
                r'translate\(([\d.]+), ([\d.]+)\)" class="plot"><rect x="0" y="0" width="([\d.]+)" height="([\d.]+)"',
                svg,
            ).groups(),
        )
        if abs(plot_w - plot_h) < 1:
            break
        width = round(width + plot_h - plot_w)

    cell_x = (i % cols) * cell_w + (cell_w - width) / 2
    cell_y = TOP + (i // cols) * cell_h
    panels.append(f'<svg x="{cell_x:.1f}" y="{cell_y:.1f}" width="{width}" height="{height}">{svg}</svg>')

    # Color bar under the panel: the same 64 steps, labeled in radians
    bar_x, bar_y, bar_h = cell_x + left, cell_y + height + 24 * scale, 40 * scale
    step_w = plot_w / N_STEPS
    cells = "".join(
        f'<rect x="{bar_x + k * step_w:.2f}" y="{bar_y:.1f}" width="{step_w + 0.6:.2f}" height="{bar_h:.1f}" fill="{c}"/>'
        for k, c in enumerate(step_colors)
    )
    text = f'font-family="{font}" font-size="{44 * scale:.1f}" fill="{INK}" text-anchor="middle"'
    t_max = t.max()
    marks = "".join(
        f'<text x="{bar_x + f * plot_w:.1f}" y="{bar_y + bar_h + 50 * scale:.1f}" {text}>{pi_label(f * t_max)}</text>'
        for f in (0, 0.5, 1)
    )
    label = f'<text x="{bar_x + plot_w / 2:.1f}" y="{bar_y + bar_h + 108 * scale:.1f}" {text}>{T}</text>'
    extras.append(cells + marks + label)

page_title = (
    f'<text x="{CANVAS_W / 2}" y="92" font-family="{font}" font-size="66" font-weight="bold" fill="{INK}" '
    f'text-anchor="middle">line-parametric · python · pygal · anyplot.ai</text>'
)
body = f'<rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{PAGE_BG}"/>{page_title}{"".join(panels)}{"".join(extras)}</svg>'
ns = 'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
box = f'viewBox="0 0 {CANVAS_W} {CANVAS_H}"'

# Save: PNG + interactive HTML, both theme-suffixed
cairosvg.svg2png(
    bytestring=f'<svg {ns} width="{CANVAS_W}" height="{CANVAS_H}" {box}>{body}'.encode(), write_to=f"plot-{THEME}.png"
)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>line-parametric</title></head>'
        f'<body style="margin:0;background:{PAGE_BG}"><div style="width:100%"><svg {ns} {box} style="width:100%;height:auto">{body}</div></body></html>'
    )
