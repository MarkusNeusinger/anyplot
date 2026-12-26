"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
        AFTER: [1.4, 2.6, 2.4, 1.7, 1.7, 1.6, 3.1, 1.8, 1.7, 2.0, 2.3, 4.3],
    }
)

# Plot
# Sort by reduction: the largest improvement ends up at the top
table = df.assign(reduction=df[BEFORE] - df[AFTER]).sort_values("reduction").reset_index(drop=True)
table["y"] = range(len(table))
x_max = table[[BEFORE, AFTER]].max().max()

# Dot area for a 45 px wide dot at 400 dpi: (45 / 400 * 72) ** 2 points squared
DOT_AREA = (45 / 400 * 72) ** 2

# Canvas: landscape 3200x1800 px (8 x 4.5 in @ dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Connecting lines (drawn first, beneath the dots): thin and subtle, one width for every row
for _, row in table.iterrows():
    ax.plot([row[BEFORE], row[AFTER]], [row["y"], row["y"]], color=INK_SOFT, alpha=0.45, linewidth=1.2, zorder=1)

# Dots: one scatterplot per end of the dumbbell
sns.scatterplot(
    data=table,
    x=BEFORE,
    y="y",
    color=IMPRINT_PALETTE[0],
    s=DOT_AREA,
    label=BEFORE,
    edgecolor="none",
    linewidth=0,
    ax=ax,
    zorder=2,
)
sns.scatterplot(
    data=table,
    x=AFTER,
    y="y",
    color=IMPRINT_PALETTE[1],
    s=DOT_AREA,
    label=AFTER,
    edgecolor="none",
    linewidth=0,
    ax=ax,
    zorder=3,
)

# Difference labels beside the After dot: left when the page got faster, right when it slowed down.
# The page-colored box keeps the vertical grid lines from running through the text.
for _, row in table.iterrows():
    faster = row["reduction"] >= 0
    sign = "−" if row["reduction"] > 0 else "+" if row["reduction"] < 0 else ""
    ax.annotate(
        f"{sign}{abs(row['reduction']):.1f} s",
        (row[AFTER], row["y"]),
        xytext=(-8 if faster else 8, 0),
        textcoords="offset points",
        va="center",
        ha="right" if faster else "left",
        fontsize=8.5,
        color=INK_SOFT,
        bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
        zorder=4,
    )

# Axes
ax.set_yticks(table["y"])
ax.set_yticklabels(table[PAGE])
ax.set_xlabel("Page load time (seconds)", fontsize=10, color=INK)
ax.set_ylabel("")
ax.set_title("dumbbell-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=28)
ax.tick_params(axis="both", labelsize=8)
ax.set_xlim(0, x_max * 1.08)
ax.set_ylim(-0.7, len(table) - 0.3)

sns.despine(ax=ax, top=True, right=True)
ax.xaxis.grid(True, linewidth=0.6)
ax.yaxis.grid(False)

legend = ax.legend(
    fontsize=8,
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    ncol=2,
    frameon=True,
    framealpha=1.0,
    borderpad=0.6,
    columnspacing=3.0,
    handletextpad=0.8,
)
for text in legend.get_texts():
    text.set_color(INK)

# Save
fig.subplots_adjust(left=0.18, right=0.95, top=0.85, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
