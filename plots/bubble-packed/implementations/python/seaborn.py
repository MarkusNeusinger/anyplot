"""anyplot.ai
bubble-packed: Basic Packed Bubble Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
COMPANY = "Company"  # role: label
MARKET_CAP = "Market cap (billion USD)"  # role: value
SECTOR = "Sector"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("companies.csv")
# Fictional companies by sector, market cap in billions USD
sectors = {
    "Technology": [("Nuvorel", 180), ("Tessark", 160), ("Quarvix", 120), ("Kelvorn", 95), ("Axenby", 75)],
    "Finance": [("Crestolm", 85), ("Morvane", 70), ("Tildane", 55), ("Fenwold", 45)],
    "Healthcare": [("Sanorelle", 90), ("Vitarune", 65), ("Ostrell", 50), ("Orvim", 40)],
    "Retail": [("Bascarra", 140), ("Trovella", 60), ("Pindle", 45), ("Wimsel", 30)],
}
df = pd.DataFrame(
    [
        {COMPANY: name, MARKET_CAP: value, SECTOR: sector}
        for sector, companies in sectors.items()
        for name, value in companies
    ]
)

# Plot
df = df.sort_values(MARKET_CAP, ascending=False).reset_index(drop=True)
radius = np.sqrt(df[MARKET_CAP]) * 4  # area proportional to value

# Circle packing: greedy closest-to-center placement without overlap
placed_x, placed_y, placed_r = [], [], []

for r in radius:
    if not placed_x:
        placed_x.append(0.0)
        placed_y.append(0.0)
        placed_r.append(r)
        continue

    best_pos, best_dist = None, float("inf")
    px_arr = np.array(placed_x)
    py_arr = np.array(placed_y)
    pr_arr = np.array(placed_r)

    for i in range(len(placed_x)):
        for angle in np.linspace(0, 2 * np.pi, 72, endpoint=False):
            gap = placed_r[i] + r + 2
            tx = placed_x[i] + gap * np.cos(angle)
            ty = placed_y[i] + gap * np.sin(angle)

            dists = np.sqrt((px_arr - tx) ** 2 + (py_arr - ty) ** 2)
            if np.all(dists >= pr_arr + r + 1):
                cdist = np.sqrt(tx**2 + ty**2)
                if cdist < best_dist:
                    best_dist = cdist
                    best_pos = (tx, ty)

    bx, by = best_pos if best_pos else (0.0, 0.0)
    placed_x.append(bx)
    placed_y.append(by)
    placed_r.append(r)

# Recenter into positive coordinate space with padding
pad = 20
x_pos = pd.Series(placed_x) - (pd.Series(placed_x) - radius).min() + pad
y_pos = pd.Series(placed_y) - (pd.Series(placed_y) - radius).min() + pad
plot_w = (x_pos + radius).max() + pad
plot_h = (y_pos + radius).max() + pad
max_dim = max(plot_w, plot_h)

# Sector colors: Imprint palette in order of first appearance
sector_order = list(df[SECTOR].unique())
sector_colors = dict(zip(sector_order, IMPRINT_PALETTE, strict=False))

# Apply seaborn theme with adaptive chrome tokens
sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "axes.labelcolor": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Square canvas — packed bubble charts are symmetric, no preferred horizontal axis
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.patch.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.set_xlim(0, max_dim)
ax.set_ylim(0, max_dim)
ax.set_aspect("equal")

# Convert data-unit radii to scatter marker sizes (points²) for pixel-accurate circles
fig.canvas.draw()
px_per_unit = ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]
pts_per_unit = px_per_unit * 72 / fig.dpi
marker_size = (radius * 2 * pts_per_unit) ** 2
sector = pd.Categorical(df[SECTOR], categories=sector_order, ordered=True)

# Draw bubbles with seaborn scatterplot
sns.scatterplot(
    x=x_pos,
    y=y_pos,
    hue=pd.Series(sector, name=SECTOR),
    size=marker_size,
    sizes=(marker_size.min(), marker_size.max()),
    hue_order=sector_order,
    palette=sector_colors,
    edgecolor=INK,
    linewidth=0.5,
    legend=True,
    ax=ax,
)

# Accent the largest bubble per sector with a thicker edge ring to highlight the dominant story
top = df.groupby(SECTOR, sort=False)[MARKET_CAP].idxmax()
ring_width = 2.5
ring_size = (radius[top] * 2 * pts_per_unit - ring_width) ** 2  # ring sits fully inside its own circle
ax.scatter(x_pos[top], y_pos[top], s=ring_size, facecolor="none", edgecolor=INK, linewidth=ring_width, zorder=3)

# Labels inside bubbles: size tiers relative to the largest circle (canvas is 2400x2400 at dpi=400)
for i, row in df.iterrows():
    r = radius[i] / radius.max()
    fill_rgb = to_rgb(sector_colors[row[SECTOR]])
    luminance = 0.2126 * fill_rgb[0] ** 2.2 + 0.7152 * fill_rgb[1] ** 2.2 + 0.0722 * fill_rgb[2] ** 2.2
    label_color = "white" if luminance < 0.18 else "#1A1A17"  # white on the blue, dark ink on the lighter fills
    if r > 0.708:
        fs_name, fs_val, show_val = 10, 8, True
    elif r > 0.52:
        fs_name, fs_val, show_val = 7.5, 6.5, True
    elif r > 0.41:
        fs_name, fs_val, show_val = 7, 7, False
    else:
        fs_name, fs_val, show_val = 6.5, 7, False

    if show_val:
        y_off = radius[i] * 0.13
        ax.text(
            x_pos[i],
            y_pos[i] + y_off,
            row[COMPANY],
            ha="center",
            va="center",
            fontsize=fs_name,
            fontweight="bold",
            color=label_color,
        )
        ax.text(
            x_pos[i],
            y_pos[i] - y_off * 2,
            f"${row[MARKET_CAP]}B",
            ha="center",
            va="center",
            fontsize=fs_val,
            color=label_color,
            alpha=0.85,
        )
    else:
        ax.text(
            x_pos[i],
            y_pos[i],
            row[COMPANY],
            ha="center",
            va="center",
            fontsize=fs_name,
            fontweight="bold",
            color=label_color,
        )

ax.axis("off")

# Title
ax.set_title(
    "Market Capitalization of Fictional Companies\nbubble-packed · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    pad=14,
    color=INK,
    linespacing=1.4,
)

# Filter seaborn-managed legend to hue (sector) entries, then reposition with sns.move_legend
leg_auto = ax.get_legend()
all_handles = leg_auto.legend_handles
all_labels = [t.get_text() for t in leg_auto.get_texts()]
sector_handles = [h for h, lbl in zip(all_handles, all_labels, strict=False) if lbl in sector_order]
sector_labels = [lbl for lbl in all_labels if lbl in sector_order]
leg_auto.remove()
ax.legend(sector_handles, sector_labels)
sns.move_legend(
    ax, "lower center", bbox_to_anchor=(0.5, -0.06), ncol=4, title=SECTOR, title_fontsize=9, fontsize=8, framealpha=0.95
)
leg = ax.get_legend()
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_title().set_color(INK)
for text in leg.get_texts():
    text.set_color(INK_SOFT)

# Reserve vertical margins for title (top) and legend (bottom)
fig.subplots_adjust(top=0.88, bottom=0.10)

# bbox_inches must stay default (None) — see prompts/library/seaborn.md "Canvas"
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
