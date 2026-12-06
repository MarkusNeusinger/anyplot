""" anyplot.ai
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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per party in the data's order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
INNER_RADIUS = 0.4  # the innermost arc as a share of the outermost one
SEAT_FILL = 0.8  # a seat's diameter as a share of the spacing between neighbouring seats
ROOM = 0.06  # room around the chamber, as a share of the outer radius

# Columns: set these to your table's column names
PARTY = "Party"  # role: party
SEATS = "Seats"  # role: seats

# Data: replace this block with your own table, for example df = pd.read_csv("chamber.csv")
# A fictional chamber: invented party names and seat counts, in the order the blocks are seated
df = pd.DataFrame(
    {
        PARTY: [
            "Lantern Circle",
            "Millstream Union",
            "Harbour Assembly",
            "Kiln Guild",
            "Orchard League",
            "Weaver Collective",
        ],
        SEATS: [74, 58, 41, 23, 12, 7],
    }
)

# Plot: reads only df and the constants above
chamber = df.dropna(subset=[PARTY, SEATS])
counts = np.rint(chamber[SEATS].to_numpy(dtype=float)).astype(int)
labels = [f"{name}: {count}" for name, count in zip(chamber[PARTY], counts, strict=True)]
total = int(counts.sum())
majority = total // 2 + 1

# Arcs: as many as keep the spacing along an arc equal to the spacing between arcs, and seats
# per arc in proportion to its radius, rounded by largest remainder
n_rows = max(1, round(0.5 + np.sqrt(0.25 + 2 * total * (1 - INNER_RADIUS) / (np.pi * (1 + INNER_RADIUS)))))
radii = np.linspace(INNER_RADIUS, 1.0, n_rows)
share = radii / radii.sum() * total
per_row = np.floor(share).astype(int)
per_row[np.argsort(per_row - share)[: total - per_row.sum()]] += 1

# Every seat's arc and angle, then all seats ordered from left to right, so that each party
# fills one contiguous block in the data's order
row = np.repeat(np.arange(n_rows), per_row)
step = np.arange(total) - np.repeat(np.cumsum(per_row) - per_row, per_row)
angle = np.where(per_row[row] > 1, np.pi * (1 - step / np.maximum(per_row[row] - 1, 1)), np.pi / 2)
order = np.lexsort((radii[row], -angle))
angle, radius = angle[order], radii[row][order]
seat_party = pd.Series(np.repeat(labels, counts), name=f"{PARTY}: {SEATS}")

# The chamber fills the height left between the title and the legend, at equal scale
fig = plt.figure(figsize=(8, 4.5), dpi=400)
fig_w, fig_h = fig.get_size_inches()
n_parties = len(labels)
legend_cols = min(int(np.ceil(n_parties / 2)), 4)
legend_h = 0.3 + 0.19 * min(int(np.ceil(n_parties / legend_cols)), 4)
plot_h = fig_h - legend_h - 0.5
scale = plot_h / (1 + 3 * ROOM)  # inches per outer radius; the room above holds the majority tick
plot_w = 2 * (1 + ROOM) * scale
ax = fig.add_axes(((fig_w - plot_w) / 2 / fig_w, legend_h / fig_h, plot_w / fig_w, plot_h / fig_h))

# A seat's size follows the tighter of the two spacings, along the arcs and between them
spacing = np.pi * radii.sum() / max(total, 1)
if n_rows > 1:
    spacing = min(spacing, (1 - INNER_RADIUS) / (n_rows - 1))
sns.scatterplot(
    x=radius * np.cos(angle),
    y=radius * np.sin(angle),
    hue=seat_party,
    hue_order=labels,
    palette=[IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_parties)],
    s=(SEAT_FILL * spacing * scale * 72) ** 2,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    ax=ax,
)

# Majority threshold: a radial line where the seat count reaches the majority, drawn in the
# hollow and past the outermost arc so that it stays clear of the seats
if majority < total:
    boundary = (angle[majority - 1] + angle[majority]) / 2
    clear = spacing * 0.75
    inner = (INNER_RADIUS * 0.65, INNER_RADIUS - clear)
    for start, end in (inner, (1 + clear, 1 + ROOM * 1.9)):
        ax.plot(
            [start * np.cos(boundary), end * np.cos(boundary)],
            [start * np.sin(boundary), end * np.sin(boundary)],
            color=INK_SOFT,
            linewidth=1.2,
            solid_capstyle="butt",
        )
    ax.annotate(
        f"Majority\n{majority} seats",
        xy=(inner[0] * np.cos(boundary), inner[0] * np.sin(boundary)),
        xytext=(0, -4),
        textcoords="offset points",
        ha="center",
        va="top",
        fontsize=9,
        color=INK_SOFT,
    )

# Style
ax.set_xlim(-1 - ROOM, 1 + ROOM)
ax.set_ylim(-ROOM, 1 + ROOM * 2)
ax.set_aspect("equal")
ax.set_axis_off()
sns.move_legend(
    ax,
    "upper center",
    bbox_to_anchor=(0.5, 0.0),
    ncol=legend_cols,
    frameon=False,
    fontsize=9,
    title_fontsize=9,
    columnspacing=1.8,
    handletextpad=0.2,
    markerscale=0.75,
)
fig.suptitle("parliament-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="bold", color=INK, y=0.97)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
