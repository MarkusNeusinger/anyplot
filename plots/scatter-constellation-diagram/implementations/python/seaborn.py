"""anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-18
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# ── Theme ──────────────────────────────────────────────────────────────────
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# ── Constants ──────────────────────────────────────────────────────────────
# Quadrant of an ideal point, keyed by (I > 0, Q > 0)
QUADRANT_NAMES = {
    (True, True): "Q1 (+I, +Q)",
    (False, True): "Q2 (−I, +Q)",
    (False, False): "Q3 (−I, −Q)",
    (True, False): "Q4 (+I, −Q)",
}

# ── Columns ────────────────────────────────────────────────────────────────
I_COMP = "In-Phase (I)"  # role: i
Q_COMP = "Quadrature (Q)"  # role: q
IDEAL_I = "Ideal in-phase"  # role: ideal_i
IDEAL_Q = "Ideal quadrature"  # role: ideal_q
QUADRANT = "Quadrant"  # role: extra

# Data: replace this block with your own table, one row per received symbol
np.random.seed(42)
levels = np.array([-3, -1, 1, 3])
grid_i, grid_q = np.meshgrid(levels, levels)
symbol_indices = np.random.randint(0, 16, size=1200)
snr_db = 20
noise_std = np.sqrt(5 / (10 ** (snr_db / 10)))
sent_i = grid_i.ravel()[symbol_indices]
sent_q = grid_q.ravel()[symbol_indices]
df = pd.DataFrame(
    {
        I_COMP: sent_i + np.random.normal(0, noise_std, len(symbol_indices)),
        Q_COMP: sent_q + np.random.normal(0, noise_std, len(symbol_indices)),
        IDEAL_I: sent_i,
        IDEAL_Q: sent_q,
    }
)

# Plot: reads only df and the constants above
df[QUADRANT] = [QUADRANT_NAMES[(i > 0, q > 0)] for i, q in zip(df[IDEAL_I], df[IDEAL_Q], strict=True)]
quad_order = sorted(df[QUADRANT].unique())
ideal = df[[IDEAL_I, IDEAL_Q]].drop_duplicates()
ideal_levels = np.sort(ideal[IDEAL_I].unique())
boundaries = (ideal_levels[:-1] + ideal_levels[1:]) / 2
limit = np.abs(ideal[[IDEAL_I, IDEAL_Q]].to_numpy()).max() * 1.5

error_sq = (df[I_COMP] - df[IDEAL_I]) ** 2 + (df[Q_COMP] - df[IDEAL_Q]) ** 2
rms_signal = np.sqrt((ideal[IDEAL_I] ** 2 + ideal[IDEAL_Q] ** 2).mean())
evm_pct = np.sqrt(error_sq.mean()) / rms_signal * 100
n_quads = df[QUADRANT].nunique()

# ── Style ──────────────────────────────────────────────────────────────────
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

# ── Canvas ─────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)  # → 2400 × 2400 px (square)

# ── Decision boundaries ────────────────────────────────────────────────────
for b in boundaries:
    ax.axhline(y=b, color=INK_MUTED, linestyle="--", linewidth=1.0, alpha=0.6)
    ax.axvline(x=b, color=INK_MUTED, linestyle="--", linewidth=1.0, alpha=0.6)

# ── KDE density contours per quadrant ──────────────────────────────────────
for i, quad in enumerate(quad_order):
    subset = df[df[QUADRANT] == quad]
    clip = tuple((0, limit) if subset[c].iloc[0] > 0 else (-limit, 0) for c in (IDEAL_I, IDEAL_Q))
    sns.kdeplot(
        data=subset, x=I_COMP, y=Q_COMP, levels=3, color=IMPRINT[i], alpha=0.4, linewidths=1.0, clip=clip, ax=ax
    )

# ── Received symbols ───────────────────────────────────────────────────────
sns.scatterplot(
    data=df,
    x=I_COMP,
    y=Q_COMP,
    hue=QUADRANT,
    hue_order=quad_order,
    palette=IMPRINT[:n_quads],
    alpha=0.45,
    s=20,
    edgecolor="none",
    ax=ax,
    legend=True,
)

# ── Ideal constellation markers ────────────────────────────────────────────
sns.scatterplot(
    data=ideal,
    x=IDEAL_I,
    y=IDEAL_Q,
    color=INK,
    s=200,
    marker="X",
    edgecolor=PAGE_BG,
    linewidth=1.2,
    ax=ax,
    legend=False,
    zorder=5,
)

# ── Chrome ─────────────────────────────────────────────────────────────────
ax.set_title(
    "scatter-constellation-diagram · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10
)
ax.set_xlabel(I_COMP, fontsize=10, color=INK)
ax.set_ylabel(Q_COMP, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=9, colors=INK_SOFT)

ax.set_xlim(-limit, limit)
ax.set_ylim(-limit, limit)
ax.set_aspect("equal")

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# ── Legend ─────────────────────────────────────────────────────────────────
legend = ax.legend(
    title=QUADRANT,
    title_fontsize=8,
    fontsize=8,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.12),
    ncol=n_quads,
    framealpha=0.9,
    edgecolor=INK_SOFT,
    markerscale=1.5,
)
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

# ── EVM annotation ─────────────────────────────────────────────────────────
ax.text(
    0.97,
    0.97,
    f"EVM = {evm_pct:.1f}%",
    transform=ax.transAxes,
    fontsize=9,
    fontweight="medium",
    ha="right",
    va="top",
    color=INK,
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
)

# ── Save ───────────────────────────────────────────────────────────────────
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
