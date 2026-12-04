""" anyplot.ai
hive-basic: Basic Hive Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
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
    ("engine", "memory"), ("engine", "scheduler"), ("engine", "logger"),
    ("runtime", "memory"), ("runtime", "cache"),
    ("compiler", "parser"), ("compiler", "memory"),
    ("logger", "config"), ("cache", "memory"), ("parser", "validator"),
    ("api", "engine"), ("api", "logger"), ("api", "config"), ("api", "cache"),
    ("cli", "engine"), ("cli", "parser"), ("cli", "formatter"),
    ("web", "runtime"), ("web", "logger"), ("web", "cache"),
    ("rest", "engine"), ("rest", "validator"),
    ("grpc", "runtime"), ("grpc", "config"),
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
group_nodes = {g: nodes[nodes["group"] == g].sort_values("degree", ascending=False, kind="stable") for g in groups}
module_group = dict(zip(nodes["module"], nodes["group"], strict=True))

# Position along each axis: highest degree innermost, evenly ranked outward
positions = {}
for g in groups:
    members = group_nodes[g]
    n = len(members)
    for rank, module in enumerate(members["module"]):
        t = rank / (n - 1) if n > 1 else 0.5
        r = INNER_RADIUS + t * (OUTER_RADIUS - INNER_RADIUS)
        positions[module] = (r * np.cos(group_angle[g]), r * np.sin(group_angle[g]))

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

# Edges: quadratic bezier curves pulled toward the center, translucent
t_vals = np.linspace(0, 1, 40)
for source, target in df[[SOURCE, TARGET]].itertuples(index=False):
    x0, y0 = positions[source]
    x1, y1 = positions[target]
    cx, cy = (x0 + x1) / 2 * 0.25, (y0 + y1) / 2 * 0.25
    fig.add_trace(
        go.Scatter(
            x=(1 - t_vals) ** 2 * x0 + 2 * (1 - t_vals) * t_vals * cx + t_vals**2 * x1,
            y=(1 - t_vals) ** 2 * y0 + 2 * (1 - t_vals) * t_vals * cy + t_vals**2 * y1,
            mode="lines",
            line={"color": group_color[module_group[source]], "width": 1.5},
            opacity=0.35,
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Nodes, one trace per group; labels sit beside the axis, away from it
label_side = {0: "middle right", 1: "top left", 2: "top right"}
for i, g in enumerate(groups):
    members = group_nodes[g]
    fig.add_trace(
        go.Scatter(
            x=[positions[m][0] for m in members["module"]],
            y=[positions[m][1] for m in members["module"]],
            mode="markers+text",
            marker={"size": 16, "color": group_color[g], "line": {"color": PAGE_BG, "width": 1.5}},
            text=members["module"],
            textposition=label_side.get(i, "top center"),
            textfont={"size": 11, "color": INK_SOFT},
            name=str(g).capitalize(),
            hovertemplate="<b>%{text}</b><br>Degree: %{customdata}<extra></extra>",
            customdata=members["degree"],
        )
    )

# Axis labels beyond the outermost nodes
for g in groups:
    a = group_angle[g]
    fig.add_annotation(
        x=OUTER_RADIUS * 1.22 * np.cos(a),
        y=OUTER_RADIUS * 1.22 * np.sin(a),
        text=f"<b>{str(g).upper()}</b>",
        showarrow=False,
        font={"size": 14, "color": group_color[g]},
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": (
            "hive-basic · python · plotly · anyplot.ai"
            "<br><sup>Software dependency network: axis by module type, distance from center by degree</sup>"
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
    },
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-1.15, 1.15]},
    yaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "range": [-0.8, 1.3],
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
