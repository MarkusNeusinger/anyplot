"""anyplot.ai
contour-decision-boundary: Decision Boundary Classifier Visualization
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_rect,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per class in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_NEIGHBORS = 5  # the classifier whose boundary is drawn
MESH_COLUMNS = 1000  # mesh columns across the plotted plane
MESH_ROWS = 300  # mesh rows down the plotted plane
MESH_MARGIN = 0.1  # how far the regions extend past the training points, as a share of the range
TINT = 0.38  # share of the class color in a region's opaque tint; the rest is the page color

# Columns: set these to your table's column names
FIRMNESS = "Firmness (N)"  # role: X1
SUGAR = "Sugar content (°Brix)"  # role: X2
CLASS = "Ripeness"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("apples.csv")
rng = np.random.default_rng(42)
ripe = pd.DataFrame({FIRMNESS: rng.normal(53, 6.5, 100), SUGAR: rng.normal(12.7, 0.5, 100), CLASS: "Ripe"})
unripe = pd.DataFrame({FIRMNESS: rng.normal(71, 6.5, 100), SUGAR: rng.normal(11.3, 0.5, 100), CLASS: "Unripe"})
df = pd.concat([ripe, unripe], ignore_index=True)

# Plot: reads only df and the constants above
df = df.dropna(subset=[FIRMNESS, SUGAR, CLASS]).astype({CLASS: str})
classes = sorted(df[CLASS].unique())
features = [FIRMNESS, SUGAR]
# The classifier works on standardized features, so both measurements count equally
classifier = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=N_NEIGHBORS))
classifier.fit(df[features].to_numpy(), df[CLASS])

# Edges of the mesh: the regions reach all four axes
x_span = df[FIRMNESS].max() - df[FIRMNESS].min()
y_span = df[SUGAR].max() - df[SUGAR].min()
x_edges = np.linspace(
    df[FIRMNESS].min() - x_span * MESH_MARGIN, df[FIRMNESS].max() + x_span * MESH_MARGIN, MESH_COLUMNS + 1
)
y_edges = np.linspace(df[SUGAR].min() - y_span * MESH_MARGIN, df[SUGAR].max() + y_span * MESH_MARGIN, MESH_ROWS + 1)

# Predict at the center of every cell
xx, yy = np.meshgrid((x_edges[:-1] + x_edges[1:]) / 2, (y_edges[:-1] + y_edges[1:]) / 2)
predicted = classifier.predict(np.column_stack([xx.ravel(), yy.ravel()])).reshape(xx.shape)

# One rectangle per mesh column and run of equal predictions
rects = []
for j in range(MESH_COLUMNS):
    column = predicted[:, j]
    starts = np.concatenate([[0], np.flatnonzero(column[1:] != column[:-1]) + 1])
    stops = np.concatenate([starts[1:], [MESH_ROWS]])
    for start, stop in zip(starts, stops, strict=True):
        rects.append((x_edges[j], x_edges[j + 1], y_edges[start], y_edges[stop], column[start]))
regions = pd.DataFrame(rects, columns=["xmin", "xmax", "ymin", "ymax", "Predicted"])

df["Classification"] = np.where(classifier.predict(df[features].to_numpy()) == df[CLASS], "Correct", "Incorrect")

# Opaque tints of the class colors on the page color
colors = IMPRINT_PALETTE[: len(classes)]
page = np.array([int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)])
tints = [
    "#" + "".join(f"{round(TINT * int(c[i : i + 2], 16) + (1 - TINT) * page[k]):02X}" for k, i in enumerate((1, 3, 5)))
    for c in colors
]

plot = (
    ggplot()
    + geom_rect(aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="Predicted"), data=regions, size=0)
    + geom_point(aes(x=FIRMNESS, y=SUGAR, color=CLASS, shape="Classification"), data=df, size=2.5, stroke=1.2)
    + scale_fill_manual(values=tints, breaks=classes, name="Predicted class")
    + scale_color_manual(values=colors, breaks=classes, name="True class")
    + scale_shape_manual(values=[16, 4], name="Classification", guide=guide_legend(override_aes={"color": INK_SOFT}))
    + scale_x_continuous(limits=[x_edges[0], x_edges[-1]], expand=[0, 0])
    + scale_y_continuous(limits=[y_edges[0], y_edges[-1]], expand=[0, 0])
    + labs(title="contour-decision-boundary · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
