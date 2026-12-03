"""anyplot.ai
parliament-basic: Parliament Seat Chart
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Seaborn theme with chrome tokens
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

# Constants
N_ROWS = 8  # concentric arcs of the chamber
INNER_RADIUS = 0.4
OUTER_RADIUS = 1.0

# Columns: set these to your table's column names
PARTY = "Party"  # role: party
SEATS = "Seats"  # role: seats
COLOR = "Color"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("chamber.csv")
df = pd.DataFrame(
    {
        PARTY: ["Harbor Alliance", "Cedar Circle", "Willow Guild", "Granite Assembly", "Lantern League"],
        SEATS: [90, 54, 32, 20, 12],
        COLOR: ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030"],
    }
)

# Plot: reads only df and the constants above
total_seats = int(df[SEATS].sum())
majority = total_seats // 2 + 1

# Seats per arc proportional to its radius, so neighbouring seats sit evenly apart
radii = np.linspace(INNER_RADIUS, OUTER_RADIUS, N_ROWS)
seats_per_row = np.round(total_seats * radii / radii.sum()).astype(int)
seats_per_row[-1] += total_seats - seats_per_row.sum()

angles = np.concatenate([np.linspace(np.pi, 0, n) for n in seats_per_row])
seat_radius = np.repeat(radii, seats_per_row)
# Sorting by angle makes each party one contiguous wedge from left to right
order = np.argsort(-angles, kind="stable")
angles, seat_radius = angles[order], seat_radius[order]

# Legend entries carry the seat counts; seats are assigned to parties in data order
labels = df[PARTY] + " (" + df[SEATS].astype(str) + ")"
seats = pd.DataFrame(
    {
        "x": seat_radius * np.cos(angles),
        "y": seat_radius * np.sin(angles),
        PARTY: np.repeat(labels.to_numpy(), df[SEATS].to_numpy(dtype=int)),
    }
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
sns.scatterplot(
    data=seats,
    x="x",
    y="y",
    hue=PARTY,
    hue_order=list(labels),
    palette=IMPRINT_PALETTE[: len(labels)],
    s=170,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
)

# Majority threshold: a ray between the last seat of the majority and the next one, outside the outer arc
cut = (angles[majority - 1] + angles[majority]) / 2
ray = np.array([OUTER_RADIUS + 0.07, OUTER_RADIUS + 0.17])
ax.plot(ray * np.cos(cut), ray * np.sin(cut), color=INK_SOFT, linestyle="--", linewidth=1.5)
ax.text(
    ray[1] * np.cos(cut),
    ray[1] * np.sin(cut) + 0.03,
    f"Majority: {majority} seats",
    ha="center",
    va="bottom",
    fontsize=10,
    color=INK_SOFT,
)

# Style
ax.set_title("parliament-basic · python · seaborn · anyplot.ai", fontsize=14, fontweight="bold", color=INK)
ax.set_xlim(-1.15, 1.15)
ax.set_ylim(-0.32, 1.35)
ax.set_aspect("equal")
ax.axis("off")
sns.move_legend(
    ax,
    "lower center",
    bbox_to_anchor=(0.5, 0.0),
    ncol=len(labels),
    title=None,
    fontsize=8,
    frameon=True,
    markerscale=0.7,
    handletextpad=0.1,
    columnspacing=0.8,
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
