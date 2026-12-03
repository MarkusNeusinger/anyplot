"""anyplot.ai
area-stacked: Stacked Area Chart
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SECTORS = ["Industrial", "Commercial", "Residential", "Transportation"]  # role: y
SECTOR = "Sector"  # role: category
UNIT = "Electricity Consumption (GWh)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("consumption.csv")
# Monthly grid electricity consumption by sector over 3 years, each sector with
# its own seasonal cycle plus a steady growth trend. Largest sector first.
np.random.seed(42)
n_months = 36
t = np.arange(n_months)
months = pd.date_range("2023-01-01", periods=n_months, freq="MS")
industrial = 4200 + 15 * t + 60 * np.sin(2 * np.pi * t / 12 + np.pi) + np.random.normal(0, 30, n_months)
commercial = 2900 + 18 * t + 280 * np.sin(2 * np.pi * t / 12) + np.random.normal(0, 45, n_months)
residential = 2500 + 10 * t + 520 * np.cos(2 * np.pi * t / 12) + np.random.normal(0, 60, n_months)
transportation = 1100 + 22 * t + 130 * np.sin(2 * np.pi * (t - 3) / 12) + np.random.normal(0, 25, n_months)
df = pd.DataFrame(
    {
        MONTH: months,
        SECTORS[0]: np.maximum(industrial, 3500),
        SECTORS[1]: np.maximum(commercial, 2000),
        SECTORS[2]: np.maximum(residential, 1500),
        SECTORS[3]: np.maximum(transportation, 700),
    }
)

# Plot: reads only df and the constants above
table = df.set_index(MONTH)[SECTORS]
total = table.sum(axis=1)
growth_pct = (total.iloc[-1] - total.iloc[0]) / total.iloc[0] * 100
top = total.max() * 1.22

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
# Opaque fills keep every data color identical in both themes; a page-colored
# hairline separates neighbouring layers.
ax.stackplot(
    table.index, table.to_numpy().T, labels=table.columns, colors=IMPRINT_PALETTE, edgecolor=PAGE_BG, linewidth=0.8
)

# Callout: total growth from the first to the last month, computed from df
ax.annotate(
    f"+{growth_pct:.0f}% total consumption\nover {len(table) // 12} years",
    xy=(table.index[-1], total.iloc[-1]),
    xytext=(table.index[max(-10, -len(table))], total.iloc[-1] * 1.07),
    fontsize=8.5,
    color=INK,
    ha="left",
    va="bottom",
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.1},
)

# Style
ax.set_title("area-stacked · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(UNIT, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(table.index[0], table.index[-1])
ax.set_ylim(0, top)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
leg = ax.legend(title=SECTOR, loc="upper left", fontsize=8, title_fontsize=8, frameon=False)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
