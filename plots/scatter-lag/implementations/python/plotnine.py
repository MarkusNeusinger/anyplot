"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_wrap,
    geom_abline,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_color_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: sequential ramp for marks (time index coloring)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
LAGS = [1, 3, 7]  # lag orders k compared side by side

# Columns: set these to your table's column names
DAY = "Day"  # role: extra
VALUE = "Temperature (°C)"  # role: value
LAG = "Lag"  # role: lag
EARLIER = "Temperature at day t (°C)"  # role: extra
LATER = "Temperature at day t+k (°C)"  # role: extra

# Data: replace this block with your own series, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
n = 300
phi = 0.85
noise = np.random.normal(0, 2.5, n)
temperatures = np.zeros(n)
temperatures[0] = 20 + noise[0]
for i in range(1, n):
    temperatures[i] = (1 - phi) * 20 + phi * temperatures[i - 1] + noise[i]
df = pd.DataFrame({DAY: np.arange(n), VALUE: temperatures})

# Plot: reads only df and the constants above
lag_labels = {k: f"Lag = {k} day{'s' if k > 1 else ''}" for k in LAGS}
pairs = pd.concat(
    [
        pd.DataFrame(
            {
                DAY: df[DAY].iloc[:-k].to_numpy(),
                EARLIER: df[VALUE].iloc[:-k].to_numpy(),
                LATER: df[VALUE].iloc[k:].to_numpy(),
                LAG: lag_labels[k],
            }
        )
        for k in LAGS
    ],
    ignore_index=True,
)
pairs[LAG] = pd.Categorical(pairs[LAG], categories=list(lag_labels.values()), ordered=True)

# Both axes show the same variable: one shared range keeps y = x on the diagonal
low = min(pairs[EARLIER].min(), pairs[LATER].min())
high = max(pairs[EARLIER].max(), pairs[LATER].max())
pad = 0.04 * (high - low)
limits = (low - pad, high + pad)

# Per-lag Pearson r, placed in the upper-left corner of each panel
by_lag = pairs.groupby(LAG, observed=True)
x_span = pairs[EARLIER].max() - pairs[EARLIER].min()
y_span = pairs[LATER].max() - pairs[LATER].min()
annot = pd.DataFrame(
    {
        EARLIER: by_lag[EARLIER].min() + 0.05 * x_span,
        LATER: by_lag[LATER].max() - 0.08 * y_span,
        "text": [f"r = {sub[EARLIER].corr(sub[LATER]):.2f}" for _, sub in by_lag],
    }
).reset_index()

plot = (
    ggplot(pairs, aes(x=EARLIER, y=LATER, color=DAY))
    + geom_abline(intercept=0, slope=1, color=INK_SOFT, linetype="dashed", size=0.7)
    + geom_point(size=2.0, alpha=0.55)
    + geom_text(
        data=annot, mapping=aes(x=EARLIER, y=LATER, label="text"), color=INK, size=8, ha="left", inherit_aes=False
    )
    + facet_wrap(LAG, ncol=3)
    + scale_x_continuous(limits=limits)
    + scale_y_continuous(limits=limits)
    + scale_color_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], name=DAY)
    + labs(x=EARLIER, y=LATER, title="scatter-lag · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        strip_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        strip_text=element_text(color=INK, size=8, weight="bold"),
        panel_grid_major=element_line(color=INK, size=0.4, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_ticks=element_blank(),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=12, weight="bold"),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=8),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
