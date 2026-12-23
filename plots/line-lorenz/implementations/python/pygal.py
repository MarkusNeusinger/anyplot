"""anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: first group is always brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for marks (stops per theme), used for the ordered phases
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
GAP_TINT = 0.3  # strength of the gap shading, as a share of the curve's color over the page background


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def tint(hex_color, share):
    """The solid color of an Imprint hex laid over the page background at the given share.

    Solid tints keep every nested gap in its own curve's hue instead of mixing all layers below it.
    """
    rgb = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    bg = [int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(b + share * (c - b)):02X}" for c, b in zip(rgb, bg, strict=True))


# Columns: set these to your table's column names
PHASE = "Cemetery phase"  # role: group
BURIAL_SHARE = "Cumulative share of burials"  # role: population_share
GOODS_SHARE = "Cumulative share of grave goods"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("lorenz.csv")
np.random.seed(42)
phases = {
    "Early phase": np.random.negative_binomial(4.0, 0.45, 64),
    "Middle phase": np.random.negative_binomial(1.2, 0.18, 82),
    "Late phase": np.random.negative_binomial(0.45, 0.04, 58),
}
frames = []
for name, goods in phases.items():
    ordered = np.sort(goods)
    frames.append(
        pd.DataFrame(
            {
                PHASE: name,
                BURIAL_SHARE: np.linspace(0, 1, len(ordered) + 1),
                GOODS_SHARE: np.concatenate([[0.0], np.cumsum(ordered) / ordered.sum()]),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
groups = df[PHASE].unique().tolist()
curves = {
    group: df[df[PHASE] == group].dropna(subset=[BURIAL_SHARE, GOODS_SHARE]).sort_values(BURIAL_SHARE)
    for group in groups
}
gini = {group: 1 - 2 * np.trapezoid(curve[GOODS_SHARE], curve[BURIAL_SHARE]) for group, curve in curves.items()}
group_colors = [ramp_color(SEQ_MARKS, i / max(len(groups) - 1, 1)) for i in range(len(groups))]
color_of = dict(zip(groups, group_colors, strict=True))
# Largest gap is shaded first, so each smaller gap nested inside covers it in its own hue
fill_order = sorted(groups, key=lambda g: gini[g], reverse=True)

# Series order: shaded gaps first, then the curves on top, then the line of equality
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple([tint(color_of[g], GAP_TINT) for g in fill_order] + group_colors + [INK]),
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=6,
)

ticks = np.linspace(0, 1, 6).tolist()
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="line-lorenz · python · pygal · anyplot.ai",
    x_title=f"{BURIAL_SHARE}, fewest goods first",
    y_title=GOODS_SHARE,
    range=(0, 1),
    xrange=(0, 1),
    x_labels=ticks,
    y_labels=ticks,
    value_formatter=lambda v: f"{v:.0%}",
    x_value_formatter=lambda v: f"{v:.0%}",
    show_x_guides=True,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=44,
    margin_left=78,
    margin_right=262,
    margin_top=40,
    margin_bottom=40,
    spacing=40,
    dots_size=7,
    truncate_legend=-1,
)

for group in fill_order:
    curve = curves[group]
    gap = list(zip(curve[BURIAL_SHARE], curve[GOODS_SHARE], strict=True))
    gap += list(zip(curve[BURIAL_SHARE][::-1], curve[BURIAL_SHARE][::-1], strict=True))
    chart.add(None, gap, fill=True, show_dots=False, stroke_style={"width": 1})

for group, curve in curves.items():
    points = list(zip(curve[BURIAL_SHARE], curve[GOODS_SHARE], strict=True))
    chart.add(f"{group} · Gini {gini[group]:.2f}", points, stroke_style={"width": 7, "linejoin": "round"})

chart.add(
    "Line of equality", [(0.0, 0.0), (1.0, 1.0)], show_dots=False, stroke_style={"width": 5, "dasharray": "24, 16"}
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
