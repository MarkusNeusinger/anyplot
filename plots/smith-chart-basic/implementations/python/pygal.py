"""anyplot.ai
smith-chart-basic: Smith Chart for RF/Impedance
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "#C9C6BB" if THEME == "light" else "#4A4A44"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
Z0 = 50  # reference impedance (ohms) used to normalize Z
R_CIRCLES = [0, 0.2, 0.5, 1, 2, 5]  # constant normalized resistance circles
X_ARCS = [0.2, 0.5, 1, 2, 5]  # constant normalized reactance arcs (drawn for +x and -x)

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
Z_REAL = "Resistance (ohm)"  # role: z_real
Z_IMAG = "Reactance (ohm)"  # role: z_imag

# Data: replace this block with your own table, for example df = pd.read_csv("s11_sweep.csv")
# Probe-fed patch antenna sweep 1-6 GHz: 80 ohm, 2 nH and 1 pF in parallel, plus 1.5 nH in series
freqs = np.linspace(1e9, 6e9, 101)
omega = 2 * np.pi * freqs
z_model = 1j * omega * 1.5e-9 + 1 / (1 / 80 + 1 / (1j * omega * 2e-9) + 1j * omega * 1e-12)
df = pd.DataFrame({FREQUENCY: freqs, Z_REAL: z_model.real, Z_IMAG: z_model.imag})

# Plot: reads only df and the constants above
z_load = df[Z_REAL] + 1j * df[Z_IMAG]
gamma = (z_load - Z0) / (z_load + Z0)

# Hover text of each locus point: frequency and impedance, no chart coordinates
locus = [
    {
        "value": (float(g.real), float(g.imag)),
        "formatter": lambda _, f=f, z=z: (
            f"{f / 1e9:.2f} GHz, Z = {z.real:.1f} {'+' if z.imag >= 0 else '-'} j{abs(z.imag):.1f} \u03a9"
        ),
    }
    for g, f, z in zip(gamma, df[FREQUENCY], z_load, strict=True)
]

# Frequency labels at the first, middle and last point of the sweep, each tied to its marker
key_rows = [0, len(df) // 2, len(df) - 1]
key_points = [
    {
        "value": locus[i]["value"],
        "label": f"{round(df[FREQUENCY].iloc[i] / 1e9, 1):g} GHz",
        "formatter": locus[i]["formatter"],
    }
    for i in key_rows
]

# Smith grid in the gamma plane: Gamma = (z - 1) / (z + 1), sampled densely so curves are smooth
sweep = np.tan(np.linspace(0, np.pi / 2, 600, endpoint=False))  # 0 .. very large, dense near 0
theta = np.linspace(0, 2 * np.pi, 361)
unit_circle = [(float(np.cos(t)), float(np.sin(t))) for t in theta]

r_grid = []
for r in R_CIRCLES:
    centre, radius = r / (r + 1), 1 / (r + 1)
    r_grid += [(float(centre + radius * np.cos(t)), float(radius * np.sin(t))) for t in theta]
    r_grid.append((None, None))

x_grid = []
for x in X_ARCS:
    for sign in (1, -1):
        z = sweep + 1j * sign * x
        g = (z - 1) / (z + 1)
        x_grid += [(float(v.real), float(v.imag)) for v in g] + [(1.0, 0.0), (None, None)]

# Style
title = "smith-chart-basic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=(IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], INK_SOFT, GRID, GRID, INK_SOFT),
    title_font_size=66,
    value_font_size=56,
    value_label_font_size=56,
    value_colors=(INK,) * 6,
    stroke_width=3,
    tooltip_font_size=44,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    print_labels=True,
    allow_interruptions=True,
    range=(-1.1, 1.1),
    xrange=(-1.1, 1.1),
    margin_left=105,
    margin_right=105,
    margin_top=20,
    margin_bottom=120,
    truncate_label=-1,
)

# Data series first so the locus is brand green and the key points take position 2
chart.add("Antenna Z(f)", locus, show_dots=True, dots_size=5, stroke_width=6)
chart.add("Key frequencies", key_points, show_dots=True, dots_size=14, stroke=False)
# Structural layer: boundary |Gamma| = 1, resistance circles, reactance arcs, real axis
chart.add("Boundary |Γ| = 1", unit_circle, show_dots=False, stroke_width=4)
chart.add("Constant resistance", r_grid, show_dots=False, stroke_width=2)
chart.add("Constant reactance", x_grid, show_dots=False, stroke_width=2)
chart.add("Real axis", [(-1.0, 0.0), (1.0, 0.0)], show_dots=False, stroke_width=2)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
