"""anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: plotnine 0.15.5 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import sys


# This file is named 'plotnine.py' — remove its directory from sys.path so the
# 'plotnine' library is found in site-packages instead of looping back here.
_d = os.path.dirname(os.path.abspath(__file__))
if _d in sys.path:
    sys.path.remove(_d)
del _d

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_x_reverse,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

# Title with length-aware fontsize
title = "\xb9H NMR of Ethanol · spectrum-nmr · python · plotnine · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12

# Constants
MULTIPLET_GAP = 0.3  # lines closer than this (ppm) belong to one multiplet
PEAK_MIN = 0.1  # a line must reach this share of the tallest line to count as a peak
PEAK_WINDOW = 61  # points; a line is the highest point in this window, so noise ripples on a flank are no peaks
REFERENCE_WIDTH = 0.05  # a signal this close to 0 ppm is the TMS reference
MULTIPLICITY = {1: "singlet", 2: "doublet", 3: "triplet", 4: "quartet"}
ASSIGNMENT = {1: "OH", 3: "CH₃", 4: "CH₂"}  # ethanol: group by splitting pattern

# Columns: set these to your table's column names
CHEMICAL_SHIFT = "Chemical Shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity"  # role: intensity
PEAK_LABEL = "Peak label"  # role: extra
LABEL_Y = "Label height"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Synthetic 1H NMR spectrum of ethanol (CH3CH2OH): Lorentzian lines
np.random.seed(42)
shift = np.linspace(-0.5, 5.0, 6000)
width = 0.015  # Lorentzian half-width of a line
j_coupling = 0.07  # spacing of the lines inside a multiplet
# (centre, amplitude) of each line: TMS singlet, CH3 triplet 1:2:1, OH singlet, CH2 quartet 1:3:3:1
lines = [(0.0, 0.4)]
lines += [(1.18 + k * j_coupling, a) for k, a in zip((-1, 0, 1), (0.7, 1.4, 0.7), strict=True)]
lines += [(2.61, 0.55)]
lines += [(3.69 + k * j_coupling, a) for k, a in zip((-1.5, -0.5, 0.5, 1.5), (0.35, 1.05, 1.05, 0.35), strict=True)]
signal = np.zeros_like(shift)
for centre, amplitude in lines:
    w = 0.012 if centre == 0.0 else width
    signal += amplitude * w**2 / ((shift - centre) ** 2 + w**2)
signal += np.random.normal(0, 0.003, len(shift))  # slight baseline noise
df = pd.DataFrame({CHEMICAL_SHIFT: shift, INTENSITY: np.maximum(signal, 0)})

# Plot: reads only df and the constants above
x_lo, x_hi = df[CHEMICAL_SHIFT].min(), df[CHEMICAL_SHIFT].max()
y_top = df[INTENSITY].max()

# Peak picking: local maxima above the threshold, grouped into multiplets
ppm = df[CHEMICAL_SHIFT].to_numpy()
height = df[INTENSITY].to_numpy()
local_max = df[INTENSITY].rolling(PEAK_WINDOW, center=True).max().to_numpy()  # highest point within the window
is_peak = (height == local_max) & (height > PEAK_MIN * y_top)
line_ppm = ppm[is_peak]
line_height = height[is_peak]
splits = np.flatnonzero(np.diff(line_ppm) > MULTIPLET_GAP) + 1
rows = []
for members, heights in zip(np.split(line_ppm, splits), np.split(line_height, splits), strict=True):
    centre = members.mean()
    is_reference = abs(centre) < REFERENCE_WIDTH
    if is_reference:
        text = f"TMS\n{round(centre, 2) + 0.0:.2f}"  # + 0.0 turns -0.00 into 0.00
    else:
        name = ASSIGNMENT.get(len(members), "")
        pattern = MULTIPLICITY.get(len(members), f"{len(members)} lines")
        text = f"{name} ({pattern})\n{centre:.2f} ppm" if name else f"{pattern}\n{centre:.2f} ppm"
    top = heights.max()
    rows.append(
        {
            CHEMICAL_SHIFT: centre,
            INTENSITY: top,
            LABEL_Y: top + (0.05 if is_reference else 0.08) * y_top,
            PEAK_LABEL: text,
            "reference": is_reference,
        }
    )
peaks = pd.DataFrame(rows)
main_peaks = peaks[~peaks["reference"]]
ref_peaks = peaks[peaks["reference"]]

plot = (
    ggplot(df, aes(x=CHEMICAL_SHIFT, y=INTENSITY))
    + geom_area(fill=BRAND, alpha=0.08)
    + geom_vline(
        data=main_peaks,
        mapping=aes(xintercept=CHEMICAL_SHIFT),
        color=BRAND,
        alpha=0.12,
        size=0.5,
        linetype="dashed",
        inherit_aes=False,
    )
    + geom_line(color=BRAND, size=1.0)
    + geom_point(
        data=peaks, mapping=aes(x=CHEMICAL_SHIFT, y=INTENSITY), color=BRAND, size=2.5, shape="o", inherit_aes=False
    )
    + geom_segment(
        data=peaks,
        mapping=aes(x=CHEMICAL_SHIFT, xend=CHEMICAL_SHIFT, y=INTENSITY, yend=LABEL_Y),
        color=INK_SOFT,
        size=0.4,
        linetype="dotted",
        inherit_aes=False,
    )
    + geom_text(
        data=main_peaks,
        mapping=aes(x=CHEMICAL_SHIFT, y=LABEL_Y, label=PEAK_LABEL),
        size=3.5,
        color=INK,
        fontweight="bold",
        va="bottom",
        ha="center",
        inherit_aes=False,
    )
    + geom_text(
        data=ref_peaks,
        mapping=aes(x=CHEMICAL_SHIFT, y=LABEL_Y, label=PEAK_LABEL),
        size=3.0,
        color=INK_SOFT,
        va="bottom",
        ha="center",
        inherit_aes=False,
    )
    + annotate(
        "text",
        x=x_hi - 0.08 * (x_hi - x_lo),
        y=0.02 * y_top,
        label="baseline",
        size=3.0,
        color=INK_MUTED,
        fontstyle="italic",
    )
    + scale_x_reverse(limits=(x_hi, x_lo))
    + scale_y_continuous(breaks=[], limits=(-0.03 * y_top, 1.23 * y_top))
    + coord_cartesian(expand=False)
    + labs(x=CHEMICAL_SHIFT, y=INTENSITY, title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 8}),
        axis_title_y=element_text(size=10, color=INK_MUTED),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_ticks_major_y=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_line_y=element_blank(),
        plot_title=element_text(size=title_fontsize, color=INK, margin={"b": 8}),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        panel_border=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        plot_margin=0.04,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
