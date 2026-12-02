"""anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per source in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINK_ALPHA = 0.4  # translucency that keeps crossing links distinguishable

# Columns: set these to your table's column names
SOURCE = "From"  # role: source
TARGET = "To"  # role: target
FLOW = "Flow (TWh)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Row order sets the node order in each column (first appearance), chosen to reduce link crossings.
df = pd.DataFrame(
    {
        SOURCE: ["Coal"] * 3 + ["Nuclear"] * 3 + ["Natural Gas"] * 4 + ["Renewables"] * 4,
        TARGET: [
            *["Industrial", "Commercial", "Residential"],
            *["Industrial", "Commercial", "Residential"],
            *["Industrial", "Commercial", "Residential", "Transportation"],
            *["Industrial", "Commercial", "Residential", "Transportation"],
        ],
        FLOW: [25, 8, 2, 8, 10, 12, 15, 18, 22, 3, 2, 4, 18, 10],
    }
)

# Plot: reads only df and the constants above
sources = list(df[SOURCE].unique())
targets = list(df.loc[~df[TARGET].isin(sources), TARGET].unique())
labels = sources + targets
label_index = {name: i for i, name in enumerate(labels)}

# Source colors follow the alphabetical order of the source names
source_hex = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(sorted(sources))}


def with_alpha(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {alpha})"


node_colors = [source_hex[name] for name in sources] + [INK_SOFT] * len(targets)
link_colors = [with_alpha(source_hex[s], LINK_ALPHA) for s in df[SOURCE]]

# Rank-ordered y hints per column keep the low-crossing order instead of alphabetical placement
node_x = [0.001] * len(sources) + [0.999] * len(targets)
node_y = list(np.linspace(0.001, 0.999, len(sources))) + list(np.linspace(0.001, 0.999, len(targets)))

fig = go.Figure(
    data=[
        go.Sankey(
            node={
                "pad": 20,
                "thickness": 28,
                "line": {"color": PAGE_BG, "width": 1},
                "label": labels,
                "color": node_colors,
                "x": node_x,
                "y": node_y,
                "hovertemplate": "%{label}: %{value} TWh<extra></extra>",
            },
            link={
                "source": df[SOURCE].map(label_index),
                "target": df[TARGET].map(label_index),
                "value": df[FLOW],
                "color": link_colors,
                "hovertemplate": "%{source.label} → %{target.label}: %{value} TWh<extra></extra>",
            },
        )
    ]
)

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
    margin={"l": 60, "r": 60, "t": 90, "b": 45},
    annotations=[
        {
            "text": "Flow values in TWh",
            "font": {"size": 11, "color": INK_SOFT},
            "x": 0.99,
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
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
