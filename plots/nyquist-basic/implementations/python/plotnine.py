"""anyplot.ai
nyquist-basic: Nyquist Plot for Control Systems
Library: plotnine 0.15.7 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os
import sys


# This file is named 'plotnine.py' — remove its own directory from sys.path
# so that 'import plotnine' resolves to the installed library, not this file.
_here = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
sys.path = [p for p in sys.path if os.path.realpath(p or ".") != _here]
del _here

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    arrow,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_path,
    geom_point,
    geom_segment,
    geom_vline,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    scale_linetype_manual,
    scale_size_manual,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CRITICAL_POINT = (-1.0, 0.0)  # the Nyquist critical point of any open-loop response
N_FREQ_LABELS = 4  # frequency labels along the curve, besides the two crossovers

# Columns: set these to your table's column names
REAL = "Real Axis [dimensionless]"  # role: real
IMAGINARY = "Imaginary Axis [dimensionless]"  # role: imaginary
FREQUENCY = "Frequency (rad/s)"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("open_loop.csv")
# Sample: G(s) = 5 / [(s+1)(0.5s+1)(0.2s+1)], a stable third-order process, evaluated at s = jω
omega = np.concatenate(
    [np.logspace(-2, -0.5, 150), np.logspace(-0.5, 0.5, 300), np.logspace(0.5, 1.5, 200), np.logspace(1.5, 3, 100)]
)
G = 5.0 / ((1j * omega + 1) * (0.5j * omega + 1) * (0.2j * omega + 1))
df = pd.DataFrame({FREQUENCY: omega, REAL: G.real, IMAGINARY: G.imag})

# Plot: reads only df and the constants above
df = df.sort_values(FREQUENCY).reset_index(drop=True)
G = df[REAL].to_numpy() + 1j * df[IMAGINARY].to_numpy()
omega = df[FREQUENCY].to_numpy()

# Positive frequencies and their conjugate mirror (negative frequencies)
POS, NEG = "Positive frequency (ω > 0)", "Negative frequency (ω < 0)"
mirror = df.iloc[::-1].copy()
mirror[IMAGINARY] = -mirror[IMAGINARY]
curves = pd.concat([df.assign(curve=POS), mirror.assign(curve=NEG)], ignore_index=True)

# Unit circle
theta = np.linspace(0, 2 * np.pi, 361)
circle = pd.DataFrame({REAL: np.cos(theta), IMAGINARY: np.sin(theta)})

# Square plot window that holds the curve, the unit circle and the critical point
x_lo, x_hi = min(df[REAL].min(), CRITICAL_POINT[0]), max(df[REAL].max(), 1.0)
y_hi = max(df[IMAGINARY].abs().max(), 1.0)
half = max((x_hi - x_lo) / 2, y_hi) * 1.45
x_mid = (x_lo + x_hi) / 2 - 0.2 * half  # shifted left to leave room for the labels
xlim, ylim = (x_mid - half, x_mid + half), (-half, half)
unit = 2 * half / 100  # one percent of the window, for label offsets

# Stability margins: gain crossover |G| = 1, phase crossover angle = -180°
gc = int(np.argmin(np.abs(np.abs(G) - 1.0)))
pc = int(np.argmin(np.abs(np.degrees(np.angle(G)) + 180.0)))
phase_margin = 180 + np.degrees(np.angle(G[gc]))
gain_margin_db = -20 * np.log10(np.abs(G[pc]))
crossings = pd.DataFrame({REAL: [G[gc].real, G[pc].real], IMAGINARY: [G[gc].imag, G[pc].imag]})

# Frequency labels: log-spaced rows between the crossovers' neighbourhood, pushed away from the origin
labelled = np.unique(
    [
        int(np.argmin(np.abs(np.log(omega) - w)))
        for w in np.linspace(np.log(omega[gc] / 8), np.log(omega[pc] * 2.5), N_FREQ_LABELS)
    ]
)
labelled = [i for i in labelled if abs(G[i] - G[gc]) > 8 * unit and abs(G[i] - G[pc]) > 8 * unit]
rows = []
for i in labelled:
    direction = G[i] / abs(G[i]) if abs(G[i]) > 0 else 1.0
    rows.append(
        {
            REAL: G[i].real,
            IMAGINARY: G[i].imag,
            "label": f"ω = {omega[i]:.2g}",
            "lx": G[i].real + 8 * unit * direction.real,
            "ly": G[i].imag + 8 * unit * direction.imag,
        }
    )
freq_points = pd.DataFrame(rows, columns=[REAL, IMAGINARY, "label", "lx", "ly"])

# Direction arrows: short segments along each branch, pointing toward increasing frequency
pos, neg = curves[curves["curve"] == POS], curves[curves["curve"] == NEG]
step = max(2, len(pos) // 60)
arrow_rows = []
for branch, fracs in ((pos, (0.08, 0.3, 0.65)), (neg, (0.35, 0.7))):
    for frac in fracs:
        i = int(frac * len(branch))
        a, b = branch.iloc[i], branch.iloc[i + step]
        arrow_rows.append({"x": a[REAL], "y": a[IMAGINARY], "xend": b[REAL], "yend": b[IMAGINARY]})
arrows = pd.DataFrame(arrow_rows)

# Callout anchors (right-aligned text), as offsets from the points they name
cp_text = (CRITICAL_POINT[0] - 7 * unit, CRITICAL_POINT[1])
pc_text = (G[pc].real - 8 * unit, G[pc].imag + 22 * unit)
gc_text = (G[gc].real - 8 * unit, G[gc].imag - 16 * unit)

plot = (
    ggplot()
    # Axes through the origin
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.3, alpha=0.5)
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.3, alpha=0.5)
    # Unit circle: dashed, subordinate to the response curve
    + geom_path(circle, aes(x=REAL, y=IMAGINARY), color=INK_SOFT, size=0.5, linetype="dashed")
    # Response curve and its negative-frequency mirror
    + geom_path(curves, aes(x=REAL, y=IMAGINARY, color="curve", linetype="curve", size="curve", alpha="curve"))
    + scale_color_manual(
        values={POS: IMPRINT_PALETTE[0], NEG: IMPRINT_PALETTE[1]}, limits=[POS, NEG], name="Frequency Response"
    )
    + scale_linetype_manual(values={POS: "solid", NEG: "dashed"}, limits=[POS, NEG], name="Frequency Response")
    + scale_size_manual(values={POS: 1.2, NEG: 0.8}, limits=[POS, NEG], name="Frequency Response")
    + scale_alpha_manual(values={POS: 0.95, NEG: 0.6}, limits=[POS, NEG], name="Frequency Response")
    # Direction arrows
    + geom_segment(
        arrows, aes(x="x", y="y", xend="xend", yend="yend"), color=INK_SOFT, size=0.8, arrow=arrow(length=0.12)
    )
    # Frequency markers and labels
    + geom_point(freq_points, aes(x=REAL, y=IMAGINARY), color=IMPRINT_PALETTE[0], size=2.5)
    + geom_point(
        crossings.iloc[[0]], aes(x=REAL, y=IMAGINARY), color=IMPRINT_PALETTE[2], size=4.5, shape="o", stroke=1.5
    )
    + geom_point(
        crossings.iloc[[1]],
        aes(x=REAL, y=IMAGINARY),
        color=IMPRINT_PALETTE[3],
        fill=IMPRINT_PALETTE[3],
        size=4.5,
        shape="s",
        stroke=1.5,
    )
    # Critical point (-1, 0)
    + geom_point(
        pd.DataFrame({REAL: [CRITICAL_POINT[0]], IMAGINARY: [CRITICAL_POINT[1]]}),
        aes(x=REAL, y=IMAGINARY),
        color=IMPRINT_PALETTE[4],
        size=5,
        shape="x",
        stroke=2.0,
    )
    + annotate(
        "text",
        x=cp_text[0],
        y=cp_text[1],
        label="Critical point\n(−1, 0)",
        color=IMPRINT_PALETTE[4],
        size=8,
        fontweight="bold",
        ha="right",
    )
    # Gain crossover (blue circle) and phase crossover (ochre square), each with its margin
    + annotate(
        "text",
        x=gc_text[0],
        y=gc_text[1],
        label=f"Gain crossover\nω = {omega[gc]:.2g} rad/s\nPM = {phase_margin:.0f}°",
        color=IMPRINT_PALETTE[2],
        size=8,
        ha="right",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=pc_text[0],
        y=pc_text[1],
        label=f"Phase crossover\nω = {omega[pc]:.2g} rad/s\nGM = {gain_margin_db:.1f} dB",
        color=IMPRINT_PALETTE[3],
        size=8,
        ha="right",
        fontweight="bold",
    )
    + coord_fixed(ratio=1, xlim=xlim, ylim=ylim)
    + labs(title="nyquist-basic · python · plotnine · anyplot.ai", x=REAL, y=IMAGINARY)
    + guides(color=guide_legend(title="Frequency Response", override_aes={"size": 2}))
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, weight="bold", ha="center", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        panel_grid_major=element_line(color=INK, size=0.2, alpha=0.15),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        legend_position="bottom",
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    )
)

# Frequency labels (muted ink, size in mm per plotnine convention)
for _, row in freq_points.iterrows():
    plot = plot + annotate("text", x=row["lx"], y=row["ly"], label=row["label"], color=INK_MUTED, size=8)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
