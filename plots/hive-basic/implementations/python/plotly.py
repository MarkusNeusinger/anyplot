"""anyplot.ai
hive-basic: Basic Hive Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per axis group, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Depends on"  # role: source
TARGET = "Used by"  # role: target
SOURCE_GROUP = "Source module type"  # role: source_group
TARGET_GROUP = "Target module type"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
edges = [
    ("engine", "logger"), ("runtime", "cache"), ("compiler", "parser"),
    ("cache", "memory"), ("memory", "logger"), ("scheduler", "logger"),
    ("api", "engine"), ("api", "logger"), ("api", "config"), ("api", "cache"), ("api", "runtime"),
    ("cli", "engine"), ("cli", "parser"), ("cli", "formatter"), ("cli", "config"),
    ("web", "runtime"), ("web", "logger"), ("web", "cache"), ("web", "engine"),
    ("rest", "engine"), ("rest", "validator"),
    ("grpc", "runtime"), ("grpc", "config"), ("grpc", "engine"),
]  # fmt: skip
core = {"engine", "runtime", "compiler", "memory", "scheduler"}
utility = {"logger", "parser", "config", "cache", "validator", "formatter"}
module_type = dict.fromkeys(core, "core") | dict.fromkeys(utility, "utility")
df = pd.DataFrame(edges, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(lambda m: module_type.get(m, "interface"))
df[TARGET_GROUP] = df[TARGET].map(lambda m: module_type.get(m, "interface"))

# Plot
INNER_RADIUS = 0.25
OUTER_RADIUS = 0.90

# Nodes come from the edge list; degree = number of edges a node takes part in
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["module", "group"], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["module", "group"], axis=1),
    ]
)
nodes = ends.groupby("module", sort=False).agg(group=("group", "first"), degree=("group", "size")).reset_index()
groups = list(nodes["group"].unique())
group_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}
group_angle = {g: np.radians(90 + 360 / len(groups) * i) for i, g in enumerate(groups)}
group_nodes = {g: nodes[nodes["group"] == g].sort_values(["degree", "module"], kind="stable") for g in groups}
module_group = dict(zip(nodes["module"], nodes["group"], strict=True))

# Position along each axis: rank by degree, highest outermost; ties follow the name
polar = {}
for g in groups:
    members = group_nodes[g]
    n = len(members)
    for rank, module in enumerate(members["module"]):
        t = rank / (n - 1) if n > 1 else 0.5
        polar[module] = (INNER_RADIUS + t * (OUTER_RADIUS - INNER_RADIUS), group_angle[g])
positions = {m: (r * np.cos(a), r * np.sin(a)) for m, (r, a) in polar.items()}

fig = go.Figure()

# Radial axes
for g in groups:
    a = group_angle[g]
    fig.add_trace(
        go.Scatter(
            x=[INNER_RADIUS * 0.7 * np.cos(a), OUTER_RADIUS * 1.05 * np.cos(a)],
            y=[INNER_RADIUS * 0.7 * np.sin(a), OUTER_RADIUS * 1.05 * np.sin(a)],
            mode="lines",
            line={"color": group_color[g], "width": 3},
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Edges: cubic Bezier curves whose control points sit at each node's radius on the angle halfway
# between the two axes, so every curve leaves its node slanted toward the other axis
t_vals = np.linspace(0, 1, 60)
for source, target in zip(df[SOURCE], df[TARGET], strict=True):
    (r0, a0), (r1, a1) = polar[source], polar[target]
    mid = a0 + ((a1 - a0 + np.pi) % (2 * np.pi) - np.pi) / 2
    x0, y0 = positions[source]
    x1, y1 = positions[target]
    cx0, cy0 = r0 * np.cos(mid), r0 * np.sin(mid)
    cx1, cy1 = r1 * np.cos(mid), r1 * np.sin(mid)
    w = [(1 - t_vals) ** 3, 3 * (1 - t_vals) ** 2 * t_vals, 3 * (1 - t_vals) * t_vals**2, t_vals**3]
    fig.add_trace(
        go.Scatter(
            x=w[0] * x0 + w[1] * cx0 + w[2] * cx1 + w[3] * x1,
            y=w[0] * y0 + w[1] * cy0 + w[2] * cy1 + w[3] * y1,
            mode="lines",
            line={"color": group_color[module_group[source]], "width": 1.5},
            opacity=0.4,
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Nodes, one trace per group
for g in groups:
    members = group_nodes[g]
    fig.add_trace(
        go.Scatter(
            x=[positions[m][0] for m in members["module"]],
            y=[positions[m][1] for m in members["module"]],
            mode="markers",
            marker={"size": 16, "color": group_color[g], "line": {"color": PAGE_BG, "width": 1.5}},
            text=members["module"],
            name=str(g).capitalize(),
            hovertemplate="<b>%{text}</b><br>Degree: %{customdata}<extra></extra>",
            customdata=members["degree"],
        )
    )

# Node names on a page-colored ground, so a curve passing behind one never cuts through the text
for module, (x, y) in positions.items():
    right = np.cos(polar[module][1]) > -0.01
    fig.add_annotation(
        x=x,
        y=y,
        text=module,
        showarrow=False,
        xanchor="left" if right else "right",
        xshift=13 if right else -13,
        bgcolor=PAGE_BG,
        borderpad=1,
        font={"size": 11, "color": INK_SOFT},
    )

# Axis labels beyond the outermost nodes
label_xy = {
    g: (OUTER_RADIUS * 1.22 * np.cos(group_angle[g]), OUTER_RADIUS * 1.22 * np.sin(group_angle[g])) for g in groups
}
for g, (x, y) in label_xy.items():
    fig.add_annotation(
        x=x, y=y, text=f"<b>{str(g).upper()}</b>", showarrow=False, font={"size": 14, "color": group_color[g]}
    )

# Square window that holds the axis labels and the node names for any number of axes
xs, ys = zip(*label_xy.values(), strict=True)
half = max(max(xs) - min(xs) + 0.5, max(ys) - min(ys) + 0.3) / 2
cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": (
            "hive-basic · python · plotly · anyplot.ai"
            "<br><sup>Software dependency network: axis by module type, distance from center = rank by degree</sup>"
        ),
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    showlegend=True,
    legend={
        "title": {"text": "Module type", "font": {"size": 12, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "x": 0.01,
        "y": 0.86,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemclick": False,
        "itemdoubleclick": False,
    },
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [cx - half, cx + half]},
    yaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "range": [cy - half, cy + half],
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 30, "r": 30, "t": 70, "b": 30},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
