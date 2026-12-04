"""anyplot.ai
network-hierarchical: Hierarchical Network Graph with Tree Layout
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks), per theme, as (position, hex) stops: depth is an ordered category
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
NODE = "Node"  # role: node
PARENT = "Parent"  # role: parent

# Data: replace this block with your own table, for example df = pd.read_csv("org_chart.csv")
# Software company organizational hierarchy (22 people, 4 levels), one row per node, empty parent for the root
df = pd.DataFrame(
    [
        ("CEO", None),
        ("VP Engineering", "CEO"),
        ("VP Product", "CEO"),
        ("VP Operations", "CEO"),
        ("Frontend Dir", "VP Engineering"),
        ("Backend Dir", "VP Engineering"),
        ("PM Lead", "VP Product"),
        ("UX Lead", "VP Product"),
        ("IT Manager", "VP Operations"),
        ("HR Manager", "VP Operations"),
        ("FE Dev 1", "Frontend Dir"),
        ("FE Dev 2", "Frontend Dir"),
        ("BE Dev 1", "Backend Dir"),
        ("BE Dev 2", "Backend Dir"),
        ("PM 1", "PM Lead"),
        ("Designer", "UX Lead"),
        ("UX Rsrch", "UX Lead"),
        ("SysAdmin", "IT Manager"),
        ("DevOps", "IT Manager"),
        ("Recruiter", "HR Manager"),
        ("Payroll", "HR Manager"),
        ("Benefits", "HR Manager"),
    ],
    columns=[NODE, PARENT],
)

# Plot: reads only df and the constants above
# Tidy-tree layout: depth gives the row, leaves take consecutive slots, parents sit over their children
links = df[df[PARENT].isin(df[NODE])]
children = links.groupby(PARENT, sort=False)[NODE].apply(list).to_dict()
roots = df.loc[~df[PARENT].isin(df[NODE]), NODE].tolist()
depth = dict.fromkeys(roots, 0)
order = []
stack = roots[::-1]
while stack:
    node = stack.pop()
    order.append(node)
    for child in reversed(children.get(node, [])):
        depth[child] = depth[node] + 1
        stack.append(child)

xpos = {}
for slot, leaf in enumerate([n for n in order if n not in children]):
    xpos[leaf] = float(slot)
for node in reversed(order):
    if node in children:
        xpos[node] = sum(xpos[c] for c in children[node]) / len(children[node])

max_depth = max(depth.values())
x_span = max(xpos.values()) - min(xpos.values())

# One color per depth: discrete steps of the sequential ramp, root to leaves
ramp = LinearSegmentedColormap.from_list("imprint_seq", [(p, c) for p, c in SEQ_MARKS])
level_names = [f"Level {d}" for d in range(max_depth + 1)]
level_colors = {name: to_hex(ramp(d / max(max_depth, 1))) for d, name in enumerate(level_names)}

node_df = pd.DataFrame(
    {
        "label": order,
        "x": [xpos[n] for n in order],
        "y": [-float(depth[n]) for n in order],
        "level": pd.Categorical([level_names[depth[n]] for n in order], categories=level_names),
        "size": [4.0 + 1.7 * (max_depth - depth[n]) for n in order],
        "leaf": [n not in children for n in order],
    }
)
edge_df = pd.DataFrame(
    {
        "x": [xpos[p] for p in links[PARENT]],
        "y": [-float(depth[p]) for p in links[PARENT]],
        "xend": [xpos[c] for c in links[NODE]],
        "yend": [-float(depth[c]) for c in links[NODE]],
    }
)

# Labels clear of every edge: root above, leaves below, inner nodes to the right
dy = 0.05 * max_depth
dx = 0.022 * x_span
root_df = node_df[node_df["label"].isin(roots)].assign(ly=lambda d: d["y"] + dy)
leaf_df = node_df[node_df["leaf"]].assign(ly=lambda d: d["y"] - dy)
inner_df = node_df[~node_df["leaf"] & ~node_df["label"].isin(roots)].assign(lx=lambda d: d["x"] + dx)

plot = (
    ggplot()
    + geom_segment(
        data=edge_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=INK_SOFT, size=0.5, alpha=0.7
    )
    + geom_point(data=node_df, mapping=aes(x="x", y="y", color="level", size="size"), alpha=0.95, stroke=0.4)
    + geom_text(data=root_df, mapping=aes(x="x", y="ly", label="label"), size=7, va="bottom", color=INK)
    + geom_text(data=leaf_df, mapping=aes(x="x", y="ly", label="label"), size=7, va="top", color=INK)
    + geom_text(data=inner_df, mapping=aes(x="lx", y="y", label="label"), size=7, ha="left", color=INK)
    + scale_color_manual(values=level_colors, limits=level_names)
    + scale_size_identity()
    + scale_x_continuous(expand=(0.04, 0))
    + scale_y_continuous(expand=(0.1, 0))
    + labs(title="network-hierarchical · python · plotnine · anyplot.ai", color="Hierarchy level")
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, ha="center", color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_position="bottom",
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
