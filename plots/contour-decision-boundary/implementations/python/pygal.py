"""anyplot.ai
contour-decision-boundary: Decision Boundary Classifier Visualization
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from sklearn.datasets import make_moons
from sklearn.svm import SVC


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per class in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MISCLASSIFIED = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
FEATURE_1 = "Feature 1"  # role: X1
FEATURE_2 = "Feature 2"  # role: X2
CLASS = "Class"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("points.csv")
X, y = make_moons(n_samples=150, noise=0.25, random_state=42)
df = pd.DataFrame({FEATURE_1: X[:, 0], FEATURE_2: X[:, 1], CLASS: y})

# Plot
valid = df.dropna(subset=[FEATURE_1, FEATURE_2, CLASS])
points = valid[[FEATURE_1, FEATURE_2]].to_numpy(dtype=float)
labels = valid[CLASS].to_numpy()
classes = np.unique(labels)

clf = SVC(kernel="rbf", C=1.0, gamma="scale").fit(points, labels)
wrong = clf.predict(points) != labels

# Mesh over the plotted plane: about 600 rows in y, runs in x reach to the midpoint of the next region's first cell
x_lo, x_hi = points[:, 0].min() - 0.5, points[:, 0].max() + 0.5
y_lo, y_hi = points[:, 1].min() - 0.5, points[:, 1].max() + 0.5
mesh_x = np.linspace(x_lo, x_hi, 400)
mesh_y = np.linspace(y_lo, y_hi, 600)
xx, yy = np.meshgrid(mesh_x, mesh_y)
zz = clf.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)


def blend(color, share=0.35):
    """The class color mixed into the page color, so regions stay lighter than the points."""
    channels = (round(int(color[i : i + 2], 16) * share + int(PAGE_BG[i : i + 2], 16) * (1 - share)) for i in (1, 3, 5))
    return "#" + "".join(f"{channel:02X}" for channel in channels)


# One run per class and row; a None breaks the line between runs
region_runs = {c: [] for c in classes}
for row, y_value in zip(zz, mesh_y, strict=True):
    start = 0
    for col in range(1, len(row) + 1):
        if col == len(row) or row[col] != row[start]:
            run_x0 = x_lo if start == 0 else (mesh_x[start - 1] + mesh_x[start]) / 2
            run_x1 = x_hi if col == len(row) else (mesh_x[col - 1] + mesh_x[col]) / 2
            region_runs[row[start]] += [(run_x0, y_value), (run_x1, y_value), None]
            start = col

region_colors = [blend(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i in range(len(classes))]
colors = region_colors + [MISCLASSIFIED] + [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(classes))]

# Row width a little above the row spacing so neighbouring rows overlap into a flat fill
ROW_WIDTH = 4.5

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(colors),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=ROW_WIDTH,
    stroke_opacity=1,
    stroke_opacity_hover=1,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="contour-decision-boundary · python · pygal · anyplot.ai",
    x_title=FEATURE_1,
    y_title=FEATURE_2,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
    show_x_guides=False,
    show_y_guides=False,
    legend_at_bottom=False,
    legend_box_size=36,
    truncate_legend=-1,
    x_value_formatter=lambda v: f"{v:.1f}",
    value_formatter=lambda v: f"{v:.1f}",
    css=["file://style.css", "file://graph.css", f"inline:.dot {{ stroke: {INK}; stroke-width: 3px; }}"],
)

# Regions first so the points sit on top; opaque rows slightly wider than their spacing overlap into a flat fill
for c in classes:
    chart.add(f"Class {c} region", region_runs[c], show_dots=False, allow_interruptions=True)

# A larger red halo under the true-class marker of each misclassified point
chart.add("Misclassified", [tuple(p) for p in points[wrong]], stroke=False, dots_size=24)
for c in classes:
    chart.add(f"Class {c}", [tuple(p) for p in points[labels == c]], stroke=False, dots_size=15)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
