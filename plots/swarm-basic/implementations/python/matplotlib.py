""" anyplot.ai
swarm-basic: Basic Swarm Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per department in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Performance Score (0-100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
groups = {"Engineering": (78, 12, 50), "Sales": (72, 15, 45), "Marketing": (82, 10, 40), "Support": (68, 14, 55)}
df = pd.DataFrame(
    {
        DEPARTMENT: [name for name, (_, _, n) in groups.items() for _ in range(n)],
        SCORE: np.concatenate([np.clip(np.random.normal(mu, sd, n), 0, 100) for mu, sd, n in groups.values()]),
    }
)

# Plot: reads only df and the constants above
departments = list(df[DEPARTMENT].unique())
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.set_xlabel(DEPARTMENT, fontsize=10, color=INK)
ax.set_ylabel(SCORE, fontsize=10, color=INK)
ax.set_title("swarm-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xticks(range(len(departments)))
ax.set_xticklabels(departments, fontsize=8)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
score_min, score_max = df[SCORE].min(), df[SCORE].max()
ax.set_yticks(np.arange(0, 101, 10))
ax.set_ylim(score_min - 0.07 * (score_max - score_min), score_max + 0.2 * (score_max - score_min))
ax.set_xlim(-0.6, len(departments) - 0.4)

ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

# Finalize the layout before computing swarm offsets, so the axes box is the real one
plt.tight_layout()
fig.canvas.draw()

# Pixel-per-data-unit scale factors from the actual transData transform.
# Category slots (x) and scores (y) live on very different scales, so
# collision testing compares real on-screen distances.
origin_px = ax.transData.transform((0, 0))
x_unit_px = ax.transData.transform((1, 0))[0] - origin_px[0]
y_unit_px = ax.transData.transform((0, 1))[1] - origin_px[1]

MARKER_SIZE = 90  # scatter `s` (points^2 area) for individual swarm points
MEAN_SIZE = 200
marker_diameter_px = 2 * np.sqrt(MARKER_SIZE / np.pi) * (fig.dpi / 72)
min_gap_px = marker_diameter_px * 1.05
max_offset = 0.45

# Candidate x-offsets, nearest-to-center first: 0, then +/-step at
# increasing radius up to max_offset.
steps = np.linspace(max_offset / 50, max_offset, 50)
candidate_offsets = np.concatenate([[0.0], np.column_stack([steps, -steps]).ravel()])

for i, dept in enumerate(departments):
    vals = df.loc[df[DEPARTMENT] == dept, SCORE].to_numpy()
    sorted_idx = np.argsort(vals)
    offsets = np.zeros(len(vals))
    placed_offsets = np.array([])
    placed_vals = np.array([])

    for idx in sorted_idx:
        val = vals[idx]
        best_offset, best_dist = 0.0, -np.inf

        for test_x in candidate_offsets:
            if placed_offsets.size:
                dist = np.hypot((test_x - placed_offsets) * x_unit_px, (val - placed_vals) * y_unit_px).min()
            else:
                dist = np.inf

            if dist > best_dist:
                best_offset, best_dist = test_x, dist
            if dist >= min_gap_px:
                break

        offsets[idx] = best_offset
        placed_offsets = np.append(placed_offsets, best_offset)
        placed_vals = np.append(placed_vals, val)

    ax.scatter(
        i + offsets,
        vals,
        s=MARKER_SIZE,
        alpha=0.75,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        edgecolors=PAGE_BG,
        linewidth=0.5,
        label=dept,
    )

    mean_val = np.mean(vals)
    ax.scatter(
        i,
        mean_val,
        s=MEAN_SIZE,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        marker="D",
        edgecolors=INK_SOFT,
        linewidth=2,
        zorder=5,
    )

# Invisible mean-marker entry for legend (smaller than the on-plot marker so it doesn't crowd the legend rows)
ax.scatter([], [], s=100, color=INK_SOFT, marker="D", edgecolors=INK_SOFT, linewidth=1, label="Mean")

leg = ax.legend(title=DEPARTMENT, fontsize=8, title_fontsize=8, loc="upper center", ncol=5, framealpha=0.9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp([*leg.get_texts(), leg.get_title()], color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
