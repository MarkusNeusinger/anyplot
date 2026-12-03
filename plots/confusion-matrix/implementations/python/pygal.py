"""anyplot.ai
confusion-matrix: Confusion Matrix Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (single polarity), fields stops: colored cells fill the plot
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


def is_light(color):
    """True when the cell color is light enough for dark text."""
    lin = [(int(color[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.3


# Columns: set these to your table's labels
TRUE_LABEL = "True Label"  # role: true_labels
PREDICTED_LABEL = "Predicted Label"  # role: predicted_labels
CLASS_NAME = "Class"  # role: extra
COUNT = "Count"  # role: extra

# Data: replace this block with your own matrix, for example df = pd.read_csv("matrix.csv", index_col=0)
class_names = ["Positive", "Neutral", "Negative", "Mixed"]
df = pd.DataFrame(
    [[142, 12, 5, 8], [18, 98, 15, 22], [7, 9, 125, 11], [14, 28, 18, 89]],
    index=pd.Index(class_names, name=CLASS_NAME),
    columns=class_names,
)

# Plot: a heatmap is a StackedBar with one series per row and every cell a bar of height 1
values = df.to_numpy(dtype=float)
n_rows, n_cols = values.shape
lo, hi = np.nanmin(values), np.nanmax(values)
rows_bottom_up = range(n_rows - 1, -1, -1)  # first class at the top

# Each row is three series (dark-text cells, white-text cells, the diagonal cell) so the printed count keeps
# its contrast and the diagonal gets its own outline; the color bar is one more column of stacked segments
# to the right of a blank spacer column
blank = {"value": 0, "formatter": lambda _: ""}
n_segments = 12
series_rows, value_colors, diagonal_css = [], [], []
for i in rows_bottom_up:
    cells = [(ramp_color(SEQ_FIELDS, (v - lo) / (hi - lo)), v) for v in values[i]]
    for kind in ("light", "dark", "diagonal"):
        if kind == "diagonal":
            diagonal_css.append(
                f".serie-{len(series_rows)} .rect {{ stroke: {INK} !important; stroke-width: 8 !important; }}"
            )
            text_color = "#1A1A17" if is_light(cells[min(i, n_cols - 1)][0]) else "#FFFFFF"
        else:
            text_color = "#1A1A17" if kind == "light" else "#FFFFFF"
        series_rows.append(
            [
                {
                    "value": 1 if shown else 0,
                    "color": color,
                    "formatter": (lambda _, v=v, shown=shown: f"{v:.0f}" if shown else ""),
                }
                for j, (color, v) in enumerate(cells)
                for shown in [(j == i) if kind == "diagonal" else (j != i and is_light(color) == (kind == "light"))]
            ]
            + [blank, blank]
        )
        value_colors.append(text_color)
tick_at = {n_segments - 1: hi, n_segments // 2: (lo + hi) / 2, 0: lo}
for seg in range(n_segments):
    color = ramp_color(SEQ_FIELDS, (seg + 0.5) / n_segments)
    tick = {"formatter": lambda _, v=tick_at.get(seg): "" if v is None else f"{v:.0f}"}
    series_rows.append([blank] * (n_cols + 1) + [{"value": n_rows / n_segments, "color": color, **tick}])
    value_colors.append("#1A1A17" if is_light(color) else "#FFFFFF")

diagonal_rules = " ".join(diagonal_css)

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=Style(
        background=PAGE_BG,
        plot_background=PAGE_BG,
        foreground=INK,
        foreground_strong=INK,
        foreground_subtle=INK_MUTED,
        colors=tuple(IMPRINT_PALETTE),
        value_colors=tuple(value_colors),
        opacity="1",
        opacity_hover="1",
        title_font_size=66,
        label_font_size=48,
        major_label_font_size=48,
        legend_font_size=44,
        value_font_size=56,
        guide_stroke_color=INK_MUTED,
        major_guide_stroke_color=INK_MUTED,
        font_family="sans-serif",
    ),
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.bar .rect {{ stroke: {PAGE_BG}; stroke-width: 10; }} .value {{ font-weight: bold; }} {diagonal_rules}",
    ],
    title="confusion-matrix · python · pygal · anyplot.ai",
    x_title=PREDICTED_LABEL,
    y_title=TRUE_LABEL,
    show_legend=False,
    print_values=True,
    print_values_position="center",
    show_x_guides=False,
    show_y_guides=False,
    range=(0, n_rows),
    y_labels=[{"value": k + 0.5, "label": str(name)} for k, name in enumerate(reversed(df.index))],
    x_labels=[*map(str, df.columns), "", COUNT],
    margin=60,
    margin_top=340,
    margin_left=260,
    margin_right=60,
    margin_bottom=140,
    truncate_label=-1,
    x_label_rotation=0,
)
for k, series in enumerate(series_rows):
    chart.add(str(k), series)

# Save
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
