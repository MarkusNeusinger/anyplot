""" anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy.cluster.hierarchy import dendrogram, linkage


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# The cells use the blue and the red of the diverging scale, so the section strip takes the other colors
STRIP_PALETTE = [c for c in IMPRINT_PALETTE if c not in ("#4467A3", "#AE3030")]
# Imprint diverging scale for z-scores centered on zero; the midpoint follows the page
IMPRINT_DIV = [[0.0, "#AE3030"], [0.5, PAGE_BG], [1.0, "#4467A3"]]

# Columns: set these to your table's labels
READING = "Sensor reading (z-score per measure)"  # role: value
PUMP = "Pump"  # role: y
MEASURE = "Measure"  # role: x
SECTION = "Section"  # role: row_group

# Data: replace this block with your own long table, one row per pump and measure cell,
# for example df = pd.read_csv("pumps.csv") with the four columns above
rng = np.random.default_rng(42)
sections = ["Intake", "Cooling loop", "Boiler feed", "Wastewater"]
measures = [
    "Flow",
    "Outlet pressure",
    "Speed",
    "Vibration",
    "Bearing temp",
    "Motor current",
    "Suction pressure",
    "Power draw",
    "Seal leakage",
    "Oil level",
    "Noise",
    "Efficiency",
]
pumps_per_section = 6
profiles = rng.normal(0, 1.4, size=(len(sections), len(measures)))  # what a typical pump of a section reads
# How closely each pump follows its section's profile: graded, and the last pump of a section fits (almost) none
fit = np.tile([1.0, 0.9, 0.8, 0.65, 0.5, 0.0], len(sections))
fit[pumps_per_section - 1 :: pumps_per_section] = [0.0, 0.25, 0.0, 0.2][: len(sections)]
section_index = np.repeat(np.arange(len(sections)), pumps_per_section)
raw = fit[:, None] * profiles[section_index] + rng.normal(0, 0.55, size=(len(fit), len(measures)))
z_scores = (raw - raw.mean(axis=0)) / raw.std(axis=0)  # z-score per measure over all pumps
pump_names = [f"P-{s + 1}{i + 1:02d}" for s in range(len(sections)) for i in range(pumps_per_section)]
df = pd.DataFrame(
    {
        PUMP: np.repeat(pump_names, len(measures)),
        MEASURE: np.tile(measures, len(pump_names)),
        READING: z_scores.ravel(),
        SECTION: np.repeat([sections[i] for i in section_index], len(measures)),
    }
)

# Plot: reads only df and the constants above
matrix = df.pivot_table(index=PUMP, columns=MEASURE, values=READING, aggfunc="mean", sort=False)
matrix = matrix.reindex(index=df[PUMP].unique(), columns=df[MEASURE].unique()).astype(float)
row_group = df.drop_duplicates(PUMP).set_index(PUMP)[SECTION]
filled = matrix.fillna(matrix.mean().mean())  # clustering needs complete rows; the heatmap keeps the gaps
row_linkage = linkage(filled.to_numpy(), method="ward", metric="euclidean")
col_linkage = linkage(filled.to_numpy().T, method="ward", metric="euclidean")
row_dendro = dendrogram(row_linkage, no_plot=True)
col_dendro = dendrogram(col_linkage, no_plot=True)
ordered = matrix.iloc[row_dendro["leaves"], col_dendro["leaves"]]
n_rows, n_cols = ordered.shape

# Row groups numbered in the order they appear from the bottom of the clustered matrix
ordered_groups = row_group.loc[ordered.index].astype(str).tolist()
group_names = list(dict.fromkeys(ordered_groups))
gene_cluster = np.array([group_names.index(g) for g in ordered_groups])
n_clusters = len(group_names)
strip_colors = [STRIP_PALETTE[i % len(STRIP_PALETTE)] for i in range(n_clusters)]
cluster_scale = []
for i in range(n_clusters):
    cluster_scale += [[i / n_clusters, strip_colors[i]], [(i + 1) / n_clusters, strip_colors[i]]]

z_limit = np.nanmax(np.abs(ordered.to_numpy()))

fig = make_subplots(
    rows=2,
    cols=3,
    column_widths=[0.22, 0.03, 0.75],
    row_heights=[0.2, 0.8],
    horizontal_spacing=0.006,
    vertical_spacing=0.008,
    specs=[[None, None, {}], [{}, {}, {}]],
)

# Column dendrogram above the matrix; scipy leaf positions 5, 15, 25, … map to cell indexes 0, 1, 2, …
for xs, ys in zip(col_dendro["icoord"], col_dendro["dcoord"], strict=True):
    fig.add_trace(
        go.Scatter(
            x=(np.array(xs) - 5) / 10,
            y=ys,
            mode="lines",
            line={"color": INK_SOFT, "width": 1},
            showlegend=False,
            hoverinfo="skip",
        ),
        row=1,
        col=3,
    )

# Row dendrogram left of the matrix, growing leftwards
for xs, ys in zip(row_dendro["icoord"], row_dendro["dcoord"], strict=True):
    fig.add_trace(
        go.Scatter(
            x=ys,
            y=(np.array(xs) - 5) / 10,
            mode="lines",
            line={"color": INK_SOFT, "width": 1},
            showlegend=False,
            hoverinfo="skip",
        ),
        row=2,
        col=1,
    )

# Row group strip, one cell per row
fig.add_trace(
    go.Heatmap(
        z=gene_cluster.reshape(-1, 1),
        x=[0],
        y=np.arange(n_rows),
        colorscale=cluster_scale,
        zmin=-0.5,
        zmax=n_clusters - 0.5,
        showscale=False,
        xgap=0,
        ygap=1,
        customdata=np.array(ordered_groups, dtype=str).reshape(-1, 1),
        text=np.array(ordered.index, dtype=str).reshape(-1, 1),
        hovertemplate="%{text}<br>" + SECTION + " %{customdata}<extra></extra>",
    ),
    row=2,
    col=2,
)

# Clustered matrix
fig.add_trace(
    go.Heatmap(
        z=ordered.to_numpy(),
        x=np.arange(n_cols),
        y=np.arange(n_rows),
        colorscale=IMPRINT_DIV,
        zmid=0,
        zmin=-z_limit,
        zmax=z_limit,
        xgap=1,
        ygap=1,
        customdata=np.array([[(pump, measure) for measure in ordered.columns] for pump in ordered.index], dtype=str),
        hovertemplate=f"{PUMP} %{{customdata[0]}}<br>{MEASURE} %{{customdata[1]}}<br>"
        + f"{READING}: %{{z:.2f}}<extra></extra>",
        colorbar={
            "title": {"text": READING.replace(" (", "<br>("), "font": {"size": 12, "color": INK}, "side": "top"},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "tickmode": "array",
            "tickvals": [-2, -1, 0, 1, 2],
            "ticktext": ["-2", "-1", "0", "1", "2"],
            "len": 0.5,
            "y": 0.3,
            "thickness": 16,
            "x": 1.19,
            "outlinewidth": 0,
            "bgcolor": PAGE_BG,
        },
    ),
    row=2,
    col=3,
)

# Legend entries for the section strip
for i in range(n_clusters):
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"symbol": "square", "size": 12, "color": strip_colors[i]},
            name=group_names[i],
            legendgroup="clusters",
            legendgrouptitle={"text": SECTION, "font": {"size": 11, "color": INK}},
        ),
        row=2,
        col=3,
    )

# Axes
hidden = {"showticklabels": False, "showgrid": False, "zeroline": False, "showline": False, "ticks": ""}
cell_x = [-0.5, n_cols - 0.5]
cell_y = [-0.5, n_rows - 0.5]
fig.update_xaxes(range=cell_x, **hidden, row=1, col=3)
fig.update_yaxes(range=[0, max(max(d) for d in col_dendro["dcoord"]) * 1.05], **hidden, row=1, col=3)
fig.update_xaxes(range=[max(max(d) for d in row_dendro["dcoord"]) * 1.05, 0], **hidden, row=2, col=1)
fig.update_yaxes(range=cell_y, **hidden, row=2, col=1)
fig.update_xaxes(range=[-0.5, 0.5], **hidden, row=2, col=2)
fig.update_yaxes(range=cell_y, **hidden, row=2, col=2)
fig.update_xaxes(
    range=cell_x,
    tickmode="array",
    tickvals=np.arange(n_cols),
    ticktext=list(ordered.columns),
    title={"text": MEASURE, "font": {"size": 12, "color": INK}},
    tickfont={"size": 10, "color": INK_SOFT},
    tickangle=-45,
    showgrid=False,
    zeroline=False,
    showline=False,
    ticks="",
    row=2,
    col=3,
)
fig.update_yaxes(
    range=cell_y,
    tickmode="array",
    tickvals=np.arange(n_rows),
    ticktext=list(ordered.index),
    title={"text": PUMP, "font": {"size": 12, "color": INK}, "standoff": 2},
    tickfont={"size": 10, "color": INK_SOFT},
    side="right",
    showgrid=False,
    zeroline=False,
    showline=False,
    ticks="",
    row=2,
    col=3,
)

# Layout
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": "heatmap-clustered · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "x": 1.19,
        "y": 1.0,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "itemclick": False,
        "itemdoubleclick": False,
    },
    margin={"l": 30, "r": 170, "t": 60, "b": 60},
    hovermode="closest",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
