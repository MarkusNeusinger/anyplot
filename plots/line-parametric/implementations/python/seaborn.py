"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Seaborn theme: warm background + theme-adaptive chrome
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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
T = "Parameter t"  # role: t
X = "x(t)"  # role: x
Y = "y(t)"  # role: y
NOTE = "Note"  # role: extra

# Data: replace this block with your own table, one row per sample of each curve
t_liss = np.linspace(0, 2 * np.pi, 1000)  # Lissajous x = sin(3t), y = sin(2t)
t_spiral = np.linspace(0, 4 * np.pi, 1000)  # Archimedean spiral x = t cos(t), y = t sin(t)
df = pd.concat(
    [
        pd.DataFrame(
            {
                CURVE: "Lissajous: x = sin(3t),  y = sin(2t)",
                T: t_liss,
                X: np.sin(3 * t_liss),
                Y: np.sin(2 * t_liss),
                NOTE: "freq. ratio  3 : 2",
            }
        ),
        pd.DataFrame(
            {
                CURVE: "Spiral: x = t·cos(t),  y = t·sin(t)",
                T: t_spiral,
                X: t_spiral * np.cos(t_spiral),
                Y: t_spiral * np.sin(t_spiral),
                NOTE: "",
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
curves = list(df[CURVE].unique())
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)  # 3200 × 1800 px
gs = GridSpec(1, len(curves), figure=fig)
axes = [fig.add_subplot(gs[0, i]) for i in range(len(curves))]


def pi_label(value):
    """Tick label for a multiple of pi: 0, π, 2π, ..."""
    k = int(round(value / np.pi))
    return "0" if k == 0 else "π" if k == 1 else f"{k}π"


for ax, curve in zip(axes, curves, strict=True):
    sub = df[df[CURVE] == curve]
    t_lo, t_hi = sub[T].min(), sub[T].max()
    ax.set_facecolor(PAGE_BG)

    # Gradient line: one LineCollection segment per pair of consecutive samples, colored by t
    pts = np.column_stack([sub[X], sub[Y]]).reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    lc = LineCollection(segs, cmap=imprint_seq, linewidths=3)
    lc.set_array(sub[T].to_numpy()[:-1])
    lc.set_clim(t_lo, t_hi)
    ax.add_collection(lc)
    ax.margins(x=0.08, y=0.2)
    ax.autoscale_view()

    # Start marker, and an end marker unless the curve closes on its start
    first, last = sub.iloc[[0]], sub.iloc[[-1]]
    closed = bool(np.allclose(first[[X, Y]].to_numpy(), last[[X, Y]].to_numpy(), atol=1e-6))
    sns.scatterplot(
        data=first,
        x=X,
        y=Y,
        s=150,
        color=IMPRINT_PALETTE[0],
        marker="o",
        zorder=5,
        label=f"t = {pi_label(t_lo)} / {pi_label(t_hi)}  (closed)" if closed else f"Start  t = {pi_label(t_lo)}",
        edgecolor=PAGE_BG,
        linewidth=1.5,
        ax=ax,
    )
    if not closed:
        sns.scatterplot(
            data=last,
            x=X,
            y=Y,
            s=150,
            color=IMPRINT_PALETTE[4],
            marker="s",
            zorder=5,
            label=f"End  t = {pi_label(t_hi)}",
            edgecolor=PAGE_BG,
            linewidth=1.5,
            ax=ax,
        )

    # Colorbar with π-symbol tick labels
    cb = fig.colorbar(lc, ax=ax, shrink=0.65, pad=0.04)
    cb.set_label(T, fontsize=8, color=INK)
    ticks = np.linspace(t_lo, t_hi, 3)
    cb.set_ticks(ticks)
    cb.set_ticklabels([pi_label(v) for v in ticks])
    cb.ax.tick_params(labelsize=8, colors=INK_SOFT)

    # Panel chrome
    ax.set_aspect("equal")
    ax.set_title(curve, fontsize=10, fontweight="medium", color=INK)
    ax.set_xlabel(X, fontsize=10, color=INK)
    ax.set_ylabel(Y, fontsize=10, color=INK)
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
    ax.legend(fontsize=8, loc="upper center", ncol=2, framealpha=0.9, facecolor=ELEVATED_BG, edgecolor=INK_SOFT)
    ax.grid(True, alpha=0.12, linewidth=0.5, color=INK)
    sns.despine(ax=ax)

    # Optional per-curve note (data storytelling)
    note = sub[NOTE].iloc[0]
    if note:
        ax.text(
            0.97,
            0.02,
            note,
            transform=ax.transAxes,
            fontsize=7,
            color=INK_MUTED,
            ha="right",
            va="bottom",
            style="italic",
        )

fig.suptitle("line-parametric · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.99)
fig.subplots_adjust(left=0.09, right=0.95, top=0.90, bottom=0.14, wspace=0.55)

# Save: exact 3200 × 1800 px; no bbox_inches="tight" (it would trim the canvas)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
