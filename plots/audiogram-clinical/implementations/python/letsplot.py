"""anyplot.ai
audiogram-clinical: Clinical Audiogram
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
# element_line has no alpha argument; lets-plot reads it from an rgba() color (INK at 15 %)
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: clinical conventions that hold for any audiogram
RIGHT_COLOR = IMPRINT_PALETTE[4]  # semantic: red = right ear
LEFT_COLOR = IMPRINT_PALETTE[2]  # semantic: blue = left ear
DB_RANGE = (-10, 120)  # dB HL axis range
# Severity bands: label, upper edge (dB HL), Imprint tint, opacity; each starts where the previous ends
BANDS = [
    ("Normal", 25, IMPRINT_PALETTE[0], 0.08),
    ("Mild", 40, IMPRINT_PALETTE[7], 0.10),
    ("Moderate", 55, IMPRINT_PALETTE[3], 0.12),
    ("Mod. Severe", 70, IMPRINT_PALETTE[3], 0.16),
    ("Severe", 90, IMPRINT_PALETTE[4], 0.12),
    ("Profound", DB_RANGE[1], IMPRINT_PALETTE[4], 0.22),
]

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
THRESHOLD_RIGHT = "Right Ear"  # role: threshold_right
THRESHOLD_LEFT = "Left Ear"  # role: threshold_left

# Data: noise-induced high-frequency sensorineural loss (occupational audiometry);
# replace with your own table, for example df = pd.read_csv("audiogram.csv")
df = pd.DataFrame(
    {
        FREQUENCY: [125, 250, 500, 1000, 2000, 4000, 8000],
        THRESHOLD_RIGHT: [15, 20, 20, 25, 40, 70, 75],
        THRESHOLD_LEFT: [10, 15, 20, 30, 50, 65, 70],
    }
)

# Plot: reads only df and the constants above
EAR, THRESHOLD = "Ear", "Hearing Level (dB HL)"
ears = [THRESHOLD_RIGHT, THRESHOLD_LEFT]
long = df.melt(id_vars=FREQUENCY, value_vars=ears, var_name=EAR, value_name=THRESHOLD)
long[EAR] = pd.Categorical(long[EAR], categories=ears, ordered=True)

# Severity band rectangles, full width of the x axis
x_lo, x_hi = df[FREQUENCY].min() / 1.25, df[FREQUENCY].max() * 1.25
edges = [DB_RANGE[0]] + [upper for _, upper, _, _ in BANDS]
bands_df = pd.DataFrame(
    {
        "xmin": x_lo,
        "xmax": x_hi,
        "ymin": edges[:-1],
        "ymax": edges[1:],
        "fill_col": [fill for _, _, fill, _ in BANDS],
        "alpha_val": [alpha for _, _, _, alpha in BANDS],
    }
)
band_labels_df = pd.DataFrame(
    {
        "x": x_hi * 0.95,
        "y": [(lo + hi) / 2 for lo, hi in zip(edges[:-1], edges[1:], strict=True)],
        "label": [name for name, _, _, _ in BANDS],
    }
)

# Octave ticks with kHz shorthand
freqs = sorted(df[FREQUENCY].unique())
freq_labels = [f"{f / 1000:g}k" if f >= 1000 else f"{f:g}" for f in freqs]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
    legend_position="right",
    panel_border=element_rect(color=INK_SOFT),
)

plot = (
    ggplot()
    # Severity bands (background layer), no outline
    + geom_rect(
        data=bands_df,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill_col", alpha="alpha_val"),
        size=0,
        show_legend=False,
    )
    + scale_fill_identity()
    + scale_alpha_identity()
    # Severity band labels (right edge)
    + geom_text(data=band_labels_df, mapping=aes(x="x", y="y", label="label"), color=INK_MUTED, size=3.8, hjust=1)
    # Connecting lines per ear
    + geom_line(data=long, mapping=aes(x=FREQUENCY, y=THRESHOLD, color=EAR), size=1.0)
    # Threshold markers: O (shape=1) for right ear, X (shape=4) for left ear
    + geom_point(data=long, mapping=aes(x=FREQUENCY, y=THRESHOLD, color=EAR, shape=EAR), size=4.5, stroke=1.5)
    + scale_color_manual(values=[RIGHT_COLOR, LEFT_COLOR], name="")
    + scale_shape_manual(values=[1, 4], name="")
    # Log x-axis with standard audiometric frequency labels
    + scale_x_log10(breaks=freqs, labels=freq_labels, limits=[x_lo, x_hi])
    # Inverted y-axis: 0 dB HL (best hearing) at the top, loss increases downward
    + scale_y_reverse(breaks=list(range(DB_RANGE[0], DB_RANGE[1] + 1, 10)), limits=list(DB_RANGE))
    + labs(x=FREQUENCY, y=THRESHOLD, title="audiogram-clinical · python · letsplot · anyplot.ai")
    + theme_bw()
    + anyplot_theme
    + ggsize(600, 600)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
