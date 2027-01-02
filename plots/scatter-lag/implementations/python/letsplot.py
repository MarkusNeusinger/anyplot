""" anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()  # noqa: F405

# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (positions 1-8)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FIT_COLOR = IMPRINT_PALETTE[1]

# Imprint sequential ramp for marks (colored points on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0) if math.isfinite(t) else 0.0
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
LAG = 1  # lag order k: y(t) is plotted against y(t + k)

# Columns: set these to your table's column names
VALUE_T = "Temperature at day t (°C)"  # role: value
VALUE_LAGGED = "Temperature at day t + 1 (°C)"  # role: lag
DAY = "Day"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
# AR(1) daily temperature, phi=0.85 -> strong positive autocorrelation
np.random.seed(42)
n = 400
phi = 0.85
innovations = np.random.randn(n) * 2.0
temperature = np.zeros(n)
temperature[0] = 20.0
for i in range(1, n):
    temperature[i] = phi * temperature[i - 1] + (1 - phi) * 20.0 + innovations[i]
df = pd.DataFrame({VALUE_T: temperature[:-LAG], VALUE_LAGGED: temperature[LAG:], DAY: np.arange(n - LAG)})

# Plot: reads only df and the constants above
r = df[VALUE_T].corr(df[VALUE_LAGGED])

# Both axes share one range, so the y = x reference runs along the diagonal
lo = min(df[VALUE_T].min(), df[VALUE_LAGGED].min())
hi = max(df[VALUE_T].max(), df[VALUE_LAGGED].max())
pad = (hi - lo) * 0.03
lo, hi = lo - pad, hi + pad
ref_df = pd.DataFrame({"x": [lo, hi], "y": [lo, hi]})

# Correlation annotation at bottom-right, where the point density is low
anno_df = pd.DataFrame({"x": [hi - 0.03 * (hi - lo)], "y": [lo + 0.05 * (hi - lo)], "label": [f"r = {r:.2f}"]})

plot = (
    ggplot(df, aes(x=VALUE_T, y=VALUE_LAGGED, color=DAY))  # noqa: F405
    # Reference diagonal y = x, lighter than the points
    + geom_line(  # noqa: F405
        aes(x="x", y="y"),  # noqa: F405
        data=ref_df,
        color=INK_MUTED,
        alpha=0.6,
        size=0.6,
        linetype="dashed",
        tooltips="none",
        inherit_aes=False,  # noqa: F405
    )
    # OLS regression line with confidence band
    + geom_smooth(  # noqa: F405
        aes(x=VALUE_T, y=VALUE_LAGGED),  # noqa: F405
        data=df,
        method="lm",
        color=FIT_COLOR,
        fill=FIT_COLOR,
        size=1.2,
        alpha=0.12,
        tooltips="none",
        inherit_aes=False,
    )
    # Points colored by temporal order
    + geom_point(  # noqa: F405
        data=df.assign(
            tip_t=[f"{v:.2f} °C" for v in df[VALUE_T]], tip_lagged=[f"{v:.2f} °C" for v in df[VALUE_LAGGED]]
        ),
        size=2.5,
        alpha=0.45,
        shape=16,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"{DAY}|@{{{DAY}}}")
        .line("Temperature at day t|@tip_t")
        .line(f"Temperature at day t + {LAG}|@tip_lagged"),
    )
    + geom_text(  # noqa: F405
        aes(x="x", y="y", label="label"),  # noqa: F405
        data=anno_df,
        size=5,
        color=INK,
        family="monospace",
        hjust=1.0,
        tooltips="none",
        inherit_aes=False,
    )
    + scale_color_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name=DAY)  # noqa: F405
    + scale_x_continuous(limits=[lo, hi])  # noqa: F405
    + scale_y_continuous(limits=[lo, hi])  # noqa: F405
    + labs(  # noqa: F405
        title="scatter-lag · python · letsplot · anyplot.ai",
        caption="AR(1) simulated daily temperature · dashed = y = x, purple = OLS fit ± 95% CI",
    )
    + ggsize(800, 450)  # noqa: F405 — scale=4 on export → 3200×1800 px
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        panel_border=element_blank(),  # noqa: F405
        panel_grid_major=element_line(color=GRID, size=0.3),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        axis_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_title=element_text(size=12, color=INK),  # noqa: F405
        axis_line=element_line(color=INK_SOFT),  # noqa: F405
        axis_ticks=element_line(color=INK_SOFT, size=0.3),  # noqa: F405
        plot_title=element_text(size=16, color=INK, face="bold"),  # noqa: F405
        plot_caption=element_text(size=10, color=INK_MUTED, face="italic", margin=[11, 0, 0, 0]),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        legend_title=element_text(size=10, color=INK),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        plot_margin=[30, 40, 20, 20],
    )
)

# Save PNG (3200×1800) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)  # noqa: F405
ggsave(plot, f"plot-{THEME}.html", path=".")  # noqa: F405
