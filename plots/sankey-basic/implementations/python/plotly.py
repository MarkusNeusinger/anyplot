"""anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
UNIT = "graduates"  # what the link width counts
LINK_ALPHA = 0.4  # translucency of the links, so crossing links stay distinguishable
PAD = 20  # vertical gap between node bars in px
THICKNESS = 28  # node bar width in px

# Columns: set these to your table's column names
SOURCE = "Faculty"  # role: source
TARGET = "Destination"  # role: target
VALUE = "Graduates"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Rows are ordered so that the first appearance of each node gives a low-crossing order.
df = pd.DataFrame(
    [
        ("Engineering", "Master's degree", 100),
        ("Engineering", "First job", 90),
        ("Engineering", "Still searching", 40),
        ("Engineering", "Teacher training", 50),
        ("Sciences", "Master's degree", 120),
        ("Sciences", "First job", 50),
        ("Sciences", "Still searching", 25),
        ("Sciences", "Teacher training", 65),
        ("Business", "Master's degree", 40),
        ("Business", "First job", 170),
        ("Business", "Still searching", 45),
        ("Business", "Teacher training", 15),
        ("Humanities", "Master's degree", 45),
        ("Humanities", "First job", 55),
        ("Humanities", "Still searching", 60),
        ("Humanities", "Teacher training", 100),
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
margin = {"l": 150, "r": 170, "t": 70, "b": 45}
plot_h = HEIGHT - margin["t"] - margin["b"]
col_totals = [df.groupby(SOURCE, sort=False)[VALUE].sum(), df.groupby(TARGET, sort=False)[VALUE].sum()]
ky = min((plot_h - PAD * (len(t) - 1)) / t.sum() for t in col_totals)  # px per unit of flow

node_y = []
for totals in col_totals:
    top = 0.0
    for total in totals:
        node_y.append((top + total * ky / 2) / plot_h)
        top += total * ky + PAD
node_total = [t for totals in col_totals for t in totals]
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
                "hovertemplate": "%{customdata}: %{value} " + UNIT + "<extra></extra>",
                "customdata": labels,
            },
            link={
                "source": [label_index[s] for s in df[SOURCE]],
                "target": [label_index[t] for t in df[TARGET]],
                "value": df[VALUE],
                "color": link_colors,
                "hovertemplate": "%{source.customdata} → %{target.customdata}: %{value} " + UNIT + "<extra></extra>",
            },
        )
    ]
)

# Node labels sit beside the outer side of each bar, clear of the links
label_annotations = [
    {
        "text": f"{name}<br><span style='font-size:12px;color:{INK_SOFT}'>{node_total[i]} {UNIT}</span>",
        "font": {"size": 16, "color": INK},
        "x": 0 if i < len(sources) else 1,
        "y": 1 - node_y[i],
        "xref": "paper",
        "yref": "paper",
        "xanchor": "right" if i < len(sources) else "left",
        "xshift": -(THICKNESS / 2 + 8) if i < len(sources) else THICKNESS / 2 + 8,
        "yanchor": "middle",
        "align": "right" if i < len(sources) else "left",
        "showarrow": False,
    }
    for i, name in enumerate(labels)
]

fig.update_layout(
    autosize=False,
    title={
        "text": "Graduate Destinations · sankey-basic · python · plotly · anyplot.ai",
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
            "text": f"Link width: {UNIT}",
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
