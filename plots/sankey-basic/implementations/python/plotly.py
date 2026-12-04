"""anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per source node in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINK_ALPHA = 0.4  # translucency of the links, so crossing links stay distinguishable
PAD = 20  # vertical gap between node bars in px
THICKNESS = 28  # node bar width in px

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
VALUE = "Flow (TWh)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Rows are ordered so that the first appearance of each node gives a low-crossing order.
df = pd.DataFrame(
    [
        ("Coal", "Industrial", 25),
        ("Coal", "Commercial", 8),
        ("Coal", "Residential", 2),
        ("Nuclear", "Industrial", 8),
        ("Nuclear", "Commercial", 10),
        ("Nuclear", "Residential", 12),
        ("Natural Gas", "Industrial", 15),
        ("Natural Gas", "Commercial", 18),
        ("Natural Gas", "Residential", 22),
        ("Natural Gas", "Transportation", 3),
        ("Renewables", "Industrial", 2),
        ("Renewables", "Commercial", 4),
        ("Renewables", "Residential", 18),
        ("Renewables", "Transportation", 10),
    ],
    columns=[SOURCE, TARGET, VALUE],
)

# Plot
sources = list(dict.fromkeys(df[SOURCE]))
targets = list(dict.fromkeys(df[TARGET]))
labels = sources + targets
label_index = {name: i for i, name in enumerate(labels)}

source_color = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(sources)}


def to_rgba(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {alpha})"


node_colors = [source_color[name] for name in sources] + [INK_SOFT] * len(targets)
link_colors = [to_rgba(source_color[s], LINK_ALPHA) for s in df[SOURCE]]

# Figure geometry: node bars are stacked top-down with PAD gaps in each column
WIDTH, HEIGHT = 800, 450
margin = {"l": 130, "r": 150, "t": 70, "b": 45}
plot_h = HEIGHT - margin["t"] - margin["b"]
col_totals = [df.groupby(SOURCE, sort=False)[VALUE].sum(), df.groupby(TARGET, sort=False)[VALUE].sum()]
ky = min((plot_h - PAD * (len(t) - 1)) / t.sum() for t in col_totals)  # px per unit of flow

node_y = []
for totals in col_totals:
    top = 0.0
    for total in totals:
        node_y.append((top + total * ky / 2) / plot_h)
        top += total * ky + PAD
node_x = [0.001] * len(sources) + [0.999] * len(targets)

fig = go.Figure(
    data=[
        go.Sankey(
            arrangement="fixed",
            node={
                "pad": PAD,
                "thickness": THICKNESS,
                "line": {"color": PAGE_BG, "width": 1},
                "label": [""] * len(labels),
                "color": node_colors,
                "x": node_x,
                "y": node_y,
                "hovertemplate": "%{customdata}: %{value} (" + VALUE + ")<extra></extra>",
                "customdata": labels,
            },
            link={
                "source": [label_index[s] for s in df[SOURCE]],
                "target": [label_index[t] for t in df[TARGET]],
                "value": df[VALUE],
                "color": link_colors,
                "hovertemplate": "%{source.customdata} → %{target.customdata}: %{value} (" + VALUE + ")<extra></extra>",
            },
        )
    ]
)

# Node labels sit beside the outer side of each bar, clear of the links
label_annotations = [
    {
        "text": name,
        "font": {"size": 16, "color": INK},
        "x": 0 if i < len(sources) else 1,
        "y": 1 - node_y[i],
        "xref": "paper",
        "yref": "paper",
        "xanchor": "right" if i < len(sources) else "left",
        "xshift": -(THICKNESS / 2 + 8) if i < len(sources) else THICKNESS / 2 + 8,
        "yanchor": "middle",
        "showarrow": False,
    }
    for i, name in enumerate(labels)
]

fig.update_layout(
    autosize=False,
    title={
        "text": "Energy Distribution · sankey-basic · python · plotly · anyplot.ai",
        "font": {"size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"size": 16, "color": INK},
    margin=margin,
    annotations=label_annotations
    + [
        {
            "text": f"Link width: {VALUE}",
            "font": {"size": 12, "color": INK_SOFT},
            "x": 1,
            "y": -0.06,
            "xref": "paper",
            "yref": "paper",
            "xanchor": "right",
            "yanchor": "top",
            "showarrow": False,
        }
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
