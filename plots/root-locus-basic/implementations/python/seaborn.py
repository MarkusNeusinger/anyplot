""" anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
STABILITY_RED = IMPRINT_PALETTE[4]  # matte red — stability boundary semantic role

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

# Constants
DAMPING_RATIOS = [0.3, 0.5, 0.7, 0.9]  # constant-damping rays of the s-plane grid
NATURAL_FREQS = [2, 4]  # constant-natural-frequency circles of the s-plane grid
REAL_TOL = 1e-9  # a root with |imaginary part| below this lies on the real axis

# Columns: set these to your table's column names
REAL = "Real axis (σ)"  # role: real
IMAGINARY = "Imaginary axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch
LINE = "Reference line"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("locus.csv")
# Closed-loop poles of G(s) = 1 / [s(s+1)(s+3)] for K = 0..200, tracked branch by branch
open_loop_poles = np.array([0.0, -1.0, -3.0])
den_coeffs = np.poly(open_loop_poles)
gains = np.concatenate(
    [
        np.linspace(0, 0.5, 200),
        np.linspace(0.5, 4.0, 400),
        np.linspace(4.0, 12.0, 400),
        np.linspace(12.0, 50.0, 300),
        np.linspace(50.0, 200.0, 200),
    ]
)
prev_roots = np.sort(open_loop_poles).astype(complex)
rows = []
for k in gains:
    char_poly = den_coeffs.copy()
    char_poly[-1] += k
    roots = np.roots(char_poly)
    matched = np.empty_like(roots)
    available = list(range(len(roots)))
    for i, previous in enumerate(prev_roots):
        best = np.argmin(np.abs(roots[available] - previous))
        matched[i] = roots[available.pop(best)]
    prev_roots = matched
    rows += [(root.real, root.imag, k, f"Locus branch {b + 1}") for b, root in enumerate(matched)]
df = pd.DataFrame(rows, columns=[REAL, IMAGINARY, GAIN, BRANCH])

# Plot: reads only df and the constants above
branches = df[BRANCH].unique()
branch_palette = IMPRINT_PALETTE[: len(branches)]
start = df[df[GAIN] == df[GAIN].min()]  # open-loop poles: where the locus begins
real_poles = np.sort(start.loc[start[IMAGINARY].abs() < REAL_TOL, REAL].to_numpy())[::-1]

# Axis window: square, origin and imaginary axis in view, derived from the locus
x_lo = np.floor(df[REAL].min())
x_hi = -x_lo / 2
half_span = (x_hi - x_lo) / 2

# Imaginary-axis crossings: interpolate where a branch's real part changes sign
crossings = []
for _, branch in df.groupby(BRANCH, sort=False):
    re, im, gain = (branch[c].to_numpy() for c in (REAL, IMAGINARY, GAIN))
    flip = np.flatnonzero((re[:-1] * re[1:] < 0) & (np.abs(im[:-1]) > REAL_TOL))
    for i in flip:
        t = re[i] / (re[i] - re[i + 1])
        crossings.append(
            {REAL: 0.0, IMAGINARY: im[i] + t * (im[i + 1] - im[i]), GAIN: gain[i] + t * (gain[i + 1] - gain[i])}
        )
crossings = pd.DataFrame(crossings, columns=[REAL, IMAGINARY, GAIN])
crossings = crossings.drop_duplicates(subset=IMAGINARY, ignore_index=True)

# Reference grid: constant damping ratio rays and constant natural frequency circles
radius = np.linspace(0, half_span * 1.1, 150)
ref_rows = []
for zeta in DAMPING_RATIOS:
    angle = np.arccos(zeta)
    for sign in (1, -1):
        ref_rows += [(-r * np.cos(angle), sign * r * np.sin(angle), f"ζ={zeta} {sign}") for r in radius]
for wn in NATURAL_FREQS:
    theta = np.linspace(np.pi / 2, np.pi, 80)
    for sign in (1, -1):
        ref_rows += [(wn * np.cos(t), sign * wn * np.sin(t), f"ωn={wn} {sign}") for t in theta]
ref = pd.DataFrame(ref_rows, columns=[REAL, IMAGINARY, LINE])
is_ray = ref[LINE].str.startswith("ζ")

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
for part, dashes in ((ref[is_ray], "--"), (ref[~is_ray], ":")):
    sns.lineplot(
        data=part,
        x=REAL,
        y=IMAGINARY,
        units=LINE,
        estimator=None,
        color=INK_MUTED,
        linewidth=0.6,
        linestyle=dashes,
        alpha=0.35,
        sort=False,
        ax=ax,
    )

# Real-axis locus: segments left of an odd number of real-axis poles
band_edges = [(real_poles[i + 1], real_poles[i]) for i in range(0, len(real_poles) - 1, 2)]
if len(real_poles) % 2:
    band_edges.append((x_lo, real_poles[-1]))
for left, right in band_edges:
    ax.plot([left, right], [0, 0], color=branch_palette[0], linewidth=6, alpha=0.18, solid_capstyle="round")

# Locus branches, grouped by hue
sns.lineplot(
    data=df, x=REAL, y=IMAGINARY, hue=BRANCH, palette=branch_palette, linewidth=2.5, alpha=0.9, sort=False, ax=ax
)

# Direction of increasing gain: an arrow a short way along each branch
ARROW_AT = 0.42  # tip position as a share of the branch's path length
ARROW_LEN = 0.05 * (x_hi - x_lo)  # shaft length along the path, equal on every branch
for color, (_, branch) in zip(branch_palette, df.groupby(BRANCH, sort=False), strict=False):
    path = branch[[REAL, IMAGINARY]].to_numpy()
    arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    # a branch that leaves the real axis carries its arrow past the crossing marks
    share = ARROW_AT if np.abs(path[:, 1]).max() < REAL_TOL else 0.75
    last = len(path) - 1
    tip = path[min(np.searchsorted(arc, share * arc[-1]), last)]
    tail = path[min(np.searchsorted(arc, share * arc[-1] - ARROW_LEN), last)]
    ax.annotate(
        "",
        xy=tip,
        xytext=tail,
        arrowprops={"arrowstyle": "-|>", "color": color, "lw": 2.5, "mutation_scale": 20, "shrinkA": 0, "shrinkB": 0},
    )

# Open-loop poles (×) and stability-boundary crossings (◆)
sns.scatterplot(
    data=start, x=REAL, y=IMAGINARY, color=INK, marker="X", s=350, edgecolor=PAGE_BG, linewidth=1.5, zorder=10, ax=ax
)
sns.scatterplot(
    data=crossings,
    x=REAL,
    y=IMAGINARY,
    color=STABILITY_RED,
    marker="D",
    s=300,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    zorder=10,
    ax=ax,
)

# Callout on the upper crossing, with the gain that reaches it
if len(crossings):
    top = crossings.loc[crossings[IMAGINARY].idxmax()]
    ax.annotate(
        f"K = {top[GAIN]:.0f}  |  jω = ±{top[IMAGINARY]:.2f}",
        xy=(top[REAL], top[IMAGINARY]),
        xytext=(-0.1 * half_span, top[IMAGINARY] + 0.4 * half_span),
        fontsize=8,
        color=STABILITY_RED,
        fontweight="bold",
        ha="right",
        bbox={
            "boxstyle": "round,pad=0.3",
            "facecolor": ELEVATED_BG,
            "edgecolor": STABILITY_RED,
            "alpha": 0.9,
            "linewidth": 1,
        },
        arrowprops={"arrowstyle": "->", "color": STABILITY_RED, "lw": 1.5, "connectionstyle": "arc3,rad=0.15"},
    )

# Damping ratio labels on two of the rays
for zeta in DAMPING_RATIOS[1::2]:
    angle = np.arccos(zeta)
    label_r = 0.4 * (x_hi - x_lo)
    ax.text(
        -label_r * np.cos(angle) - 0.1,
        -label_r * np.sin(angle) - 0.5,
        f"ζ={zeta}",
        fontsize=8,
        color=INK_MUTED,
        alpha=0.85,
        style="italic",
    )

# Real and imaginary axes
ax.axhline(0, color=INK_SOFT, linewidth=0.5, alpha=0.5)
ax.axvline(0, color=INK_SOFT, linewidth=0.5, alpha=0.5)

# Style
title = "root-locus-basic · python · seaborn · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
ax.set_title(title, fontsize=max(8, round(12 * ratio)), color=INK, pad=12)
ax.set_xlabel(REAL, fontsize=10, color=INK)
ax.set_ylabel(IMAGINARY, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(x_lo, x_hi)
ax.set_ylim(-half_span, half_span)
ax.set_aspect("equal")
sns.despine(ax=ax)

# Legend: branches, titled with the transfer function
legend = ax.get_legend()
tf_poles = "".join("s" if p == 0 else f"(s+{-p:g})" for p in sorted(real_poles, reverse=True))
legend.set_title(f"G(s) = 1 / [{tf_poles}]")
legend.get_title().set_fontsize(8)
legend.get_title().set_fontstyle("italic")
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_fontsize(8)
    text.set_color(INK_SOFT)
legend.get_frame().set_linewidth(0.5)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
