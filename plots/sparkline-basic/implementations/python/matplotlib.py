"""anyplot.ai
sparkline-basic: Basic Sparkline
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-16
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — single hue for every sparkline (one metric "family")
BRAND = "#009E73"  # Imprint position 1 — the line, ALWAYS first series
LOW = "#AE3030"  # Imprint position 5 — marks each series minimum
HIGH = "#4467A3"  # Imprint position 3 — marks each series maximum

# Columns: set these to your table's column names
METRIC = "Metric"  # role: extra
DAY = "Day"  # role: extra
VALUE = "Value"  # role: values
UNIT = "Unit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("metrics.csv")
# A KPI dashboard of 60-day trends: one row per metric and day.
np.random.seed(42)
n_points = 60
x = np.arange(n_points)
series = {
    "Website Visitors": (1200 + 16 * x + 130 * np.sin(x / 3.0) + np.random.randn(n_points) * 55, ""),
    "Daily Revenue": (38 + 0.55 * x + 6 * np.sin(x / 5.0 + 1) + np.random.randn(n_points) * 2.2, " k USD"),
    "Conversion Rate": (2.0 + 1.4 * (x / n_points) ** 1.5 + np.random.randn(n_points) * 0.12, "%"),
    "Active Users": (1500 - 9 * x + 180 * np.sin(x / 4.0) + np.random.randn(n_points) * 70, ""),
    "Avg. Session": (4.6 + 1.2 * np.sin(x / 8.0) + np.random.randn(n_points) * 0.25, " min"),
    "Newsletter Signups": (30 + 80 * (x / n_points) ** 2 + 14 * np.sin(x / 2.5) + np.random.randn(n_points) * 6, ""),
}
df = pd.DataFrame(
    {
        METRIC: np.repeat(list(series), n_points),
        DAY: np.tile(x, len(series)),
        VALUE: np.concatenate([v for v, _ in series.values()]),
        UNIT: np.repeat([u for _, u in series.values()], n_points),
    }
)

# Plot — one slim, chrome-free axes per metric, stacked vertically
groups = list(df.groupby(METRIC, sort=False))
fig, axes = plt.subplots(len(groups), 1, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, squeeze=False)
fig.subplots_adjust(left=0.20, right=0.86, top=0.86, bottom=0.05, hspace=0.7)

for ax, (name, rows) in zip(axes[:, 0], groups, strict=True):
    days = rows[DAY].to_numpy(dtype=float)
    values = rows[VALUE].to_numpy(dtype=float)
    ax.set_facecolor(PAGE_BG)

    # Thin line + faint area fill — the defining sparkline look
    ax.plot(days, values, color=BRAND, linewidth=1.6, solid_capstyle="round")
    ax.fill_between(days, values, np.nanmin(values), color=BRAND, alpha=0.10)

    # Highlight the extremes and the latest point
    i_min, i_max = int(np.nanargmin(values)), int(np.nanargmax(values))
    ax.scatter(days[i_min], values[i_min], s=22, color=LOW, zorder=5)
    ax.scatter(days[i_max], values[i_max], s=22, color=HIGH, zorder=5)
    ax.scatter(days[-1], values[-1], s=28, color=BRAND, zorder=6)

    # Strip all chart chrome — pure sparkline
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    # Breathing room so the line never touches the cell edges
    pad = (np.nanmax(values) - np.nanmin(values)) * 0.28
    ax.set_ylim(np.nanmin(values) - pad, np.nanmax(values) + pad)
    ax.set_xlim(np.nanmin(days) - 1.5, np.nanmax(days) + 1.5)

    # Last value: two decimals below 10, one below 100, none above
    decimals = 2 if abs(values[-1]) < 10 else 1 if abs(values[-1]) < 100 else 0
    unit = str(rows[UNIT].iloc[-1])

    # Metric name (left) and current value (right), table-cell style
    ax.text(-0.025, 0.5, name, transform=ax.transAxes, ha="right", va="center", fontsize=9, color=INK_SOFT)
    ax.text(
        1.02,
        0.5,
        f"{values[-1]:,.{decimals}f}{unit}",
        transform=ax.transAxes,
        ha="left",
        va="center",
        fontsize=10,
        fontweight="medium",
        color=INK,
    )

# Title (mandated format)
fig.suptitle("sparkline-basic · python · matplotlib · anyplot.ai", fontsize=13, fontweight="medium", color=INK, y=0.96)

# Save (figsize 8x4.5 @ dpi 400 → 3200x1800; no bbox_inches — see library prompt)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
