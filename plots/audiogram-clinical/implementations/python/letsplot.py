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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Clinical convention: red circles (O) for the right ear, blue crosses (X) for the left ear
RIGHT_COLOR, LEFT_COLOR = "#AE3030", "#4467A3"  # Imprint red (5) and blue (3)
RIGHT_SHAPE, LEFT_SHAPE = 1, 4  # lets-plot shapes: open circle, cross
# Hearing-loss severity scale in dB HL: (label, upper bound, Imprint fill color, fill alpha); Normal starts at -10
SEVERITY_FLOOR = -10
SEVERITY_BANDS = [
    ("Normal", 25, "#009E73", 0.08),
    ("Mild", 40, "#99B314", 0.10),
    ("Moderate", 55, "#BD8233", 0.12),
    ("Mod. Severe", 70, "#BD8233", 0.16),
    ("Severe", 90, "#AE3030", 0.12),
    ("Profound", 120, "#AE3030", 0.22),
]

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
RIGHT_EAR = "Right Ear"  # role: threshold_right
LEFT_EAR = "Left Ear"  # role: threshold_left
THRESHOLD = "Hearing Level (dB HL)"  # role: extra
EAR = "Ear"  # role: extra

# Data: noise-induced high-frequency sensorineural loss; replace with your own table, for example df = pd.read_csv("audiogram.csv")
df = pd.DataFrame(
    {
        FREQUENCY: [125, 250, 500, 1000, 2000, 4000, 8000],
        RIGHT_EAR: [15, 20, 20, 25, 40, 70, 75],
        LEFT_EAR: [10, 15, 20, 30, 50, 65, 70],
    }
)

# Plot: reads only df and the constants above
ears = [RIGHT_EAR, LEFT_EAR]
long = df.melt(id_vars=FREQUENCY, value_vars=ears, var_name=EAR, value_name=THRESHOLD).dropna()
long[EAR] = pd.Categorical(long[EAR], categories=ears, ordered=True)
test_freqs = sorted(df[FREQUENCY].dropna().astype(float).unique())
x_lo, x_hi = test_freqs[0] / 1.25, test_freqs[-1] * 1.25
y_top = SEVERITY_BANDS[-1][1]

lowers = [SEVERITY_FLOOR] + [upper for _, upper, _, _ in SEVERITY_BANDS[:-1]]
bands_df = pd.DataFrame(
    {
        "xmin": x_lo,
        "xmax": x_hi,
        "ymin": lowers,
        "ymax": [upper for _, upper, _, _ in SEVERITY_BANDS],
        "fill_col": [color for _, _, color, _ in SEVERITY_BANDS],
        "alpha_val": [alpha for _, _, _, alpha in SEVERITY_BANDS],
    }
)
band_labels_df = pd.DataFrame(
    {
        "x": x_hi * 0.95,
        "y": (bands_df["ymin"] + bands_df["ymax"]) / 2,
        "label": [name for name, _, _, _ in SEVERITY_BANDS],
    }
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=INK_SOFT, size=0.3),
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
    # Severity bands (background layer)
    + geom_rect(
        data=bands_df,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill_col", alpha="alpha_val"),
        color=None,
        show_legend=False,
    )
    + scale_fill_identity()
    + scale_alpha_identity()
    # Severity band labels (right edge)
    + geom_text(data=band_labels_df, mapping=aes(x="x", y="y", label="label"), color=INK_MUTED, size=3.0, hjust=1)
    # Connecting lines per ear
    + geom_line(data=long, mapping=aes(x=FREQUENCY, y=THRESHOLD, color=EAR), size=1.0)
    # Threshold markers: O (shape=1) for right ear, X (shape=4) for left ear
    + geom_point(data=long, mapping=aes(x=FREQUENCY, y=THRESHOLD, color=EAR, shape=EAR), size=4.5, stroke=1.5)
    + scale_color_manual(values=[RIGHT_COLOR, LEFT_COLOR], name="")
    + scale_shape_manual(values=[RIGHT_SHAPE, LEFT_SHAPE], name="")
    # Log x-axis with standard audiometric frequency labels
    + scale_x_log10(
        breaks=test_freqs, labels=[f"{f / 1000:g}k" if f >= 1000 else f"{f:g}" for f in test_freqs], limits=[x_lo, x_hi]
    )
    # Inverted y-axis: 0 dB HL (best hearing) at top, loss increases downward
    + scale_y_reverse(breaks=list(range(SEVERITY_FLOOR, y_top + 1, 10)), limits=[SEVERITY_FLOOR, y_top])
    + labs(x=FREQUENCY, y=THRESHOLD, title="audiogram-clinical · python · letsplot · anyplot.ai")
    + theme_bw()
    + anyplot_theme
    + ggsize(600, 600)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
