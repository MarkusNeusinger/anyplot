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

# Columns: set these to your table's column names
PARTY = "Party"  # role: party
SEATS = "Seats"  # role: seats

# Data: a fictional chamber with made-up parties and seat counts
df = pd.DataFrame(
    {
        PARTY: ["Harbor Alliance", "Cedar Assembly", "Lantern Union", "Quarry Bloc", "Meadow League"],
        SEATS: [90, 54, 32, 20, 12],
    }
)

# Plot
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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Seat layout: concentric semicircular arcs, seats shared out in proportion to the arc length
seat_counts = df[SEATS].round().astype(int)
total_seats = int(seat_counts.sum())
n_rows = 5
row_weights = np.arange(1, n_rows + 1)
seats_per_row = (total_seats * row_weights // row_weights.sum()).astype(int)
seats_per_row[-1] += total_seats - seats_per_row.sum()

radii, angles = [], []
for row, n_row_seats in enumerate(seats_per_row):
    radii += [0.4 + row * 0.15] * n_row_seats
    angles += list(np.linspace(np.pi, 0, n_row_seats))
seats = pd.DataFrame({"radius": radii, "angle": angles}).sort_values(["angle", "radius"], ascending=[False, True])
seats = seats.reset_index(drop=True)
seats["x"] = seats["radius"] * np.cos(seats["angle"])
seats["y"] = seats["radius"] * np.sin(seats["angle"])

# Each party fills one contiguous block of seats, left to right, in the data order
party_labels = (df[PARTY] + ": " + seat_counts.astype(str)).tolist()
seats[PARTY] = np.repeat(party_labels, seat_counts.to_numpy())

sns.scatterplot(
    data=seats,
    x="x",
    y="y",
    hue=PARTY,
    hue_order=party_labels,
    palette=IMPRINT_PALETTE[: len(party_labels)],
    s=75,
    edgecolor=PAGE_BG,
    linewidth=0.6,
    ax=ax,
)

# Majority threshold: a radial line outside the arcs, between the seat that reaches the majority and the next
majority = total_seats // 2 + 1
cut_angle = seats["angle"].iloc[majority - 1 : majority + 1].mean()
r_in, r_out, r_label = seats["radius"].max() + 0.08, seats["radius"].max() + 0.2, seats["radius"].max() + 0.26
ax.plot(
    [r_in * np.cos(cut_angle), r_out * np.cos(cut_angle)],
    [r_in * np.sin(cut_angle), r_out * np.sin(cut_angle)],
    color=INK_SOFT,
    linestyle="--",
    linewidth=1.5,
)
ax.text(
    r_label * np.cos(cut_angle),
    r_label * np.sin(cut_angle),
    f"Majority: {majority} seats",
    fontsize=9,
    color=INK_SOFT,
    ha="center",
    va="bottom",
)

sns.move_legend(
    ax,
    "upper left",
    title=PARTY + ": seats",
    fontsize=9,
    title_fontsize=10,
    frameon=True,
    markerscale=1.2,
    labelcolor=INK,
)
ax.set_xlim(-1.15, 1.15)
ax.set_ylim(-0.08, 1.45)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("parliament-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
