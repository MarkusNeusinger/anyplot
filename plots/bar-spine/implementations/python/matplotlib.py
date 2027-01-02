"""anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import importlib
import os
import sys


# This file is named matplotlib.py, which shadows the actual matplotlib package.
# Strip this directory from sys.path before importing matplotlib so Python finds
# the installed package instead of this script.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here and p != ""]

plt = importlib.import_module("matplotlib.pyplot")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
_OUT = os.path.dirname(os.path.abspath(__file__))
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per fill category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PASSENGER_CLASS = "Class or Crew"  # role: x_category
OUTCOME = "Outcome"  # role: fill_category
PASSENGERS = "People"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("contingency.csv")
# Titanic survival by passenger class (classic contingency table)
df = pd.DataFrame(
    {
        PASSENGER_CLASS: ["1st Class", "2nd Class", "3rd Class", "Crew"] * 2,
        OUTCOME: ["Survived"] * 4 + ["Did Not Survive"] * 4,
        PASSENGERS: [203, 118, 178, 212, 122, 167, 528, 673],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=PASSENGER_CLASS, columns=OUTCOME, values=PASSENGERS, aggfunc="sum", sort=False)
class_totals = table.sum(axis=1)

# Marginal proportions → bar widths (width encodes class size)
bar_widths = (class_totals / class_totals.sum()).to_numpy()
# Conditional proportions within each bar (height encodes the outcome share)
shares = table.div(class_totals, axis=0)
# Left-edge positions for adjacent bars
x_left = np.concatenate([[0], np.cumsum(bar_widths)[:-1]])
center_positions = x_left + bar_widths / 2

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bottom = np.zeros(len(table))
for i, outcome in enumerate(table.columns):
    segment = shares[outcome].to_numpy()
    bars = ax.bar(
        x_left,
        segment,
        width=bar_widths,
        bottom=bottom,
        align="edge",
        color=IMPRINT_PALETTE[i],
        edgecolor=PAGE_BG,
        linewidth=0.8,
        label=outcome,
    )
    # Percentage labels centered within each segment (blank when too small to hold text)
    ax.bar_label(
        bars,
        labels=[f"{p:.0%}" if p > 0.08 else "" for p in segment],
        label_type="center",
        fontsize=8,
        fontweight="bold",
        color="white" if i == 0 else "#1A1A17",
    )
    bottom = bottom + segment

# X-axis: centered tick labels under variable-width bars
ax.set_xticks(center_positions)
ax.set_xticklabels(table.index, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", length=0, labelcolor=INK_SOFT)

# Y-axis: percentage scale
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8, color=INK_SOFT)
ax.tick_params(axis="y", length=0, labelcolor=INK_SOFT)

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)

# Annotation: contrast the first bar's first-outcome share with the last bar's
first_outcome = table.columns[0]
ax.annotate(
    f"{table.index[0]}: {shares[first_outcome].iloc[0]:.0%} {first_outcome.lower()}\n"
    f"vs. {shares[first_outcome].iloc[-1]:.0%} for {table.index[-1].lower()}",
    xy=(center_positions[0], shares[first_outcome].iloc[0]),
    xytext=(0.28, 0.88),
    textcoords="axes fraction",
    fontsize=7,
    color=INK_SOFT,
    ha="center",
    va="bottom",
    arrowprops={"arrowstyle": "-|>", "color": INK_SOFT, "lw": 1.2},
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.35"},
    zorder=7,
)

# Style
ax.set_xlabel(f"{PASSENGER_CLASS} aboard the Titanic", fontsize=10, color=INK)
ax.set_ylabel(f"Proportion of {PASSENGERS}", fontsize=10, color=INK)
ax.set_title("bar-spine · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.18, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Legend: outside the plot area, to the right, so it covers no bar
leg = ax.legend(
    title=OUTCOME, fontsize=8, title_fontsize=8, loc="center left", bbox_to_anchor=(1.02, 0.5), framealpha=1.0
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

plt.tight_layout()
plt.savefig(os.path.join(_OUT, f"plot-{THEME}.png"), dpi=400, facecolor=PAGE_BG)
