""" anyplot.ai
confusion-matrix: Confusion Matrix Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from pygal.graph.graph import Graph
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (single polarity), fields stops: colored cells fill the plot
IMPRINT_SEQ = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
COUNT = "Count"  # colour bar title: every cell counts test samples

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


# pygal has no heatmap, so a custom Graph subclass draws the cells
class ConfusionMatrixChart(Graph):
    """Custom Confusion Matrix Chart for pygal - displays classification results."""

    def __init__(self, *args, **kwargs):
        self.matrix = kwargs.pop("matrix")
        self.colormap = kwargs.pop("colormap")
        self.x_axis_title = kwargs.pop("x_axis_title")
        self.y_axis_title = kwargs.pop("y_axis_title")
        self.value_title = kwargs.pop("value_title")
        super().__init__(*args, **kwargs)

    def _interpolate_color(self, value, min_val, max_val):
        """Blend the (position, hex) stops of the colormap linearly in sRGB."""
        t = 1.0 if max_val == min_val else (value - min_val) / (max_val - min_val)
        t = max(0.0, min(1.0, t))
        (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(self.colormap) if t <= b[0])
        share = (t - p0) / (p1 - p0)
        return "#" + "".join(
            f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02x}" for i in (1, 3, 5)
        )

    @staticmethod
    def _text_on(color):
        """Dark or white text, whichever contrasts more with the cell color."""
        lin = [(int(color[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
        luminance = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
        return "#1A1A17" if luminance > 0.3 else "#FFFFFF"

    def _text(self, parent, text, x, y, size, fill, anchor="start", weight="normal"):
        node = self.svg.node(parent, "text", x=x, y=y)
        node.set("text-anchor", anchor)
        node.set("fill", fill)
        node.set("style", f"font-size:{size}px;font-weight:{weight};font-family:sans-serif")
        node.text = text
        return node

    def _plot(self):
        """Draw the confusion matrix."""
        values = self.matrix.to_numpy(dtype=float, na_value=float("nan"))
        n_rows, n_cols = values.shape
        n_classes = max(n_rows, n_cols)
        row_labels = [str(label) for label in self.matrix.index]
        col_labels = [str(label) for label in self.matrix.columns]
        min_val = float(np.nanmin(values))
        max_val = float(np.nanmax(values))

        plot_width = self.view.width
        plot_height = self.view.height

        label_margin_left = 340
        label_margin_bottom = 290
        label_margin_top = 20
        label_margin_right = 200

        available_width = plot_width - label_margin_left - label_margin_right
        available_height = plot_height - label_margin_bottom - label_margin_top

        cell_size = min(available_width, available_height) / n_classes * 0.92
        gap = cell_size * 0.03
        grid_size = n_classes * (cell_size + gap) - gap

        x_offset = self.view.x(0) + label_margin_left + (available_width - grid_size) / 2
        y_offset = self.view.y(n_classes) + label_margin_top + (available_height - grid_size) / 2

        cm_group = self.svg.node(self.nodes["plot"], class_="confusion-matrix")

        # Axis titles
        y_title_x = x_offset - 290
        y_title_y = y_offset + grid_size / 2
        node = self._text(cm_group, self.y_axis_title, y_title_x, y_title_y, 56, INK, "middle", "bold")
        node.set("transform", f"rotate(-90, {y_title_x}, {y_title_y})")
        self._text(
            cm_group, self.x_axis_title, x_offset + grid_size / 2, y_offset + grid_size + 250, 56, INK, "middle", "bold"
        )

        # Class labels: rows on the left, columns rotated below the grid
        tick_size = min(44, int(cell_size * 0.3))
        for i, label in enumerate(row_labels):
            y = y_offset + i * (cell_size + gap) + cell_size / 2
            self._text(cm_group, label, x_offset - 18, y + tick_size * 0.35, tick_size, INK, "end", "600")
        for j, label in enumerate(col_labels):
            x = x_offset + j * (cell_size + gap) + cell_size / 2
            y = y_offset + grid_size + 28
            node = self._text(cm_group, label, x, y, tick_size, INK, "start", "600")
            node.set("transform", f"rotate(45, {x}, {y})")

        # Cells with counts; the diagonal (correct predictions) gets a heavier outline
        value_size = min(52, int(cell_size * 0.3))
        for i in range(n_rows):
            for j in range(n_cols):
                value = values[i][j]
                if np.isnan(value):
                    continue
                color = self._interpolate_color(value, min_val, max_val)

                x = x_offset + j * (cell_size + gap)
                y = y_offset + i * (cell_size + gap)
                on_diagonal = i == j

                rect = self.svg.node(cm_group, "rect", x=x, y=y, width=cell_size, height=cell_size, rx=6, ry=6)
                rect.set("fill", color)
                rect.set("stroke", INK if on_diagonal else INK_SOFT)
                rect.set("stroke-width", "5" if on_diagonal else "1.5")

                self._text(
                    cm_group,
                    str(int(value)),
                    x + cell_size / 2,
                    y + cell_size / 2 + value_size * 0.35,
                    value_size,
                    self._text_on(color),
                    "middle",
                    "bold",
                )

        # Colorbar
        colorbar_width = 40
        colorbar_height = grid_size * 0.85
        colorbar_x = x_offset + grid_size + 60
        colorbar_y = y_offset + (grid_size - colorbar_height) / 2

        n_segments = 50
        segment_height = colorbar_height / n_segments
        for seg_i in range(n_segments):
            seg_value = min_val + (max_val - min_val) * (n_segments - 1 - seg_i) / (n_segments - 1)
            self.svg.node(
                cm_group,
                "rect",
                x=colorbar_x,
                y=colorbar_y + seg_i * segment_height,
                width=colorbar_width,
                height=segment_height + 1,
                fill=self._interpolate_color(seg_value, min_val, max_val),
            )
        self.svg.node(
            cm_group,
            "rect",
            x=colorbar_x,
            y=colorbar_y,
            width=colorbar_width,
            height=colorbar_height,
            fill="none",
            stroke=INK,
            stroke_width="2",
        )

        cb_label_size = 44
        tick_x = colorbar_x + colorbar_width + 10
        for frac, value in ((0, max_val), (0.5, (min_val + max_val) / 2), (1, min_val)):
            self._text(
                cm_group,
                str(int(value)),
                tick_x,
                colorbar_y + colorbar_height * frac + cb_label_size * 0.35,
                cb_label_size,
                INK,
            )

        self._text(
            cm_group, self.value_title, colorbar_x + colorbar_width / 2, colorbar_y - 45, 44, INK, "middle", "bold"
        )

    def _compute(self):
        """Compute the box for rendering."""
        n_classes = max(self.matrix.shape)
        self._box.xmin = 0
        self._box.xmax = n_classes
        self._box.ymin = 0
        self._box.ymax = n_classes


chart = ConfusionMatrixChart(
    width=2400,
    height=2400,
    style=Style(
        background=PAGE_BG,
        plot_background=PAGE_BG,
        foreground=INK,
        foreground_strong=INK,
        foreground_subtle=INK_MUTED,
        colors=tuple(IMPRINT_PALETTE),
        title_font_size=66,
        legend_font_size=34,
        label_font_size=44,
        major_label_font_size=44,
        guide_stroke_color=INK_MUTED,
        major_guide_stroke_color=INK_MUTED,
        value_font_size=28,
        font_family="sans-serif",
    ),
    title="confusion-matrix · python · pygal · anyplot.ai",
    matrix=matrix,
    colormap=IMPRINT_SEQ,
    x_axis_title=PREDICTED_LABEL,
    y_axis_title=TRUE_LABEL,
    value_title=COUNT,
    show_legend=False,
    margin=80,
    margin_top=40,
    margin_bottom=70,
    show_x_labels=False,
    show_y_labels=False,
)
chart.add("", [0])

# Save
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>confusion-matrix - pygal</title>
    <style>
        body {{ margin: 0; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: {PAGE_BG}; }}
        .chart {{ max-width: 100%; height: auto; }}
    </style>
</head>
<body>
    <figure class="chart">
        {chart.render(is_unicode=True)}
    </figure>
</body>
</html>
"""

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)
