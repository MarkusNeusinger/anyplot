"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "#E3E2DB" if THEME == "light" else "#2A2A27"

# Imprint sequential ramp for marks, with this theme's own stops (low t → high t)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


RAMP = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
T = "t (rad)"  # role: t
X = "x"  # role: x
Y = "y"  # role: y
CURVE = "Curve"  # role: extra
X_LABEL = "x label"  # role: extra
Y_LABEL = "y label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
# One row per sampled t, one panel per curve; each curve carries its panel title and axis labels.
# Lissajous figure: x = sin(3t), y = sin(2t), t ∈ [0, 2π]
t_lissajous = np.linspace(0, 2 * np.pi, 1000)
lissajous = pd.DataFrame(
    {
        CURVE: "Lissajous Figure  ·  3:2 frequency ratio, closed",
        X_LABEL: "x(t) = sin(3t)",
        Y_LABEL: "y(t) = sin(2t)",
        T: t_lissajous,
        X: np.sin(3 * t_lissajous),
        Y: np.sin(2 * t_lissajous),
    }
)
# Archimedean spiral: x = t·cos(t), y = t·sin(t), t ∈ [0, 4π]
t_spiral = np.linspace(0, 4 * np.pi, 1000)
spiral = pd.DataFrame(
    {
        CURVE: "Archimedean Spiral  ·  expanding outward",
        X_LABEL: "x(t) = t·cos(t)",
        Y_LABEL: "y(t) = t·sin(t)",
        T: t_spiral,
        X: t_spiral * np.cos(t_spiral),
        Y: t_spiral * np.sin(t_spiral),
    }
)
df = pd.concat([lissajous, spiral], ignore_index=True)

# Plot: reads only df and the constants above
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major=element_line(color=GRID_COLOR, size=0.4),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_blank(),
    axis_ticks=element_blank(),
    plot_title=element_text(size=13, color=INK, face="bold"),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=10, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
)

# One panel per curve in the data's order. A closed curve (start ≡ end) shows only its start
# marker; an open curve shows both start and end markers.
panels = []
for curve, part in df.groupby(CURVE, sort=False):
    start, end = part.iloc[[0]], part.iloc[[-1]]
    closed = np.isclose(start[X].iloc[0], end[X].iloc[0]) and np.isclose(start[Y].iloc[0], end[Y].iloc[0])
    panel = (
        ggplot(part, aes(x=X, y=Y, color=T))
        + geom_path(
            size=1.5,
            tooltips=layer_tooltips()
            .title(str(curve).split("  ·")[0])
            .format("^color", ".2f")
            .format("^x", ".2f")
            .format("^y", ".2f")
            .line(f"{T}|^color")
            .line(f"{X}|^x")
            .line(f"{Y}|^y"),
        )
        + geom_point(data=start, mapping=aes(x=X, y=Y), color=RAMP[0], size=5, shape=16)
    )
    if not closed:
        panel += geom_point(data=end, mapping=aes(x=X, y=Y), color=RAMP[-1], size=5, shape=17)
    panel += (
        scale_color_gradientn(colors=RAMP, name=T, format=".1f")
        + coord_fixed()
        + labs(x=part[X_LABEL].iloc[0], y=part[Y_LABEL].iloc[0], title=curve)
        + anyplot_theme
        + theme(legend_position="bottom")
    )
    panels.append(panel)

# Side-by-side layout with overall title
grid_plot = gggrid(panels, ncol=2)
title_str = "line-parametric · python · letsplot · anyplot.ai"
final_plot = (
    grid_plot
    + ggsize(800, 450)
    + ggtitle(title_str)
    + theme(
        plot_title=element_text(size=16, color=INK, face="bold"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

# Save PNG and interactive HTML
ggsave(final_plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(final_plot, f"plot-{THEME}.html", path=".")
