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
IMPRINT_SEQ = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def ink_on(color):
    """Dark or white text, whichever contrasts more with the cell color."""
    lin = [(int(color[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
    return "#1A1A17" if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.3 else "#FFFFFF"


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

# Plot: pygal has no heatmap, so a StackedBar carries it: one stacked unit per cell, colored by its count
matrix = df.to_numpy(dtype=float)
lo, hi = float(np.nanmin(matrix)), float(np.nanmax(matrix))
n_rows, n_cols = df.shape
n_steps = 24  # color bar segments, stacked in the column right of the grid
tick_values = [25, 50, 75, 100, 125]
bar_col = n_cols
height_step = n_rows / n_steps

EMPTY = {"value": 0, "formatter": lambda _: ""}  # a zero-height unit that prints nothing
chart_series = []  # (values per column, text ink); series stack bottom-up, so the first row goes last
for row_pos in reversed(range(n_rows)):
    for ink in ("#1A1A17", "#FFFFFF"):
        values = [EMPTY] * (n_cols + 1)
        for col_pos in range(n_cols):
            count = matrix[row_pos, col_pos]
            if np.isnan(count):
                continue
            color = ramp_color(IMPRINT_SEQ, (count - lo) / (hi - lo))
            if ink_on(color) != ink:
                continue
            on_diagonal = row_pos == col_pos
            values[col_pos] = {
                "value": 1,
                "style": f"fill:{color};stroke:{INK if on_diagonal else PAGE_BG};stroke-width:{7 if on_diagonal else 16}px",
                "formatter": lambda _, count=count: str(int(count)),
            }
        chart_series.append((values, ink))
for step in range(n_steps):
    count = lo + (hi - lo) * (step + 0.5) / n_steps
    color = ramp_color(IMPRINT_SEQ, (step + 0.5) / n_steps)
    tick = next((t for t in tick_values if abs(t - count) <= (hi - lo) / n_steps / 2), None)
    values = [EMPTY] * n_cols + [
        {
            "value": height_step,
            "style": f"fill:{color};stroke:none",
            "formatter": lambda _, tick=tick: "" if tick is None else str(tick),
        }
    ]
    chart_series.append((values, ink_on(color)))

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=Style(
        background=PAGE_BG,
        plot_background=PAGE_BG,
        foreground=INK,
        foreground_strong=INK,
        foreground_subtle=INK_MUTED,
        guide_stroke_color=INK_MUTED,
        major_guide_stroke_color=INK_MUTED,
        colors=tuple(IMPRINT_PALETTE),
        value_colors=tuple(ink for _, ink in chart_series),
        opacity="1",
        stroke_opacity="1",
        stroke_opacity_hover="1",
        opacity_hover="1",
        title_font_size=66,
        label_font_size=44,
        major_label_font_size=44,
        value_font_size=52,
        value_label_font_size=52,
        font_family="sans-serif",
    ),
    title="confusion-matrix · python · pygal · anyplot.ai",
    x_title=PREDICTED_LABEL,
    y_title=TRUE_LABEL,
    x_labels=[*df.columns, COUNT],
    y_labels=[{"value": n_rows - i - 0.5, "label": str(name)} for i, name in enumerate(df.index)],
    range=(0, n_rows),
    css=["file://style.css", "file://graph.css", "inline:rect.rect{stroke-width:inherit !important}"],
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
    print_values_position="center",
    x_label_rotation=0,
    margin_left=60,
    margin_right=60,
    margin_top=380,
    margin_bottom=415,
    truncate_label=-1,
)
for values, _ in chart_series:
    chart.add("", values)

# Save
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
