"""anyplot.ai
line-arrhenius: Arrhenius Plot for Reaction Kinetics
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_smooth,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from scipy import stats


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")

# Imprint palette — position 1 (brand green) for the only series
BRAND = "#009E73"

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

R = 8.314  # gas constant (J/(mol·K))

TEMPERATURE = "temperature_K"  # role: temperature_K
RATE = "rate_constant_k"  # role: rate_constant_k

# Data — first-order decomposition: Ea = 75 kJ/mol, A = 1e12 s⁻¹, 15 % noise on ln(k)
np.random.seed(42)
temperature_K = np.array([300, 325, 350, 375, 400, 425, 450, 475, 500, 550, 600])
ln_k_true = np.log(1e12) - 75000 / (R * temperature_K)
df = pd.DataFrame({TEMPERATURE: temperature_K, RATE: np.exp(ln_k_true + np.random.normal(0, 0.15, len(temperature_K)))})

# Plot
INV_T = "inv_T"
LN_K = "ln_k"
df[INV_T] = 1.0 / df[TEMPERATURE]
df[LN_K] = np.log(df[RATE])
df["temp_label"] = df[TEMPERATURE].astype(str) + " K"
df["k_label"] = df[RATE].map(lambda k: f"{k:.2e}")

# Linear fit for the annotation values
slope, intercept, r_value, _, _ = stats.linregress(df[INV_T], df[LN_K])
eq_text = f"Slope = −Ea/R = {slope:.0f} K\nEa = {-slope * R / 1000:.1f} kJ/mol\nR² = {r_value**2:.4f}"
x_span = df[INV_T].max() - df[INV_T].min()
y_span = df[LN_K].max() - df[LN_K].min()
annot = pd.DataFrame({"x": [df[INV_T].max()], "y": [df[LN_K].min() + y_span * 0.25], "label": [eq_text]})

# Secondary temperature axis (lets-plot has no transformed second axis): round temperatures
# placed at their own 1/T positions in a headroom band above the highest point
temp_ticks = np.arange(np.ceil(df[TEMPERATURE].min() / 50) * 50, df[TEMPERATURE].max() + 1, 50)
y_row = df[LN_K].max() + y_span * 0.10
ticks = pd.DataFrame(
    {
        "x": 1.0 / temp_ticks,
        "y_label": y_row,
        "y_start": y_row - y_span * 0.035,
        "y_end": y_row - y_span * 0.06,
        "label": [f"{t:.0f} K" for t in temp_ticks],
    }
)
axis_title = pd.DataFrame({"x": [1.0 / temp_ticks.mean()], "y": [y_row + y_span * 0.09], "label": ["Temperature (K)"]})
y_breaks = np.arange(np.ceil(df[LN_K].min() / 2) * 2, df[LN_K].max(), 2)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    plot_title=element_text(size=16, color=INK, face="bold"),
    plot_margin=[40, 40, 20, 20],
)

plot = (
    ggplot()
    # Regression line and confidence band computed by lets-plot
    + geom_smooth(
        aes(x=INV_T, y=LN_K), data=df, method="lm", color=BRAND, fill=BRAND, size=1.5, alpha=0.18, se=True, level=0.95
    )
    # Data markers on top of the line
    + geom_point(
        aes(x=INV_T, y=LN_K),
        data=df,
        fill=BRAND,
        color=PAGE_BG,
        size=4,
        shape=21,
        stroke=1.2,
        tooltips=layer_tooltips().line("@temp_label").line("1/T = @inv_T").line("ln(k) = @ln_k").line("k = @k_label"),
    )
    # Slope = −Ea/R annotation next to the line
    + geom_text(aes(x="x", y="y", label="label"), data=annot, size=4.5, color=INK_SOFT, hjust=1)
    # Secondary axis: temperature labels with ticks, then its title
    + geom_text(aes(x="x", y="y_label", label="label"), data=ticks, size=4.5, color=INK_SOFT)
    + geom_segment(aes(x="x", y="y_start", xend="x", yend="y_end"), data=ticks, color=INK_MUTED, size=0.5)
    + geom_text(aes(x="x", y="y", label="label"), data=axis_title, size=4, color=INK_SOFT, fontface="italic")
    + labs(x="1/T (K⁻¹)", y="ln(k)", title="line-arrhenius · python · letsplot · anyplot.ai")
    + scale_x_continuous(
        breaks=(1.0 / temp_ticks).tolist(),
        labels=[f"{v:.2e}" for v in 1.0 / temp_ticks],
        limits=[df[INV_T].min() - x_span * 0.06, df[INV_T].max() + x_span * 0.06],
    )
    + scale_y_continuous(breaks=y_breaks.tolist(), limits=[df[LN_K].min() - y_span * 0.08, y_row + y_span * 0.15])
    + ggsize(800, 450)
    + anyplot_theme
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
