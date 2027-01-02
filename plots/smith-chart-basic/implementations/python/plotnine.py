""" anyplot.ai
smith-chart-basic: Smith Chart for RF/Impedance
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
Z0 = 50  # reference impedance in ohms, the Smith chart's normalization
R_VALUES = [0.2, 0.5, 1, 2, 5]  # normalized resistance circles of the standard grid
X_VALUES = [0.2, 0.5, 1, 2, 5]  # normalized reactance arcs, drawn for + and -
N_LABELS = 4  # frequency labels along the locus
VIEW = 1.1  # half-width of the view around the unit disc |Γ| <= 1

# Columns: set these to your table's column names
FREQUENCY = "Frequency (GHz)"  # role: frequency
Z_REAL = "Resistance (ohm)"  # role: z_real
Z_IMAG = "Reactance (ohm)"  # role: z_imag
GAMMA_RE = "Re Γ"  # role: extra
GAMMA_IM = "Im Γ"  # role: extra
GROUP = "group"  # role: extra
LABEL = "label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("s11.csv")
# Patch antenna (120 ohm, 4 nH and 0.6 pF in parallel) seen through 10 mm of 50 ohm air line, 1-6 GHz
freq_ghz = np.linspace(1, 6, 76)
omega = 2 * np.pi * freq_ghz * 1e9
z_patch = 1 / (1 / 120 + 1 / (1j * omega * 4e-9) + 1j * omega * 0.6e-12)
t = np.tan(2 * np.pi * freq_ghz * 1e9 * 0.010 / 299792458)
z_in = 50 * (z_patch + 50j * t) / (50 + 1j * z_patch * t)
df = pd.DataFrame({FREQUENCY: freq_ghz, Z_REAL: z_in.real, Z_IMAG: z_in.imag})

# Plot: reads only df and the constants above
# Reflection coefficient of the normalized impedance Z/Z0
z_norm = (df[Z_REAL] + 1j * df[Z_IMAG]) / Z0
gamma = (z_norm - 1) / (z_norm + 1)
locus = pd.DataFrame({GAMMA_RE: np.real(gamma), GAMMA_IM: np.imag(gamma)})

# Constant-resistance circles: center r/(r+1), radius 1/(r+1), all touching Γ = 1
theta = np.linspace(0, 2 * np.pi, 400)
r_frames = [
    pd.DataFrame({GAMMA_RE: r / (r + 1) + np.cos(theta) / (r + 1), GAMMA_IM: np.sin(theta) / (r + 1), GROUP: f"r_{r}"})
    for r in R_VALUES
]
r_circles = pd.concat(r_frames, ignore_index=True)

# Constant-reactance arcs: the image of Z = r + jx for r from 0 to infinity, so each arc runs from the
# boundary circle (r = 0) all the way to the right-hand point Γ = 1 (r -> infinity)
r_sweep = np.concatenate([np.linspace(0, 2, 300), np.geomspace(2, 1e6, 300)[1:]])
x_frames = []
for xv in X_VALUES:
    for sign in (1, -1):
        z_arc = r_sweep + 1j * sign * xv
        arc = (z_arc - 1) / (z_arc + 1)
        arc = np.append(arc, 1 + 0j)
        x_frames.append(pd.DataFrame({GAMMA_RE: arc.real, GAMMA_IM: arc.imag, GROUP: f"x_{sign}_{xv}"}))
x_arcs = pd.concat(x_frames, ignore_index=True)

boundary = pd.DataFrame({GAMMA_RE: np.cos(theta), GAMMA_IM: np.sin(theta)})
real_axis = pd.DataFrame({GAMMA_RE: [-1.0, 1.0], GAMMA_IM: [0.0, 0.0]})

# Frequency labels at the first point, the last point and evenly spaced points between
key_idx = np.unique(np.linspace(0, len(df) - 1, N_LABELS).round().astype(int))
key_pts = locus.iloc[key_idx].reset_index(drop=True)
key_pts[LABEL] = [f"{f:.1f} GHz" for f in df[FREQUENCY].iloc[key_idx]]

# Resistance values printed on the real axis at the left crossing of each circle
r_labels = pd.DataFrame(
    {GAMMA_RE: [(r - 1) / (r + 1) for r in R_VALUES], GAMMA_IM: 0.0, LABEL: [f"{r:g}" for r in R_VALUES]}
)

# Each label sits beside its point, in the vertical or diagonal direction that stays farthest from the locus
# and from the resistance values (printed just below the real axis)
r_text = r_labels[[GAMMA_RE, GAMMA_IM]].to_numpy() + np.array([0.0, -0.06])
dense = np.linspace(0, len(locus) - 1, 10 * len(locus))
locus_dense = np.column_stack([np.interp(dense, np.arange(len(locus)), locus[c]) for c in (GAMMA_RE, GAMMA_IM)])
path = np.vstack([locus_dense, r_text, [[0.0, 0.0], [0.04, 0.0], [-0.04, 0.0], [0.0, 0.04], [0.0, -0.04]]])
# rough extent of a label on the chart: wide, and a little tall
text_span = np.array([[dx, dy] for dx in np.linspace(-0.12, 0.12, 13) for dy in (-0.03, -0.015, 0.0, 0.015, 0.03)])
directions = [(0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1), (1, 0), (-1, 0)]
spots = []
for point in key_pts[[GAMMA_RE, GAMMA_IM]].to_numpy():
    offsets = [reach * np.array(d) for reach in (0.08, 0.1, 0.12) for d in directions]
    # enough clearance is as good as more; among those, the nearest label wins
    score = [
        min(np.linalg.norm((point + o + text_span)[:, None, :] - path[None, :, :], axis=2).min(), 0.07)
        - 0.3 * np.linalg.norm(o)
        for o in offsets
    ]
    spots.append(point + offsets[int(np.argmax(score))])
    path = np.vstack([path, spots[-1] + text_span])  # later labels keep clear of this one
key_labels = key_pts.copy()
key_labels[[GAMMA_RE, GAMMA_IM]] = np.array(spots)

plot = (
    ggplot()
    + geom_path(aes(x=GAMMA_RE, y=GAMMA_IM, group=GROUP), data=r_circles, color=INK_SOFT, size=0.4, alpha=0.6)
    + geom_path(aes(x=GAMMA_RE, y=GAMMA_IM, group=GROUP), data=x_arcs, color=INK_SOFT, size=0.4, alpha=0.4)
    + geom_path(aes(x=GAMMA_RE, y=GAMMA_IM), data=boundary, color=INK, size=1.0)
    + geom_path(aes(x=GAMMA_RE, y=GAMMA_IM), data=real_axis, color=INK_SOFT, size=0.5)
    + geom_text(
        aes(x=GAMMA_RE, y=GAMMA_IM, label=LABEL), data=r_labels, color=INK_MUTED, size=8, nudge_y=-0.04, va="top"
    )
    + geom_path(aes(x=GAMMA_RE, y=GAMMA_IM), data=locus, color=IMPRINT_PALETTE[0], size=1.5)
    + geom_point(aes(x=GAMMA_RE, y=GAMMA_IM), data=locus, color=IMPRINT_PALETTE[0], size=2.5, alpha=0.65)
    + geom_point(aes(x=GAMMA_RE, y=GAMMA_IM), data=key_pts, shape="o", fill="none", color=INK, size=5, stroke=0.9)
    + geom_text(aes(x=GAMMA_RE, y=GAMMA_IM, label=LABEL), data=key_labels, color=INK, size=9, fontweight="bold")
    + annotate("point", x=0, y=0, color=IMPRINT_PALETTE[1], size=4)
    + coord_fixed(ratio=1, xlim=(-VIEW, VIEW), ylim=(-VIEW, VIEW))
    + scale_x_continuous(breaks=[])
    + scale_y_continuous(breaks=[])
    + labs(title="smith-chart-basic · python · plotnine · anyplot.ai", x="", y="")
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, ha="center", color=INK, fontweight="bold"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_title=element_text(color=INK),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
