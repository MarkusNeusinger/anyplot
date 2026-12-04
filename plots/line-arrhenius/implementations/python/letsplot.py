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
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_smooth,
    geom_text,
    gggrid,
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

# Imprint palette — position 1 (brand green) for first/only series
BRAND = "#009E73"

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
R = 8.314  # gas constant (J/(mol·K))
TICK_STEP_K = 50  # the secondary axis labels every 50 K

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature_K
RATE = "Rate constant k (s⁻¹)"  # role: rate_constant_k

# Data: replace this block with your own table, for example df = pd.read_csv("rates.csv")
# First-order decomposition, Ea = 75 kJ/mol and A = 1e12 s⁻¹, with a little scatter
np.random.seed(42)
temperatures = np.array([300, 325, 350, 375, 400, 425, 450, 475, 500, 550, 600])
ln_rate = np.log(1e12) - 75000 / (R * temperatures) + np.random.normal(0, 0.15, len(temperatures))
df = pd.DataFrame({TEMPERATURE: temperatures, RATE: np.exp(ln_rate)})

# Plot: reads only df and the constants above
INV_T = "inv_t"
LN_K = "ln_k"
points = pd.DataFrame(
    {
        INV_T: 1.0 / df[TEMPERATURE],
        LN_K: np.log(df[RATE]),
        "label_T": [f"{t:g} K" for t in df[TEMPERATURE]],
        "label_k": [f"{k:.2e}" for k in df[RATE]],
    }
).dropna()

fit = stats.linregress(points[INV_T], points[LN_K])
activation_kJ = -fit.slope * R / 1000
eq_text = f"Slope = −Ea/R = {fit.slope:.0f} K\nEa = {activation_kJ:.1f} kJ/mol\nR² = {fit.rvalue**2:.4f}"

x_min, x_max = points[INV_T].min(), points[INV_T].max()
y_min, y_max = points[LN_K].min(), points[LN_K].max()
x_pad = (x_max - x_min) * 0.05
y_pad = (y_max - y_min) * 0.06
annotation = pd.DataFrame({"x": [x_max], "y": [y_min + (y_max - y_min) * 0.62], "label": [eq_text]})

# Secondary axis: round temperatures at their 1/T positions, drawn in a strip above the panel
t_ticks = np.arange(np.ceil(df[TEMPERATURE].min() / TICK_STEP_K) * TICK_STEP_K, df[TEMPERATURE].max() + 1, TICK_STEP_K)
ticks = pd.DataFrame(
    {INV_T: 1.0 / t_ticks, "label": [f"{t:g} K" for t in t_ticks], "y_label": 0.42, "y_tick0": 0.0, "y_tick1": 0.14}
)
strip_title = pd.DataFrame({INV_T: [(x_min + x_max) / 2], "label": [TEMPERATURE], "y_label": 0.85})

x_limits = [x_min - x_pad, x_max + x_pad]
x_breaks = points[INV_T].tolist()

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(
        color="rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)", size=0.3
    ),
    panel_grid_minor=element_blank(),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    plot_margin=[10, 40, 10, 20],
)

main = (
    ggplot(points, aes(x=INV_T, y=LN_K))
    + geom_smooth(method="lm", color=BRAND, fill=BRAND, size=1.5, alpha=0.18, se=True, level=0.95)
    + geom_point(
        fill=BRAND,
        color=PAGE_BG,
        size=4,
        shape=21,
        stroke=1.2,
        tooltips=layer_tooltips()
        .line("@label_T")
        .line(f"1/T = @{INV_T}")
        .line(f"ln(k) = @{LN_K}")
        .line("k = @label_k"),
    )
    + geom_text(aes(x="x", y="y", label="label"), data=annotation, size=4.5, color=INK_SOFT, hjust=1)
    + labs(x="1/T (K⁻¹)", y="ln(k)")
    + scale_x_continuous(breaks=x_breaks, labels=[f"{v:.2e}" for v in x_breaks])
    + scale_y_continuous(expand=[0.06, 0])
    + coord_cartesian(xlim=x_limits)
    + anyplot_theme
)

strip = (
    ggplot(ticks, aes(x=INV_T))
    + geom_text(aes(y="y_label", label="label"), size=4.5, color=INK_SOFT)
    + geom_segment(aes(y="y_tick0", xend=INV_T, yend="y_tick1"), color=INK_MUTED, size=0.5)
    + geom_text(aes(y="y_label", label="label"), data=strip_title, size=4, color=INK_SOFT, fontface="italic")
    + scale_x_continuous(breaks=x_breaks)
    + scale_y_continuous(limits=[0, 1])
    + coord_cartesian(xlim=x_limits)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        axis_text=element_blank(),
        axis_title=element_blank(),
        plot_margin=[10, 40, 0, 20],
    )
)

plot = (
    gggrid([strip, main], ncol=1, heights=[1, 6], vspace=0, align=True)
    + ggsize(800, 450)
    + labs(title="line-arrhenius · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, color=INK, face="bold"),
    )
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
