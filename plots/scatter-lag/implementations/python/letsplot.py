"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()  # noqa: F405

# Theme-adaptive chrome — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored points on the page), (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
VALUE = "Temperature (°C)"  # role: value
LAG = "Lag order (days)"  # role: lag
DAY = "Day"  # role: extra

# Data: AR(1) daily temperature series, phi=0.85 → strong positive autocorrelation.
# Replace this block with your own table, for example df = pd.read_csv("series.csv")
np.random.seed(42)
n = 400
phi = 0.85
innovations = np.random.randn(n) * 2.0
temperature = np.zeros(n)
temperature[0] = 20.0
for i in range(1, n):
    temperature[i] = phi * temperature[i - 1] + (1 - phi) * 20.0 + innovations[i]
df = pd.DataFrame({DAY: np.arange(n), VALUE: temperature, LAG: 1})

# Plot: reads only df and the constants above
lag = int(df[LAG].iloc[0])
X_COL = "y(t)"
Y_COL = f"y(t + {lag})"
pairs = pd.DataFrame(
    {X_COL: df[VALUE].to_numpy()[:-lag], Y_COL: df[VALUE].to_numpy()[lag:], DAY: df[DAY].to_numpy()[:-lag]}
)

# Autocorrelation at the chosen lag
r = pairs[X_COL].corr(pairs[Y_COL])

# Diagonal reference line (y = x) over the shared value range
ref_min = min(pairs[X_COL].min(), pairs[Y_COL].min()) - 1
ref_max = max(pairs[X_COL].max(), pairs[Y_COL].max()) + 1
ref_df = pd.DataFrame({X_COL: [ref_min, ref_max], Y_COL: [ref_min, ref_max]})

# Correlation annotation: placed at bottom-right where point density is low
anno_df = pd.DataFrame({X_COL: [ref_max - 1.5], Y_COL: [ref_min + 1.5], "label": [f"r = {r:.2f}"]})

plot = (
    ggplot(pairs, aes(x=X_COL, y=Y_COL, color=DAY))  # noqa: F405
    # Reference diagonal: y = x (perfect autocorrelation)
    + geom_line(  # noqa: F405
        aes(x=X_COL, y=Y_COL),  # noqa: F405
        data=ref_df,
        color=INK_SOFT,
        size=0.8,
        linetype="dashed",
        inherit_aes=False,  # noqa: F405
    )
    # OLS regression line — letsplot-native geom_smooth with confidence band
    + geom_smooth(  # noqa: F405
        aes(x=X_COL, y=Y_COL),  # noqa: F405
        data=pairs,
        method="lm",
        color=IMPRINT_PALETTE[1],
        fill=IMPRINT_PALETTE[1],
        size=1.2,
        alpha=0.12,
        inherit_aes=False,
    )
    # Data points colored by temporal order (Imprint sequential ramp)
    + geom_point(  # noqa: F405
        size=2.5,
        alpha=0.45,
        shape=16,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"{DAY}|@{{{DAY}}}")
        .line(f"{X_COL}|@{{{X_COL}}}{{.2f}}")
        .line(f"{Y_COL}|@{{{Y_COL}}}{{.2f}}"),
    )
    # Correlation coefficient annotation
    + geom_text(  # noqa: F405
        aes(x=X_COL, y=Y_COL, label="label"),  # noqa: F405
        data=anno_df,
        size=5,
        color=INK,
        family="monospace",
        hjust=1.0,
        inherit_aes=False,
    )
    # lets-plot's gradientn takes evenly spaced colors, so sample the stops at 256 steps
    + scale_color_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name=DAY)  # noqa: F405
    + labs(  # noqa: F405
        title="scatter-lag · python · letsplot · anyplot.ai",
        caption=f"AR(1) simulated daily temperature · dashed = y = x, purple = OLS fit ± 95% CI · lag = {lag}",
    )
    + ggsize(800, 450)  # noqa: F405 — scale=4 on export → 3200×1800 px
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        panel_grid_major=element_line(color=GRID, size=0.3),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        axis_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_title=element_text(size=12, color=INK),  # noqa: F405
        axis_line=element_line(color=INK_SOFT),  # noqa: F405
        axis_ticks=element_line(color=INK_SOFT, size=0.3),  # noqa: F405
        plot_title=element_text(size=16, color=INK, face="bold"),  # noqa: F405
        plot_caption=element_text(size=8, color=INK_MUTED, face="italic"),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        legend_title=element_text(size=10, color=INK),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        plot_margin=[30, 40, 20, 20],
    )
)

# Save PNG (3200×1800) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)  # noqa: F405
ggsave(plot, f"plot-{THEME}.html", path=".")  # noqa: F405
