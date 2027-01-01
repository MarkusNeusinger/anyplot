"""anyplot.ai
audiogram-clinical: Clinical Audiogram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import sys


sys.path.pop(0)  # prevent this file (plotnine.py) from shadowing the plotnine library

import math
import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_linetype_manual,
    scale_shape_manual,
    scale_x_log10,
    scale_y_reverse,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Audiogram uses strict clinical color conventions (semantic exception, Imprint members)
RIGHT_COLOR = "#AE3030"  # Imprint matte red - right ear standard
LEFT_COLOR = "#4467A3"  # Imprint blue - left ear standard

# Constants
OCTAVES = [125, 250, 500, 1000, 2000, 4000, 8000]  # standard audiometric test frequencies
OCTAVE_LABELS = ["125", "250", "500", "1k", "2k", "4k", "8k"]
FREQ_LIMITS = (100, 16000)  # one octave of headroom right of 8 kHz for the band labels
LABEL_SPAN = 8000  # gridlines stop here so the band names stand clear of them
LEVEL_LIMITS = (-10, 120)  # dB HL, standard audiogram range
SEVERITY = ["Normal", "Mild", "Moderate", "Mod. Severe", "Severe", "Profound"]
SEVERITY_EDGES = [-10, 25, 40, 55, 70, 90, 120]  # dB HL boundaries of the six bands
LEVEL_TICKS = list(range(-10, 130, 10))  # gridline every 10 dB
SPEECH_RANGE = (500, 4000)  # Hz, clinically critical for speech intelligibility
# Opaque Imprint tints (green, ochre, red) for the ordered severity bands, Normal to Profound
if THEME == "light":
    BAND_FILLS = ["#D4EADE", "#E1E6D5", "#ECDFCA", "#E9D2BF", "#E5C4B7", "#E0B4AF"]
else:
    BAND_FILLS = ["#162B23", "#272B1D", "#33291A", "#3F2A1C", "#48261E", "#562221"]
BAND_NAMES = ["Normal", "Mild", "Moderate", "Mod.\nSevere", "Severe", "Profound"]  # two lines where long
# One octave as wide as 20 dB is high: panel aspect (height / width) from the axis spans
ASPECT = ((LEVEL_LIMITS[1] - LEVEL_LIMITS[0]) / 20) / math.log2(FREQ_LIMITS[1] / FREQ_LIMITS[0])

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
THRESHOLD_RIGHT = "Right Ear (O)"  # role: threshold_right
THRESHOLD_LEFT = "Left Ear (X)"  # role: threshold_left
EAR = "Ear"  # role: extra
LEVEL = "Hearing Level (dB HL)"  # role: extra
BAND = "Severity"  # role: extra
XMIN, XMAX, YMIN, YMAX = "xmin", "xmax", "ymin", "ymax"  # role: extra
LABEL_X, LABEL_Y, LABEL = "label_x", "label_y", "label"  # role: extra

# Data: noise-induced high-frequency sensorineural hearing loss; replace with your own table
df = pd.DataFrame(
    {
        FREQUENCY: [125, 250, 500, 1000, 2000, 4000, 8000],
        THRESHOLD_RIGHT: [10, 10, 15, 20, 30, 55, 65],
        THRESHOLD_LEFT: [15, 15, 20, 25, 40, 60, 75],
    }
)

# Plot: reads only df and the constants above
long = df.melt(id_vars=FREQUENCY, var_name=EAR, value_name=LEVEL)
ears = [THRESHOLD_RIGHT, THRESHOLD_LEFT]

# Severity bands span the full frequency width
bands = pd.DataFrame(
    {XMIN: FREQ_LIMITS[0], XMAX: FREQ_LIMITS[1], YMIN: SEVERITY_EDGES[:-1], YMAX: SEVERITY_EDGES[1:], BAND: SEVERITY}
)
band_labels = pd.DataFrame({LABEL_X: LABEL_SPAN * 1.1, LABEL_Y: (bands[YMIN] + bands[YMAX]) / 2, LABEL: BAND_NAMES})
# Gridlines drawn above the bands; horizontal ones stop before the band-name strip
vgrid = pd.DataFrame({XMIN: OCTAVES, XMAX: OCTAVES, YMIN: LEVEL_LIMITS[0], YMAX: LEVEL_LIMITS[1]})
hgrid = pd.DataFrame({XMIN: FREQ_LIMITS[0], XMAX: LABEL_SPAN, YMIN: LEVEL_TICKS, YMAX: LEVEL_TICKS})
speech_line = pd.DataFrame({XMIN: [SPEECH_RANGE[0]], XMAX: [SPEECH_RANGE[1]], YMIN: [-3], YMAX: [-3]})
speech_label = pd.DataFrame(
    {LABEL_X: [(SPEECH_RANGE[0] * SPEECH_RANGE[1]) ** 0.5], LABEL_Y: [LEVEL_LIMITS[0] + 3.5], LABEL: ["Speech range"]}
)

# Title font scaling
title = "audiogram-clinical · python · plotnine · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

plot = (
    ggplot(long, aes(x=FREQUENCY, y=LEVEL))
    # Severity shading (drawn first so data sits on top)
    + geom_rect(data=bands, mapping=aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=BAND), inherit_aes=False)
    + scale_fill_manual(values=dict(zip(SEVERITY, BAND_FILLS)), limits=SEVERITY)
    + guides(fill=False)
    # Gridlines on top of the opaque bands
    + geom_segment(
        data=vgrid,
        mapping=aes(x=XMIN, xend=XMAX, y=YMIN, yend=YMAX),
        inherit_aes=False,
        color=INK_SOFT,
        size=0.3,
        alpha=0.5,
    )
    + geom_segment(
        data=hgrid,
        mapping=aes(x=XMIN, xend=XMAX, y=YMIN, yend=YMAX),
        inherit_aes=False,
        color=INK_SOFT,
        size=0.3,
        alpha=0.5,
    )
    # Speech frequency range: a thin line under its name, no tint
    + geom_segment(
        data=speech_line, mapping=aes(x=XMIN, xend=XMAX, y=YMIN, yend=YMAX), inherit_aes=False, color=INK_SOFT, size=0.7
    )
    # Connecting lines per ear
    + geom_line(aes(color=EAR, linetype=EAR), size=1.0)
    # Threshold markers: O for right, X for left
    + geom_point(aes(color=EAR, shape=EAR), size=4.5, stroke=0.9)
    # Severity band names in the strip right of 8 kHz
    + geom_text(
        data=band_labels,
        mapping=aes(x=LABEL_X, y=LABEL_Y, label=LABEL),
        inherit_aes=False,
        size=8,
        color=INK_MUTED,
        ha="left",
        lineheight=0.9,
    )
    # Speech range label near top of band (inverted axis: the lowest dB value is at the top)
    + geom_text(
        data=speech_label,
        mapping=aes(x=LABEL_X, y=LABEL_Y, label=LABEL),
        inherit_aes=False,
        size=8,
        color=INK_MUTED,
        ha="center",
    )
    # Color: right=red, left=blue (clinical convention); same name merges legend entries
    + scale_color_manual(values=dict(zip(ears, [RIGHT_COLOR, LEFT_COLOR])), limits=ears, name=" ")
    + scale_shape_manual(values=dict(zip(ears, ["o", "x"])), limits=ears, name=" ")
    + scale_linetype_manual(values=dict(zip(ears, ["solid", "dashed"])), limits=ears, name=" ")
    # Logarithmic frequency axis with standard audiometric ticks
    + scale_x_log10(breaks=OCTAVES, labels=OCTAVE_LABELS, limits=FREQ_LIMITS, expand=(0, 0))
    # Inverted hearing level axis: 0 dB at top, loss increases downward
    + scale_y_reverse(limits=LEVEL_LIMITS[::-1], breaks=LEVEL_TICKS, expand=(0, 0))
    + labs(title=title)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(size=7),
        plot_title=element_text(size=title_fontsize, color=INK, weight="bold"),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=None),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_rect(color=INK_SOFT, fill=None, size=0.5),
        legend_position="top",
        legend_direction="horizontal",
        aspect_ratio=ASPECT,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
