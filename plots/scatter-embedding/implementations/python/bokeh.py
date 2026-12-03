""" anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Label, Range1d, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from sklearn.datasets import make_blobs
from sklearn.manifold import TSNE


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical categorical order, first series always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERPLEXITY = 30

# Columns: set these to your table's column names
X = "t-SNE 1"  # role: x
Y = "t-SNE 2"  # role: y
CLUSTER = "Cluster"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# Synthetic high-dimensional document embeddings reduced via t-SNE. Cluster centers
# and spreads are varied (rather than uniform) to mimic the ambiguity real embeddings
# show: Data Engineering is nudged close to Machine Learning so the two overlap
# slightly, and cluster_std differs per group.
cluster_names = [
    "Machine Learning",
    "Data Engineering",
    "Natural Language Processing",
    "Computer Vision",
    "Distributed Systems",
    "Bioinformatics",
]
np.random.seed(42)
n_features = 20
centers = np.random.uniform(-10, 10, size=(6, n_features))
centers[1] = centers[0] + np.random.normal(scale=1.5, size=n_features)
cluster_std = [2.5, 3.2, 2.1, 2.9, 1.9, 3.5]
features, cluster_ids = make_blobs(n_samples=900, n_features=n_features, centers=centers, cluster_std=cluster_std)
embedding = TSNE(n_components=2, perplexity=PERPLEXITY, random_state=42, max_iter=1000).fit_transform(features)
df = pd.DataFrame(
    {X: embedding[:, 0], Y: embedding[:, 1], CLUSTER: pd.Categorical.from_codes(cluster_ids, cluster_names)}
).sort_values(CLUSTER, kind="stable")

# Plot: reads only df and the constants above
# Fit axes to the 2nd-98th percentile rather than the raw min/max — a handful of
# t-SNE stragglers otherwise inflate the range and leave empty margins.
x_lo, x_hi = np.nanpercentile(df[X], [2, 98])
y_lo, y_hi = np.nanpercentile(df[Y], [2, 98])
x_pad = (x_hi - x_lo) * 0.10
y_pad = (y_hi - y_lo) * 0.10
clusters = list(df[CLUSTER].astype(str).unique())

# Canonical 3200x1800 landscape canvas
W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    title="NLP Document Clusters · scatter-embedding · python · bokeh · anyplot.ai",
    x_range=Range1d(x_lo - x_pad, x_hi + x_pad),
    y_range=Range1d(y_lo - y_pad, y_hi + y_pad),
    tools="pan,wheel_zoom,box_zoom,reset,hover",
    tooltips=[(CLUSTER, f"@{{{CLUSTER}}}")],
    toolbar_location=None,  # default toolbar shrinks the saved PNG below `height=`
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=140,  # extra room for the two-line title + subtitle stack
    min_border_right=50,
)

p.add_layout(
    Title(
        text=f"t-SNE (perplexity={PERPLEXITY})", text_font_size="30pt", text_color=INK_SOFT, text_font_style="italic"
    ),
    "above",
)

# Chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"

p.xaxis.axis_label = X
p.yaxis.axis_label = Y
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"

# Hide tick labels — embedding coordinates are not directly interpretable
p.xaxis.major_label_text_alpha = 0
p.yaxis.major_label_text_alpha = 0
p.xaxis.major_tick_line_alpha = 0
p.yaxis.major_tick_line_alpha = 0
p.xaxis.minor_tick_line_alpha = 0
p.yaxis.minor_tick_line_alpha = 0

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

# One scatter call per cluster so Bokeh assigns legend entries
for i, name in enumerate(clusters):
    p.scatter(
        x=X,
        y=Y,
        source=ColumnDataSource(df[df[CLUSTER] == name]),
        color=IMPRINT_PALETTE[i],
        size=14,
        alpha=0.40,
        line_color=PAGE_BG,
        line_width=0.6,
        legend_label=name,
    )

# Centroid annotations — label each cluster at its centre
centroids = df.groupby(CLUSTER, sort=False, observed=True)[[X, Y]].mean()
px_per_x = (W - 230) / (x_hi - x_lo + 2 * x_pad)
px_per_y = (H - 300) / (y_hi - y_lo + 2 * y_pad)
for i, name in enumerate(clusters):
    # A label whose box would touch a close neighbour's box moves away from it:
    # the upper centroid's box sits above its centroid, the lower one's below.
    dx_px = (centroids[X] - centroids.loc[name, X]) * px_per_x
    dy_px = (centroids[Y] - centroids.loc[name, Y]) * px_per_y
    near = (dx_px.abs() < 650) & (dy_px.abs() < 100) & (centroids.index != name)
    side = 0 if not near.any() else (1 if dy_px[near].mean() < 0 else -1)
    p.add_layout(
        Label(
            x=float(centroids.loc[name, X]),
            y=float(centroids.loc[name, Y]),
            y_offset=side * 8,
            text=name,
            text_font_size="26pt",
            text_color=INK,
            text_align="center",
            text_baseline={1: "bottom", 0: "middle", -1: "top"}[side],
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.80,
            border_line_color=IMPRINT_PALETTE[i],
            border_line_width=2,
            border_line_alpha=0.7,
            padding=8,
        )
    )

# Style legend
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 34
p.legend.glyph_width = 34
p.legend.location = "top_right"
p.legend.click_policy = "hide"

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome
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
# Headless Chrome's --window-size sets the OUTER window, which still reserves a
# phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
