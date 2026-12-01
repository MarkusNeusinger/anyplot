""" anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — node types in canonical order
COLOR_DECISION = "#009E73"  # position 1, brand green
COLOR_CHANCE = "#C475FD"  # position 2, lavender
COLOR_TERMINAL = "#4467A3"  # position 3, blue
COLOR_PRUNE = "#AE3030"  # position 5, semantic: error/rejected

# Constants
DECISION, CHANCE, TERMINAL = "decision", "chance", "terminal"  # node types and their shapes

# Columns: set these to your table's column names
NODE_ID = "node_id"  # role: node_id
NODE_TYPE = "node_type"  # role: node_type
PARENT_ID = "parent_id"  # role: parent_id
BRANCH_LABEL = "branch_label"  # role: branch_label
PROBABILITY = "probability"  # role: probability
PAYOFF = "payoff"  # role: payoff

# Data: replace this block with your own table, for example df = pd.read_csv("tree.csv")
# Two-stage investment decision tree (payoffs in $K); children are listed top to bottom.
df = pd.DataFrame(
    [
        ("D1", DECISION, None, None, None, None),
        ("C1", CHANCE, "D1", "Launch Product", None, None),
        ("C2", CHANCE, "D1", "License Tech", None, None),
        ("T1", TERMINAL, "D1", "Do Nothing", None, 0),
        ("D2", DECISION, "C1", "High Demand", 0.6, None),
        ("T2", TERMINAL, "C1", "Low Demand", 0.4, 50),
        ("T3", TERMINAL, "C2", "Strong Partner", 0.5, 250),
        ("T4", TERMINAL, "C2", "Weak Partner", 0.5, 120),
        ("C3", CHANCE, "D2", "Expand", None, None),
        ("T5", TERMINAL, "D2", "Don't Expand", None, 300),
        ("T6", TERMINAL, "C3", "Success", 0.7, 500),
        ("T7", TERMINAL, "C3", "Failure", 0.3, 100),
    ],
    columns=[NODE_ID, NODE_TYPE, PARENT_ID, BRANCH_LABEL, PROBABILITY, PAYOFF],
)

# Plot: reads only df and the constants above
# Canvas: 3200×1800 landscape (Imprint catalog standard)
W, H = 3200, 1800
X_RANGE = (-280, 3250)
Y_RANGE = (-100, 1880)
X_LEFT, X_RIGHT = 220, 2800  # root column and deepest column, data units ≈ pixels
Y_BOTTOM, Y_TOP = 125, 1620  # lowest and highest leaf row

rows = df.drop_duplicates(NODE_ID).set_index(NODE_ID)
linked = rows[rows[PARENT_ID].isin(rows.index)]
children = {nid: list(g.index) for nid, g in linked.groupby(PARENT_ID, sort=False)}
root = rows.index[~rows[PARENT_ID].isin(rows.index)][0]

# Depth, leaf order (top to bottom as listed) and EMV rollback
depth, leaf_order = {root: 0}, []
stack = [root]
while stack:
    nid = stack.pop()
    kids = children.get(nid, [])
    if not kids:
        leaf_order.append(nid)
    for k in kids:
        depth[k] = depth[nid] + 1
    stack.extend(reversed(kids))

emv = {}


def roll(nid):
    kids = children.get(nid, [])
    if not kids:
        emv[nid] = float(rows.at[nid, PAYOFF])
    else:
        vals = [roll(k) for k in kids]
        if rows.at[nid, NODE_TYPE] == DECISION:
            emv[nid] = max(vals)
        else:
            emv[nid] = sum(rows.at[k, PROBABILITY] * v for k, v in zip(kids, vals, strict=True))
    return emv[nid]


roll(root)

# Layout: x from depth (terminals share the right edge), y from leaf rows; a parent sits at the middle of its children
inner_depth = max([d for nid, d in depth.items() if nid in children], default=0)
step = (X_RIGHT - X_LEFT) / (inner_depth + 1)
x_pos = {nid: X_LEFT + d * step if nid in children else X_RIGHT for nid, d in depth.items()}
y_pos = {leaf: Y_TOP - i / max(len(leaf_order) - 1, 1) * (Y_TOP - Y_BOTTOM) for i, leaf in enumerate(leaf_order)}


def place(nid):
    kids = children.get(nid, [])
    if kids:
        ys = [place(k) for k in kids]
        y_pos[nid] = (ys[0] + ys[-1]) / 2
    return y_pos[nid]


place(root)

# A branch is pruned when it, or one above it, is a decision option that is not the best
pruned = {}
for nid in sorted(depth, key=depth.get):
    parent = rows.at[nid, PARENT_ID]
    if nid == root:
        continue
    worse = rows.at[parent, NODE_TYPE] == DECISION and emv[nid] < emv[parent]
    pruned[nid] = worse or pruned.get(parent, False)

# Optimal-path highlight: the band spanned by the unpruned routes
kept = [y_pos[nid] for nid in pruned if not pruned[nid]] or [y_pos[root]]
band_bottom, band_top = min(kept) - 50, max(kept) + 50

p = figure(
    width=W,
    height=H,
    title="tree-decision · python · bokeh · anyplot.ai",
    x_range=X_RANGE,
    y_range=Y_RANGE,
    toolbar_location=None,  # omit toolbar so exported PNG height == H
    min_border_bottom=60,
    min_border_left=60,
    min_border_top=110,
    min_border_right=60,
)

# Subtle fill highlighting the optimal-path region
p.add_layout(BoxAnnotation(bottom=band_bottom, top=band_top, fill_color=COLOR_DECISION, fill_alpha=0.04))

# Draw edges: right-angle connectors (horizontal → vertical → horizontal)
for dst in pruned:
    src = rows.at[dst, PARENT_ID]
    sx, sy, dx, dy = x_pos[src], y_pos[src], x_pos[dst], y_pos[dst]
    mid_x = sx + 0.72 * step
    is_pruned = pruned[dst]

    lw = 4 if is_pruned else 7
    alpha = 0.35 if is_pruned else 0.80
    dash = [14, 8] if is_pruned else "solid"

    p.line(
        [sx, mid_x, mid_x, dx], [sy, sy, dy, dy], line_width=lw, line_alpha=alpha, line_color=INK_SOFT, line_dash=dash
    )

    # Branch label — placed on the vertical connector segment
    prob = rows.at[dst, PROBABILITY]
    branch_text = rows.at[dst, BRANCH_LABEL] if pd.isna(prob) else f"{rows.at[dst, BRANCH_LABEL]} (p={prob})"
    label_y = (sy + dy) / 2
    p.add_layout(
        Label(
            x=mid_x,
            y=label_y,
            text=branch_text,
            text_font_size="28pt",
            text_color=INK_MUTED if is_pruned else INK_SOFT,
            text_align="right",
            text_baseline="middle",
            x_offset=-10,
        )
    )

    # Red cross mark on pruned branches
    if is_pruned:
        cx, cy, cs = mid_x + 48, label_y, 18
        p.multi_line(
            [[cx - cs, cx + cs], [cx - cs, cx + cs]],
            [[cy - cs, cy + cs], [cy + cs, cy - cs]],
            line_width=5,
            line_color=COLOR_PRUNE,
            line_alpha=0.75,
        )


def node_source(kind):
    ids = [nid for nid in depth if rows.at[nid, NODE_TYPE] == kind]
    return ColumnDataSource(
        data={
            "x": [x_pos[n] for n in ids],
            "y": [y_pos[n] for n in ids],
            "name": ids,
            "emv": [f"${emv[n]:g}K" for n in ids],
            NODE_TYPE: [kind.capitalize()] * len(ids),
        }
    )


decision_src, chance_src, terminal_src = (node_source(k) for k in (DECISION, CHANCE, TERMINAL))

# Decision nodes — squares (width/height in data units ≈ pixels)
r_dec = p.rect(
    "x",
    "y",
    width=100,
    height=100,
    source=decision_src,
    fill_color=COLOR_DECISION,
    fill_alpha=0.90,
    line_color=INK,
    line_width=3,
)

# Chance nodes — circles (size in screen px)
r_ch = p.scatter(
    "x",
    "y",
    source=chance_src,
    size=80,
    marker="circle",
    fill_color=COLOR_CHANCE,
    fill_alpha=0.90,
    line_color=INK,
    line_width=3,
)

# Terminal nodes — right-pointing triangles
r_term = p.scatter(
    "x",
    "y",
    source=terminal_src,
    size=78,
    marker="triangle",
    fill_color=COLOR_TERMINAL,
    fill_alpha=0.90,
    line_color=INK,
    line_width=3,
    angle=-np.pi / 2,
)

# Interactive hover
p.add_tools(
    HoverTool(
        renderers=[r_dec, r_ch, r_term],
        tooltips=f"""
        <div style="font-size:18px;padding:8px;background:{ELEVATED_BG};
                    color:{INK};border-radius:4px;border:1px solid {INK_SOFT};">
            <b>@name</b> (@{{{NODE_TYPE}}})<br/>Value: <b>@emv</b>
        </div>
        """,
        point_policy="snap_to_data",
    )
)

# Node labels — placed in data coordinates to avoid overlapping node shapes.
# Decision/chance: label bottom above the node centre (clears shape top).
# Terminal: label top 65 data units below node centre (clears triangle bottom).
for nid in depth:
    kind = rows.at[nid, NODE_TYPE]
    if kind == TERMINAL:
        p.add_layout(
            Label(
                x=x_pos[nid],
                y=y_pos[nid] - 70,  # below triangle
                text=f"${emv[nid]:g}K",
                text_font_size="30pt",
                text_font_style="bold",
                text_align="center",
                text_baseline="top",
                text_color=INK,
            )
        )
    else:
        offset = 78 if kind == DECISION else 130
        p.add_layout(
            Label(
                x=x_pos[nid],
                y=y_pos[nid] + offset,
                text=f"EMV ${emv[nid]:g}K",
                text_font_size="28pt",
                text_font_style="bold",
                text_align="center",
                text_baseline="bottom",
                text_color=INK,
            )
        )

# Legend — top-left corner
leg_x = 30
leg_y0 = 1720
leg_gap = 80

for i, (ntype, color, marker, label) in enumerate(
    [
        (DECISION, COLOR_DECISION, "square", "Decision Node"),
        (CHANCE, COLOR_CHANCE, "circle", "Chance Node"),
        (TERMINAL, COLOR_TERMINAL, "triangle", "Terminal Node"),
    ]
):
    ly = leg_y0 - i * leg_gap
    angle = -np.pi / 2 if ntype == TERMINAL else 0
    p.scatter([leg_x + 18], [ly], size=34, marker=marker, fill_color=color, line_color=INK, line_width=2, angle=angle)
    p.add_layout(
        Label(
            x=leg_x + 18,
            y=ly,
            text=label,
            text_font_size="30pt",
            text_color=INK_SOFT,
            x_offset=22,
            text_baseline="middle",
        )
    )

# Pruned legend entry
ly = leg_y0 - 3 * leg_gap
p.line([leg_x + 5, leg_x + 32], [ly, ly], line_width=4, line_dash=[10, 6], line_color=INK_SOFT, line_alpha=0.55)
cs = 9
p.multi_line(
    [[leg_x + 18 - cs, leg_x + 18 + cs], [leg_x + 18 - cs, leg_x + 18 + cs]],
    [[ly - cs, ly + cs], [ly + cs, ly - cs]],
    line_width=4,
    line_color=COLOR_PRUNE,
    line_alpha=0.75,
)
p.add_layout(
    Label(
        x=leg_x + 18,
        y=ly,
        text="Pruned (suboptimal)",
        text_font_size="30pt",
        text_color=INK_SOFT,
        x_offset=22,
        text_baseline="middle",
    )
)

# Theme-adaptive chrome
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = INK_SOFT
p.outline_line_alpha = 0.25
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save interactive HTML (required catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome — same pattern as highcharts.py.
# window-size must match figure width/height exactly so the bokeh canvas fills
# the viewport without white space.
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
# Force exact viewport dimensions via CDP — avoids the ~139 px browser-chrome
# overhead that headless Chrome subtracts from --window-size height.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh JS render
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
