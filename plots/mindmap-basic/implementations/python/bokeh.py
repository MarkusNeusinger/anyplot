""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per main branch, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
W, H = 3200, 1800
BORDER_TOP, BORDER = 150, 30
FONT_PT = {0: 44, 1: 38, 2: 34}  # center, main branches, deeper ideas
PX_PER_PT = 4 / 3
CHAR_WIDTH = 0.51  # average glyph width as a share of the font size

# Columns: set these to your table's column names
NODE = "Node"  # role: node
PARENT = "Parent"  # role: parent
LABEL = "Label"  # role: label
SIBLING_ORDER = "Sibling order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("mindmap.csv")
rows = [
    ("thesis", None, "Doctoral thesis", None),
    ("question", "thesis", "Research question", 1),
    ("gap", "question", "Knowledge gap", 1),
    ("hypotheses", "question", "Hypotheses", 2),
    ("scope", "question", "Scope and limits", 3),
    ("literature", "thesis", "Literature", 2),
    ("search", "literature", "Database search", 1),
    ("keywords", "search", "Keyword strings", 1),
    ("citations", "search", "Citation tracking", 2),
    ("matrix", "literature", "Synthesis matrix", 2),
    ("references", "literature", "Reference manager", 3),
    ("methods", "thesis", "Methods", 3),
    ("design", "methods", "Study design", 1),
    ("pilot", "design", "Pilot study", 1),
    ("sampling", "design", "Sampling plan", 2),
    ("ethics", "methods", "Ethics approval", 2),
    ("instruments", "methods", "Survey items", 3),
    ("data", "thesis", "Data", 4),
    ("fieldwork", "data", "Fieldwork", 1),
    ("cleaning", "data", "Cleaning", 2),
    ("analysis", "data", "Analysis", 3),
    ("models", "analysis", "Mixed models", 1),
    ("scripts", "analysis", "Reproducible code", 2),
    ("writing", "thesis", "Writing", 5),
    ("outline", "writing", "Chapter outline", 1),
    ("drafts", "writing", "Draft schedule", 2),
    ("feedback", "writing", "Peer feedback", 3),
    ("supervision", "thesis", "Supervision", 6),
    ("meetings", "supervision", "Monthly meetings", 1),
    ("committee", "supervision", "Thesis committee", 2),
    ("milestones", "supervision", "Milestones", 3),
    ("proposal", "milestones", "Proposal defense", 1),
    ("defense", "milestones", "Final defense", 2),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER]).astype({SIBLING_ORDER: "Int64"})

# Plot: reads only df and the constants above
tree = pd.DataFrame(
    {
        "node": df[NODE].astype(str),
        "parent": df[PARENT].where(df[PARENT].notna() & (df[PARENT].astype(str) != ""), None),
        "label": df[LABEL].where(df[LABEL].notna(), df[NODE]).astype(str),
        "order": pd.to_numeric(df[SIBLING_ORDER], errors="coerce"),
        "row": np.arange(len(df)),
    }
)
labels = dict(zip(tree["node"], tree["label"], strict=True))
root = tree.loc[tree["parent"].isna(), "node"].iloc[0]
children = {
    parent: list(group["node"])
    for parent, group in tree.sort_values(["order", "row"], na_position="last").groupby("parent", sort=False)
}

# Depth, main branch and side of every idea reachable from the central topic
main_branches = children.get(root, [])
n_right = (len(main_branches) + 1) // 2
depth, branch, side = {root: 0}, {root: -1}, {root: 0}
queue = list(main_branches)
for i, node in enumerate(main_branches):
    depth[node], branch[node], side[node] = 1, i, 1 if i < n_right else -1
while queue:
    node = queue.pop(0)
    for child in children.get(node, []):
        depth[child], branch[child], side[child] = depth[node] + 1, branch[node], side[node]
        queue.append(child)

# Vertical slots: leaves in reading order, clockwise from the top right, a half slot between branches
y_slot = {}
for branches in (main_branches[:n_right], main_branches[n_right:][::-1]):
    slot = 0.0
    for top in branches:
        stack = [top]
        while stack:
            node = stack.pop()
            kids = children.get(node, [])
            if kids:
                stack.extend(kids[::-1])
            else:
                y_slot[node] = slot
                slot += 1
        slot += 0.5
max_slots = max([v + 1 for v in y_slot.values()] + [1])

# One scale for text, lines and gaps, so the map fits the canvas for any table
max_depth = max(depth.values())
font_px = {d: FONT_PT[min(d, 2)] * PX_PER_PT for d in range(max_depth + 1)}
stem_len = {  # bold main-branch labels run wider, so their stems get more room
    n: len(labels[n]) * font_px[depth[n]] * CHAR_WIDTH + (0.9 if depth[n] == 1 else 0.5) * font_px[depth[n]]
    for n in depth
}
center_half = len(labels[root]) * font_px[0] * CHAR_WIDTH / 2 + 0.6 * font_px[0]
gap_px = 1.1 * font_px[2]
half_w, half_h = (W - 2 * BORDER) / 2, (H - BORDER_TOP - BORDER) / 2

