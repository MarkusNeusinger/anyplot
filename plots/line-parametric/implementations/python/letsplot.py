"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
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
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), as (position, hex) stops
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
CURVE = "Curve"  # role: extra
T = "t (rad)"  # role: t
X = "x(t)"  # role: x
Y = "y(t)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
# Lissajous figure x = sin(3t), y = sin(2t) over [0, 2π]; Archimedean spiral x = t·cos(t), y = t·sin(t) over [0, 4π]
t_liss = np.linspace(0, 2 * np.pi, 1000)
t_spir = np.linspace(0, 4 * np.pi, 1000)
df = pd.DataFrame(
    {
        CURVE: ["Lissajous Figure"] * 1000 + ["Archimedean Spiral"] * 1000,
        T: np.concatenate([t_liss, t_spir]),
        X: np.concatenate([np.sin(3 * t_liss), t_spir * np.cos(t_spir)]),
        Y: np.concatenate([np.sin(2 * t_liss), t_spir * np.sin(t_spir)]),
    }
)

# Plot: reads only df and the constants above
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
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

panels = []
for name, curve in df.groupby(CURVE, sort=False):
    # A curve is closed when its last point lands on its first point
    closed = np.allclose(curve[[X, Y]].iloc[0], curve[[X, Y]].iloc[-1], atol=1e-6)
    note = "closed" if closed else "open"
    panel = (
        ggplot(curve, aes(x=X, y=Y, color=T))
        + geom_path(size=1.5, alpha=0.9)
        + geom_point(data=curve.iloc[[0]], mapping=aes(x=X, y=Y), color=RAMP[0], size=5, shape=16)
        + scale_color_gradientn(colors=RAMP, name=T, format=".1f")
        + coord_fixed()
        + labs(title=f"{name}  ·  {note} curve")
        + anyplot_theme
    )
    if not closed:
        panel = panel + geom_point(data=curve.iloc[[-1]], mapping=aes(x=X, y=Y), color=RAMP[-1], size=5, shape=17)
    panels = [*panels, panel]

# Side-by-side layout with overall title
title_str = "line-parametric · python · letsplot · anyplot.ai"
final_plot = (
    gggrid(panels, ncol=2)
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
