"""anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import sys


# sys.path[0] is the script directory — remove it so 'plotnine' resolves to the installed package
sys.path.pop(0)

import os

import numpy as np
import pandas as pd
from mizani.formatters import custom_format
from plotnine import (
    aes,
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
    geom_text,
    geom_vline,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint style guide
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
REAL = "real"  # role: real
IMAG = "imaginary"  # role: imaginary
GAIN = "gain"  # role: gain
BRANCH = "branch"  # role: branch

# Constants
# Transfer function G(s) = 1 / [s(s+1)(s+3)]: open-loop poles at s=0, -1, -3; no open-loop zeros
open_loop_poles = np.array([0.0, -1.0, -3.0])
open_loop_zeros = np.array([])

# Data
# Transfer function G(s) = 1 / [s(s+1)(s+3)]
# Open-loop poles at s=0, -1, -3; no open-loop zeros
# Characteristic equation: s^3 + 4s^2 + 3s + K = 0
num_coeffs = np.array([1.0])
den_coeffs = np.poly(open_loop_poles)

gains = np.concatenate(
    [
        np.linspace(0, 0.5, 200),
        np.linspace(0.5, 2, 300),
        np.linspace(2, 6, 400),
        np.linspace(6, 20, 400),
        np.linspace(20, 80, 300),
    ]
)

branch_data = []
for K in gains:
    char_eq = den_coeffs.copy()
    char_eq[-1] += K * num_coeffs[-1]
    roots = np.roots(char_eq)
    roots = np.sort_complex(roots)
    for branch_idx, root in enumerate(roots):
        branch_data.append({REAL: root.real, IMAG: root.imag, GAIN: K, BRANCH: f"Branch {branch_idx + 1}"})

df = pd.DataFrame(branch_data)

# Plot
branch_colors = dict(zip(sorted(df[BRANCH].unique()), IMPRINT, strict=False))

# Imaginary axis crossings (stability boundary)
crossings = []
for branch in df[BRANCH].unique():
    branch_df = df[df[BRANCH] == branch].reset_index(drop=True)
    for i in range(1, len(branch_df)):
        r0 = branch_df.loc[i - 1, REAL]
        r1 = branch_df.loc[i, REAL]
        if r0 * r1 < 0:
            frac = abs(r0) / (abs(r0) + abs(r1))
            cross_imag = branch_df.loc[i - 1, IMAG] + frac * (branch_df.loc[i, IMAG] - branch_df.loc[i - 1, IMAG])
            cross_gain = branch_df.loc[i - 1, GAIN] + frac * (branch_df.loc[i, GAIN] - branch_df.loc[i - 1, GAIN])
            crossings.append({REAL: 0.0, IMAG: cross_imag, GAIN: cross_gain})

# Real axis segments on the root locus: from the right, each pair of real features bounds one
# segment; an unpaired leftmost feature extends to the plot edge
X_MIN, X_MAX = -5.2, 2.2
real_features = np.sort(np.concatenate([open_loop_poles, open_loop_zeros]))
seg_intervals = [
    (real_features[i - 1] if i > 0 else X_MIN, real_features[i]) for i in range(len(real_features) - 1, -1, -2)
]

seg_df = pd.DataFrame(seg_intervals, columns=["x_start", "x_end"])
seg_df["y"] = 0.0

# Direction-of-increasing-gain arrows on each branch
arrows = []
for branch in df[BRANCH].unique():
    b_df = df[df[BRANCH] == branch].reset_index(drop=True)
    mid = len(b_df) * 2 // 5
    if mid > 0:
        arrows.append(
            {
                "x": b_df.loc[mid - 1, REAL],
                "y": b_df.loc[mid - 1, IMAG],
                "xend": b_df.loc[mid, REAL],
                "yend": b_df.loc[mid, IMAG],
            }
        )

arrow_df = pd.DataFrame(arrows)

# Markers: open-loop poles
pole_df = pd.DataFrame({REAL: open_loop_poles, IMAG: np.zeros(len(open_loop_poles)), "type": "Open-loop Pole"})

crossing_df = pd.DataFrame(crossings, columns=[REAL, IMAG, GAIN])
crossing_label_df = crossing_df.copy()
crossing_label_df["label"] = crossing_label_df[GAIN].apply(lambda g: f"K={g:.1f}")

# Damping ratio guide lines radiating from origin into left half-plane
radius = 4.8
damp_lines = []
for zeta in [0.2, 0.4, 0.6, 0.8]:
    theta = np.arccos(zeta)
    x_end = -radius * zeta
    y_pos = radius * np.sin(theta)
    damp_lines += [
        {"x": 0, "y": 0, "xend": x_end, "yend": y_pos, "label": f"ζ={zeta}"},
        {"x": 0, "y": 0, "xend": x_end, "yend": -y_pos, "label": f"ζ={zeta}"},
    ]

damp_df = pd.DataFrame(damp_lines)
damp_label_df = damp_df[damp_df["yend"] > 0].copy()
damp_label_df["lx"] = damp_label_df["xend"] * 0.8 - 0.2
damp_label_df["ly"] = damp_label_df["yend"] * 0.8

# Natural frequency circles
wn_data = []
for wn in [1.0, 2.0, 3.0, 4.0]:
    for t in np.linspace(0, 2 * np.pi, 100):
        wn_data.append({REAL: wn * np.cos(t), IMAG: wn * np.sin(t), "wn": f"ωn={wn}"})

wn_df = pd.DataFrame(wn_data)
# ωn labels sit on their own circle in the lower half, between the real axis and the ζ=0.8 ray
wn_label_df = pd.DataFrame(
    [
        {REAL: -wn * np.cos(np.radians(20)), IMAG: -wn * np.sin(np.radians(20)), "label": f"ωn={int(wn)}"}
        for wn in [1.0, 2.0, 3.0, 4.0]
    ]
)

# Axis label formatters (mizani)
sigma_fmt = custom_format("{:.0f}")


plot = (
    ggplot()
    # Damping ratio guide lines
    + geom_segment(
        damp_df, aes(x="x", y="y", xend="xend", yend="yend"), color=INK_SOFT, linetype="dashed", size=0.45, alpha=0.5
    )
    + geom_text(
        damp_label_df, aes(x="lx", y="ly", label="label"), color=INK_MUTED, size=9, fontstyle="italic", ha="right"
    )
    # Natural frequency circles
    + geom_path(wn_df, aes(x=REAL, y=IMAG, group="wn"), color=INK_SOFT, linetype="dotted", size=0.35, alpha=0.5)
    + geom_text(wn_label_df, aes(x=REAL, y=IMAG, label="label"), color=INK_MUTED, size=9, fontstyle="italic")
    # Real axis segments
    + geom_segment(
        seg_df, aes(x="x_start", y="y", xend="x_end", yend="y"), color=INK_SOFT, size=2.0, alpha=0.45, linetype="solid"
    )
    # Axes (real and imaginary) sit under the branches so Branch 1 stays green along the real axis
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.4)
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.4)
    # Root locus branches — Imprint palette positions 1, 2, 3
    + geom_path(df, aes(x=REAL, y=IMAG, color=BRANCH, group=BRANCH), size=1.1, alpha=0.9)
    # Direction-of-increasing-gain arrows
    + geom_segment(arrow_df, aes(x="x", y="y", xend="xend", yend="yend"), color=INK, size=0.9, arrow=arrow(length=0.15))
    # Open-loop poles (×)
    + geom_point(pole_df, aes(x=REAL, y=IMAG, shape="type"), size=4, color=INK, stroke=1.5)
    + scale_shape_manual(values={"Open-loop Pole": "x"}, name="Markers")
    # Imaginary axis crossings — Imprint matte red: semantic role (instability boundary)
    + geom_point(crossing_df, aes(x=REAL, y=IMAG), shape="D", size=4, color="#AE3030", stroke=1.2)
    + geom_text(
        crossing_label_df,
        aes(x=REAL, y=IMAG, label="label"),
        color="#AE3030",
        size=9,
        ha="left",
        nudge_x=0.4,
        nudge_y=0.3,
        fontweight="bold",
    )
    + scale_color_manual(values=branch_colors)
    + scale_x_continuous(labels=sigma_fmt, breaks=[-5, -4, -3, -2, -1, 0, 1, 2])
    + scale_y_continuous(
        labels=lambda vs: ["0" if int(round(v)) == 0 else f"{int(round(v))}j" for v in vs],
        breaks=[-4, -3, -2, -1, 0, 1, 2, 3, 4],
    )
    + coord_fixed(ratio=1, xlim=(X_MIN, X_MAX), ylim=(-4.8, 4.8))
    + labs(
        title="root-locus-basic · python · plotnine · anyplot.ai",
        x="Real Axis (σ)",
        y="Imaginary Axis (jω)",
        color="Branch",
    )
    + guides(
        shape=guide_legend(order=1, override_aes={"size": 4}), color=guide_legend(order=2, override_aes={"size": 2})
    )
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, weight="bold", ha="center", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=10, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        legend_key_size=14,
        panel_grid_major=element_line(color=INK, size=0.2, alpha=0.12),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        axis_line=element_line(color=INK_SOFT, size=0.4),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
