"""anyplot.ai
confusion-matrix: Confusion Matrix Heatmap
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_gradientn,
    scale_x_discrete,
    scale_y_discrete,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (confusion-matrix is single-polarity: only the sequential ramp below is used)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled cells (fields), as (position, hex) stops, low to high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
TRUE_LABEL = "True Label"  # role: true_labels
PREDICTED_LABEL = "Predicted Label"  # role: predicted_labels
CLASS_NAMES = "Class"  # role: extra
COUNT = "Sample Count"  # role: extra

# Data: replace this block with your own labeled square matrix, for example df = pd.read_csv("matrix.csv", index_col=0)
class_names = ["Negative", "Neutral", "Positive"]
df = pd.DataFrame(
    [
        [85, 12, 3],  # Negative: mostly correct, some confused with Neutral
        [8, 72, 20],  # Neutral: harder to classify, confused with both
        [4, 15, 81],  # Positive: mostly correct, some confused with Neutral
    ],
    index=pd.Index(class_names, name=CLASS_NAMES),
    columns=pd.Index(class_names, name=CLASS_NAMES),
)

# Plot: reads only df and the constants above
long = df.rename_axis(index=TRUE_LABEL, columns=PREDICTED_LABEL).stack().rename(COUNT).reset_index()
true_order = df.index.tolist()
pred_order = df.columns.tolist()

# Label color follows the luminance of the tile it sits on, so every count stays legible
ramp = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
long[COUNT] = long[COUNT].astype(float)
lo, hi = long[COUNT].min(), long[COUNT].max()


def luminance(rgb):
    r, g, b, _ = rgb if len(rgb) == 4 else (*rgb, 1.0)
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_on(tile_rgb):
    tile = luminance(tile_rgb)
    contrast = {c: (max(tile, luminance(to_rgb(c))) + 0.05) / (min(tile, luminance(to_rgb(c))) + 0.05) for c in LABELS}
    return max(contrast, key=contrast.get)


LABELS = ["#1A1A17", "#FAF8F1"]
long["text_color"] = [text_on(ramp((v - lo) / (hi - lo))) if pd.notna(v) else LABELS[0] for v in long[COUNT]]

plot = (
    ggplot(long, aes(x=PREDICTED_LABEL, y=TRUE_LABEL, fill=COUNT))
    + geom_tile(color=PAGE_BG, size=1.5)
    + geom_text(aes(label=COUNT, color="text_color"), size=18, fontweight="bold", show_legend=False)
    + scale_fill_gradientn(colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS])
    + scale_color_identity()
    + scale_x_discrete(limits=pred_order)
    + scale_y_discrete(limits=true_order[::-1])
    + labs(title="confusion-matrix · python · plotnine · anyplot.ai")
    + coord_fixed(ratio=1)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        text=element_text(size=9, color=INK),
        axis_title=element_text(size=12, weight="bold", color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=13, weight="bold", ha="center", color=INK),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=9, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
