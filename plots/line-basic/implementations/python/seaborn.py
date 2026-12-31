""" anyplot.ai
line-basic: Basic Line Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 83/100 | Updated: 2026-12-31
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: single series uses the first position
BRAND = "#009E73"

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
    },
)

# Columns: set these to your table's column names
DATE = "Date"  # role: x
DISCHARGE = "Discharge (m³/s)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("discharge.csv")
rng = np.random.default_rng(11)
days = pd.date_range("2025-03-01", periods=150, freq="D")
t = np.arange(len(days))
base = 35 + 95 * np.exp(-0.5 * ((t - 48) / 20) ** 2) + 12 * np.exp(-t / 120)
rain = np.zeros(len(days))
for start, size in [(18, 14), (86, 22), (112, 30), (133, 12)]:
    rain[start:] += size * np.exp(-np.arange(len(days) - start) / 4)
flow = (base + rain) * np.exp(rng.normal(0, 0.05, len(days)))
df = pd.DataFrame({DATE: days, DISCHARGE: flow})

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.lineplot(data=df, x=DATE, y=DISCHARGE, ax=ax, color=BRAND, linewidth=2, marker="o", markersize=3.5)

# Style
ax.set_title("River Discharge · line-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xlabel(DATE, fontsize=10)
ax.set_ylabel(DISCHARGE, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.yaxis.grid(True, alpha=0.10, linewidth=0.8)
sns.despine(ax=ax)
plt.tight_layout()

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
