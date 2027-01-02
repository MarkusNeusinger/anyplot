""" anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool
from bokeh.plotting import figure
from scipy.cluster.hierarchy import dendrogram, linkage
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for branches inside a cluster, position 2 for the merges above the cut
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CUT_SHARE = 0.7  # merges above this share of the highest merge distance are colored as between-cluster

# Columns: set these to your table's column names
SAMPLE = "Iris sample"  # role: labels
FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: feature_
DISTANCE = "Merge distance (Ward linkage)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv")
# Rows 16-20, 66-70 and 116-120 of the published Iris dataset (Fisher, 1936), in cm
species = {
    "Setosa": [
        [5.7, 4.4, 1.5, 0.4],
        [5.4, 3.9, 1.3, 0.4],
        [5.1, 3.5, 1.4, 0.3],
        [5.7, 3.8, 1.7, 0.3],
        [5.1, 3.8, 1.5, 0.3],
    ],
    "Versicolor": [
        [6.7, 3.1, 4.4, 1.4],
        [5.6, 3.0, 4.5, 1.5],
        [5.8, 2.7, 4.1, 1.0],
        [6.2, 2.2, 4.5, 1.5],
        [5.6, 2.5, 3.9, 1.1],
    ],
    "Virginica": [
        [6.4, 3.2, 5.3, 2.3],
        [6.5, 3.0, 5.5, 1.8],
        [7.7, 3.8, 6.7, 2.2],
        [7.7, 2.6, 6.9, 2.3],
        [6.0, 2.2, 5.0, 1.5],
    ],
}
names, rows = [], []
for name, measurements in species.items():
    rows += measurements
    names += [f"{name}-{i + 1}" for i in range(len(measurements))]
df = pd.DataFrame(rows, columns=FEATURES)
df.insert(0, SAMPLE, names)

# Plot: reads only df and the constants above
# Items with a missing measurement are left out; features in different units are standardized
table = df.dropna(subset=FEATURES).reset_index(drop=True)
labels = table[SAMPLE].astype(str).tolist()
n_samples = len(labels)
features = table[FEATURES].to_numpy(dtype=float)
units = {name.rsplit("(", 1)[-1] for name in FEATURES}
if len(units) > 1:
    features = (features - features.mean(axis=0)) / features.std(axis=0)
linkage_matrix = linkage(features, method="ward")
max_dist = linkage_matrix[:, 2].max()
cut_height = CUT_SHARE * max_dist

# scipy lays out the U-shaped links; sorted by merge distance they match the rows of the linkage matrix
tree = dendrogram(linkage_matrix, no_plot=True)
leaf_order = tree["leaves"]
ordered_labels = [labels[i] for i in leaf_order]
link_rows = np.argsort(np.array(tree["dcoord"])[:, 1], kind="stable")
members = {i: [labels[i]] for i in range(n_samples)}
branches = {"within": [], "between": []}
for step, link in enumerate(link_rows):
    left, right, dist, count = linkage_matrix[step]
    left, right = int(left), int(right)
    members[n_samples + step] = members[left] + members[right]
    kind = "between" if dist > cut_height else "within"
    branches[kind].append(
        {
            "xs": [x / 10 - 0.5 for x in tree["icoord"][link]],
            "ys": tree["dcoord"][link],
            "distance": f"{dist:.2f}",
            "size": f"{int(count)} items",
            "left": ", ".join(members[left][:3]) + ("..." if len(members[left]) > 3 else ""),
            "right": ", ".join(members[right][:3]) + ("..." if len(members[right]) > 3 else ""),
        }
    )

W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    title="dendrogram-basic · python · bokeh · anyplot.ai",
    x_axis_label=SAMPLE,
    y_axis_label=DISTANCE,
    x_range=(-0.8, n_samples - 0.2),
    y_range=(-max_dist * 0.02, max_dist * 1.06),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Dendrogram branches: one renderer per color class so the legend explains each
renderers = []
styles = {"within": ("Within-cluster", IMPRINT_PALETTE[0]), "between": ("Between-cluster", IMPRINT_PALETTE[1])}
for kind, (legend_text, color) in styles.items():
    if not branches[kind]:
        continue
    source = ColumnDataSource(pd.DataFrame(branches[kind]))
    renderers.append(
        p.multi_line(
            xs="xs",
            ys="ys",
            source=source,
            line_width=6,
            line_color=color,
            line_alpha=0.95,
            hover_line_width=9,
            hover_line_alpha=1.0,
            hover_line_color=IMPRINT_PALETTE[3],
            legend_label=legend_text,
        )
    )

p.add_tools(
    HoverTool(
        renderers=renderers,
        tooltips=[("Merge distance", "@distance"), ("Cluster size", "@size"), ("Left", "@left"), ("Right", "@right")],
        line_policy="interp",
    )
)

# Leaf labels on x-axis
p.xaxis.ticker = FixedTicker(ticks=list(range(n_samples)))
p.xaxis.major_label_overrides = dict(enumerate(ordered_labels))
p.xaxis.major_label_orientation = 0.785  # 45 degrees

# Style
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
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

p.xgrid.visible = False
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

p.xaxis.axis_line_color = None
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.legend.location = "top_right"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.glyph_width = 60
p.legend.glyph_height = 40
p.legend.label_standoff = 16
p.legend.spacing = 14
p.legend.padding = 22
p.legend.margin = 16

# Save HTML, then screenshot it via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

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
