"""anyplot.ai
bubble-basic: Basic Bubble Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, NullLocator
from mpl_toolkits.axes_grid1.inset_locator import inset_axes


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_AREA = 10  # marker area (pt^2) added to every bubble so the smallest stays visible
AREA_SPAN = 395  # extra marker area (pt^2) the largest bubble gets on top of MIN_AREA

# Columns: set these to your table's column names
PRICE = "Retail Price ($)"  # role: x
QUALITY = "Customer Quality Rating (1–10)"  # role: y
SALES = "Sales Volume (K units)"  # role: size
CATEGORY = "Product Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("products.csv")
# Retail product portfolio: price vs quality rating, sales volume as bubble size
np.random.seed(42)

category_specs = [
    {
        "name": "Electronics",
        "price_mean": 320,
        "price_std": 170,
        "quality_mean": 7.2,
        "quality_std": 1.0,
        "sales_mean": 45,
        "sales_std": 22,
        "n": 24,
    },
    {
        "name": "Furniture",
        "price_mean": 680,
        "price_std": 240,
        "quality_mean": 6.7,
        "quality_std": 1.2,
        "sales_mean": 18,
        "sales_std": 9,
        "n": 20,
    },
    {
        "name": "Kitchenware",
        "price_mean": 55,
        "price_std": 30,
        "quality_mean": 6.1,
        "quality_std": 1.4,
        "sales_mean": 68,
        "sales_std": 32,
        "n": 26,
    },
    {
        "name": "Outdoor Gear",
        "price_mean": 190,
        "price_std": 85,
        "quality_mean": 7.6,
        "quality_std": 0.9,
        "sales_mean": 30,
        "sales_std": 14,
        "n": 20,
    },
]

price_parts, quality_parts, sales_parts, category_parts = [], [], [], []
for spec in category_specs:
    n = spec["n"]
    prices = np.random.normal(spec["price_mean"], spec["price_std"], n)
    qualities = np.random.normal(spec["quality_mean"], spec["quality_std"], n)
    sales = np.random.normal(spec["sales_mean"], spec["sales_std"], n)

    # Explicit outlier pair per category — a bargain-bin low and a flagship
    # high, derived from that category's own mean/std — so every category
    # visibly spans its full realistic range instead of relying on luck.
    bargain_price = max(spec["price_mean"] - 2.2 * spec["price_std"], spec["price_mean"] * 0.25)
    flagship_price = spec["price_mean"] + 2.6 * spec["price_std"]
    prices = np.append(prices, [bargain_price, flagship_price])
    qualities = np.append(
        qualities, [spec["quality_mean"] - 1.6 * spec["quality_std"], spec["quality_mean"] + 1.7 * spec["quality_std"]]
    )
    sales = np.append(
        sales, [spec["sales_mean"] + 1.4 * spec["sales_std"], spec["sales_mean"] - 0.9 * spec["sales_std"]]
    )

    price_parts.append(prices)
    quality_parts.append(qualities)
    sales_parts.append(sales)
    category_parts.extend([spec["name"]] * (n + 2))

df = pd.DataFrame(
    {
        PRICE: np.clip(np.concatenate(price_parts), 8, 1200),
        QUALITY: np.clip(np.concatenate(quality_parts), 1, 10),
        SALES: np.clip(np.concatenate(sales_parts), 3, 130),
        CATEGORY: category_parts,
    }
)

# Plot: reads only df and the constants above
# Bubble area (matplotlib's s= is area in pt^2) grows with the sales value.
sales_max = df[SALES].max()


def bubble_area(value):
    return value / sales_max * AREA_SPAN + MIN_AREA


fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for i, (name, rows) in enumerate(df.groupby(CATEGORY, sort=False)):
    ax.scatter(
        rows[PRICE],
        rows[QUALITY],
        s=bubble_area(rows[SALES]),
        alpha=0.5,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        edgecolors=PAGE_BG,
        linewidths=0.8,
        label=name,
        zorder=3,
    )

# Size legend — a real inset panel (matplotlib-native technique), placed in the
# right margin below the category legend so it never covers bubbles
legend_caps = [5 * round(sales_max * share / 5) for share in (0.12, 0.46, 0.92)]
legend_ax = inset_axes(
    ax,
    width="28%",
    height="30%",
    loc="lower left",
    bbox_to_anchor=(1.03, 0.0, 1, 1),
    bbox_transform=ax.transAxes,
    borderpad=0,
)
legend_ax.set_facecolor(ELEVATED_BG)
legend_ax.set_xlim(0, 1)
legend_ax.set_ylim(0, 1)
legend_ax.set_xticks([])
legend_ax.set_yticks([])
for spine in legend_ax.spines.values():
    spine.set_color(INK_SOFT)
    spine.set_linewidth(0.8)
legend_ax.set_title(SALES, fontsize=9, fontweight="bold", color=INK, loc="left", pad=4)
for cap, y in zip(legend_caps, (0.18, 0.5, 0.84), strict=True):
    legend_ax.scatter(
        0.24,
        y,
        s=bubble_area(cap),
        color=INK_MUTED,
        alpha=0.5,
        edgecolors=PAGE_BG,
        linewidths=0.8,
        transform=legend_ax.transAxes,
        clip_on=False,
    )
    legend_ax.text(0.46, y, f"{cap}K", fontsize=9, color=INK_SOFT, va="center", transform=legend_ax.transAxes)

# Category color legend — outside the axes, right of the data, bold title leads the eye ahead of the body text
category_legend = ax.legend(
    fontsize=9,
    loc="upper left",
    bbox_to_anchor=(1.03, 1.0),
    borderaxespad=0,
    framealpha=1.0,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    title=CATEGORY,
    title_fontsize=10,
    handletextpad=0.5,
    borderpad=0.7,
)
for handle in category_legend.legend_handles:
    handle.set_sizes([60])
plt.setp(category_legend.get_title(), color=INK, fontweight="bold")
plt.setp(category_legend.get_texts(), color=INK_SOFT)

# Style — descriptive prefix clarifies the retail domain; title fontsize scales
# down since the prefix pushes past the 67-char baseline the style-guide default
# is tuned for.
title = "Retail Product Portfolio · bubble-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_xlabel(f"{PRICE[:-1]}, log scale)", fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(QUALITY, fontsize=10, color=INK, labelpad=8)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=12)
ax.tick_params(axis="both", labelsize=8, labelcolor=INK_SOFT, length=0)

for spine in ax.spines.values():
    spine.set_visible(False)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)
ax.xaxis.grid(False)

# Log x-axis: retail price is heavily right-skewed, so a linear axis crushes the
# low-price cluster into an unreadable clump. Ticks sit at 1 and 3 per decade.
price_low, price_high = df[PRICE].min(), df[PRICE].max()
ax.set_xscale("log")
ax.set_xlim(price_low * 0.875, price_high * 1.17)
decades = range(int(np.floor(np.log10(price_low))), int(np.ceil(np.log10(price_high))) + 1)
ax.set_xticks([m * 10.0**d for d in decades for m in (1, 3) if price_low <= m * 10.0**d <= price_high])
ax.xaxis.set_minor_locator(NullLocator())
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}"))
ax.set_ylim(df[QUALITY].min() - 0.5, df[QUALITY].max() + 0.5)

fig.subplots_adjust(left=0.09, right=0.74, top=0.92, bottom=0.12)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
