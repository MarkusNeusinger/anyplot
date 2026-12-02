""" anyplot.ai
line-win-probability: Win Probability Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-01
"""

import os

import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: home team takes position 1, away team position 3 (semantic pairing)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
HOME_COLOR = IMPRINT_PALETTE[0]
AWAY_COLOR = IMPRINT_PALETTE[2]

# Constants
QUARTERS = 4  # an American football game has four periods

# Columns: set these to your table's column names
PLAY = "Play Number"  # role: game_time
WIN_PROB = "Win Probability"  # role: win_probability
EVENT = "Scoring event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game: Eagles (home) vs Cowboys (away), win probability after every play
np.random.seed(42)
n_plays = 120
swings = {8: 0.12, 22: -0.10, 35: 0.15, 48: 0.08, 58: -0.18, 72: 0.14, 85: -0.06, 95: 0.12, 110: -0.05}
# Running score as home-away; the unlabelled swings are a 13-7 field goal (play 48) and a 20-17 field goal (play 85)
labelled = {8: "FG 3-0", 22: "TD 3-7", 35: "TD 10-7", 58: "TD 13-14", 72: "TD 20-14", 95: "TD 27-17"}
noise = np.random.normal(0, 0.012, n_plays + 1)
win_prob = np.full(n_plays + 1, 0.50)
prob = 0.50
for i in range(1, n_plays + 1):
    prob = np.clip(prob + swings.get(i, 0.0) + noise[i], 0.02, 0.98)
    win_prob[i] = prob
# Late-game convergence to an Eagles win
for i in range(105, n_plays + 1):
    t = (i - 105) / (n_plays - 105)
    win_prob[i] = win_prob[105] * (1 - t**2) + 1.0 * t**2
df = pd.DataFrame(
    {PLAY: np.arange(n_plays + 1), WIN_PROB: win_prob, EVENT: [labelled.get(i) for i in range(n_plays + 1)]}
)
df.attrs = {"home": "Eagles", "away": "Cowboys", "score": (27, 20)}

# Plot: reads only df and the constants above
home, away = df.attrs["home"], df.attrs["away"]
home_pts, away_pts = df.attrs["score"]
x = df[PLAY].to_numpy()
y = df[WIN_PROB].to_numpy()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Fill above/below 50% — balanced alphas so neither team's fill dominates visually
ax.fill_between(x, y, 0.5, where=(y >= 0.5), color=HOME_COLOR, alpha=0.30, interpolate=True)
ax.fill_between(x, y, 0.5, where=(y < 0.5), color=AWAY_COLOR, alpha=0.30, interpolate=True)

# Win probability line via LineCollection — each segment takes the leading team's color
points = np.array([x, y]).T.reshape(-1, 1, 2)
segments = np.concatenate([points[:-1], points[1:]], axis=1)
midpoints = (y[:-1] + y[1:]) / 2
seg_colors = [HOME_COLOR if m >= 0.5 else AWAY_COLOR for m in midpoints]
ax.add_collection(LineCollection(segments, colors=seg_colors, linewidths=2.5, zorder=3, capstyle="round"))

# 50% baseline
ax.axhline(y=0.5, color=INK_MUTED, linewidth=1.2, linestyle="--", alpha=0.6, zorder=2)

# Quarter dividers and labels, spread evenly over the game
edges = np.linspace(x.min(), x.max(), QUARTERS + 1)
for edge in edges[1:-1]:
    ax.axvline(x=edge, color=INK_MUTED, linewidth=0.8, linestyle=":", alpha=0.4)
for q in range(QUARTERS):
    ax.text(
        (edges[q] + edges[q + 1]) / 2,
        0.04,
        f"Q{q + 1}",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="center",
        fontsize=8,
        color=INK_MUTED,
        fontweight="medium",
    )

# Annotate key scoring events with a halo so labels stay legible over fills
for _, row in df[df[EVENT].notna()].iterrows():
    wp = row[WIN_PROB]
    leading_home = wp >= 0.5
    txt = ax.annotate(
        row[EVENT],
        xy=(row[PLAY], wp),
        xytext=(0, 17 if leading_home else -17),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        ha="center",
        va="center",
        color=INK,
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.8},
        zorder=4,
    )
    txt.set_path_effects([pe.withStroke(linewidth=2.5, foreground=PAGE_BG)])
    ax.plot(
        row[PLAY],
        wp,
        "o",
        color=HOME_COLOR if leading_home else AWAY_COLOR,
        markersize=5,
        zorder=5,
        markeredgecolor=PAGE_BG,
        markeredgewidth=0.8,
    )

# Axes: full 0–100% probability range
ax.set_xlim(x.min(), x.max())
ax.set_ylim(-0.02, 1.05)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1, decimals=0))

# Grid — subtle y-axis only
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Labels and scaled title
title = f"{home} {home_pts} – {away} {away_pts} · line-win-probability · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title)))
ax.set_xlabel(PLAY, fontsize=10, color=INK)
ax.set_ylabel(WIN_PROB, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Legend
handles = [
    mpatches.Patch(color=HOME_COLOR, alpha=0.5, label=home),
    mpatches.Patch(color=AWAY_COLOR, alpha=0.5, label=away),
]
leg = ax.legend(handles=handles, fontsize=8, loc="upper left", framealpha=0.9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.91, bottom=0.12)

# Save — no bbox_inches="tight" (would trim the canvas from 3200×1800)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
