"""anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
"""

import os

import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens — Imprint palette, see prompts/default-style-guide.md
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp, marks stops (colored points on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
IN_PHASE = "In-Phase (I)"  # role: i
QUADRATURE = "Quadrature (Q)"  # role: q
IDEAL_I = "Ideal in-phase (I)"  # role: ideal_i
IDEAL_Q = "Ideal quadrature (Q)"  # role: ideal_q

# Data: replace this block with your own table, for example df = pd.read_csv("symbols.csv")
rng = np.random.default_rng(42)
levels = np.array([-3, -1, 1, 3])
grid_i, grid_q = np.meshgrid(levels, levels)
grid_i = grid_i.ravel()
grid_q = grid_q.ravel()
sent = rng.integers(0, len(grid_i), 1200)
noise_std = np.sqrt(np.mean(grid_i**2 + grid_q**2) / 10 ** (20 / 10))  # 20 dB SNR
df = pd.DataFrame(
    {
        IN_PHASE: grid_i[sent] + rng.normal(0, noise_std, len(sent)),
        QUADRATURE: grid_q[sent] + rng.normal(0, noise_std, len(sent)),
        IDEAL_I: grid_i[sent],
        IDEAL_Q: grid_q[sent],
    }
)

# Plot: reads only df and the constants above
error = np.hypot(df[IN_PHASE] - df[IDEAL_I], df[QUADRATURE] - df[IDEAL_Q])
signal_power = np.mean(df[IDEAL_I] ** 2 + df[IDEAL_Q] ** 2)
evm = np.sqrt(np.mean(error**2) / signal_power) * 100
snr_db = 10 * np.log10(signal_power / np.mean(error**2))

ideal = df[[IDEAL_I, IDEAL_Q]].drop_duplicates()
ideal_levels = np.sort(ideal[IDEAL_I].unique())
boundaries = (ideal_levels[:-1] + ideal_levels[1:]) / 2  # midway between neighboring ideal points
lim = np.ceil(np.abs(ideal[[IDEAL_I, IDEAL_Q]].to_numpy()).max()) + 2
edges = np.concatenate([[-lim], boundaries, [lim]])

# Square canvas for symmetric I/Q geometry (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Decision regions — subtle alternating shading, theme-adaptive
for row in range(len(edges) - 1):
    for col in range(len(edges) - 1):
        if (row + col) % 2 == 0:
            ax.fill_between([edges[col], edges[col + 1]], edges[row], edges[row + 1], color=INK, alpha=0.05, zorder=0)

# Decision boundaries — theme-adaptive dashed lines
for boundary in boundaries:
    ax.axhline(boundary, color=INK_SOFT, linestyle="--", linewidth=0.9, alpha=0.4, zorder=1)
    ax.axvline(boundary, color=INK_SOFT, linestyle="--", linewidth=0.9, alpha=0.4, zorder=1)

# Received symbols — Imprint sequential ramp for error magnitude
norm = mcolors.PowerNorm(gamma=0.7, vmin=error.min(), vmax=error.max())
scatter = ax.scatter(
    df[IN_PHASE], df[QUADRATURE], c=error, cmap=imprint_seq, norm=norm, s=32, alpha=0.45, edgecolors="none", zorder=2
)

# Colorbar — theme-adaptive labels and frame
cbar = fig.colorbar(scatter, ax=ax, shrink=0.68, pad=0.02, aspect=28)
cbar.set_label("Error Magnitude", fontsize=8, labelpad=8, color=INK_SOFT)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.8)

# Ideal constellation points — Imprint matte red (semantic anchor for reference/target)
ax.scatter(
    ideal[IDEAL_I],
    ideal[IDEAL_Q],
    s=350,
    marker="X",
    color=IMPRINT_PALETTE[4],
    edgecolors=PAGE_BG,
    linewidth=1.5,
    zorder=4,
    label="Ideal symbols",
    path_effects=[pe.withStroke(linewidth=3, foreground=PAGE_BG)],
)

# Style
title = "scatter-constellation-diagram · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

ax.set_xlabel(IN_PHASE, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(QUADRATURE, fontsize=10, color=INK, labelpad=8)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=12)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
ax.set_aspect("equal")

for spine in ax.spines.values():
    spine.set_edgecolor(INK_SOFT)
    spine.set_linewidth(0.6)

leg = ax.legend(fontsize=8, loc="upper left", framealpha=0.9, markerscale=0.6, borderpad=0.7)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# EVM annotation — theme-adaptive
ax.text(
    0.97,
    0.03,
    f"EVM = {evm:.1f}%",
    transform=ax.transAxes,
    fontsize=10,
    fontweight="bold",
    ha="right",
    va="bottom",
    color=INK,
    bbox={
        "boxstyle": "round,pad=0.4",
        "facecolor": ELEVATED_BG,
        "edgecolor": INK_SOFT,
        "linewidth": 1.2,
        "alpha": 0.95,
    },
)

# SNR / symbols info — theme-adaptive secondary text
ax.text(
    0.97,
    0.975,
    f"SNR = {snr_db:.0f} dB  |  {len(df)} symbols",
    transform=ax.transAxes,
    fontsize=8,
    ha="right",
    va="top",
    color=INK_MUTED,
    fontstyle="italic",
)

plt.tight_layout()

# Save — do NOT add bbox_inches='tight' (would trim canvas from 2400×2400 target)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
