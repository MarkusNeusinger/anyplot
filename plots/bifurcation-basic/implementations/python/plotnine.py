"""anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: plotnine 0.15.7 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os
import sys


# Prevent this file (plotnine.py) from shadowing the installed plotnine package
sys.path = [p for p in sys.path if p and not p.endswith("implementations") and not p.endswith("/python")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bin2d,
    geom_vline,
    ggplot,
    guides,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome (Imprint tokens)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp (fields: colored bins fill the panel), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
BIFURCATION_R = [3.0, 3.449, 3.544]  # period-doubling points of the logistic map

# Columns
PARAMETER = "Growth Rate (r)"  # role: parameter
STATE = "Steady-State Population (x)"  # role: state

# Data — logistic map: x(n+1) = r * x(n) * (1 - x(n))
r_values = np.linspace(2.5, 4.0, 4000)
n_discard = 300
n_keep = 150

parameter = np.empty(r_values.size * n_keep)
state = np.empty(r_values.size * n_keep)

x0 = 0.5
idx = 0
for r in r_values:
    x = x0
    for _ in range(n_discard):
        x = r * x * (1.0 - x)
    for _ in range(n_keep):
        x = r * x * (1.0 - x)
        parameter[idx] = r
        state[idx] = x
        idx += 1

df = pd.DataFrame({PARAMETER: parameter, STATE: state})

# Plot
# geom_bin2d (2D density histogram) is the distinctive plotnine read on
# this spec. A log-scaled imprint_seq fill keeps the sparse chaotic bins visible
# instead of washing them out against the dense fixed-point/period branches.
r_min, r_max = df[PARAMETER].min(), df[PARAMETER].max()
y_top = df[STATE].max()
y_low = df[STATE].min()
y_span = y_top - y_low
x_gap = (r_max - r_min) * 0.012
label_size = 5.5
period_labels = [f"Period-{2 ** (i + 1)}\nr ≈ {r:g}" for i, r in enumerate(BIFURCATION_R)]

plot = (
    ggplot(df, aes(x=PARAMETER, y=STATE))
    + geom_bin2d(bins=(440, 280), na_rm=True)
    + scale_fill_gradientn(colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS], trans="log10")
    + geom_vline(xintercept=BIFURCATION_R, linetype="dashed", color=INK_SOFT, alpha=0.7, size=0.4)
    + annotate(
        "text",
        x=BIFURCATION_R[0] - x_gap,
        y=y_top - 0.03 * y_span,
        label=period_labels[0],
        size=label_size,
        color=INK,
        ha="right",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=BIFURCATION_R[1] - x_gap,
        y=y_top - 0.03 * y_span,
        label=period_labels[1],
        size=label_size,
        color=INK,
        ha="right",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=BIFURCATION_R[2] + x_gap,
        y=y_low + 0.08 * y_span,
        label=period_labels[2],
        size=label_size,
        color=INK,
        ha="left",
        fontweight="bold",
    )
    + labs(title="bifurcation-basic · python · plotnine · anyplot.ai")
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + coord_cartesian(xlim=(r_min, r_max), ylim=(0, 1.0))
    + guides(fill=False)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major=element_line(color=INK_MUTED, size=0.25, alpha=0.18),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        legend_position="none",
    )
)

# Save (3200 x 1800 px)
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
