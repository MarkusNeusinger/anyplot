"""anyplot.ai
smith-chart-basic: Smith Chart for RF/Impedance
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks stops) for the frequency sweep, per theme
IMPRINT_SEQ_STOPS = (
    [(0, "#009E73"), (0.687, "#024582"), (1, "#351E45")]
    if THEME == "light"
    else [(0, "#6F7E20"), (0.21, "#009E73"), (1, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", IMPRINT_SEQ_STOPS)

# Constants
Z0 = 50  # reference impedance in ohms used to normalize Z
VSWR_LEVELS = [1.5, 2, 3]  # VSWR circles drawn around the matched center
RESISTANCE_VALUES = [0.2, 0.5, 1, 2, 5]  # normalized resistance circles
REACTANCE_VALUES = [0.2, 0.5, 1, 2, 5]  # normalized reactance arcs
LABELED_REACTANCE = [0.2, 0.5, 1]  # arcs whose value is printed at the boundary
N_KEY_POINTS = 5  # frequency labels along the locus

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
Z_REAL = "Resistance (ohm)"  # role: z_real
Z_IMAG = "Reactance (ohm)"  # role: z_imag

# Data: replace this block with your own table, for example df = pd.read_csv("s11_sweep.csv")
# Passive antenna feed, 1-6 GHz: a series R-L-C branch (10 ohm, 3 nH, 0.5 pF)
# in series with a parallel R-L-C resonance (120 ohm, 1 nH, 2 pF)
sweep_hz = np.linspace(1e9, 6e9, 101)
omega = 2 * np.pi * sweep_hz
z_series = 10 + 1j * omega * 3e-9 + 1 / (1j * omega * 0.5e-12)
z_parallel = 1 / (1 / 120 + 1 / (1j * omega * 1e-9) + 1j * omega * 2e-12)
z_load = z_series + z_parallel
df = pd.DataFrame({FREQUENCY: sweep_hz, Z_REAL: z_load.real, Z_IMAG: z_load.imag})

# Plot: reflection coefficient from the normalized impedance
z_norm = (df[Z_REAL] + 1j * df[Z_IMAG]).to_numpy() / Z0
gamma = (z_norm - 1) / (z_norm + 1)
freq_ghz = (df[FREQUENCY] / 1e9).to_numpy()

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
ax.set_axis_off()

grid_style = {"color": INK_MUTED, "linewidth": 0.7, "alpha": 0.4}

# Constant resistance circles, clipped to the unit disk
theta = np.linspace(0, 2 * np.pi, 500)
for r in [0, *RESISTANCE_VALUES]:
    center = r / (r + 1)
    radius = 1 / (r + 1)
    x_c = center + radius * np.cos(theta)
    y_c = radius * np.sin(theta)
    inside = x_c**2 + y_c**2 <= 1.001
    ax.plot(np.where(inside, x_c, np.nan), np.where(inside, y_c, np.nan), **grid_style)
    if r > 0:
        # Value sits on its own circle, at the circle's crossing of the real axis (left side)
        ax.text(center - radius, -0.025, f"{r:g}", fontsize=8, color=INK_SOFT, ha="center", va="top")

# Constant reactance arcs, clipped to the unit disk
for x in REACTANCE_VALUES:
    radius = 1 / x
    # Full arc circles centered at (1, ±1/x); the mask keeps the part inside the unit disk
    x_arc = 1 + radius * np.cos(theta)
    for y_arc in (radius + radius * np.sin(theta), -radius + radius * np.sin(theta)):
        inside = x_arc**2 + y_arc**2 <= 1.001
        ax.plot(np.where(inside, x_arc, np.nan), np.where(inside, y_arc, np.nan), **grid_style)
    if x in LABELED_REACTANCE:
        # The arc meets the boundary at angle 2*arctan(1/x); the value sits just outside
        angle = 2 * np.arctan(1 / x)
        lx, ly = np.cos(angle), np.sin(angle)
        ax.text(lx * 1.07, ly * 1.07, f"+j{x:g}", fontsize=8, color=INK_SOFT, ha="center", va="center")
        ax.text(lx * 1.07, -ly * 1.07, f"-j{x:g}", fontsize=8, color=INK_SOFT, ha="center", va="center")

# Real axis and unit circle boundary (|gamma| = 1)
ax.axhline(y=0, **grid_style)
ax.plot(np.cos(theta), np.sin(theta), color=INK_SOFT, linewidth=1.5)

# VSWR circles as matplotlib patches
for vswr in VSWR_LEVELS:
    gamma_mag = (vswr - 1) / (vswr + 1)
    ax.add_patch(
        mpatches.Circle(
            (0, 0), gamma_mag, fill=False, linestyle="--", edgecolor=IMPRINT_PALETTE[1], linewidth=1.2, alpha=0.7
        )
    )
    ax.text(
        0,
        gamma_mag + 0.02,
        f"VSWR {vswr:g}",
        fontsize=8,
        color=IMPRINT_PALETTE[1],
        ha="center",
        va="bottom",
        alpha=0.95,
    )

# Matched condition marker at the chart center
ax.plot(0, 0, "o", color=IMPRINT_PALETTE[0], markeredgecolor=PAGE_BG, markersize=8, zorder=6)

# Impedance locus: one connected curve colored by frequency
points = np.array([gamma.real, gamma.imag]).T.reshape(-1, 1, 2)
segments = np.concatenate([points[:-1], points[1:]], axis=1)
norm = Normalize(vmin=freq_ghz.min(), vmax=freq_ghz.max())
lc = LineCollection(segments, cmap=imprint_seq, norm=norm, linewidth=3, capstyle="round", zorder=5)
lc.set_array(freq_ghz[:-1])
ax.add_collection(lc)

# Key frequency points, labeled and tied to the locus by arrows
key_indices = np.linspace(0, len(df) - 1, N_KEY_POINTS).astype(int)
ax.scatter(
    gamma.real[key_indices],
    gamma.imag[key_indices],
    c=freq_ghz[key_indices],
    cmap=imprint_seq,
    norm=norm,
    s=45,
    edgecolors=PAGE_BG,
    linewidths=0.8,
    zorder=7,
)
# Label offsets in points, one per key point in sweep order, chosen to clear the locus
LABEL_OFFSETS = [(15, -36), (0, -42), (60, -35), (-30, -45), (45, 35)]
for idx, offset in zip(key_indices, LABEL_OFFSETS, strict=False):
    gx, gy = gamma.real[idx], gamma.imag[idx]
    ax.annotate(
        f"{freq_ghz[idx]:.1f} GHz",
        (gx, gy),
        xytext=offset,
        textcoords="offset points",
        fontsize=8,
        color=INK,
        ha="center",
        va="center",
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 0.8},
        bbox={"boxstyle": "round,pad=0.15", "facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.8},
        zorder=10,
    )

# Frequency colorbar
cbar = fig.colorbar(lc, ax=ax, shrink=0.7, pad=0.01, fraction=0.04)
cbar.set_label("Frequency (GHz)", fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, labelcolor=INK_SOFT, color=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

ax.set_xlim(-1.15, 1.15)
ax.set_ylim(-1.15, 1.15)
ax.set_title("smith-chart-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

# Legend
legend_handles = [
    Line2D([], [], marker="o", linestyle="", color=IMPRINT_PALETTE[0], markersize=7, label="Matched (Z = Z₀)"),
    Line2D([], [], linestyle="--", color=IMPRINT_PALETTE[1], linewidth=1.2, label="VSWR circles"),
]
leg = ax.legend(handles=legend_handles, fontsize=8, loc="upper left", bbox_to_anchor=(0.0, 1.0))
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.02, right=0.92, top=0.94, bottom=0.02)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
