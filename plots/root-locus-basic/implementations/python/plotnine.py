"""anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: plotnine 0.15.7 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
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

# Imprint palette: all eight positions, one per branch in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic anchor outside the categorical order: instability boundary
CROSSING_COLOR = "#AE3030"

# Constants
DAMPING_RATIOS = [0.2, 0.4, 0.6, 0.8]  # constant-damping rays drawn from the origin
ARROW_FRACTION = 0.4  # arrows sit this far along each branch's gain sweep

# Columns: set these to your table's column names
REAL = "Real Axis (σ)"  # role: real
IMAGINARY = "Imaginary Axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch

# Data: replace this block with your own table, for example df = pd.read_csv("locus.csv")
# Closed-loop poles of G(s) = 1 / [s(s+1)(s+3)] swept over gain K: s^3 + 4s^2 + 3s + K = 0
open_loop_poles = [0.0, -1.0, -3.0]
gain_sweep = np.concatenate(
    [
        np.linspace(0, 0.5, 200),
        np.linspace(0.5, 2, 300),
        np.linspace(2, 6, 400),
        np.linspace(6, 20, 400),
        np.linspace(20, 80, 300),
    ]
)
rows = []
for k in gain_sweep:
    char_eq = np.poly(open_loop_poles)
    char_eq[-1] += k
    for i, root in enumerate(np.sort_complex(np.roots(char_eq))):
        rows.append({REAL: root.real, IMAGINARY: root.imag, GAIN: k, BRANCH: f"Branch {i + 1}"})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
branches = df[BRANCH].unique().tolist()

# Open-loop poles are where every branch starts (K = 0)
poles = df[df[GAIN] == df[GAIN].min()][[REAL, IMAGINARY]].copy()
poles["type"] = "Open-loop pole"

# Frame the locus: equal span on both axes so the square canvas is filled
y_max = max(df[IMAGINARY].abs().max(), df[REAL].abs().max() / 2) * 1.12
x_min = df[REAL].min() - 0.3
x_max = x_min + 2 * y_max

# Imaginary-axis crossings: linear interpolation where a branch changes sign in its real part
crossings = []
for name in branches:
    b = df[df[BRANCH] == name].reset_index(drop=True)
    for i in range(1, len(b)):
        r0, r1 = b.loc[i - 1, REAL], b.loc[i, REAL]
        if r0 * r1 < 0:
            frac = abs(r0) / (abs(r0) + abs(r1))
            crossings.append(
                {
                    REAL: 0.0,
                    IMAGINARY: b.loc[i - 1, IMAGINARY] + frac * (b.loc[i, IMAGINARY] - b.loc[i - 1, IMAGINARY]),
                    GAIN: b.loc[i - 1, GAIN] + frac * (b.loc[i, GAIN] - b.loc[i - 1, GAIN]),
                }
            )
crossing_df = pd.DataFrame(crossings, columns=[REAL, IMAGINARY, GAIN])
crossing_df["label"] = [f"K={g:.1f}" for g in crossing_df[GAIN]]

# Real-axis locus: left of an odd number of real poles (the poles here have no zeros)
real_poles = sorted(poles[REAL], reverse=True)
seg_rows = []
for i in range(0, len(real_poles), 2):
    seg_start = real_poles[i + 1] if i + 1 < len(real_poles) else x_min
    seg_rows.append({"x_start": seg_start, "x_end": real_poles[i], "y": 0.0})
seg_df = pd.DataFrame(seg_rows)

# Direction of increasing gain: one arrow per branch
arrow_rows = []
for name in branches:
    b = df[df[BRANCH] == name].reset_index(drop=True)
    mid = max(int(len(b) * ARROW_FRACTION), 1)
    arrow_rows.append(
        {
            "x": b.loc[mid - 1, REAL],
            "y": b.loc[mid - 1, IMAGINARY],
            "xend": b.loc[mid, REAL],
            "yend": b.loc[mid, IMAGINARY],
        }
    )
arrow_df = pd.DataFrame(arrow_rows)

# Constant damping-ratio rays into the left half-plane, labelled on the upper ray
ray_len = 2 * y_max
ray_rows = []
for zeta in DAMPING_RATIOS:
    dx, dy = -ray_len * zeta, ray_len * np.sqrt(1 - zeta**2)
    ray_rows.append({"x": 0.0, "y": 0.0, "xend": dx, "yend": dy})
    ray_rows.append({"x": 0.0, "y": 0.0, "xend": dx, "yend": -dy})
ray_df = pd.DataFrame(ray_rows)
ray_label_df = pd.DataFrame(
    [
        {"x": -0.8 * y_max * zeta, "y": 0.8 * y_max * np.sqrt(1 - zeta**2), "label": f"ζ={zeta}"}
        for zeta in DAMPING_RATIOS
    ]
)

# Natural-frequency circles around the origin, one per whole unit inside the frame
unit = 10 ** np.floor(np.log10(y_max))  # grid step that scales with the data
wn_values = np.arange(1, int(y_max / unit) + 1) * unit
theta = np.linspace(0, 2 * np.pi, 200)
wn_df = pd.concat(
    [pd.DataFrame({"x": wn * np.cos(theta), "y": wn * np.sin(theta), "wn": f"ωn={wn:g}"}) for wn in wn_values]
)
label_angle = np.radians(155)
wn_label_df = pd.DataFrame(
    {
        "x": wn_values * np.cos(label_angle),
        "y": wn_values * np.sin(label_angle),
        "label": [f"ωn={wn:g}" for wn in wn_values],
    }
)

sigma_fmt = custom_format("{:.0f}")

plot = (
    ggplot()
    # Damping-ratio rays and natural-frequency circles stay behind the locus
    + geom_segment(
        ray_df, aes(x="x", y="y", xend="xend", yend="yend"), color=INK_SOFT, linetype="dashed", size=0.45, alpha=0.5
    )
    + geom_text(ray_label_df, aes(x="x", y="y", label="label"), color=INK_MUTED, size=4.5, fontstyle="italic")
    + geom_path(wn_df, aes(x="x", y="y", group="wn"), color=INK_SOFT, linetype="dotted", size=0.35, alpha=0.5)
    + geom_text(wn_label_df, aes(x="x", y="y", label="label"), color=INK_MUTED, size=4.5, fontstyle="italic")
    # Real-axis segments of the locus
    + geom_segment(seg_df, aes(x="x_start", y="y", xend="x_end", yend="y"), color=INK_SOFT, size=2.0, alpha=0.45)
    # Locus branches, one Imprint color each in order
    + geom_path(df, aes(x=REAL, y=IMAGINARY, color=BRANCH, group=BRANCH), size=1.1, alpha=0.9)
    + geom_segment(arrow_df, aes(x="x", y="y", xend="xend", yend="yend"), color=INK, size=0.9, arrow=arrow(length=0.15))
    # Open-loop poles as x markers
    + geom_point(poles, aes(x=REAL, y=IMAGINARY, shape="type"), size=4, color=INK, stroke=1.5)
    + scale_shape_manual(values={"Open-loop pole": "x"}, name="Markers")
    # Imaginary-axis crossings: the stability boundary
    + geom_point(crossing_df, aes(x=REAL, y=IMAGINARY), shape="D", size=4, color=CROSSING_COLOR, stroke=1.2)
    + geom_text(
        crossing_df,
        aes(x=REAL, y=IMAGINARY, label="label"),
        color=CROSSING_COLOR,
        size=4.0,
        ha="left",
        nudge_x=0.4,
        nudge_y=0.3,
        fontweight="bold",
    )
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.4)
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.4)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=branches)
    + scale_x_continuous(labels=sigma_fmt, breaks=np.arange(np.ceil(x_min / unit), np.floor(x_max / unit) + 1) * unit)
    + scale_y_continuous(
        labels=lambda vs: ["0" if int(round(v)) == 0 else f"{int(round(v))}j" for v in vs],
        breaks=np.arange(-np.floor(y_max / unit), np.floor(y_max / unit) + 1) * unit,
    )
    + coord_fixed(ratio=1, xlim=(x_min, x_max), ylim=(-y_max, y_max))
    + labs(title="root-locus-basic · python · plotnine · anyplot.ai", x=REAL, y=IMAGINARY, color=BRANCH)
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
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_line(color=INK, size=0.2, alpha=0.12),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        axis_line=element_line(color=INK_SOFT, size=0.4),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
