""" anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import PercentFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — Retained uses the brand green, Churned uses the semantic
# red anchor (bad/loss role), per the style guide's status semantic exception.
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)
sns.set_context("notebook", font_scale=1.0)

# Constants
# Status semantics: retained customers keep the brand green, churned ones the semantic red
# anchor; any other status takes the palette position of its order in the table.
STATUS_POSITION = {"Retained": 0, "Churned": 4}

# Columns: set these to your table's column names
CHANNEL = "Acquisition Channel"  # role: x_category
STATUS = "Status"  # role: fill_category
CUSTOMERS = "Customers"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
# Customers acquired per channel, six months later split into retained/churned
df = pd.DataFrame(
    {
        CHANNEL: [
            "Referral",
            "Referral",
            "Organic Search",
            "Organic Search",
            "Email",
            "Email",
            "Direct",
            "Direct",
            "Paid Social",
            "Paid Social",
        ],
        STATUS: ["Retained", "Churned"] * 5,
        CUSTOMERS: [663, 187, 440, 180, 280, 150, 186, 124, 122, 168],
    }
)

# Plot: reads only df and the constants above
channel_totals = df.groupby(CHANNEL, sort=False)[CUSTOMERS].sum()
fill_order = df[STATUS].unique()
palette = {status: IMPRINT[STATUS_POSITION.get(status, j)] for j, status in enumerate(fill_order)}

# Each channel spans its share of all customers on a 0-1 axis; one histogram bin per channel
edges = np.concatenate([[0], channel_totals.cumsum().to_numpy() / channel_totals.sum()])
centers = (edges[:-1] + edges[1:]) / 2
channel_center = dict(zip(channel_totals.index, centers, strict=True))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# seaborn stacks the status segments of every bin and normalizes each bar to 100%
sns.histplot(
    data=df,
    x=df[CHANNEL].map(channel_center),
    weights=CUSTOMERS,
    hue=STATUS,
    hue_order=fill_order[::-1],  # seaborn stacks the last level at the bottom
    palette=palette,
    bins=edges.tolist(),
    multiple="fill",
    shrink=1,
    alpha=1,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
)

# Percentage labels inside every segment tall enough to hold one
for container in ax.containers:
    labels = [f"{bar.get_height():.0%}" if bar.get_height() > 0.06 else "" for bar in container]
    ax.bar_label(container, labels=labels, label_type="center", fontsize=11, color="white", fontweight="bold")

# Style
title = "Customer Retention by Channel · bar-spine · python · seaborn · anyplot.ai"
title_fontsize = round(12 * min(1.0, 67 / len(title)))
title_fontsize = max(title_fontsize, 8)

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_xticks(centers, labels=[f"{channel}\n(n={n})" for channel, n in channel_totals.items()], fontsize=9)
ax.tick_params(axis="x", length=0)
ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
ax.tick_params(axis="y", labelsize=8)
ax.set_xlabel(CHANNEL, fontsize=10, color=INK)
ax.set_ylabel("Proportion of Customers", fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)

sns.despine(ax=ax, bottom=True)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

sns.move_legend(ax, "upper left", bbox_to_anchor=(1.01, 1), fontsize=8, title_fontsize=9, frameon=True, borderaxespad=0)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
