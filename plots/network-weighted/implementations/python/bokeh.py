"""anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
EDGE_GREY = "#7C7B74" if THEME == "light" else "#9A9992"

# Imprint palette: one color per island group, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Island A"  # role: source
TARGET = "Island B"  # role: target
WEIGHT = "Passengers per week"  # role: weight
SOURCE_GROUP = "Group A"  # role: source_group
TARGET_GROUP = "Group B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("ferries.csv")
# Ferry passengers per week between 14 islands of an invented archipelago, one row per route
MAIN, LANTERN, HEATH = "Main Isles", "Lantern Isles", "Heath Isles"
df = pd.DataFrame(
    [
        ("Port Alder", "Kestrel Quay", 9400, MAIN, MAIN),
        ("Port Alder", "Mill Haven", 7200, MAIN, MAIN),
        ("Port Alder", "Oakstead", 2600, MAIN, MAIN),
        ("Kestrel Quay", "Mill Haven", 1900, MAIN, MAIN),
        ("Mill Haven", "Brindle Cross", 1400, MAIN, MAIN),
        ("Oakstead", "Brindle Cross", 800, MAIN, MAIN),
        ("Kestrel Quay", "Brindle Cross", 600, MAIN, MAIN),
        ("Lantern Rock", "Wick Skerry", 8100, LANTERN, LANTERN),
        ("Lantern Rock", "Glimmer Holm", 2300, LANTERN, LANTERN),
        ("Lantern Rock", "Beacon Ness", 1700, LANTERN, LANTERN),
        ("Wick Skerry", "Glimmer Holm", 1100, LANTERN, LANTERN),
        ("Glimmer Holm", "Tallow Isle", 650, LANTERN, LANTERN),
        ("Beacon Ness", "Tallow Isle", 420, LANTERN, LANTERN),
        ("Heather Ness", "Peat Holm", 6100, HEATH, HEATH),
        ("Heather Ness", "Gorse Sound", 1500, HEATH, HEATH),
        ("Peat Holm", "Gorse Sound", 900, HEATH, HEATH),
        ("Gorse Sound", "Linnet Isle", 520, HEATH, HEATH),
        ("Peat Holm", "Linnet Isle", 300, HEATH, HEATH),
        ("Port Alder", "Lantern Rock", 3100, MAIN, LANTERN),
        ("Kestrel Quay", "Wick Skerry", 750, MAIN, LANTERN),
        ("Mill Haven", "Heather Ness", 1250, MAIN, HEATH),
        ("Oakstead", "Gorse Sound", 480, MAIN, HEATH),
        ("Lantern Rock", "Heather Ness", 1000, LANTERN, HEATH),
        ("Beacon Ness", "Linnet Isle", 350, LANTERN, HEATH),
        ("Tallow Isle", "Peat Holm", 560, LANTERN, HEATH),
        ("Brindle Cross", "Tallow Isle", 340, MAIN, LANTERN),
    ],
    columns=[SOURCE, TARGET, WEIGHT, SOURCE_GROUP, TARGET_GROUP],
)

# Plot: reads only df and the constants above
W, H, TOP = 3200, 1800, 110
PLOT_H = H - TOP  # one data unit is one pixel of the plot frame
LEGEND_W = 800  # the right strip is kept free of the network for the legend
NET_RIGHT = W - LEGEND_W

# One line per pair of islands, with the sum of the weights where a pair comes in several rows
rows = df.dropna(subset=[WEIGHT]).copy()
swap = rows[SOURCE].astype(str) > rows[TARGET].astype(str)
rows["lo"] = np.where(swap, rows[TARGET], rows[SOURCE])
rows["hi"] = np.where(swap, rows[SOURCE], rows[TARGET])
pairs = rows.groupby(["lo", "hi"], sort=False)[WEIGHT].sum().reset_index()

# Island groups come from the group columns
group_of = {}
for name_col, group_col in ((SOURCE, SOURCE_GROUP), (TARGET, TARGET_GROUP)):
    group_of.update(dict(zip(rows[name_col], rows[group_col], strict=True)))
islands = list(pd.unique(rows[[SOURCE, TARGET]].to_numpy().ravel()))
groups = list(dict.fromkeys(group_of[i] for i in islands))
group_color = {g: IMPRINT_PALETTE[k] for k, g in enumerate(groups)}
n_nodes = len(islands)
index = {name: i for i, name in enumerate(islands)}
src = pairs["lo"].map(index).to_numpy()
tgt = pairs["hi"].map(index).to_numpy()
weights = pairs[WEIGHT].to_numpy(dtype=float)
w_min, w_max = weights.min(), weights.max()
w_span = (w_max - w_min) or 1.0

# Weighted degree sizes the nodes: diameter in px
weighted_degree = np.zeros(n_nodes)
np.add.at(weighted_degree, src, weights)
np.add.at(weighted_degree, tgt, weights)
wd_span = np.ptp(weighted_degree) or 1.0
node_sizes = 56 + (weighted_degree - weighted_degree.min()) / wd_span * 74
radius = node_sizes / 2

# Edge width in px grows linearly with the weight, and heavier edges are more opaque
edge_w = 3 + (weights - w_min) / w_span * 15
edge_a = 0.55 + (weights - w_min) / w_span * 0.35
LABEL_PX, LABEL_H = 26.0, 46.0  # estimated width per character and height of a 32pt bold label

# Force-directed layout, tried from several seeds: all nodes repel, edges attract in proportion to
# their weight. A layout is kept when no edge runs behind a foreign node and every name has a spot
# beside its own node, clear of edges, other nodes, other names and the legend strip.
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
best = None
for seed in range(1_500_000 // (n_nodes * len(src))):
    rng = np.random.default_rng(seed)
    pos = rng.random((n_nodes, 2)) * 10
    for _ in range(250):
        diff = pos[:, None, :] - pos[None, :, :]
        dist = np.linalg.norm(diff, axis=2) + 0.1
        forces = (diff / dist[..., None] ** 2 * 2).sum(axis=1)
        pull = (pos[tgt] - pos[src]) * 0.05 * np.sqrt(weights / weights.mean())[:, None]
        np.add.at(forces, src, pull)
        np.add.at(forces, tgt, -pull)
        pos += forces * 0.1
    pos = (pos - pos.min(axis=0)) / np.ptp(pos, axis=0)
    cx = 300 + pos[:, 0] * (NET_RIGHT - 600)
    cy = 140 + pos[:, 1] * (PLOT_H - 280)
    centres = np.column_stack([cx, cy])

    # Edges against foreign nodes, and nodes against nodes
    p0, p1 = centres[src], centres[tgt]
    seg = p1 - p0
    rel = centres[:, None, :] - p0[None, :, :]
    t = np.clip((rel * seg).sum(axis=2) / (seg**2).sum(axis=1), 0, 1)
    gap = np.linalg.norm(rel - t[..., None] * seg, axis=2)
    need = radius[:, None] + edge_w[None, :] / 2 + 14
    behind = gap < need
    behind[src, np.arange(len(src))] = False
    behind[tgt, np.arange(len(tgt))] = False
    apart = np.linalg.norm(centres[:, None] - centres[None, :], axis=2)
    crowded = (apart < radius[:, None] + radius[None, :] + 40) & ~np.eye(n_nodes, dtype=bool)
    score = int(behind.sum()) + int(crowded.sum() // 2)

    # Points along every edge, for the label clearance test
    samples, sample_hw = [], []
    for k in range(len(src)):
        steps = int(np.linalg.norm(seg[k]) / 6) + 2
        samples.append(p0[k] + np.linspace(0, 1, steps)[:, None] * seg[k])
        sample_hw.append(np.full(steps, edge_w[k] / 2))
    samples, sample_hw = np.vstack(samples), np.concatenate(sample_hw)

    # Names: first free spot among eight directions at two distances
    labels, taken = [], []
    for i in range(n_nodes):
        w_lab, h_lab = len(str(islands[i])) * LABEL_PX + 8, LABEL_H + 8
        choice = None
        for dist_gap in (16, 40):
            for dx, dy in DIRECTIONS:
                norm = np.hypot(dx, dy)
                ax = cx[i] + dx * (radius[i] + dist_gap) / norm
                ay = cy[i] + dy * (radius[i] + dist_gap) / norm
                x0 = ax if dx > 0 else ax - w_lab if dx < 0 else ax - w_lab / 2
                y0 = ay - h_lab / 2 if dy == 0 else ay if dy > 0 else ay - h_lab
                x1, y1 = x0 + w_lab, y0 + h_lab
                if x0 < 10 or x1 > NET_RIGHT - 20 or y0 < 10 or y1 > PLOT_H - 10:
                    continue
                on_edge = (
                    (np.abs(samples[:, 0] - (x0 + x1) / 2) < w_lab / 2 + sample_hw + 8)
                    & (np.abs(samples[:, 1] - (y0 + y1) / 2) < h_lab / 2 + sample_hw + 8)
                ).any()
                nearest = np.column_stack([np.clip(cx, x0, x1), np.clip(cy, y0, y1)])
                on_node = (np.linalg.norm(nearest - centres, axis=1) < radius + 10)[np.arange(n_nodes) != i].any()
                on_label = any(x0 < b1 + 8 and b0 < x1 + 8 and y0 < c1 + 8 and c0 < y1 + 8 for b0, b1, c0, c1 in taken)
                if not (on_edge or on_node or on_label):
                    choice = (ax, ay, dx, dy, (x0, x1, y0, y1))
                    break
            if choice:
                break
        if choice is None:
            score += 1
            dx, dy = 1, 0
            ax, ay = cx[i] + radius[i] + 16, cy[i]
            choice = (ax, ay, dx, dy, (ax, ax + w_lab, ay - h_lab / 2, ay + h_lab / 2))
        labels.append(choice)
        taken.append(choice[4])
    if best is None or score < best[0]:
        best = (score, cx, cy, labels)
    if score == 0:
        break
_, node_x, node_y, labels = best

edge_source = ColumnDataSource(
    {
        "x0": node_x[src],
        "y0": node_y[src],
        "x1": node_x[tgt],
        "y1": node_y[tgt],
        "width": edge_w,
        "alpha": edge_a,
        "a": pairs["lo"].to_numpy(),
        "b": pairs["hi"].to_numpy(),
        "passengers": [f"{w:,.0f}" for w in weights],
    }
)
node_source = ColumnDataSource(
    {
        "x": node_x,
        "y": node_y,
        "size": node_sizes,
        "name": islands,
        "color": [group_color[group_of[i]] for i in islands],
        "group": [group_of[i] for i in islands],
        "total": [f"{wd:,.0f}" for wd in weighted_degree],
    }
)

p = figure(
    width=W,
    height=H,
    title="network-weighted · python · bokeh · anyplot.ai",
    tools="",
    toolbar_location=None,
    x_range=Range1d(0, W),
    y_range=Range1d(0, PLOT_H),
    min_border_top=TOP,
    min_border_bottom=0,
    min_border_left=0,
    min_border_right=0,
)

# Style
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.align = "center"

# Edges first, so nodes and names sit on top
edges_renderer = p.segment(
    x0="x0",
    y0="y0",
    x1="x1",
    y1="y1",
    source=edge_source,
    line_width="width",
    line_alpha="alpha",
    line_color=EDGE_GREY,
    line_cap="round",
)
nodes_renderer = p.scatter(
    x="x", y="y", source=node_source, size="size", fill_color="color", fill_alpha=1.0, line_color=PAGE_BG, line_width=4
)
p.add_tools(
    HoverTool(
        renderers=[edges_renderer], line_policy="interp", tooltips=[("Route", "@a and @b"), (WEIGHT, "@passengers")]
    ),
    HoverTool(
        renderers=[nodes_renderer], tooltips=[("Island", "@name"), ("Group", "@group"), ("All passengers", "@total")]
    ),
)

# Each name stands beside its own node, at the spot the layout search found free
for island, (ax, ay, dx, dy, _) in zip(islands, labels, strict=True):
    p.text(
        x=[ax],
        y=[ay],
        text=[island],
        text_font_size="32pt",
        text_font_style="bold",
        text_color=INK,
        text_align="left" if dx > 0 else "right" if dx < 0 else "center",
        text_baseline="middle" if dy == 0 else "bottom" if dy > 0 else "top",
    )

# Legend in the free strip on the right: sample edges use the same width and opacity as the data edges
legend_x = NET_RIGHT + 40
legend_y = PLOT_H / 2 + 330
p.text(
    x=[legend_x],
    y=[legend_y],
    text=[WEIGHT],
    text_font_size="34pt",
    text_font_style="bold",
    text_color=INK,
    text_baseline="middle",
)
for k, w in enumerate([w_min, (w_min + w_max) / 2, w_max]):
    y_pos = legend_y - 100 - k * 90
    p.segment(
        x0=[legend_x],
        y0=[y_pos],
        x1=[legend_x + 220],
        y1=[y_pos],
        line_width=3 + (w - w_min) / w_span * 15,
        line_alpha=0.55 + (w - w_min) / w_span * 0.35,
        line_color=EDGE_GREY,
        line_cap="round",
    )
    p.text(
        x=[legend_x + 260],
        y=[y_pos],
        text=[f"{w:,.0f}"],
        text_font_size="30pt",
        text_baseline="middle",
        text_color=INK_SOFT,
    )
group_y = legend_y - 100 - 3 * 90 - 30
for k, g in enumerate(groups):
    p.scatter(
        x=[legend_x + 30], y=[group_y - k * 90], size=56, fill_color=group_color[g], line_color=PAGE_BG, line_width=4
    )
    p.text(
        x=[legend_x + 90],
        y=[group_y - k * 90],
        text=[str(g)],
        text_font_size="30pt",
        text_baseline="middle",
        text_color=INK_SOFT,
    )
p.text(
    x=[legend_x],
    y=[group_y - len(groups) * 90 - 10],
    text=["Node size: all passengers"],
    text_font_size="28pt",
    text_font_style="italic",
    text_baseline="middle",
    text_color=INK_SOFT,
)

# Save HTML (interactive artifact) and screenshot it for the PNG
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
