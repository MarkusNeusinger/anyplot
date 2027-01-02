""" anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
import plotly.figure_factory as ff
from scipy.cluster.hierarchy import linkage


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Colorscale: maps to scipy color keys (b,c,g,k,m,r,w,y) alphabetically
# Cluster colours follow the Imprint palette; merges above the cluster cut use INK_SOFT
colorscale = [
    INK_SOFT,  # b -> above-cut merges (theme-adaptive)
    IMPRINT_PALETTE[2],  # c -> Imprint blue
    IMPRINT_PALETTE[0],  # g -> Imprint green, first cluster
    INK_SOFT,  # k
    IMPRINT_PALETTE[6],  # m
    IMPRINT_PALETTE[1],  # r -> Imprint lavender
    PAGE_BG,  # w
    IMPRINT_PALETTE[3],  # y
]

# Column constants
SAMPLE = "Iris flower sample"  # role: labels
FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: feature_

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv")
# Rows 11-15, 61-65 and 111-115 of the published Iris dataset (Fisher, 1936), in cm
measurements = [
    [5.4, 3.7, 1.5, 0.2],
    [4.8, 3.4, 1.6, 0.2],
    [4.8, 3.0, 1.4, 0.1],
    [4.3, 3.0, 1.1, 0.1],
    [5.8, 4.0, 1.2, 0.2],
    [5.0, 2.0, 3.5, 1.0],
    [5.9, 3.0, 4.2, 1.5],
    [6.0, 2.2, 4.0, 1.0],
    [6.1, 2.9, 4.7, 1.4],
    [5.6, 2.9, 3.6, 1.3],
    [6.5, 3.2, 5.1, 2.0],
    [6.4, 2.7, 5.3, 1.9],
    [6.8, 3.0, 5.5, 2.1],
    [5.7, 2.5, 5.0, 2.0],
    [5.8, 2.8, 5.1, 2.4],
]
df = pd.DataFrame(measurements, columns=FEATURES)
df.insert(0, SAMPLE, [f"{name}-{i}" for name in ("Setosa", "Versicolor", "Virginica") for i in range(1, 6)])

# Plot - Ward linkage dendrogram with Imprint cluster colouring
# Items with a missing measurement are left out; all features share one unit (cm), so no standardising is needed
complete = df.dropna(subset=FEATURES)
features = complete[FEATURES].to_numpy()
# Colour cut halfway between the third-last and second-last merge, which yields three clusters
merge_heights = linkage(features, method="ward")[:, 2]
n_merges = len(merge_heights)
cluster_cut = (merge_heights[-min(3, n_merges)] + merge_heights[-min(2, n_merges)]) / 2
fig = ff.create_dendrogram(
    features,
    labels=complete[SAMPLE].tolist(),
    colorscale=colorscale,
    linkagefun=lambda x: linkage(x, method="ward"),
    color_threshold=cluster_cut,
)

# Branch widths and merge-distance hover
for trace in fig.data:
    trace.line.width = 3
    max_y = max((y for y in trace.y if y is not None and y > 0), default=0)
    trace.hovertemplate = f"Merge distance: {max_y:.2f}<extra></extra>"

title = "dendrogram-basic · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": SAMPLE, "font": {"color": INK, "size": 14}},
        "tickfont": {"size": 12, "color": INK_SOFT},
        "tickangle": -35,
        "showline": False,
        "zeroline": False,
        "mirror": False,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "Distance (Ward linkage)", "font": {"color": INK, "size": 14}},
        "tickfont": {"size": 12, "color": INK_SOFT},
        "showline": False,
        "zeroline": False,
        "mirror": False,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    xaxis2={
        "visible": False,
        "showticklabels": False,
        "showline": False,
        "showgrid": False,
        "zeroline": False,
        "ticks": "",
    },
    yaxis2={
        "visible": False,
        "showticklabels": False,
        "showline": False,
        "showgrid": False,
        "zeroline": False,
        "ticks": "",
    },
    margin={"l": 80, "r": 40, "t": 60, "b": 110},
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 12, "bordercolor": INK_SOFT},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
