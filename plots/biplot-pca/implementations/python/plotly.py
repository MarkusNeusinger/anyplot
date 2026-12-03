"""anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.datasets import load_iris
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SEPAL_LENGTH = "sepal length (cm)"  # role: features
SEPAL_WIDTH = "sepal width (cm)"  # role: extra
PETAL_LENGTH = "petal length (cm)"  # role: extra
PETAL_WIDTH = "petal width (cm)"  # role: extra
FEATURES = [SEPAL_LENGTH, SEPAL_WIDTH, PETAL_LENGTH, PETAL_WIDTH]
SPECIES = "Species"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=FEATURES)
df[SPECIES] = [iris.target_names[k].capitalize() for k in iris.target]

# Plot: reads only df and the constants above
clean = df.dropna(subset=FEATURES).reset_index(drop=True)
X_scaled = StandardScaler().fit_transform(clean[FEATURES])
pca = PCA(n_components=2)
scores = pca.fit_transform(X_scaled)
loadings = pca.components_.T * np.sqrt(pca.explained_variance_)
var_explained = pca.explained_variance_ratio_ * 100

# One common factor scales all arrows to the spread of the scores
scale_factor = np.abs(scores).max() / np.abs(loadings).max() * 0.9
tips = loadings * scale_factor
limit = max(np.abs(scores).max(), np.abs(tips).max()) * 1.2

fig = go.Figure()

# Scores per group
for i, (group, rows) in enumerate(clean.groupby(SPECIES, sort=False)):
    fig.add_trace(
        go.Scatter(
            x=scores[rows.index, 0],
            y=scores[rows.index, 1],
            mode="markers",
            marker={"size": 8, "color": IMPRINT_PALETTE[i], "opacity": 0.8, "line": {"width": 0.5, "color": PAGE_BG}},
            name=str(group),
            legendgroup=str(group),
        )
    )

# Loading arrows from the origin, each named at its tip
for (x_end, y_end), feature in zip(tips, FEATURES, strict=True):
    # Tips on the same side alternate above/below so near-parallel arrows keep distinct names
    peers = tips[np.sign(tips[:, 0]) == np.sign(x_end), 1]
    label_above = len(peers) == 1 or int((peers < y_end).sum()) % 2 == 1
    fig.add_annotation(
        x=x_end,
        y=y_end,
        ax=0,
        ay=0,
        xref="x",
        yref="y",
        axref="x",
        ayref="y",
        showarrow=True,
        arrowhead=2,
        arrowsize=1.4,
        arrowwidth=1.8,
        arrowcolor=INK_SOFT,
    )
    fig.add_annotation(
        x=x_end,
        y=y_end,
        text=feature.removesuffix(" (cm)"),
        showarrow=False,
        font={"size": 12, "color": INK_SOFT},
        xanchor="left" if x_end > 0 else "right",
        yanchor="bottom" if label_above else "top",
        xshift=4 if x_end > 0 else -4,
        yshift=3 if label_above else -3,
    )

fig.update_layout(
    autosize=False,
    title={
        "text": "biplot-pca · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": f"PC1 ({var_explained[0]:.1f}%)", "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "range": [-limit, limit],
        "zeroline": True,
        "zerolinewidth": 1,
        "zerolinecolor": INK_SOFT,
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": f"PC2 ({var_explained[1]:.1f}%)", "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "range": [-limit, limit],
        "zeroline": True,
        "zerolinewidth": 1,
        "zerolinecolor": INK_SOFT,
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    legend={
        "font": {"size": 11, "color": INK_SOFT},
        "x": 0.98,
        "y": 0.02,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 70, "r": 30, "t": 60, "b": 60},
)

# Save outputs
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
