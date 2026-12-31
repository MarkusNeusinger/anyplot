""" anyplot.ai
confusion-matrix: Confusion Matrix Heatmap
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-31
"""

import math
import os
import re
from itertools import pairwise

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp (single polarity), fields stops: the colored cells fill the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def text_on(color):
    """Dark or white text, whichever contrasts more with the cell color."""
    lin = [(int(color[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
    return "#1A1A17" if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.3 else "#FFFFFF"


# Constants
COUNT = "Count"  # colour key title: every cell counts test samples
ROW_GAP = 0.12 / 0.88  # gap between matrix rows in row heights, as pygal leaves 12 % of a column between bars

# Columns: set these to your table's column names
TRUE_LABEL = "True Label"  # role: true_labels
PREDICTED_LABEL = "Predicted Label"  # role: predicted_labels

# Data: replace this block with your own table, for example df = pd.read_csv("predictions.csv")
# One row per test sample: its true class and the class the model predicted
classes = ["Positive", "Neutral", "Negative", "Mixed"]
counts = [[142, 12, 5, 8], [18, 98, 15, 22], [7, 9, 125, 11], [14, 28, 18, 89]]
df = pd.DataFrame(
    [
        (true, predicted)
        for true, row in zip(classes, counts, strict=True)
        for predicted, n in zip(classes, row, strict=True)
        for _ in range(n)
    ],
    columns=[TRUE_LABEL, PREDICTED_LABEL],
)

# Plot: the matrix is counted from df; both axes list the classes in the order they first appear
class_order = pd.concat([df[TRUE_LABEL], df[PREDICTED_LABEL]]).dropna().unique()
matrix = pd.crosstab(
    pd.Categorical(df[TRUE_LABEL], categories=class_order),
    pd.Categorical(df[PREDICTED_LABEL], categories=class_order),
    dropna=False,
)
n_classes = len(class_order)
max_count = max(int(matrix.to_numpy().max()), 1)

# Colour key: round steps from 0 up to the first one at or above the largest count; the cell colours
# run over the same range, so the colour of every cell lies within the key
magnitude = 10 ** math.floor(math.log10(max_count / 4)) if max_count >= 4 else 1
step = next(magnitude * k for k in (1, 2, 2.5, 5, 10) if max_count / (magnitude * k) <= 6)
ticks = [step * k for k in range(math.ceil(max_count / step) + 1)]
key_top = ticks[-1]

# Every cell is a stacked bar segment of height 1, colored by its count, and an unpainted segment of
# ROW_GAP parts two rows as far as the columns stand apart. Only the diagonal (correct predictions)
# has a stroke, an ink outline that no neighbouring cell paints over
cell_text_css = []
rows = []  # bottom to top: pygal stacks the first series at the bottom, so the first class sits on top
for s, true_class in enumerate(reversed(matrix.index)):
    if s:
        gap = {"value": ROW_GAP, "style": "fill: none; stroke: none", "formatter": lambda _: ""}
        rows.append([dict(gap) for _ in range(n_classes)])
        # the page answers a hover on a cell only, never on the unpainted gap between two rows
        cell_text_css.append(f".series.serie-{len(rows) - 1} .reactive {{ pointer-events: none !important; }}")
    cells = []
    for j, predicted_class in enumerate(matrix.columns):
        count = int(matrix.loc[true_class, predicted_class])
        color = ramp_color(SEQ_FIELDS, count / key_top)
        edge = INK if true_class == predicted_class else "none"
        cells.append(
            {
                "value": 1,
                "style": f"fill: {color}; stroke: {edge}",
                "formatter": lambda _, c=count: str(c),
                "label": f"Actual: {true_class} · Predicted: {predicted_class}",
            }
        )
        cell_text_css.append(
            f".text-overlay .series.serie-{len(rows)} text.value:nth-child({j + 1}) "
            f"{{ fill: {text_on(color)} !important; }}"
        )
    rows.append(cells)
cell_css = "\n".join(cell_text_css)

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    # matrix rows and gaps first (their segments carry their own fill), then one swatch per colour-key step
    colors=tuple(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(rows)))
    + tuple(ramp_color(SEQ_FIELDS, tick / key_top) for tick in ticks),
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    opacity="1",
    opacity_hover=".85",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width=9,
    stroke_width_hover=9,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=60,
    tooltip_font_size=36,
    font_family="sans-serif",
)

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=style,
    title="confusion-matrix · python · pygal · anyplot.ai",
    x_title=PREDICTED_LABEL,
    y_title=TRUE_LABEL,
    x_labels=[str(c) for c in matrix.columns],
    y_labels=[
        {"value": (n_classes - 1 - i) * (1 + ROW_GAP) + 0.5, "label": str(c)} for i, c in enumerate(matrix.index)
    ],
    range=(0, n_classes + (n_classes - 1) * ROW_GAP),
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
    print_zeroes=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(ticks),
    legend_box_size=56,
    truncate_legend=-1,
    margin_top=50,
    margin_bottom=50,
    margin_left=60,
    margin_right=100,
    spacing=36,
    css=["file://style.css", "file://graph.css", f"inline:{cell_css}"],
)
# The matrix rows and gaps carry no legend entry (title None); the row names sit on the y axis
for cells in rows:
    chart.add(None, cells)
# Colour key: one legend swatch per round count, the value scale of the cell colors
for k, tick in enumerate(ticks):
    chart.add(f" {COUNT} {tick:g}" if k == 0 else f" {tick:g}", [], formatter=lambda _: "")

# Save
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")

# pygal gives each y tick label a native tooltip with its raw axis value (3.909...): hovering outside a cell shows nothing
svg_page = re.sub(r"<title>-?[\d.]+</title>", "", chart.render(is_unicode=True))

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>confusion-matrix - pygal</title>
    <style>
        body {{ margin: 0; background: {PAGE_BG}; }}
        .chart {{ margin: 0; }}
    </style>
</head>
<body>
    <figure class="chart" style="width: 100%">
        {svg_page}
    </figure>
</body>
</html>
"""

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)
