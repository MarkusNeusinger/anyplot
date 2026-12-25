"""anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-25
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

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
WINTER = "Winter"  # role: time_point
GROUND = "Feeding ground"  # role: category
NEXT_WINTER = "Next winter"  # role: extra
NEXT_GROUND = "Feeding ground next winter"  # role: extra
GEESE = "Geese"  # role: flow
BLOCK = "Geese in block"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# One row per band: the main feeding ground of a collared goose in one winter, its ground the next winter, and the count.
flows = [
    ("Winter 1", "Salt marsh", "Salt marsh", 85),
    ("Winter 1", "Salt marsh", "Mudflat", 2),
    ("Winter 1", "Salt marsh", "Lake shore", 1),
    ("Winter 1", "Salt marsh", "Farmland", 12),
    ("Winter 1", "Mudflat", "Salt marsh", 2),
    ("Winter 1", "Mudflat", "Mudflat", 77),
    ("Winter 1", "Mudflat", "Lake shore", 2),
    ("Winter 1", "Mudflat", "Farmland", 9),
    ("Winter 1", "Lake shore", "Salt marsh", 2),
    ("Winter 1", "Lake shore", "Lake shore", 60),
    ("Winter 1", "Lake shore", "Farmland", 8),
    ("Winter 1", "Farmland", "Salt marsh", 3),
    ("Winter 1", "Farmland", "Mudflat", 3),
    ("Winter 1", "Farmland", "Lake shore", 3),
    ("Winter 1", "Farmland", "Farmland", 51),
    ("Winter 2", "Salt marsh", "Salt marsh", 78),
    ("Winter 2", "Salt marsh", "Mudflat", 2),
    ("Winter 2", "Salt marsh", "Farmland", 12),
    ("Winter 2", "Mudflat", "Salt marsh", 2),
    ("Winter 2", "Mudflat", "Mudflat", 70),
    ("Winter 2", "Mudflat", "Farmland", 10),
    ("Winter 2", "Lake shore", "Lake shore", 56),
    ("Winter 2", "Lake shore", "Farmland", 10),
    ("Winter 2", "Farmland", "Salt marsh", 6),
    ("Winter 2", "Farmland", "Mudflat", 4),
    ("Winter 2", "Farmland", "Lake shore", 2),
    ("Winter 2", "Farmland", "Farmland", 68),
    ("Winter 3", "Salt marsh", "Salt marsh", 73),
    ("Winter 3", "Salt marsh", "Farmland", 13),
    ("Winter 3", "Mudflat", "Salt marsh", 1),
    ("Winter 3", "Mudflat", "Mudflat", 65),
    ("Winter 3", "Mudflat", "Farmland", 10),
    ("Winter 3", "Lake shore", "Lake shore", 48),
    ("Winter 3", "Lake shore", "Farmland", 10),
    ("Winter 3", "Farmland", "Salt marsh", 6),
    ("Winter 3", "Farmland", "Mudflat", 5),
    ("Winter 3", "Farmland", "Lake shore", 2),
    ("Winter 3", "Farmland", "Farmland", 87),
]
df = pd.DataFrame(flows, columns=[WINTER, GROUND, NEXT_GROUND, GEESE])

# Plot: reads only df and the constants above
winters = list(dict.fromkeys(df[WINTER]))
winters.append("Winter " + str(len(winters) + 1))
df[NEXT_WINTER] = df[WINTER].map(dict(zip(winters[:-1], winters[1:], strict=True)))
df[BLOCK] = df.groupby([WINTER, GROUND])[GEESE].transform("sum")
grounds = list(dict.fromkeys(list(df[GROUND]) + list(df[NEXT_GROUND])))
n_winters, n_grounds = len(winters), len(grounds)
color_of = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(grounds)}

# Node i of column t is ground g: index = t * n_grounds + g
node_labels = grounds * n_winters
node_colors = [color_of[g] for g in node_labels]
node_winters = np.repeat(winters, n_grounds)

# Block sizes: what each ground sends (all but the last column) or receives (last column)
sent = df.groupby([WINTER, GROUND])[BLOCK].first()
received = df.groupby([NEXT_WINTER, NEXT_GROUND])[GEESE].sum()
size = np.array([sent.get((w, g), received.get((w, g), 0)) for w in winters for g in grounds], dtype=float)

# Every column holds the same total, so one set of heights puts all columns level, top and bottom
plot_h = 450 - 85 - 30
plot_w = 800 - 40 - 40
pad = 22
heights = size.reshape(n_winters, n_grounds)
scale = (plot_h - pad * (n_grounds - 1)) / heights[0].sum() / plot_h
tops = np.cumsum(heights * scale + pad / plot_h, axis=1) - heights * scale - pad / plot_h
y_positions = (tops + heights * scale / 2).ravel()
x_positions = np.repeat(np.arange(n_winters) / (n_winters - 1), n_grounds)

winter_index = {w: t for t, w in enumerate(winters)}
sources = [winter_index[w] * n_grounds + grounds.index(g) for w, g in zip(df[WINTER], df[GROUND], strict=True)]
targets = [
    (winter_index[w] + 1) * n_grounds + grounds.index(g) for w, g in zip(df[WINTER], df[NEXT_GROUND], strict=True)
]
link_colors = []
for g in df[GROUND]:
    hex_color = color_of[g]
    r, g_, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    link_colors.append(f"rgba({r},{g_},{b},0.35)")

fig = go.Figure(
    data=[
        go.Sankey(
            arrangement="fixed",
            node=dict(
                pad=pad,
                thickness=20,
                line=dict(color=INK_SOFT, width=0.5),
                label=node_labels,
                color=node_colors,
                x=x_positions,
                y=y_positions,
                customdata=np.column_stack([node_winters, size.astype(int)]),
                hovertemplate="<b>%{customdata[0]} · %{label}</b><br>%{customdata[1]} geese<extra></extra>",
            ),
            link=dict(
                source=sources,
                target=targets,
                value=list(df[GEESE]),
                color=link_colors,
                customdata=np.column_stack(
                    [[winters[winter_index[w]] for w in df[WINTER]], [winters[winter_index[w] + 1] for w in df[WINTER]]]
                ),
                hovertemplate="<b>%{customdata[0]} · %{source.label}</b> → <b>%{customdata[1]} · %{target.label}</b>"
                "<br>%{value} geese<extra></extra>",
            ),
        )
    ]
)

# Column headers, centered over their columns
for t, winter in enumerate(winters):
    fig.add_annotation(
        x=max(t / (n_winters - 1), 10 / plot_w),
        y=1.0,
        yanchor="bottom",
        yshift=8,
        xref="paper",
        yref="paper",
        text=f"<b>{winter}</b>",
        showarrow=False,
        font=dict(size=13, color=INK),
        xanchor="center",
    )

# Style
fig.update_layout(
    autosize=False,
    title=dict(
        text="Goose Feeding Grounds · alluvial-basic · python · plotly · anyplot.ai"
        f"<br><span style='font-size:12px;color:{INK_SOFT}'>320 collared geese by main feeding ground</span>",
        font=dict(size=16, color=INK),
        x=0.5,
        xanchor="center",
        y=0.96,
    ),
    font=dict(size=11, color=INK),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin=dict(l=40, r=40, t=85, b=30),
    showlegend=False,
    xaxis=dict(visible=False),
    yaxis=dict(visible=False),
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
