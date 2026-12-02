"""anyplot.ai
swarm-basic: Basic Swarm Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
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
CONDITION = "Experimental Condition"  # role: category
REACTION_TIME = "Reaction Time (ms)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("reaction_times.csv")
np.random.seed(42)

conditions = ["Control", "Distraction", "Time Pressure", "Fatigue"]
n_per_condition = [42, 36, 50, 38]

data = []
for condition, n in zip(conditions, n_per_condition, strict=True):
    if condition == "Control":
        # Fast, tightly clustered baseline responses
        times = np.random.normal(420, 35, n)
    elif condition == "Distraction":
        # Slower on average, wider spread from divided attention
        times = np.random.normal(480, 70, n)
    elif condition == "Time Pressure":
        # Bimodal: rushed guesses vs. deliberate, careful responses
        times = np.concatenate([np.random.normal(350, 25, n // 2), np.random.normal(520, 40, n - n // 2)])
    else:  # Fatigue
        # Generally slower, with a few severe attention lapses
        times = np.concatenate(
            [
                np.random.normal(460, 55, n - 4),
                np.array([650, 700, 300, 310]),  # Lapses and rare quick guesses
            ]
        )

    for rt in times:
        data.append({CONDITION: condition, REACTION_TIME: np.clip(rt, 250, 750)})

df = pd.DataFrame(data)

# Plot: reads only df and the constants above
groups = df[CONDITION].drop_duplicates().tolist()
counts = df[CONDITION].value_counts()
medians = df.groupby(CONDITION, sort=False)[REACTION_TIME].median()
n_groups = len(groups)
y_low, y_high = df[REACTION_TIME].min(), df[REACTION_TIME].max()
y_pad = (y_high - y_low) * 0.08

# figsize=(8, 4.5) @ dpi=400 → 3200×1800 (see prompts/library/seaborn.md "Canvas")
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

sns.swarmplot(
    data=df,
    x=CONDITION,
    y=REACTION_TIME,
    hue=CONDITION,
    palette=IMPRINT_PALETTE[:n_groups],
    size=5,
    alpha=0.85,
    linewidth=0.3,
    edgecolor=PAGE_BG,
    ax=ax,
    legend=False,
)

# Median markers: hollow diamonds so the points underneath stay visible
for i, group in enumerate(groups):
    ax.scatter(i, medians[group], marker="D", s=70, facecolor="none", edgecolor=INK, linewidth=1.8, zorder=10)
ax.scatter([], [], marker="D", s=55, facecolor="none", edgecolor=INK, linewidth=1.8, label="Median")

# Style
ax.set_title("swarm-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xlabel(CONDITION, fontsize=10)
ax.set_ylabel(REACTION_TIME, fontsize=10)
# Sample size folded into each tick label
ax.set_xticks(range(n_groups))
ax.set_xticklabels([f"{g}\n(n={counts[g]})" for g in groups])
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.set_ylim(y_low - y_pad, y_high + y_pad * 2.5)
ax.legend(fontsize=8, loc="upper right")
sns.despine(ax=ax)

# Save
plt.tight_layout(pad=1.2)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
