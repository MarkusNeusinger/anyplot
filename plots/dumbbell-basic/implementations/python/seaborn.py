"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme-adaptive seaborn styling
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
        "grid.alpha": 0.12,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
PAGE = "Page"  # role: category
BEFORE = "Before optimisation"  # role: start_value
AFTER = "After optimisation"  # role: end_value

# Data: replace this block with your own table, for example df = pd.read_csv("load_times.csv")
# Page load time (seconds) before and after a performance optimisation
df = pd.DataFrame(
    {
        PAGE: [
            "Home",
            "Product Listing",
            "Search Results",
            "Product Detail",
            "Shopping Cart",
            "Checkout",
            "User Account",
            "Blog Index",
            "Blog Article",
            "Contact Us",
            "About Us",
            "Order History",
        ],
        BEFORE: [4.2, 6.8, 5.5, 5.1, 3.8, 4.9, 3.2, 4.5, 3.6, 2.9, 2.5, 3.9],
        AFTER: [1.4, 2.3, 1.9, 1.7, 1.1, 1.6, 0.9, 1.5, 1.2, 0.8, 0.7, 1.3],
    }
)

# Plot
# Sort by reduction: the largest improvement ends up at the top
table = df.assign(reduction=df[BEFORE] - df[AFTER]).sort_values("reduction").reset_index(drop=True)
table["y"] = range(len(table))
red_min, red_max = table["reduction"].min(), table["reduction"].max()
red_span = (red_max - red_min) or 1.0
x_max = table[[BEFORE, AFTER]].max().max()

# Canvas: landscape 3200x1800 px (8 x 4.5 in @ dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Connecting lines (drawn first, beneath the dots); width encodes the size of the improvement
for _, row in table.iterrows():
    lw = 0.8 + (row["reduction"] - red_min) / red_span * 1.4
    ax.plot([row[BEFORE], row[AFTER]], [row["y"], row["y"]], color=INK_SOFT, alpha=0.45, linewidth=lw, zorder=1)

# Dots: one scatterplot per end of the dumbbell
sns.scatterplot(
    data=table,
    x=BEFORE,
    y="y",
    color=IMPRINT_PALETTE[0],
    s=210,
    label=BEFORE,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
    zorder=2,
)
sns.scatterplot(
    data=table,
    x=AFTER,
    y="y",
    color=IMPRINT_PALETTE[1],
    s=210,
    label=AFTER,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
    zorder=3,
)

# Difference labels right of the Before dot
for _, row in table.iterrows():
    ax.annotate(
        f"−{row['reduction']:.1f}s",
        (row[BEFORE], row["y"]),
        xytext=(11, 0),
        textcoords="offset points",
        va="center",
        ha="left",
        fontsize=8.5,
        color=INK_MUTED,
    )

# Axes
ax.set_yticks(table["y"])
ax.set_yticklabels(table[PAGE])
ax.set_xlabel("Page load time (seconds)", fontsize=10, color=INK)
ax.set_ylabel("")
ax.set_title("dumbbell-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=14)
ax.tick_params(axis="both", labelsize=8)
ax.set_xlim(0, x_max * 1.25)
ax.set_ylim(-0.7, len(table) - 0.3)

sns.despine(ax=ax, top=True, right=True)
ax.xaxis.grid(True, linewidth=0.6)
ax.yaxis.grid(False)

legend = ax.legend(fontsize=8, loc="lower right", frameon=True, framealpha=1.0, borderpad=0.7)
for text in legend.get_texts():
    text.set_color(INK)

# Save
fig.subplots_adjust(left=0.18, right=0.95, top=0.89, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
