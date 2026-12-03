"""anyplot.ai
scatter-connected-temporal: Connected Scatter Plot with Temporal Path
Library: letsplot 4.11.0 | Python 3.13.16
Quality: pending | Updated: 2026-10-08
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_gradientn,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens — theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.12)" if THEME == "light" else "rgba(240,239,232,0.12)"

# Imprint palette (all eight positions); the plot itself uses the continuous Imprint marks ramp below
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks and lines on the page, as (position, hex) stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
UNEMPLOYMENT = "Unemployment rate (%)"  # role: x
INFLATION = "Inflation rate (%)"  # role: y
YEAR = "Year"  # role: time

# Data: Phillips curve dynamics, one row per year in chronological order
# (replace with your own table, for example df = pd.read_csv("macro.csv"))
np.random.seed(42)
years = np.arange(1990, 2024)

unemployment = np.concatenate(
    [
        np.linspace(5.6, 4.0, 10) + np.random.randn(10) * 0.3,  # 1990–1999 decline
        np.linspace(4.0, 6.3, 4) + np.random.randn(4) * 0.2,  # 2000–2003 recession
        np.linspace(6.3, 4.4, 4) + np.random.randn(4) * 0.2,  # 2004–2007 recovery
        np.linspace(4.4, 10.0, 2) + np.random.randn(2) * 0.3,  # 2008–2009 financial crisis
        np.linspace(10.0, 3.5, 14) + np.random.randn(14) * 0.3,  # 2010–2023 long recovery
    ]
)
inflation = np.concatenate(
    [
        np.linspace(5.4, 2.3, 10) + np.random.randn(10) * 0.4,  # 1990s disinflation
        np.linspace(2.3, 1.6, 4) + np.random.randn(4) * 0.3,  # low inflation
        np.linspace(1.6, 3.8, 4) + np.random.randn(4) * 0.3,  # rising
        np.linspace(3.8, -0.4, 2) + np.random.randn(2) * 0.4,  # deflation scare
        np.linspace(-0.4, 6.5, 14) + np.random.randn(14) * 0.5,  # recovery to post-covid
    ]
)

df = pd.DataFrame({UNEMPLOYMENT: unemployment, INFLATION: inflation, YEAR: years})

# Plot
n = len(df)
x_span = df[UNEMPLOYMENT].max() - df[UNEMPLOYMENT].min()
y_span = df[INFLATION].max() - df[INFLATION].min()

# Key time points, chosen by rule: start, end, peak unemployment, lowest and highest inflation
key_rows = sorted({0, n - 1, df[UNEMPLOYMENT].idxmax(), df[INFLATION].idxmin(), df[INFLATION].idxmax()})
df_labels = df.loc[key_rows].copy()


def label_offset(i):
    """Offset pointing away from the path at row i, so the label sits on the open side of its marker."""
    here = np.array([df[UNEMPLOYMENT][i] / x_span, df[INFLATION][i] / y_span])
    away = np.zeros(2)
    for j in (i - 1, i + 1):
        if 0 <= j < n:
            other = np.array([df[UNEMPLOYMENT][j] / x_span, df[INFLATION][j] / y_span])
            away += (here - other) / np.linalg.norm(here - other)
    away = away / np.linalg.norm(away) if np.linalg.norm(away) > 1e-9 else np.array([0.0, 1.0])
    return away * 0.055


offsets = np.array([label_offset(i) for i in key_rows])
df_labels["label_x"] = df_labels[UNEMPLOYMENT].to_numpy() + offsets[:, 0] * x_span
df_labels["label_y"] = df_labels[INFLATION].to_numpy() + offsets[:, 1] * y_span
df_labels["label"] = df_labels[YEAR].astype(str)

df_endpoints = df.iloc[[0, n - 1]]

# Direction arrow on the final segment of the path
arrow_df = pd.DataFrame(
    {
        "x": [df[UNEMPLOYMENT].iloc[-2]],
        "y": [df[INFLATION].iloc[-2]],
        "xend": [df[UNEMPLOYMENT].iloc[-1]],
        "yend": [df[INFLATION].iloc[-1]],
    }
)

ramp = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]
year_breaks = [df[YEAR].min(), int(df[YEAR].median()), df[YEAR].max()]
title = "scatter-connected-temporal · python · letsplot · anyplot.ai"

plot = (
    ggplot(df, aes(x=UNEMPLOYMENT, y=INFLATION))
    + geom_path(aes(color=YEAR), size=1.5, alpha=0.75, tooltips="none")
    + geom_segment(
        data=arrow_df,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        color=ramp[-1],
        size=2.2,
        arrow=arrow(angle=25, length=10, type="closed"),
    )
    + geom_point(
        aes(fill=YEAR),
        color=PAGE_BG,
        size=3.5,
        stroke=1.0,
        shape=21,
        alpha=0.9,
        tooltips=layer_tooltips()
        .line(f"{YEAR}|@{{{YEAR}}}")
        .line(f"{UNEMPLOYMENT}|@{{{UNEMPLOYMENT}}}{{.1f}}")
        .line(f"{INFLATION}|@{{{INFLATION}}}{{.1f}}"),
    )
    + geom_point(
        data=df_endpoints,
        mapping=aes(x=UNEMPLOYMENT, y=INFLATION, fill=YEAR),
        color=INK,
        size=6.0,
        stroke=1.8,
        shape=21,
        alpha=1.0,
    )
    + geom_text(
        data=df_labels,
        mapping=aes(x="label_x", y="label_y", label="label"),
        size=5,
        color=INK,
        family="monospace",
        fontface="bold",
    )
    + scale_color_gradientn(colors=ramp, name=YEAR, breaks=year_breaks, labels=[str(y) for y in year_breaks])
    + scale_fill_gradientn(colors=ramp, guide="none")
    + scale_x_continuous(expand=[0.08, 0])
    + scale_y_continuous(expand=[0.10, 0])
    + labs(
        x=UNEMPLOYMENT,
        y=INFLATION,
        title=title,
        subtitle=f"Phillips curve: {UNEMPLOYMENT.lower()} vs {INFLATION.lower()}, {year_breaks[0]}–{year_breaks[-1]}",
    )
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        plot_subtitle=element_text(size=10, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        plot_margin=[20, 20, 10, 10],
    )
)

# Save — PNG at 3200×1800 (800×450 × scale=4), plus interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
