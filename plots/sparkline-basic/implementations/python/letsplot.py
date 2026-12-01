"""anyplot.ai
sparkline-basic: Basic Sparkline
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    facet_wrap,
    geom_line,
    geom_point,
    geom_ribbon,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — brand green is the sparkline line; red/blue mark the extremes
BRAND = "#009E73"  # Imprint position 1 — the trend line (always first series)
LOW = "#AE3030"  # Imprint matte red — minimum (semantic low)
HIGH = "#4467A3"  # Imprint blue — maximum

# Columns: set these to your table's column names
METRIC = "Metric"  # role: extra
DAY = "Day"  # role: extra
VALUE = "Value"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("kpis.csv")
# A small-multiples KPI dashboard: six product metrics over 45 days, each with its own trend shape.
np.random.seed(42)
n_days = 45
series = {
    "Monthly Revenue ($K)": 120 + np.cumsum(np.random.randn(n_days) * 2.0 + 0.7),
    "Active Users (K)": 48 + np.cumsum(np.random.randn(n_days) * 1.4 + 0.35),
    "Conversion Rate (%)": 3.1 + np.cumsum(np.random.randn(n_days) * 0.12),
    "Avg Session (min)": 9.0 + np.cumsum(np.random.randn(n_days) * 0.18 - 0.02),
    "Churn Rate (%)": 5.4 - np.cumsum(np.random.randn(n_days) * 0.05 + 0.018),
    "NPS Score": 31 + np.cumsum(np.random.randn(n_days) * 0.7 + 0.45),
}
df = pd.DataFrame(
    {
        METRIC: np.repeat(list(series), n_days),
        DAY: np.tile(np.arange(n_days), len(series)),
        VALUE: np.concatenate(list(series.values())),
    }
)

# Plot: reads only df and the constants above
df[METRIC] = pd.Categorical(df[METRIC], categories=df[METRIC].unique(), ordered=True)
by_metric = df.groupby(METRIC, observed=True)[VALUE]
df["floor"] = by_metric.transform("min")  # area anchored to each panel's floor

# Highlight dots: minimum, maximum and latest point of every metric, in one frame that drives the legend key
KIND = "kind"
kinds = ["minimum", "maximum", "latest"]
dots = pd.concat(
    [df.loc[by_metric.idxmin()], df.loc[by_metric.idxmax()], df.loc[df.groupby(METRIC, observed=True)[DAY].idxmax()]],
    keys=kinds,
    names=[KIND, None],
).reset_index(level=KIND)
dots[KIND] = pd.Categorical(dots[KIND], categories=kinds, ordered=True)

# Invisible padding rows widen each free y range by 12 % so the dots are not cut at the panel edge
span = by_metric.transform("max") - df["floor"]
pad = pd.concat([df[[METRIC, DAY]], df[[METRIC, DAY]]], ignore_index=True)
pad[VALUE] = pd.concat([df["floor"] - 0.12 * span, df["floor"] + 1.12 * span], ignore_index=True)

# Pure sparklines: no axes, ticks, or gridlines; each panel free on y.
# Subtle area anchored to each panel's floor, thin line, and red/blue/green dots.
plot = (
    ggplot(df, aes(DAY, VALUE))
    + geom_ribbon(aes(ymin="floor", ymax=VALUE), fill=BRAND, alpha=0.10, size=0)
    + geom_line(color=BRAND, size=1.3)
    # A single mapped point layer so min/max/latest get a real legend key.
    + geom_point(data=dots, mapping=aes(color=KIND), size=4.2)
    + scale_color_manual(name="", values={"minimum": LOW, "maximum": HIGH, "latest": BRAND})
    + geom_point(data=pad, alpha=0, size=0)
    + facet_wrap(METRIC, ncol=1, scales="free_y")
    + labs(title="sparkline-basic · python · letsplot · anyplot.ai")
    + ggsize(800, 450)  # scale=4 on export -> 3200 x 1800 px (landscape)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        strip_text=element_text(size=13, color=INK_SOFT, hjust=0),
        strip_background=element_blank(),  # drop the bordered strip frame (cleaner sparkline chrome)
        legend_position="bottom",  # compact key: red=min, blue=max, green=latest
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_key=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[24, 170, 24, 170],
    )
)

# Save PNG (scale 4x -> 3200 x 1800) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