# Each side gets its own columns, as wide as the longest idea there that has children
x_start, extent = {}, {}
for s in (1, -1):
    x = center_half
    for d in range(1, max_depth + 1):
        x_start[s, d] = x + gap_px
        x = x_start[s, d] + max([stem_len[n] for n in children if depth.get(n) == d and side[n] == s] + [0])
    extent[s] = max([x_start[s, depth[n]] + stem_len[n] for n in depth if side[n] == s] + [center_half])
    extent[s] += 0.5 * font_px[2]
scale = min(1.0, 2 * half_w / (extent[1] + extent[-1]), 2 * half_h / (max_slots * 1.9 * font_px[2]))
row_h = min(2 * (half_h - font_px[2]) / max_slots, 3.2 * font_px[2] * scale)
x_lo = (extent[1] - extent[-1]) * scale / 2 - half_w  # centres the map by its real extent

# Leaves get their slot, every parent sits at the middle of its children
y_pos = {node: ((max_slots - 1) / 2 - slot) * row_h for node, slot in y_slot.items()}
for node in sorted(depth, key=depth.get, reverse=True):
    kids = [k for k in children.get(node, []) if k in y_pos]
    if kids:
        y_pos[node] = (y_pos[kids[0]] + y_pos[kids[-1]]) / 2
y_pos[root] = 0.0

line_px = {d: 20 * scale * 0.55 ** (d - 1) for d in range(1, max_depth + 1)}
nodes = [n for n in depth if n != root]
stem = pd.DataFrame(
    {
        "node": nodes,
        "label": [labels[n] for n in nodes],
        "theme": [labels[main_branches[branch[n]]] for n in nodes],
        "depth": [depth[n] for n in nodes],
        "side": [side[n] for n in nodes],
        "y": [y_pos[n] for n in nodes],
        "color": [IMPRINT_PALETTE[branch[n]] for n in nodes],
    }
)
stem["width"] = stem["depth"].map(line_px)
stem["x0"] = [side[n] * x_start[side[n], depth[n]] * scale for n in nodes]
stem_end_len = [
    x_start[side[n], depth[n] + 1] - gap_px - x_start[side[n], depth[n]] if n in children else stem_len[n]
    for n in nodes
]
stem["x1"] = stem["x0"] + stem["side"] * np.array(stem_end_len) * scale
stem_end = dict(zip(stem["node"], stem["x1"], strict=True)) | {root: 0.0}

edge = stem.assign(parent=tree.set_index("node").loc[stem["node"], "parent"].to_numpy())
edge["px"] = edge["parent"].map(stem_end)
edge["py"] = edge["parent"].map(y_pos)
edge["cx"] = (edge["px"] + edge["x0"]) / 2

p = figure(
    width=W,
    height=H,
    title="mindmap-basic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    x_range=Range1d(x_lo, x_lo + 2 * half_w),
    y_range=Range1d(-half_h, half_h),
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER,
    min_border_left=BORDER,
    min_border_right=BORDER,
)

# Curved branches with horizontal ends, then the stem each label sits on
edges = ColumnDataSource(edge)
p.bezier(
    x0="px",
    y0="py",
    x1="x0",
    y1="y",
    cx0="cx",
    cy0="py",
    cx1="cx",
    cy1="y",
    line_color="color",
    line_width="width",
    line_cap="round",
    source=edges,
)
stems = p.segment(
    x0="x0", y0="y", x1="x1", y1="y", line_color="color", line_width="width", line_cap="round", source=edges
)

# Labels sit on their own stem and read away from the center
for sign, align in ((1, "left"), (-1, "right")):
    for d in range(1, max_depth + 1):
        rows_d = stem[(stem["side"] == sign) & (stem["depth"] == d)]
        p.text(
            x=rows_d["x0"] + sign * 0.4 * font_px[d] * scale,
            y=rows_d["y"] + rows_d["width"] / 2 + 0.12 * font_px[d] * scale,
            text=rows_d["label"],
            text_align=align,
            text_baseline="bottom",
            text_font_size=f"{FONT_PT[min(d, 2)] * scale:.1f}pt",
            text_font_style="bold" if d == 1 else "normal",
            text_color=INK if d == 1 else INK_SOFT,
        )

# Central topic: a larger node in the neutral ink color
p.ellipse(
    x=0,
    y=0,
    width=2 * center_half * scale,
    height=2.6 * font_px[0] * scale,
    fill_color=INK,
    line_color=PAGE_BG,
    line_width=6,
)
p.text(
    x=[0],
    y=[0],
    text=[labels[root]],
    text_align="center",
    text_baseline="middle",
    text_font_size=f"{FONT_PT[0] * scale:.1f}pt",
    text_font_style="bold",
    text_color=PAGE_BG,
)

p.add_tools(HoverTool(renderers=[stems], tooltips=[("Idea", "@label"), ("Branch", "@theme"), ("Level", "@depth")]))

# Style: no axes, ticks or grid, because positions carry no scale
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

# Save
output_file(f"plot-{THEME}.html", title="mindmap-basic · bokeh · anyplot.ai")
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
