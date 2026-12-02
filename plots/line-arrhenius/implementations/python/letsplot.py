"""anyplot.ai
line-arrhenius: Arrhenius Plot for Reaction Kinetics
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot import ggsave
from scipy import stats


LetsPlot.setup_html()  # noqa: F405

THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — position 1 (brand green) for the single series
BRAND = "#009E73"

# Constants
GAS_CONSTANT = 8.314  # J/(mol·K)

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature_K
RATE_CONSTANT = "Rate constant k (s⁻¹)"  # role: rate_constant_k
INV_T = "1/T (K⁻¹)"  # role: extra
LN_K = "ln(k)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("kinetics.csv")
# First-order decomposition, Ea = 75 kJ/mol and A = 1e12 s⁻¹, with measurement scatter
rng = np.random.default_rng(42)
temperatures = np.array([300, 325, 350, 375, 400, 425, 450, 475, 500, 550, 600])
true_rate = 1e12 * np.exp(-75000 / (GAS_CONSTANT * temperatures))
df = pd.DataFrame(
    {TEMPERATURE: temperatures, RATE_CONSTANT: true_rate * np.exp(rng.normal(0, 0.15, len(temperatures)))}
)

# Plot: reads only df and the constants above
points = pd.DataFrame(
    {
        INV_T: 1.0 / df[TEMPERATURE],
        LN_K: np.log(df[RATE_CONSTANT]),
        TEMPERATURE: df[TEMPERATURE].astype(str) + " K",
        RATE_CONSTANT: [f"{k:.2e}" for k in df[RATE_CONSTANT]],
    }
)

# Linear regression for the annotation values
fit = stats.linregress(points[INV_T], points[LN_K])
activation_energy = -fit.slope * GAS_CONSTANT / 1000  # kJ/mol
eq_text = f"Slope = −Ea/R = {fit.slope:.0f} K\nEa = {activation_energy:.1f} kJ/mol\nR² = {fit.rvalue**2:.4f}"
x_min, x_max = points[INV_T].min(), points[INV_T].max()
y_min, y_max = points[LN_K].min(), points[LN_K].max()
y_range = y_max - y_min

# Secondary x-axis: temperature labels at the top of the panel (lets-plot has no secondary axis)
temp_ticks = np.round(np.linspace(df[TEMPERATURE].min(), df[TEMPERATURE].max(), 6) / 10) * 10
y_top = y_max + y_range * 0.08
ticks = pd.DataFrame(
    {
        INV_T: 1.0 / temp_ticks,
        "y_label": y_top,
        "y_tick_start": y_top - y_range * 0.02,
        "y_tick_end": y_top - y_range * 0.04,
        "label": [f"{t:.0f} K" for t in temp_ticks],
    }
)
axis_title = pd.DataFrame({INV_T: [(x_min + x_max) / 2], "y_label": [y_top + y_range * 0.06], "label": [TEMPERATURE]})
annotation = pd.DataFrame(
    {INV_T: [x_max - (x_max - x_min) * 0.02], LN_K: [2 * np.floor((y_min + y_range * 0.6) / 2) + 1], "label": [eq_text]}
)

anyplot_theme = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
    panel_grid_major_x=element_blank(),  # noqa: F405
    panel_grid_major_y=element_line(color=INK_SOFT, size=0.3),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    panel_border=element_blank(),  # noqa: F405
    axis_line=element_line(color=INK_SOFT),  # noqa: F405
    axis_ticks=element_blank(),  # noqa: F405
    axis_ticks_length=0,
    axis_title=element_text(size=12, color=INK),  # noqa: F405
    axis_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
    plot_title=element_text(size=16, color=INK, face="bold"),  # noqa: F405
    plot_margin=[40, 40, 20, 20],
)

plot = (
    ggplot()  # noqa: F405
    # Confidence band + regression line
    + geom_smooth(  # noqa: F405
        aes(x=INV_T, y=LN_K),  # noqa: F405
        data=points,
        method="lm",
        color=BRAND,
        size=1.5,
        alpha=0.30,
        se=True,
        level=0.95,
    )
    # Data points with tooltips
    + geom_point(  # noqa: F405
        aes(x=INV_T, y=LN_K),  # noqa: F405
        data=points,
        fill=BRAND,
        color=PAGE_BG,
        size=4,
        shape=21,
        stroke=1.2,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"@{{{TEMPERATURE}}}")
        .line(f"1/T = @{{{INV_T}}}")
        .line(f"ln(k) = @{{{LN_K}}}")
        .line(f"k = @{{{RATE_CONSTANT}}}"),
    )
    # Regression parameters annotation
    + geom_text(  # noqa: F405
        aes(x=INV_T, y=LN_K, label="label"),  # noqa: F405
        data=annotation,
        size=4.5,
        color=INK_SOFT,
        hjust=1,
    )
    # Secondary axis: temperature tick labels and ticks
    + geom_text(  # noqa: F405
        aes(x=INV_T, y="y_label", label="label"),  # noqa: F405
        data=ticks,
        size=4.5,
        color=INK_SOFT,
    )
    + geom_segment(  # noqa: F405
        aes(x=INV_T, y="y_tick_start", xend=INV_T, yend="y_tick_end"),  # noqa: F405
        data=ticks,
        color=INK_MUTED,
        size=0.5,
    )
    # Secondary axis title
    + geom_text(  # noqa: F405
        aes(x=INV_T, y="y_label", label="label"),  # noqa: F405
        data=axis_title,
        size=4,
        color=INK_SOFT,
        fontface="italic",
    )
    + labs(  # noqa: F405
        x=INV_T, y=LN_K, title="line-arrhenius · python · letsplot · anyplot.ai"
    )
    + scale_x_continuous(  # noqa: F405
        breaks=(1.0 / temp_ticks).tolist(), labels=[f"{v:.2e}" for v in 1.0 / temp_ticks]
    )
    + scale_y_continuous(  # noqa: F405
        limits=[y_min - y_range * 0.08, y_top + y_range * 0.10]
    )
    + coord_cartesian(xlim=[x_min * 0.95, x_max * 1.05])  # noqa: F405
    + ggsize(800, 450)  # noqa: F405
    + anyplot_theme
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
