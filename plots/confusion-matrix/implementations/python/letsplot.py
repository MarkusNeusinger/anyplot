""" anyplot.ai
confusion-matrix: Confusion Matrix Heatmap
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os
from itertools import pairwise

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_identity,
    scale_fill_gradientn,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: imprint_seq (fields stops, colored cells fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
DARK_TEXT = "#1A1A17"  # annotation color on light cells
LIGHT_TEXT = "#FAF8F1"  # annotation color on dark cells
LUMINANCE_SPLIT = 0.3  # cells lighter than this get dark text


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
TRUE_LABEL = "True Label"  # role: true_labels
PRED_LABEL = "Predicted Label"  # role: predicted_labels
COUNT = "Count"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("predictions.csv")
# One row per classified sample; the example expands a 4-class result (rows = true, columns = predicted)
_classes = ["Cat", "Dog", "Bird", "Fish"]
_counts = [
    [45, 8, 3, 2],  # Cat: sometimes confused with Dog
    [6, 52, 4, 1],  # Dog: sometimes confused with Cat
    [2, 3, 38, 5],  # Bird: sometimes confused with Fish
    [1, 2, 7, 41],  # Fish: sometimes confused with Bird
]
df = pd.DataFrame(
    [
        (t, p)
        for t, row in zip(_classes, _counts, strict=True)
        for p, n in zip(_classes, row, strict=True)
        for _ in range(n)
    ],
    columns=[TRUE_LABEL, PRED_LABEL],
)

# Plot
class_names = list(dict.fromkeys(list(df[TRUE_LABEL].dropna()) + list(df[PRED_LABEL].dropna())))
matrix = pd.crosstab(
    pd.Categorical(df[TRUE_LABEL], categories=class_names),
    pd.Categorical(df[PRED_LABEL], categories=class_names),
    dropna=False,
)
matrix.index.name, matrix.columns.name = TRUE_LABEL, PRED_LABEL
long = matrix.stack().rename(COUNT).reset_index()
row_total = matrix.sum(axis=1).clip(lower=1)
row_share = (matrix.div(row_total, axis=0) * 100).round().stack().to_numpy().astype(int)
long["Label"] = [f"{c}\n({p}%)" for c, p in zip(long[COUNT], row_share, strict=True)]
span = (long[COUNT].max() - long[COUNT].min()) or 1
cell_fill = [ramp_color(SEQ_FIELDS, (c - long[COUNT].min()) / span) for c in long[COUNT]]
long["text_color"] = [DARK_TEXT if luminance(f) > LUMINANCE_SPLIT else LIGHT_TEXT for f in cell_fill]

# Rows run top to bottom, so reverse the true labels for the diagonal to fall from top-left
long[TRUE_LABEL] = pd.Categorical(long[TRUE_LABEL], categories=class_names[::-1], ordered=True)
long[PRED_LABEL] = pd.Categorical(long[PRED_LABEL], categories=class_names, ordered=True)

plot = (
    ggplot(long, aes(x=PRED_LABEL, y=TRUE_LABEL, fill=COUNT))
    + geom_tile(color=PAGE_BG, size=1.5, tooltips="none")
    + geom_text(aes(label="Label", color="text_color"), size=5, fontface="bold")
    + scale_color_identity()
    + scale_fill_gradientn(colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)], name=COUNT)
    + labs(
        title="confusion-matrix · python · letsplot · anyplot.ai",
        caption="Cell labels: count (share of the true class, row-normalized)",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=14, face="bold", color=INK),
        plot_caption=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=11, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        panel_grid=element_blank(),
        plot_margin=[10, 14, 14, 10],
    )
    + ggsize(600, 600)
)

# Save PNG (scale 4x = 2400 x 2400 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
