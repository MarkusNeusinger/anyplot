""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import itertools
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per component in stacking order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
RESERVE = "Wetland reserve"  # role: category
SEASON = "Survey season"  # role: group
BIRD_GROUP = "Bird group"  # role: component
BIRDS = "Birds counted"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("waterbird_counts.csv")
np.random.seed(42)
reserves = ["Reed Marsh", "Saltmarsh Bay", "Willow Fen", "Otter Lake"]
seasons = ["Spring", "Summer", "Winter"]
bird_groups = ["Ducks", "Geese", "Waders", "Herons & egrets", "Gulls & terns"]
site_base = np.array(
    [[420, 160, 210, 90, 140], [300, 240, 520, 60, 380], [510, 120, 150, 130, 70], [360, 200, 90, 110, 210]]
)
season_factor = np.array([[1.0, 0.5, 1.3, 1.0, 0.8], [0.6, 0.0, 0.5, 1.4, 1.5], [1.7, 2.3, 0.9, 0.7, 1.0]])
counts = site_base[:, None, :] * season_factor[None, :, :] * np.random.uniform(0.85, 1.15, (4, 3, 5))
df = pd.DataFrame(list(itertools.product(reserves, seasons, bird_groups)), columns=[RESERVE, SEASON, BIRD_GROUP])
df[BIRDS] = np.round(counts.ravel())

# Plot: reads only df and the constants above
reserve_order = list(df[RESERVE].unique())
season_order = list(df[SEASON].unique())
component_order = list(df[BIRD_GROUP].unique())
# Components past the eighth take the muted "other" anchor instead of recycling an Imprint hue
colors = {c: IMPRINT_PALETTE[i] if i < len(IMPRINT_PALETTE) else INK_MUTED for i, c in enumerate(component_order)}

# Each segment's top = running sum of the components up to it, per stack
df["_top"] = df.groupby([RESERVE, SEASON], sort=False)[BIRDS].cumsum()
totals = df.groupby([RESERVE, SEASON], sort=False)[BIRDS].sum(min_count=1)

n_groups = len(season_order)
cluster_width = 0.84
stack_width = cluster_width / n_groups
offsets = (np.arange(n_groups) - (n_groups - 1) / 2) * stack_width

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Draw the running sums from the top component down, so each lower layer covers the one above it
for component in reversed(component_order):
    layer = df[df[BIRD_GROUP] == component]
    sns.barplot(
        data=layer,
        x=RESERVE,
        y="_top",
        hue=SEASON,
        order=reserve_order,
        hue_order=season_order,
        palette=[colors[component]] * n_groups,
        saturation=1,
        width=cluster_width,
        gap=0.06,
        edgecolor=PAGE_BG,
        linewidth=0.8,
        errorbar=None,
        legend=False,
        ax=ax,
    )

# Stack totals, summed from the segments
top = np.nanmax(totals.to_numpy())
for (reserve, season), total in totals.items():
    if pd.notna(total):
        x = reserve_order.index(reserve) + offsets[season_order.index(season)]
        ax.text(x, total + top * 0.012, f"{total:,.0f}", ha="center", va="bottom", fontsize=7, color=INK_SOFT)

# Two-tier x axis: group label under each stack, category label centered under each cluster
cluster_x = np.arange(len(reserve_order))
stack_x = (cluster_x[:, None] + offsets[None, :]).ravel()
ax.set_xticks(stack_x, season_order * len(reserve_order), fontsize=7.5)
ax.tick_params(axis="x", length=0, pad=3)
reserve_axis = ax.secondary_xaxis(location=0)
reserve_axis.set_xticks(cluster_x, reserve_order, fontsize=9.5, fontweight="medium", color=INK)
reserve_axis.tick_params(axis="x", length=0, pad=17)
reserve_axis.spines["bottom"].set_visible(False)
reserve_axis.set_xlabel(f"{RESERVE} and {SEASON.lower()}", fontsize=10, color=INK, labelpad=6)

# Style
ax.set_title("bar-stacked-grouped · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=40)
ax.set_xlabel("")
ax.set_ylabel(f"{BIRDS} (individuals)", fontsize=10, color=INK)
ax.set_ylim(0, top * 1.1)
ax.set_xlim(-0.5, len(reserve_order) - 0.5)
ax.tick_params(axis="y", labelsize=8, length=0)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.yaxis.grid(True, linewidth=0.6)
ax.set_axisbelow(True)
sns.despine(ax=ax, left=True)

handles = [Patch(facecolor=colors[c], edgecolor=PAGE_BG, label=c) for c in component_order]
ax.legend(
    handles=handles,
    title=f"{BIRD_GROUP} (stacked from the baseline up)",
    fontsize=8,
    title_fontsize=8,
    ncols=min(len(component_order), 5),
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    frameon=False,
    handlelength=1.4,
    columnspacing=1.6,
)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
