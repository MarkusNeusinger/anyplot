"""anyplot.ai
nyquist-basic: Nyquist Plot for Control Systems
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import signal


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — categorical positions
BRAND = "#009E73"  # position 1 — positive-frequency branch
IMPRINT_PURPLE = "#C475FD"  # position 2 — negative-frequency (mirror) branch
CRIT_RED = "#AE3030"  # semantic anchor — critical stability threshold

# Seaborn theme — ticks style with theme-adaptive chrome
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
        "grid.linewidth": 0.8,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
CRITICAL_POINT = (-1.0, 0.0)  # the Nyquist stability criterion's critical point
FREQ_MARKS = [0.1, 0.5, 1.0]  # decade frequencies annotated on the curve (rad/s)

# Columns: set these to your table's column names
FREQUENCY = "Frequency (rad/s)"  # role: frequency
REAL = "Real"  # role: real
IMAGINARY = "Imaginary"  # role: imaginary

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Open-loop transfer function G(s) = 10 / ((s+1)(0.5s+1)(0.2s+1)), evaluated along s = jω
den = np.polymul(np.polymul([1.0, 1.0], [0.5, 1.0]), [0.2, 1.0])
omega = np.logspace(-2, 2, 800)
_, H = signal.freqresp(signal.TransferFunction([10.0], den), omega)
df = pd.DataFrame({FREQUENCY: omega, REAL: H.real, IMAGINARY: H.imag})

# Plot: reads only df and the constants above
# Both branches in one tidy table: the mirror (ω < 0) is the conjugate of the positive branch
POS, NEG = "G(jω), ω ≥ 0", "G(jω), ω < 0"
mirror = df.assign(Branch=NEG)
mirror[IMAGINARY] = -mirror[IMAGINARY]
branches = pd.concat([df.assign(Branch=POS), mirror], ignore_index=True)
real_part = df[REAL].to_numpy()
imag_part = df[IMAGINARY].to_numpy()

# Canvas — square 2400×2400 for equal-aspect Nyquist plot
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)

# Both branches via seaborn lineplot with hue + dashes
sns.lineplot(
    data=branches,
    x=REAL,
    y=IMAGINARY,
    hue="Branch",
    palette=[BRAND, IMPRINT_PURPLE],
    linewidth=2.5,
    sort=False,
    estimator=None,
    style="Branch",
    dashes={POS: "", NEG: (5, 3)},
    ax=ax,
    legend=True,
)

# De-emphasize the mirror (negative-frequency) branch
for line in ax.get_lines():
    if line.get_linestyle() != "-":
        line.set_alpha(0.55)

# Unit circle for reference
theta = np.linspace(0, 2 * np.pi, 200)
ax.plot(np.cos(theta), np.sin(theta), color=INK_SOFT, linewidth=1.0, linestyle=":", alpha=0.7, zorder=1)

# Axis reference lines
ax.axhline(y=0, color=INK_SOFT, linewidth=0.7, zorder=0, alpha=0.4)
ax.axvline(x=0, color=INK_SOFT, linewidth=0.7, zorder=0, alpha=0.4)

# Critical point (−1, 0) — semantic red anchor marks instability threshold
ax.plot(*CRITICAL_POINT, marker="x", color=CRIT_RED, markersize=16, markeredgewidth=3, zorder=5)
ax.annotate(
    "Critical point\n(−1, 0)",
    xy=CRITICAL_POINT,
    xytext=(30, 30),
    textcoords="offset points",
    fontsize=8,
    color=CRIT_RED,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": CRIT_RED, "lw": 1.5},
)

# Direction arrows along positive-frequency branch
arrow_step = max(1, len(df) // 100)
arrow_indices = [int(len(df) * share) for share in (0.1, 0.3125, 0.5625)]
for idx in arrow_indices:
    ax.annotate(
        "",
        xy=(real_part[idx + arrow_step], imag_part[idx + arrow_step]),
        xytext=(real_part[idx], imag_part[idx]),
        arrowprops={"arrowstyle": "->", "color": BRAND, "lw": 2.2},
    )

# Frequency annotations: decade frequencies plus the two crossovers read from df
gain_idx = int(np.argmin(np.abs(np.hypot(real_part, imag_part) - 1.0)))  # |G| = 1
phase_idx = int(np.argmin(np.where(real_part < -0.5, np.abs(imag_part), np.inf)))  # Im G = 0 on the negative real axis
freq_indices = [int(np.argmin(np.abs(df[FREQUENCY] - f))) for f in FREQ_MARKS] + [gain_idx, phase_idx]
mark_names = [f"ω={f}" for f in FREQ_MARKS]
mark_names += [f"ω={df[FREQUENCY][gain_idx]:.2f}\ngain crossover", f"ω={df[FREQUENCY][phase_idx]:.2f}\nphase crossover"]
freq_df = df.iloc[freq_indices].assign(Label=mark_names).reset_index(drop=True)

sns.scatterplot(
    data=freq_df,
    x=REAL,
    y=IMAGINARY,
    color=BRAND,
    s=110,
    zorder=4,
    ax=ax,
    legend=False,
    edgecolor=PAGE_BG,
    linewidth=1.5,
)

# Text offsets (data units) chosen to keep every label inside the axes and clear of the crowded origin
offsets = [(-1.9, 0.4), (1.4, 0.0), (1.4, -0.9), (4.5, -2.1), (6.0, 1.8)]
for (_, row), (ox, oy) in zip(freq_df.iterrows(), offsets, strict=True):
    x, y = row[REAL], row[IMAGINARY]
    ax.annotate(
        row["Label"],
        xy=(x, y),
        xytext=(x + ox, y + oy),
        fontsize=8,
        color=INK_SOFT,
        ha="center",
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 0.9},
    )

# Style
title = "nyquist-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel("Real Part  Re[G(jω)]", fontsize=10, color=INK)
ax.set_ylabel("Imaginary Part  Im[G(jω)]", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_aspect("equal")
sns.despine(ax=ax)

# Grid — subtle both-axis for complex-plane orientation
ax.grid(True, alpha=0.12, linewidth=0.8, color=INK)

# Legend
handles, labels = ax.get_legend_handles_labels()
if handles:
    ax.legend(handles, labels, loc="upper right", framealpha=0.9, edgecolor=INK_SOFT, fontsize=8, facecolor=ELEVATED_BG)

plt.tight_layout()

# Save — no bbox_inches to preserve exact 2400×2400 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
