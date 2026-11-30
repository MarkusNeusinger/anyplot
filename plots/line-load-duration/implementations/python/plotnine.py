""" anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 78/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_ribbon,
    geom_segment,
    ggplot,
    guide_legend,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# ── Theme tokens ──────────────────────────────────────────────────────────────
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic assignment for energy load regions
# Base Load (always-on, sustainable): position 1 — #009E73 (brand green)
# Intermediate (mid-merit, earth/energy): position 4 — #BD8233 (ochre)
# Peak (urgent demand): position 5 — #AE3030 (matte red, semantic for critical)
REGION_COLORS = {"Base Load": "#009E73", "Intermediate": "#BD8233", "Peak": "#AE3030"}

# ── Constants ─────────────────────────────────────────────────────────────────
BASE_CAPACITY = 500  # MW, boundary between base and intermediate generation
INTER_CAPACITY = 800  # MW, boundary between intermediate and peak generation

# ── Columns ───────────────────────────────────────────────────────────────────
HOUR = "Hours"  # role: hour
LOAD = "Load (MW)"  # role: load_mw

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
np.random.seed(42)
n_hours = 8760
base_load, peak_load = 400, 1200
idx = np.arange(n_hours)
hour_of_day = idx % 24
day_of_year = idx // 24
seasonal = 80 * np.sin(2 * np.pi * (day_of_year - 30) / 365)
daily = np.where(hour_of_day >= 6, 120 * np.sin(np.pi * (hour_of_day - 6) / 18), -60)
raw_load = 700 + seasonal + daily + np.random.normal(0, 30, n_hours)
# Scale to the declared range, then rank from the highest load to the lowest
raw_load = base_load + (raw_load - raw_load.min()) / (raw_load.max() - raw_load.min()) * (peak_load - base_load)
df = pd.DataFrame({HOUR: idx, LOAD: np.sort(raw_load)[::-1]})

# Plot: reads only df and the constants above
load = df[LOAD].to_numpy()
hours = df[HOUR].to_numpy()
n_hours = len(df)
load_max = df[LOAD].max()
total_energy_gwh = np.trapezoid(load) / 1000
peak_hours = int((load > INTER_CAPACITY).sum())

REGIONS = ["Base Load", "Intermediate", "Peak"]
bounds = [(0.0, BASE_CAPACITY), (float(BASE_CAPACITY), INTER_CAPACITY), (float(INTER_CAPACITY), np.inf)]
df_regions = pd.concat(
    [
        pd.DataFrame(
            {
                "hour": hours,
                "ymin": lo,
                "ymax": np.clip(load, lo, hi) if hi < np.inf else np.maximum(load, lo),
                "region": name,
            }
        )
        for name, (lo, hi) in zip(REGIONS, bounds, strict=True)
    ],
    ignore_index=True,
)
df_regions["region"] = pd.Categorical(df_regions["region"], categories=REGIONS[::-1], ordered=True)

df_segments = pd.DataFrame(
    {
        "x": [0, 0],
        "xend": [n_hours, n_hours],
        "y": [BASE_CAPACITY, INTER_CAPACITY],
        "yend": [BASE_CAPACITY, INTER_CAPACITY],
    }
)
x_breaks = list(range(0, n_hours, 2000))
y_breaks = list(range(0, int(load_max) + 1, 200))

plot = (
    ggplot()
    + geom_ribbon(data=df_regions, mapping=aes(x="hour", ymin="ymin", ymax="ymax", fill="region"), alpha=0.5)
    + geom_segment(
        data=df_segments,
        mapping=aes(x="x", xend="xend", y="y", yend="yend"),
        linetype="dashed",
        color=INK_SOFT,
        size=0.5,
        alpha=0.8,
    )
    + geom_line(data=df, mapping=aes(x=HOUR, y=LOAD), color=INK, size=1.0)
    + annotate(
        "label",
        x=n_hours * 0.82,
        y=BASE_CAPACITY,
        label=f"Base Capacity — {BASE_CAPACITY} MW",
        size=3.0,
        ha="center",
        color=INK_SOFT,
        fill=ELEVATED_BG,
        alpha=0.92,
        fontweight="bold",
        label_padding=0.3,
    )
    + annotate(
        "label",
        x=n_hours * 0.82,
        y=INTER_CAPACITY,
        label=f"Intermediate Capacity — {INTER_CAPACITY} MW",
        size=3.0,
        ha="center",
        color=INK_SOFT,
        fill=ELEVATED_BG,
        alpha=0.92,
        fontweight="bold",
        label_padding=0.3,
    )
    + annotate(
        "text",
        x=peak_hours * 0.45,
        y=INTER_CAPACITY + 90,
        label="Peak",
        size=3.5,
        ha="center",
        color=REGION_COLORS["Peak"],
        fontweight="bold",
        fontstyle="italic",
    )
    + annotate(
        "text",
        x=n_hours * 0.35,
        y=(BASE_CAPACITY + INTER_CAPACITY) / 2,
        label="Intermediate",
        size=3.5,
        ha="center",
        color=REGION_COLORS["Intermediate"],
        fontweight="bold",
        fontstyle="italic",
    )
    + annotate(
        "text",
        x=n_hours * 0.55,
        y=BASE_CAPACITY * 0.45,
        label="Base Load",
        size=3.5,
        ha="center",
        color=REGION_COLORS["Base Load"],
        fontweight="bold",
        fontstyle="italic",
    )
    + annotate(
        "label",
        x=n_hours * 0.72,
        y=load_max - 60,
        label=f"Total Energy: {total_energy_gwh:,.0f} GWh",
        size=3.0,
        ha="center",
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.92,
        fontweight="bold",
        label_padding=0.4,
    )
    + scale_fill_manual(
        values=REGION_COLORS, guide=guide_legend(title="Load Region", override_aes={"alpha": 0.7}, nrow=1)
    )
    + scale_x_continuous(breaks=x_breaks, labels=[f"{b:,}" for b in x_breaks], expand=(0.02, 0))
    + scale_y_continuous(breaks=y_breaks, expand=(0.02, 0))
    + coord_cartesian(ylim=(0, load_max + 100))
    + labs(x=HOUR, y=LOAD, title="line-load-duration · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, weight="bold", color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, weight="bold", color=INK),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_background=element_rect(fill=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="bottom",
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key_size=12,
        plot_margin=0.03,
    )
)

# ── Save ──────────────────────────────────────────────────────────────────────
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
