""" anyplot.ai
network-hierarchical: Hierarchical Network Graph with Tree Layout
Library: pygal 3.1.3 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per tier in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
NODE = "Position"  # role: node
PARENT = "Reports to"  # role: parent
TIER = "Tier"  # role: level

# Data: replace this block with your own edge list, for example df = pd.read_csv("org.csv")
# (one row per node; the root has an empty parent)
df = pd.DataFrame(
    {
        NODE: [
            "CEO",
            "VP Engineering",
            "VP Sales",
            "VP Operations",
            "Dir Frontend",
            "Dir Backend",
            "Dir DevOps",
            "Dir Americas",
            "Dir EMEA",
            "Dir Dock",
            "Dir HR",
            "Mgr React",
            "Mgr Vue",
            "Mgr API",
            "Mgr DB",
            "Mgr Cloud",
            "Mgr NA",
            "Mgr LATAM",
            "Mgr UK",
            "Mgr Germany",
            "Mgr Fleet",
            "Mgr Talent",
        ],
        PARENT: [
            None,
            "CEO",
            "CEO",
            "CEO",
            "VP Engineering",
            "VP Engineering",
            "VP Engineering",
            "VP Sales",
            "VP Sales",
            "VP Operations",
            "VP Operations",
            "Dir Frontend",
            "Dir Frontend",
            "Dir Backend",
            "Dir Backend",
            "Dir DevOps",
            "Dir Americas",
            "Dir Americas",
            "Dir EMEA",
            "Dir EMEA",
            "Dir Dock",
            "Dir HR",
        ],
        TIER: ["Executive"] + ["Vice presidents"] * 3 + ["Directors"] * 7 + ["Managers"] * 11,
    }
)

# Plot: tree layout derived from df only
rank = {node: i for i, node in enumerate(df[NODE])}
known = set(df[NODE])
# A parent that is empty or names no node marks a root
parent_of = {node: (parent if parent in known else None) for node, parent in zip(df[NODE], df[PARENT], strict=True)}
children = {node: [] for node in df[NODE]}
for node, parent in parent_of.items():
    if parent is not None:
        children[parent].append(node)

# Depth and root-to-node path (parents come before children in df)
depth = {}
path = {}
for node, parent in parent_of.items():
    depth[node] = 0 if parent is None else depth[parent] + 1
    path[node] = (rank[node],) if parent is None else (*path[parent], rank[node])
max_depth = max(depth.values())

# Leaves take consecutive slots in tree order; each parent is centered over its children, deepest level first
leaves = sorted((node for node in df[NODE] if not children[node]), key=path.get)
x_pos = {node: float(slot) for slot, node in enumerate(leaves)}
for node in sorted(df[NODE], key=depth.get, reverse=True):
    if children[node]:
        x_pos[node] = (min(x_pos[kid] for kid in children[node]) + max(x_pos[kid] for kid in children[node])) / 2
pos = {node: (x_pos[node], max_depth - depth[node]) for node in df[NODE]}

# Labels: leaves sit centered below their node; inner nodes sit beside it, clear of the edges that leave it
LABEL_CSS = ".text-overlay text.label{font-size:40px !important;text-anchor:middle !important;font-style:normal;transform:translateY(8px)}"
tiers = list(df[TIER].unique())
for k, tier in enumerate(tiers, start=1):
    for j, node in enumerate(df.loc[df[TIER] == tier, NODE], start=1):
        if children[node]:
            LABEL_CSS += (
                f".text-overlay .serie-{k} text.label:nth-child({j})"
                "{text-anchor:start !important;transform:translate(0px,-30px) !important}"
            )

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(INK_MUTED, *IMPRINT_PALETTE),  # first series is the edge layer
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_colors=(INK,) * 9,
    stroke_width=3,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    title="network-hierarchical · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=28,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(-0.5, len(leaves) - 0.5),
    range=(-0.45, max_depth + 0.45),
    print_values=False,
    print_labels=True,
    explicit_size=True,
    # pygal fixes the point-label size at 10px; restyle and place the labels by tier
    css=("file://style.css", "file://graph.css", f"inline:{LABEL_CSS}"),
    truncate_legend=-1,
    margin=40,
    margin_top=40,
)

# Reporting lines: one continuous walk through the tree in preorder, climbing back along existing edges
# between branches, so every parent-child pair is traced and no stray segment joins unrelated nodes
walk = []
current = None
for node in sorted(df[NODE], key=path.get):
    while current is not None and current != parent_of[node]:
        current = parent_of[current]
        if current is not None:
            walk.append(pos[current])
    walk.append(pos[node])
    current = node
chart.add("Reporting line", walk, show_dots=False, stroke=True, stroke_style={"width": 3})

# Nodes, one series per tier, each point labelled with its own name
for tier in tiers:
    members = df.loc[df[TIER] == tier, NODE]
    chart.add(tier, [{"value": pos[node], "label": node} for node in members], stroke=False, dots_size=24)

chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
