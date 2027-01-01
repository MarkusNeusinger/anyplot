""" anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: plotly 7.1.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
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

# Imprint palette (first series is always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
FEATURES = ["sepal length (cm)", "sepal width (cm)", "petal length (cm)", "petal width (cm)"]  # role: feature_
SPECIES = "Species"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=FEATURES)
df[SPECIES] = [iris.target_names[code].capitalize() for code in iris.target]

# Plot
df = df.dropna(subset=FEATURES).reset_index(drop=True)
groups = df[SPECIES].dropna().unique()
pca = PCA(n_components=2)
scores = pca.fit_transform(StandardScaler().fit_transform(df[FEATURES]))
loadings = pca.components_.T * np.sqrt(pca.explained_variance_)
var_explained = pca.explained_variance_ratio_ * 100

fig = go.Figure()

for i, group in enumerate(groups):
    mask = (df[SPECIES] == group).to_numpy()
    fig.add_trace(
        go.Scatter(
            x=scores[mask, 0],
            y=scores[mask, 1],
            mode="markers",
            marker={"size": 9, "color": IMPRINT_PALETTE[i], "opacity": 0.8, "line": {"width": 0.5, "color": PAGE_BG}},
            name=group,
            hovertemplate=f"{SPECIES}: %{{fullData.name}}<br>PC1 score: %{{x:.2f}}<br>PC2 score: %{{y:.2f}}<extra></extra>",
        )
    )

# One common factor scales every loading arrow to the spread of the scores
scale_factor = np.abs(scores).max() / np.abs(loadings).max() * 0.9

arrow_color = INK_SOFT
# Of the arrows pointing right, the lowest tip gets its name below, the others above
lowest_right = np.argmin(np.where(loadings[:, 0] > 0, loadings[:, 1], np.inf))
for k, (loading, name) in enumerate(zip(loadings, FEATURES, strict=True)):
    x_end, y_end = loading * scale_factor
    below = k == lowest_right
    fig.add_trace(
        go.Scatter(
            x=[0, x_end],
            y=[0, y_end],
            mode="lines",
            line={"color": arrow_color, "width": 2},
            showlegend=False,
            hoverinfo="skip",
        )
    )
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
        arrowsize=1.3,
        arrowwidth=2,
        arrowcolor=arrow_color,
    )
    # The name sits just beyond the tip, on the side the arrow points to
    fig.add_annotation(
        x=x_end,
        y=y_end,
        text=name.replace(" (cm)", ""),
        showarrow=False,
        font={"size": 12, "color": arrow_color},
        xanchor="left" if x_end > 0 else "right",
        yanchor="top" if below else "bottom",
        xshift=4 if x_end > 0 else -4,
        yshift=-8 if below else 4,
    )

fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": "biplot-pca · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": f"PC1 ({var_explained[0]:.1f}%)", "font": {"size": 15, "color": INK}},
        "tickfont": {"size": 12, "color": INK_SOFT},
        "zeroline": True,
        "zerolinewidth": 1,
        "zerolinecolor": arrow_color,
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": f"PC2 ({var_explained[1]:.1f}%)", "font": {"size": 15, "color": INK}},
        "tickfont": {"size": 12, "color": INK_SOFT},
        "zeroline": True,
        "zerolinewidth": 1,
        "zerolinecolor": arrow_color,
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    legend={
        "itemclick": False,
        "itemdoubleclick": False,
        "font": {"size": 12, "color": INK_SOFT},
        "x": 0.98,
        "y": 0.02,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 60, "r": 30, "t": 50, "b": 55},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
