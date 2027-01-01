"""anyplot.ai
network-hierarchical: Hierarchical Network Graph with Tree Layout
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Hover box stays light with dark text in both themes
TIP_BG = "#FFFDF6"
TIP_INK = "#1A1A17"

# Imprint palette (levels use the sequential marks ramp below, since depth is ordered)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks: (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
PARENT = "Parent"  # role: parent
CHILD = "Child"  # role: node

# Data: replace this block with your own edge list, for example df = pd.read_csv("reports_to.csv")
# Software company org chart, 24 people over 4 management levels (parent -> child)
reports = {
    "CEO": ["VP Engineering", "VP Product", "VP Operations"],
    "VP Engineering": ["Frontend Dir.", "Backend Dir."],
    "VP Product": ["PM Lead", "UX Lead"],
    "VP Operations": ["IT Manager", "HR Manager"],
    "Frontend Dir.": ["FE Dev 1", "FE Dev 2"],
    "Backend Dir.": ["BE Dev 1", "BE Dev 2", "BE Dev 3"],
    "PM Lead": ["PM 1", "PM 2"],
    "UX Lead": ["Designer 1", "Designer 2"],
    "IT Manager": ["IT Support 1", "IT Support 2"],
    "HR Manager": ["HR Spec 1", "HR Spec 2", "Recruiter"],
}
df = pd.DataFrame(
    [(parent, child) for parent, children in reports.items() for child in children], columns=[PARENT, CHILD]
)

# Plot: reads only df and the constants above
# Depth of each node below the root (the one node that is never a child), in order of appearance
roots = [p for p in df[PARENT].unique() if p not in set(df[CHILD])]
parent_of = dict(zip(df[CHILD], df[PARENT], strict=True))
depth = {}
for node in [*roots, *df[CHILD]]:
    steps, up = 0, node
    while up in parent_of:
        up, steps = parent_of[up], steps + 1
    depth[node] = steps
nodes = pd.DataFrame({"label": list(depth), "level": list(depth.values())})
n_levels = nodes["level"].max() + 1

# Tree layout: one row per level, nodes of a level spread evenly and centered
SPACING = 1.8
Y_STEP = 2.0
nodes["y"] = -nodes["level"] * Y_STEP
children = df.groupby(PARENT, sort=False)[CHILD].apply(list).to_dict()
# Leaves take consecutive slots in depth-first order; parents sit over the mean of their children
order, stack = [], list(reversed(roots))
while stack:
    node = stack.pop()
    order.append(node)
    stack.extend(reversed(children.get(node, [])))
x_of = {name: i * SPACING for i, name in enumerate(n for n in order if n not in children)}
for name in sorted(children, key=depth.get, reverse=True):
    x_of[name] = sum(x_of[c] for c in children[name]) / len(children[name])
centre = (max(x_of.values()) + min(x_of.values())) / 2
nodes["x"] = [x_of[label] - centre for label in nodes["label"]]
nodes["size"] = 70 - 7 * nodes["level"]
nodes["color"] = [ramp_color(SEQ_MARKS, lvl / max(n_levels - 1, 1)) for lvl in nodes["level"]]
pos = nodes.set_index("label")[["x", "y"]]

edges = pd.DataFrame(
    {
        "x0": pos.loc[df[PARENT], "x"].to_numpy(),
        "y0": pos.loc[df[PARENT], "y"].to_numpy(),
        "x1": pos.loc[df[CHILD], "x"].to_numpy(),
        "y1": pos.loc[df[CHILD], "y"].to_numpy(),
    }
)

W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    title="network-hierarchical · python · bokeh · anyplot.ai",
    tools="",
    toolbar_location=None,
    min_border_left=40,
    min_border_right=40,
    min_border_bottom=60,
    min_border_top=110,
    x_range=(nodes["x"].min() - 0.9, nodes["x"].max() + 0.9),
    y_range=(nodes["y"].min() - 1.4, nodes["y"].max() + 1.6),
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = PAGE_BG
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# Edges: thinner and lighter than the nodes
p.segment(
    x0="x0",
    y0="y0",
    x1="x1",
    y1="y1",
    source=ColumnDataSource(edges),
    line_width=3,
    line_color=INK_SOFT,
    line_alpha=0.45,
)

# Nodes: one renderer per level for the legend
legend_items = []
node_renderers = []
for lvl in range(n_levels):
    rows = nodes[nodes["level"] == lvl]
    renderer = p.scatter(
        x="x",
        y="y",
        source=ColumnDataSource(rows),
        size="size",
        fill_color="color",
        line_color=INK_SOFT,
        line_width=2,
        alpha=0.95,
    )
    name = f"Level {lvl}: {rows['label'].iloc[0]}" if len(rows) == 1 else f"Level {lvl}"
    legend_items.append(LegendItem(label=name, renderers=[renderer]))
    node_renderers.append(renderer)

legend = Legend(
    items=legend_items,
    location="top_right",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_height=40,
    glyph_width=40,
    spacing=10,
    padding=22,
    border_line_color=INK_SOFT,
    border_line_width=2,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.95,
)
p.add_layout(legend, "center")

# Labels above their own node
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="label",
        source=ColumnDataSource(nodes),
        text_font_size="28pt",
        text_color=INK,
        text_align="center",
        y_offset=42,
        background_fill_color=PAGE_BG,
        background_fill_alpha=1.0,
    )
)
TIP_STYLE = f"font-size:28pt; color:{TIP_INK}; background:{TIP_BG}; padding:6px 12px;"
p.add_tools(
    HoverTool(
        renderers=node_renderers,
        tooltips=(
            f'<div style="{TIP_STYLE}"><b>Role:</b> @label</div><div style="{TIP_STYLE}"><b>Level:</b> @level</div>'
        ),
    )
)

p.title.text_font_size = "44pt"
p.title.text_color = INK
p.title.align = "center"

# Save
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
