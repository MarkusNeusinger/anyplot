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
from scipy.signal import find_peaks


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
SPLITTING = {1: "singlet", 3: "triplet", 4: "quartet"}  # lines per multiplet -> name
GROUP_NAMES = {1.18: "CH₃", 3.69: "CH₂", 2.61: "OH"}  # assignment of each signal in ethanol
MIN_LINE = 0.05  # a line stands out from its surroundings by this share of the tallest line
MULTIPLET_GAP = 0.2  # ppm; lines closer than this belong to one multiplet

# Columns: set these to your table's column names
CHEMICAL_SHIFT = "Chemical Shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity"  # role: intensity

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
np.random.seed(42)
shift = np.linspace(-0.5, 5.0, 6000)
width = 0.015  # Lorentzian line width
j_coupling = 0.07


def lorentz(center, height, w=width):
    return height * w**2 / ((shift - center) ** 2 + w**2)


signal = lorentz(0.0, 0.4, 0.012)  # TMS reference singlet
signal += lorentz(1.18 - j_coupling, 0.7) + lorentz(1.18, 1.4) + lorentz(1.18 + j_coupling, 0.7)  # CH3 triplet 1:2:1
for k, h in zip((-1.5, -0.5, 0.5, 1.5), (0.35, 1.05, 1.05, 0.35), strict=True):  # CH2 quartet 1:3:3:1
    signal += lorentz(3.69 + k * j_coupling, h)
signal += lorentz(2.61, 0.55)  # OH singlet
signal += np.random.normal(0, 0.003, len(shift))

df = pd.DataFrame({CHEMICAL_SHIFT: shift, INTENSITY: np.maximum(signal, 0)})

# Plot: reads only df and the constants above
x_min, x_max = df[CHEMICAL_SHIFT].min(), df[CHEMICAL_SHIFT].max()
y_min, y_max = df[INTENSITY].min(), df[INTENSITY].max()
span = y_max - y_min

# Resolve the lines from df, group them into multiplets and mark each at its tallest line
line_idx, _ = find_peaks(df[INTENSITY].to_numpy(), prominence=MIN_LINE * span)
line_x = df[CHEMICAL_SHIFT].to_numpy()[line_idx]
line_y = df[INTENSITY].to_numpy()[line_idx]
breaks_at = np.flatnonzero(np.diff(line_x) > MULTIPLET_GAP) + 1
rows = []
for xs, ys in zip(np.split(line_x, breaks_at), np.split(line_y, breaks_at), strict=True):
    centre = round(float(xs.mean()), 2) + 0.0
    tallest = int(np.argmax(ys))
    is_ref = bool(xs.min() == line_x.min())  # TMS: the line at the lowest shift
    name = (
        "TMS"
        if is_ref
        else f"{GROUP_NAMES[min(GROUP_NAMES, key=lambda k: abs(k - centre))]} ({SPLITTING.get(len(xs), 'multiplet')})"
    )
    rows.append(
        {
            "px": xs[tallest],
            "py": ys[tallest],
            "ly": ys[tallest] + 0.07 * span,
            "label": f"{name}\n{centre:.2f} ppm",
            "ref": is_ref,
        }
    )
peaks = pd.DataFrame(rows)
main_peaks = peaks[~peaks["ref"]]
ref_peaks = peaks[peaks["ref"]]

plot = (
    ggplot(df, aes(x=CHEMICAL_SHIFT, y=INTENSITY))
    + geom_area(fill=BRAND, alpha=0.08)
    + geom_vline(data=main_peaks, mapping=aes(xintercept="px"), color=BRAND, alpha=0.12, size=0.5, linetype="dashed")
    + geom_line(color=BRAND, size=1.0)
    + geom_point(data=peaks, mapping=aes(x="px", y="py"), color=BRAND, size=2.5, shape="o")
    + geom_segment(
        data=peaks, mapping=aes(x="px", xend="px", y="py", yend="ly"), color=INK_SOFT, size=0.4, linetype="dotted"
    )
    + geom_text(
        data=main_peaks,
        mapping=aes(x="px", y="ly", label="label"),
        size=9,
        color=INK,
        fontweight="bold",
        va="bottom",
        ha="center",
    )
    + geom_text(
        data=ref_peaks, mapping=aes(x="px", y="ly", label="label"), size=9, color=INK_SOFT, va="bottom", ha="center"
    )
    + annotate(
        "text",
        x=x_max - 0.08 * (x_max - x_min),
        y=y_min + 0.06 * span,
        label="baseline",
        size=8,
        color=INK_MUTED,
        fontstyle="italic",
    )
    + scale_x_reverse(limits=(x_max, x_min))
    + scale_y_continuous(breaks=[], limits=(y_min - 0.03 * span, y_min + 1.4 * span))
    + coord_cartesian(expand=False)
    + labs(title=title)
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
