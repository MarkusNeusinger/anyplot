""" anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, HoverTool, Label, VeeHead
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from sklearn.datasets import load_iris
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: feature_
SPECIES = "Species"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=FEATURES)
df[SPECIES] = iris.target_names[iris.target]

# Plot: reads only df and the constants above
clean = df.dropna(subset=FEATURES)
X_scaled = StandardScaler().fit_transform(clean[FEATURES])
pca = PCA(n_components=2)
scores = pca.fit_transform(X_scaled)
loadings = pca.components_.T
explained_var = pca.explained_variance_ratio_ * 100

# One common factor lengthens all loading arrows so they sit alongside the scores
loading_scale = 0.72 * np.abs(scores[:, 0]).max() / np.abs(loadings[:, 0]).max()
loadings_scaled = loadings * loading_scale

# Equal length per unit on both axes: the y range comes from the scores and the arrow tips
# with room for the labels, the x range takes the same span scaled by the frame's aspect
FRAME_W, FRAME_H = 2400 - 180 - 50, 2400 - 110 - 160
y_range = (
    min(scores[:, 1].min(), loadings_scaled[:, 1].min()) - 0.3,
    max(scores[:, 1].max(), loadings_scaled[:, 1].max()) + 0.8,
)
x_low = min(scores[:, 0].min(), loadings_scaled[:, 0].min()) - 0.3
x_range = (x_low, x_low + (y_range[1] - y_range[0]) * FRAME_W / FRAME_H)

p = figure(
    width=2400,
    height=2400,
    title="biplot-pca · python · bokeh · anyplot.ai",
    x_axis_label=f"PC1 ({explained_var[0]:.1f}% of variance)",
    y_axis_label=f"PC2 ({explained_var[1]:.1f}% of variance)",
    x_range=x_range,
    y_range=y_range,
    match_aspect=True,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

# Origin reference lines
p.line(x=list(x_range), y=[0, 0], line_width=3, line_color=INK_SOFT, line_alpha=0.3, line_dash="dashed")
p.line(x=[0, 0], y=list(y_range), line_width=3, line_color=INK_SOFT, line_alpha=0.3, line_dash="dashed")

# Observation scores by group
plot_df = pd.DataFrame({"pc1": scores[:, 0], "pc2": scores[:, 1], SPECIES: clean[SPECIES].to_numpy()})
for i, group in enumerate(plot_df[SPECIES].unique()):
    rows = ColumnDataSource(plot_df[plot_df[SPECIES] == group])
    dots = p.scatter(
        x="pc1",
        y="pc2",
        source=rows,
        size=24,
        alpha=0.7,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        legend_label=str(group),
    )
    p.add_tools(
        HoverTool(
            renderers=[dots], tooltips=[(SPECIES, f"@{{{SPECIES}}}"), ("PC1", "@pc1{0.00}"), ("PC2", "@pc2{0.00}")]
        )
    )

p.legend.title = SPECIES
p.legend.title_text_font_size = "30pt"
p.legend.title_text_color = INK
p.legend.label_text_font_size = "30pt"
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.location = "top_right"
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.9
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.5

# Loading arrows, each labeled at its tip; tips that sit close together (the petal pair)
# get their names above and below the tips instead of beyond them
tip_gap = np.hypot(*(loadings_scaled[:, None, :] - loadings_scaled[None, :, :]).transpose(2, 0, 1))
near_tip = {
    FEATURES[i]: FEATURES[j]
    for i in range(len(FEATURES))
    for j in range(len(FEATURES))
    if i != j and tip_gap[i, j] < 0.5
}
for name, (x_end, y_end) in zip(FEATURES, loadings_scaled, strict=True):
    p.add_layout(
        Arrow(
            end=VeeHead(size=36, fill_color=INK_SOFT, line_color=INK_SOFT),
            x_start=0,
            y_start=0,
            x_end=x_end,
            y_end=y_end,
            line_width=5,
            line_color=INK_SOFT,
        )
    )
    direction = np.array([x_end, y_end]) / np.hypot(x_end, y_end)
    x_offset, y_offset = float(direction[0] * 30), float(direction[1] * 30 - 14)
    align = "left" if direction[0] >= 0 else "right"
    if name in near_tip:
        # stands just above the tip (the steeper of the pair) or just below it (the flatter one)
        above = y_end > loadings_scaled[FEATURES.index(near_tip[name]), 1]
        x_offset, y_offset, align = (-10.0, 52.0, "left") if above else (-20.0, -75.0, "left")
    p.add_layout(
        Label(
            x=x_end,
            y=y_end,
            x_offset=x_offset,
            y_offset=y_offset,
            text=name,
            text_font_size="30pt",
            text_font_style="bold",
            text_color=INK,
            text_align=align,
        )
    )

# Save HTML + PNG via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

W, H = 2400, 2400
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)

driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
