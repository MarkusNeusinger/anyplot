"""anyplot.ai
smith-chart-basic: Smith Chart for RF/Impedance
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
LOCUS_COLOR = IMPRINT_PALETTE[0]  # impedance locus
REACT_COLOR = IMPRINT_PALETTE[1]  # reactance arcs
VSWR_COLOR = IMPRINT_PALETTE[2]  # VSWR reference circle

# Apply seaborn theme for chrome elements
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
Z0 = 50  # reference impedance in ohms
VSWR = 3  # reference standing-wave ratio drawn as a constant-|Γ| circle
N_KEY_POINTS = 5  # frequency labels along the locus
R_PARALLEL = 90  # parallel resistance in ohms
L_PARALLEL = 2e-9  # parallel inductance in henries
C_PARALLEL = 1.2e-12  # parallel capacitance in farads
C_SERIES = 5e-12  # series feed capacitance in farads
GAMMA_REAL = "Real(Γ)"  # derived locus column: reflection coefficient, real part
GAMMA_IMAG = "Imag(Γ)"  # derived locus column: reflection coefficient, imaginary part

# Columns: set these to your table's column names
FREQUENCY = "Frequency (GHz)"  # role: frequency
Z_REAL = "Resistance (Ω)"  # role: z_real
Z_IMAG = "Reactance (Ω)"  # role: z_imag

# Data: replace this block with your own table, for example df = pd.read_csv("s11.csv")
# Antenna impedance sweep 1–6 GHz: R, L and C in parallel, fed through a series capacitor
freq_ghz = np.linspace(1, 6, 100)
omega = 2 * np.pi * freq_ghz * 1e9
z_load = 1 / (1 / R_PARALLEL + 1 / (1j * omega * L_PARALLEL) + 1j * omega * C_PARALLEL) + 1 / (1j * omega * C_SERIES)
df = pd.DataFrame({FREQUENCY: freq_ghz, Z_REAL: z_load.real, Z_IMAG: z_load.imag})

# Plot: reads only df and the constants above
z_norm = (df[Z_REAL].to_numpy() + 1j * df[Z_IMAG].to_numpy()) / Z0
gamma = (z_norm - 1) / (z_norm + 1)
locus = pd.DataFrame({GAMMA_REAL: gamma.real, GAMMA_IMAG: gamma.imag, FREQUENCY: df[FREQUENCY]})

# Square canvas (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Smith chart grid — constant resistance circles, all touching the point (1, 0)
theta = np.linspace(0, 2 * np.pi, 400)
for r in [0.2, 0.5, 1, 2, 5]:
    cx = r / (r + 1) + np.cos(theta) / (r + 1)
    cy = np.sin(theta) / (r + 1)
    ax.plot(cx, cy, color=INK_SOFT, linewidth=0.8, alpha=0.6, zorder=1)
    ax.text((r - 1) / (r + 1) + 0.015, 0.02, f"r={r}", fontsize=8, color=INK_SOFT, ha="left", va="bottom", zorder=2)

# Constant reactance arcs: Γ of z = r + jx for r from 0 (boundary) to infinity (the point (1, 0))
r_sweep = np.tan(np.linspace(0, np.pi / 2 - 1e-6, 400))
for x in [0.2, 0.5, 1, 2, 5]:
    for sign in (1, -1):
        g_arc = (r_sweep + 1j * sign * x - 1) / (r_sweep + 1j * sign * x + 1)
        ax.plot(g_arc.real, g_arc.imag, color=REACT_COLOR, linewidth=0.8, alpha=0.6, zorder=1)

    # Values just outside the arc's end on the boundary, skipping ±5 where the ends crowd together
    if x <= 2:
        end = (1j * x - 1) / (1j * x + 1)
        for sign, text in ((1, f"x={x}"), (-1, f"x=−{x}")):
            pos = 1.04 * (end.real + 1j * sign * end.imag)
            ha = "right" if pos.real < -0.2 else "left" if pos.real > 0.2 else "center"
            va = "center" if abs(pos.imag) < 0.95 else "bottom" if pos.imag > 0 else "top"
            ax.text(pos.real, pos.imag, text, fontsize=8, color=REACT_COLOR, ha=ha, va=va, fontweight="bold")

# Unit circle boundary and real axis
ax.plot(np.cos(theta), np.sin(theta), color=INK_SOFT, linewidth=1.5, zorder=1)
ax.plot([-1, 1], [0, 0], color=INK_SOFT, linewidth=1.0, alpha=0.6, zorder=1)

# VSWR circle: constant |Γ| = (VSWR - 1) / (VSWR + 1)
vswr_r = (VSWR - 1) / (VSWR + 1)
ax.plot(vswr_r * np.cos(theta), vswr_r * np.sin(theta), "--", color=VSWR_COLOR, linewidth=1.5, zorder=2)
ax.text(
    0.36,
    0.38,
    f"VSWR {VSWR}:1",
    fontsize=8,
    color=VSWR_COLOR,
    fontweight="bold",
    zorder=3,
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
)

# Impedance locus in frequency order: one connected curve, solid color
sns.lineplot(data=locus, x=GAMMA_REAL, y=GAMMA_IMAG, sort=False, color=LOCUS_COLOR, linewidth=2.5, ax=ax, zorder=5)

# Key frequency markers, outlined in the page color for contrast against the locus
key_pos = np.unique(np.linspace(0, len(locus) - 1, N_KEY_POINTS).astype(int))
markers = locus.iloc[key_pos]
sns.scatterplot(
    data=markers,
    x=GAMMA_REAL,
    y=GAMMA_IMAG,
    s=100,
    color=INK,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    ax=ax,
    zorder=10,
    legend=False,
)

# Frequency annotations: offsets in points, taken in order along the sweep
label_offsets = [(9, -2), (-9, 7), (-10, 0), (9, -8), (-4, -15)]
for i, (_, row) in enumerate(markers.iterrows()):
    ox, oy = label_offsets[i]
    ax.annotate(
        f"{row[FREQUENCY]:.1f} GHz",
        (row[GAMMA_REAL], row[GAMMA_IMAG]),
        textcoords="offset points",
        xytext=(ox, oy),
        ha="right" if ox < 0 else "left",
        va="center",
        fontsize=8,
        fontweight="bold",
        color=INK,
        zorder=11,
    )

# Center marker — matched condition Z = Z₀
ax.scatter([0], [0], s=80, color=INK, marker="+", linewidths=2, zorder=10)
ax.annotate("Z₀ (50 Ω)", (0, 0), textcoords="offset points", xytext=(6, -12), fontsize=8, color=INK)

# Style: the Smith grid replaces the Cartesian frame
ax.set_xlim(-1.12, 1.12)
ax.set_ylim(-1.12, 1.12)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("smith-chart-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

# Legend below the chart
ax.plot([], [], color=INK_SOFT, linewidth=0.8, alpha=0.6, label="Constant R circles")
ax.plot([], [], color=REACT_COLOR, linewidth=0.8, alpha=0.6, label="Constant X arcs")
ax.plot([], [], color=VSWR_COLOR, linewidth=1.5, linestyle="--", label=f"VSWR {VSWR}:1 circle")
ax.plot([], [], color=LOCUS_COLOR, linewidth=2.5, label="Impedance locus")
legend = ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2, fontsize=8, framealpha=0.9)
for text in legend.get_texts():
    text.set_color(INK)

plt.tight_layout()

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
