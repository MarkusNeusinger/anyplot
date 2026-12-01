"""anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — branches follow canonical order, first always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"  # semantic anchor: stability-boundary warning markers

# Columns: set these to your table's column names
REAL = "Real Axis (σ)"  # role: real
IMAG = "Imaginary Axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch

# Data: replace this block with your own locus table, for example df = pd.read_csv("locus.csv")
# Example: G(s) = (s+2) / [s(s+1)(s+3)(s+5)], a DC servo position control loop
num_coeffs = np.array([1.0, 2.0])  # (s+2)
den_coeffs = np.array([1.0, 9.0, 23.0, 15.0, 0.0])  # s(s+1)(s+3)(s+5)
n_branches = len(den_coeffs) - 1
gains = np.concatenate(
    [
        np.linspace(0, 1, 200),
        np.linspace(1, 10, 300),
        np.linspace(10, 50, 300),
        np.linspace(50, 200, 300),
        np.linspace(200, 1000, 400),
    ]
)
num_padded = np.concatenate([np.zeros(len(den_coeffs) - len(num_coeffs)), num_coeffs])
locus = np.array([np.sort_complex(np.roots(den_coeffs + k * num_padded)) for k in gains])
for i in range(1, len(gains)):  # greedy nearest-neighbour tracking keeps each branch continuous
    free = list(range(n_branches))
    order = []
    for prev_root in locus[i - 1]:
        best = min(free, key=lambda j: abs(locus[i, j] - prev_root))
        order.append(best)
        free.remove(best)
    locus[i] = locus[i, order]
df = pd.DataFrame(
    {
        REAL: locus.real.T.ravel(),
        IMAG: locus.imag.T.ravel(),
        GAIN: np.tile(gains, n_branches),
        BRANCH: np.repeat([f"Branch {b + 1}" for b in range(n_branches)], len(gains)),
    }
)

# Plot: reads only df and the constants above
branches = [rows.reset_index(drop=True) for _, rows in df.groupby(BRANCH, sort=False)]
poles = np.array([rows.loc[rows[GAIN].idxmin(), REAL] for rows in branches])  # K = 0 starts at the open-loop poles
reach = abs(np.nanmin(poles)) * 1.4  # half-width of the left plane framing the locus

# Open-loop zeros: a branch that ends inside the span of the poles has run into a finite zero
ends = np.array(
    [complex(rows[REAL].iloc[rows[GAIN].argmax()], rows[IMAG].iloc[rows[GAIN].argmax()]) for rows in branches]
)
zeros = ends[np.abs(ends) < abs(np.nanmin(poles))]

# Imaginary-axis crossings (stability boundary): sign changes of the real part along each branch
crossings = []
for rows in branches:
    re, im = rows[REAL].to_numpy(), rows[IMAG].to_numpy()
    for i in np.flatnonzero(re[:-1] * re[1:] < 0):
        t = abs(re[i]) / (abs(re[i]) + abs(re[i + 1]))
        crossings.append(im[i] + t * (im[i + 1] - im[i]))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Path-effect stroke uses PAGE_BG so it works in both light and dark
stroke = pe.withStroke(linewidth=2, foreground=PAGE_BG)

# Constant damping-ratio rays (ζ = 0.2, 0.4, 0.6, 0.8) in the left half-plane
for zeta in [0.2, 0.4, 0.6, 0.8]:
    angle = np.arccos(zeta)
    r = np.linspace(0, reach, 100)
    ax.plot(-r * np.cos(angle), r * np.sin(angle), "--", color=INK_MUTED, linewidth=0.5, alpha=0.45)
    ax.plot(-r * np.cos(angle), -r * np.sin(angle), "--", color=INK_MUTED, linewidth=0.5, alpha=0.45)
    lr = reach * (0.43 if zeta >= 0.8 else 0.54)
    ax.text(
        -lr * np.cos(angle) - 0.1,
        lr * np.sin(angle) + 0.18,
        f"ζ={zeta}",
        fontsize=8,
        color=INK_MUTED,
        alpha=0.9,
        ha="right",
        path_effects=[stroke],
    )

# Constant natural-frequency arcs (ωn = 1, 2, …), left half-plane only
theta = np.linspace(np.pi / 2, 3 * np.pi / 2, 200)
for wn in range(1, int(abs(np.nanmin(poles))) + 2):
    ax.plot(wn * np.cos(theta), wn * np.sin(theta), "--", color=INK_MUTED, linewidth=0.5, alpha=0.45)

# Locus branches, Imprint canonical order
for i, rows in enumerate(branches):
    ax.plot(rows[REAL], rows[IMAG], color=IMPRINT_PALETTE[i], linewidth=2.0, alpha=0.9, zorder=3)

# Directional arrows (increasing gain)
for i, rows in enumerate(branches):
    idx = len(rows) // 3
    p1 = (rows.loc[idx, REAL], rows.loc[idx, IMAG])
    p2 = (rows.loc[idx + 5, REAL], rows.loc[idx + 5, IMAG])
    if np.hypot(p2[0] - p1[0], p2[1] - p1[1]) > 0.005:
        ax.add_patch(
            mpatches.FancyArrowPatch(
                p1,
                p2,
                arrowstyle="-|>",
                color=IMPRINT_PALETTE[i],
                linewidth=1.5,
                mutation_scale=12,
                zorder=4,
                path_effects=[pe.withStroke(linewidth=3, foreground=PAGE_BG, alpha=0.5)],
            )
        )

# Open-loop poles (×) and zeros (○) — INK colour so they flip with theme
ax.scatter(poles, np.zeros_like(poles), marker="x", s=120, color=INK, linewidths=2.0, zorder=5, label="Open-loop poles")
ax.scatter(
    zeros.real,
    np.zeros_like(zeros.real),
    marker="o",
    s=100,
    facecolors="none",
    edgecolors=INK,
    linewidths=2.0,
    zorder=5,
    label="Open-loop zeros",
)

# Imaginary-axis crossings: amber diamonds (semantic: stability-boundary warning)
for im in crossings:
    ax.scatter(0, im, marker="D", s=80, color=AMBER, edgecolors=INK_SOFT, linewidths=0.8, zorder=6)
    ax.annotate(
        f"jω≈{im:+.1f}",
        xy=(0, im),
        xytext=(10, 5),
        textcoords="offset points",
        fontsize=8,
        color=AMBER,
        fontweight="bold",
        path_effects=[stroke],
        zorder=7,
    )

# Real-axis locus: left of an odd count of real poles and zeros
real_pts = np.sort(np.concatenate([poles, zeros.real]))
for k in range(len(real_pts)):
    if (len(real_pts) - k) % 2 == 1:
        left = real_pts[k - 1] if k > 0 else -reach
        ax.plot([left, real_pts[k]], [0, 0], color=IMPRINT_PALETTE[0], linewidth=3.5, alpha=0.22, zorder=2)

# Origin cross-hair
ax.axhline(y=0, color=INK_SOFT, linewidth=0.6, zorder=1)
ax.axvline(x=0, color=INK_SOFT, linewidth=0.6, zorder=1)

# Style
title = "root-locus-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.set_xlabel(REAL, fontsize=10, color=INK)
ax.set_ylabel(IMAG, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax.set_aspect("equal")
ax.set_xlim(-reach, reach * 0.36)
ax.set_ylim(-reach * 5 / 7, reach * 5 / 7)

leg = ax.legend(fontsize=8, loc="upper left", framealpha=0.9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.12, right=0.96, top=0.93, bottom=0.09)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
