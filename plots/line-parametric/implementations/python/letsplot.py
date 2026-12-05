"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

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
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint sequential ramp for marks (colored lines on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
START_COLOR = "#009E73"  # Imprint position 1 — start marker


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


END_COLOR = ramp_color(SEQ_MARKS, 1.0)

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

# Constants
AXIS_LABELS = {"Lissajous": ("x(t) = sin(3t)", "y(t) = sin(2t)"), "Spiral": ("x(t) = t·cos(t)", "y(t) = t·sin(t)")}
PANEL_TITLES = {
    "Lissajous": "Lissajous Figure  ·  3:2 frequency ratio, closed",
    "Spiral": "Archimedean Spiral  ·  expanding outward",
}

# Column constants
CURVE = "curve"  # which parametric curve a row belongs to
PARAM = "t (rad)"  # role: t
X = "x"  # role: x
Y = "y"  # role: y

# Data — Lissajous figure x = sin(3t), y = sin(2t), t in [0, 2π]; spiral x = t·cos(t), y = t·sin(t), t in [0, 4π]
n_points = 1000
t_lissajous = np.linspace(0, 2 * np.pi, n_points)
t_spiral = np.linspace(0, 4 * np.pi, n_points)
df = pd.concat(
    [
        pd.DataFrame({CURVE: "Lissajous", PARAM: t_lissajous, X: np.sin(3 * t_lissajous), Y: np.sin(2 * t_lissajous)}),
        pd.DataFrame(
            {CURVE: "Spiral", PARAM: t_spiral, X: t_spiral * np.cos(t_spiral), Y: t_spiral * np.sin(t_spiral)}
        ),
    ],
    ignore_index=True,
)

# Plot
ramp = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]
path_tooltips = layer_tooltips().line(f"t = @{{{PARAM}}}").format(PARAM, ".2f")

panels = []
for name, curve in df.groupby(CURVE, sort=False):
    start, end = curve.iloc[[0]], curve.iloc[[-1]]
    panel = (
        ggplot(curve, aes(x=X, y=Y, color=PARAM))
        + geom_path(size=1.5, tooltips=path_tooltips)
        + geom_point(data=start, color=START_COLOR, size=5, shape=16)
        + scale_color_gradientn(colors=ramp, format=".1f")
        + coord_fixed()
        + labs(
            x=AXIS_LABELS.get(name, (X, Y))[0], y=AXIS_LABELS.get(name, (X, Y))[1], title=PANEL_TITLES.get(name, name)
        )
        + anyplot_theme
    )
    # A closed curve ends where it starts: only an open curve gets its own end marker
    if not np.allclose(start[[X, Y]].to_numpy(), end[[X, Y]].to_numpy()):
        panel = panel + geom_point(data=end, color=END_COLOR, size=5, shape=17)
    panels += [panel]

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
