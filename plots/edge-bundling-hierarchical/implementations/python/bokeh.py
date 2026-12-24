""" anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, DataRange1d, HoverTool, Legend
from bokeh.plotting import figure
from scipy.interpolate import BSpline
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BETA = 0.85  # bundling strength: 0 draws straight lines, 1 follows the hierarchy fully
GROUP_RADIUS = 0.5  # radius of the (undrawn) group nodes of the hierarchy
GAP_SLOTS = 1.5  # empty leaf slots between two groups on the circle


def bundled_path(ctrl, beta, samples=80):
    """Clamped B-spline through control points pulled toward their chord by 1 - beta."""
    n = len(ctrl)
    chord = ctrl[0] + np.linspace(0, 1, n)[:, None] * (ctrl[-1] - ctrl[0])
    pts = beta * ctrl + (1 - beta) * chord
    k = min(3, n - 1)
    knots = np.concatenate([np.zeros(k), np.linspace(0, 1, n - k + 1), np.ones(k)])
    curve = BSpline(knots, pts, k)(np.linspace(0, 1, samples))
    return curve[:, 0], curve[:, 1]


# Columns: set these to your table's column names
SOURCE = "Citing catalogue entry"  # role: source
SOURCE_GROUP = "Department"  # role: source_group
TARGET = "Cited catalogue entry"  # role: target
TARGET_GROUP = "Cited department"  # role: target_group
WEIGHT = "Shared references"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("catalogue_links.csv")
np.random.seed(42)
departments = {
    "Prehistory": [
        "Hand axe",
        "Flint blade",
        "Bone needle",
        "Clay figurine",
        "Bronze torc",
        "Beaker pot",
        "Antler pick",
    ],
    "Ancient Egypt": ["Scarab", "Canopic jar", "Ushabti", "Funerary papyrus", "Faience bowl", "Stela", "Mummy mask"],
    "Near East": ["Cylinder seal", "Clay tablet", "Wall relief", "Ivory panel", "Glazed brick", "Boundary stone"],
    "Greece & Rome": ["Krater", "Amphora", "Kouros", "Glass flask", "Coin hoard", "Oil lamp", "Fresco", "Mosaic"],
    "Medieval Europe": ["Reliquary", "Psalter", "Seal matrix", "Chess piece", "Enamel plaque", "Pilgrim badge"],
    "East Asia": ["Bronze vessel", "Jade disc", "Celadon vase", "Lacquer box", "Silk scroll", "Bronze mirror"],
}
names = list(departments)
# How often entries of one department cite another: trade and influence routes form the bundles
affinity = np.array(
    [
        [6, 1, 2, 1, 0.3, 0.2],
        [1, 7, 5, 2, 0.3, 0.2],
        [2, 5, 6, 4, 0.5, 0.4],
        [1, 2, 4, 7, 4, 0.8],
        [0.3, 0.3, 0.5, 4, 6, 1.5],
        [0.2, 0.2, 0.4, 0.8, 1.5, 6],
    ]
)
pairs = [(i, j) for i in range(len(names)) for j in range(len(names))]
probs = np.array([affinity[i, j] for i, j in pairs])
rows = []
for idx in np.random.choice(len(pairs), size=190, p=probs / probs.sum()):
    i, j = pairs[idx]
    src = np.random.choice(departments[names[i]])
    tgt = np.random.choice([e for e in departments[names[j]] if e != src])
    rows.append((src, names[i], tgt, names[j], int(np.random.choice([1, 1, 1, 2, 2, 3, 4, 5]))))
df = pd.DataFrame(rows, columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP, WEIGHT])
df = df.drop_duplicates(subset=[SOURCE, TARGET], ignore_index=True)

# Plot: reads only df and the constants above
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["leaf", "group"], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["leaf", "group"], axis=1),
    ],
    ignore_index=True,
).dropna()
# Each leaf belongs to one group: the group it first appears with, sources first
leaves = ends.drop_duplicates(subset="leaf", ignore_index=True)
group_of = dict(zip(leaves["leaf"], leaves["group"], strict=True))
groups = list(dict.fromkeys(leaves["group"]))
color_of = {g: IMPRINT_PALETTE[k % len(IMPRINT_PALETTE)] for k, g in enumerate(groups)}  # a ninth group reuses a colour
leaves["order"] = leaves["group"].map({g: k for k, g in enumerate(groups)})
leaves = leaves.sort_values("order", kind="stable", ignore_index=True)

# Leaf angles: clockwise from 12 o'clock, a gap of GAP_SLOTS before each group
slot = np.arange(len(leaves)) + GAP_SLOTS * leaves["order"].to_numpy()
total_slots = len(leaves) + GAP_SLOTS * len(groups)
step = 2 * np.pi / total_slots
leaves["theta"] = np.pi / 2 - step * (slot + GAP_SLOTS / 2)
leaves["x"] = np.cos(leaves["theta"])
leaves["y"] = np.sin(leaves["theta"])
leaf_xy = dict(zip(leaves["leaf"], leaves[["x", "y"]].to_numpy(), strict=True))
group_theta = leaves.groupby("group", sort=False)["theta"].mean()
group_xy = {g: GROUP_RADIUS * np.array([np.cos(t), np.sin(t)]) for g, t in group_theta.items()}

# Bundled links: leaf → group → center → group → leaf; a link inside one group skips the center
links = df[df[SOURCE].isin(group_of) & df[TARGET].isin(group_of)]
xs, ys = [], []
for src, tgt in links[[SOURCE, TARGET]].itertuples(index=False):
    s_grp, t_grp = group_of[src], group_of[tgt]
    if s_grp == t_grp:
        ctrl = np.array([leaf_xy[src], group_xy[s_grp], leaf_xy[tgt]])
    else:
        ctrl = np.array([leaf_xy[src], group_xy[s_grp], (0.0, 0.0), group_xy[t_grp], leaf_xy[tgt]])
    path_x, path_y = bundled_path(ctrl, BETA)
    xs.append(path_x)
    ys.append(path_y)
w = links[WEIGHT].astype(float)
w_span = w.max() - w.min()
width = 1.6 + 4.4 * ((w - w.min()) / w_span if w_span > 0 else 0.5)
link_source = ColumnDataSource(
    {
        "xs": xs,
        "ys": ys,
        "color": links[SOURCE].map(group_of).map(color_of).to_list(),
        "width": width.to_list(),
        "src": links[SOURCE].astype(str).to_list(),
        "tgt": links[TARGET].astype(str).to_list(),
        "weight": w.to_list(),
    }
)

# Leaf labels follow the radius, flipped on the left half so they never read upside down
right = np.cos(leaves["theta"]) >= 0
label_r = 1.075
label_source = ColumnDataSource(
    {
        "x": label_r * leaves["x"],
        "y": label_r * leaves["y"],
        "text": leaves["leaf"].astype(str),
        "angle": np.where(right, leaves["theta"], leaves["theta"] + np.pi),
        "align": np.where(right, "left", "right"),
    }
)

# Room for the longest label: about 0.5 em per character at 30pt (40 px) on a ~2000 px frame
longest = leaves["leaf"].astype(str).str.len().max()
reach = 1.09 / (1 - 2 * 0.5 * 40 * longest / 2000)

title = "Museum Catalogue Cross-References · edge-bundling-hierarchical · python · bokeh · anyplot.ai"
p = figure(
    width=2400,
    height=2400,
    title=title,
    toolbar_location=None,
    match_aspect=True,
    min_border_left=40,
    min_border_right=40,
    min_border_top=110,
    min_border_bottom=110,
)
# The ranges fit the invisible corner points at ±reach; match_aspect keeps the circle round
p.x_range = DataRange1d(range_padding=0)
p.y_range = DataRange1d(range_padding=0)
p.scatter(x=[-reach, reach], y=[-reach, reach], alpha=0)

links_renderer = p.multi_line(
    xs="xs", ys="ys", source=link_source, line_color="color", line_width="width", line_alpha=0.38
)
p.add_tools(
    HoverTool(
        renderers=[links_renderer],
        tooltips=[(SOURCE, "@src"), (TARGET, "@tgt"), (WEIGHT, "@weight")],
        line_policy="interp",
    )
)

# Group arcs just outside the leaves; their legend names each department
half = step / 2
legend_items = []
for g in groups:
    t = leaves.loc[leaves["group"] == g, "theta"]
    arc = p.annular_wedge(
        x=0,
        y=0,
        inner_radius=1.025,
        outer_radius=1.05,
        start_angle=t.min() - half,
        end_angle=t.max() + half,
        color=color_of[g],
        line_color=None,
    )
    legend_items.append((str(g), [arc]))

p.scatter(
    x=leaves["x"],
    y=leaves["y"],
    size=14,
    color=leaves["group"].map(color_of).to_list(),
    line_color=PAGE_BG,
    line_width=2,
)
p.text(
    x="x",
    y="y",
    text="text",
    angle="angle",
    text_align="align",
    text_baseline="middle",
    source=label_source,
    text_font_size="30pt",
    text_color=INK_SOFT,
)

legend_title = f"{SOURCE_GROUP} · link color = citing entry's department · wider link = more {WEIGHT.lower()}"
legend = Legend(items=legend_items, title=legend_title, orientation="horizontal", ncols=3, location="center")
p.add_layout(legend, "below")

# Style
p.title.text_font_size = f"{max(34, round(50 * 67 / len(title)))}pt"
p.title.text_color = INK
p.title.align = "center"
p.axis.visible = False
p.grid.visible = False
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 70  # clear space between the legend box and the canvas edge
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save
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
