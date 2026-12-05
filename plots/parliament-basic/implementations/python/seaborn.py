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

# Columns: set these to your table's column names
PARTY = "Party"  # role: party
SEATS = "Seats"  # role: seats

# Data: replace this block with your own table, for example df = pd.read_csv("chamber.csv")
df = pd.DataFrame(
    {PARTY: ["Alder Union", "Birch Assembly", "Cedar Front", "Delta Circle", "Elm Guild"], SEATS: [90, 54, 32, 20, 12]}
)

# Plot
seat_counts = df[SEATS].round().astype(int)
total_seats = int(seat_counts.sum())
majority = total_seats // 2 + 1

# Seat layout: concentric arcs, each holding a share of the seats that grows with its radius
n_rows = 5
row_weights = np.arange(1, n_rows + 1)
seats_per_row = (total_seats * row_weights // row_weights.sum()).astype(int)
seats_per_row[-1] += total_seats - seats_per_row.sum()
radii = 0.4 + 0.15 * np.arange(n_rows)

angles = np.concatenate([np.linspace(np.pi, 0, n) for n in seats_per_row])
rho = np.repeat(radii, seats_per_row)
layout = pd.DataFrame({"x": rho * np.cos(angles), "y": rho * np.sin(angles)})

# Seats are filled left to right, so each party is one contiguous block
layout = layout.sort_values(["x", "y"], ascending=[True, False]).reset_index(drop=True)
legend_labels = df[PARTY] + " (" + seat_counts.astype(str) + ")"
layout[PARTY] = np.repeat(legend_labels.to_numpy(), seat_counts.to_numpy())

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Majority line: between the last seat of the majority and the next one
x_split = layout["x"].iloc[majority - 1 : majority + 1].mean()
ax.plot(
    [x_split, x_split], [radii[-1] + 0.06, radii[-1] + 0.14], color=INK_SOFT, linestyle="--", linewidth=1.2, zorder=1
)
ax.text(x_split, radii[-1] + 0.16, f"Majority: {majority} seats", fontsize=8, color=INK_SOFT, ha="center", va="bottom")

sns.scatterplot(
    data=layout,
    x="x",
    y="y",
    hue=PARTY,
    hue_order=legend_labels,
    palette=IMPRINT_PALETTE[: len(df)],
    s=60,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    ax=ax,
    zorder=2,
)

ax.set_xlim(-1.1, 1.1)
ax.set_ylim(-0.05, 1.3)
ax.set_aspect("equal")
ax.axis("off")

sns.move_legend(
    ax,
    "upper left",
    bbox_to_anchor=(0.0, 1.0),
    title=f"{PARTY} (seats)",
    title_fontsize=8,
    fontsize=7,
    labelspacing=0.3,
    markerscale=0.7,
)

ax.set_title("parliament-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
