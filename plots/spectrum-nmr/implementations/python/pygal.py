"""anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — hybrid-v3 sort; position 1 (#009E73) always first series
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns
CHEMICAL_SHIFT = "Chemical Shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity (a.u.)"  # role: intensity

# Data: synthetic 1H NMR spectrum of ethanol (CH3-CH2-OH); replace with your own table, e.g. df = pd.read_csv("nmr.csv")
rng = np.random.default_rng(42)
shift = np.linspace(0, 12, 6000)
w = 0.010  # Lorentzian half-width for multiplet peaks
j = 0.07  # J coupling in ppm


def lorentz(height, center, width):
    return height * width**2 / ((shift - center) ** 2 + width**2)


signal = lorentz(0.30, 0.00, 0.008)  # TMS reference singlet
for k, h in zip((-1, 0, 1), (0.50, 1.00, 0.50), strict=True):  # CH3 triplet, 1:2:1
    signal += lorentz(h, 1.18 + k * j, w)
for k, h in zip(
    (-1.5, -0.5, 0.5, 1.5), (0.1667, 0.5, 0.5, 0.1667), strict=True
):  # CH2 quartet, 1:3:3:1, area 2/3 of the triplet
    signal += lorentz(h, 3.69 + k * j, w)
signal += lorentz(0.445, 2.61, 0.015)  # OH singlet, area 1/3 of the triplet (CH3:CH2:OH = 3:2:1)
signal += rng.normal(0, 0.003, len(shift))  # subtle baseline noise

df = pd.DataFrame({CHEMICAL_SHIFT: shift, INTENSITY: np.clip(signal, 0, None)})

# Plot: reads only df and the constants above
cs_plot = df[CHEMICAL_SHIFT].to_numpy()
int_plot = df[INTENSITY].to_numpy()
cs_negated = -cs_plot  # negate x to reverse the axis (NMR convention: high ppm on left)

# Peak annotations with functional group labels
peak_info = [(0.00, "TMS"), (1.18, "CH₃ triplet"), (2.61, "OH"), (3.69, "CH₂ quartet")]

# Style — Imprint palette, theme-adaptive chrome, canonical 3200×1800 sizing
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=40,
    stroke_width=2.5,
)

# Chart — 3200×1800 landscape (canonical canvas for native-pixel pygal)
title = "Ethanol ¹H NMR · spectrum-nmr · python · pygal · anyplot.ai"
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    x_title=CHEMICAL_SHIFT,
    y_title=INTENSITY,
    show_dots=False,
    print_labels=True,
    print_values=False,
    show_x_guides=False,
    show_y_guides=True,
    show_legend=False,
    xrange=(-12.5, 0.8),
    range=(-0.02, 1.12),
    margin=35,
    margin_top=60,
    margin_bottom=80,
    margin_left=75,
    margin_right=300,
    tooltip_fancy_mode=True,
    tooltip_border_radius=8,
    x_value_formatter=lambda x: f"{abs(x):.1f}",
    y_value_formatter=lambda y: f"{y:.3f}",
    x_labels_major_every=2,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis > .line { stroke: transparent !important; }",
        "inline:.chart-background { rx: 0; ry: 0; }",
        f"inline:.text-overlay .series .label {{ font-size: 46px !important; fill: {INK} !important; font-weight: bold !important; }}",
    ],
)

# Spectrum line — stroke_style width=4 for crisp visibility at 3200×1800
spectrum_points = [(float(cs), float(inten)) for cs, inten in zip(cs_negated, int_plot, strict=False)]
chart.add("¹H NMR Spectrum", spectrum_points, stroke_style={"width": 4}, fill=False)

# Peak markers — search in downsampled arrays so dots snap to spectrum line
for ppm, group_name in peak_info:
    mask = np.abs(cs_plot - ppm) < 0.15
    region_idx = np.where(mask)[0]
    if region_idx.size == 0:  # no data near this peak: nothing to mark
        continue
    idx = int(region_idx[np.argmax(int_plot[region_idx])])
    peak_x = -float(cs_plot[idx])
    peak_y = float(int_plot[idx])
    label_text = f"{ppm:.2f}"
    legend_label = f"{group_name} ({ppm:.1f})"
    point = {
        "value": (peak_x, peak_y),
        "label": label_text,
        "formatter": lambda p: f"{abs(p[0]):.2f} ppm: {p[1]:.2f} a.u.",
    }
    chart.add(legend_label, [point], stroke=False, show_dots=True, dots_size=14)

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
