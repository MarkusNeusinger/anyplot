""" anyplot.ai
chernoff-basic: Chernoff Faces for Multivariate Data
Library: plotly 7.1.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.datasets import load_iris


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FACE_FEATURES = ["Face width", "Face height", "Eye size", "Mouth curvature"]  # one per variable, in order

# Columns: set these to your table's column names
OBSERVATION = "Observation"  # role: observation_id
SPECIES = "Species"  # role: extra
VARIABLES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("flowers.csv")
iris = load_iris()
picks = []
for k in range(3):
    members = np.where(iris.target == k)[0]
    spread = np.sum((iris.data[members] - iris.data[members].mean(axis=0)) ** 2, axis=1)
    order = np.argsort(spread)
    picks.extend(members[order[[0, len(order) // 4, len(order) // 2, 3 * len(order) // 4, -1]]])
df = pd.DataFrame(iris.data[picks], columns=VARIABLES)
df.insert(0, SPECIES, [iris.target_names[iris.target[p]].capitalize() for p in picks])
df.insert(0, OBSERVATION, [f"Flower {p + 1}" for p in picks])


# Plot: reads only df and the constants above
def ellipse(x, y, rx, ry):
    """Closed ellipse outline as x/y lists, ended by None so traces can chain several shapes."""
    t = np.linspace(0, 2 * np.pi, 180)
    return list(x + rx * np.cos(t)) + [None], list(y + ry * np.sin(t)) + [None]


def add_shape_trace(fig, parts, fill, line_color, line_width, name=None):
    """One trace holding many shapes: parts is a list of (xs, ys) outlines."""
    xs = [v for part in parts for v in part[0]]
    ys = [v for part in parts for v in part[1]]
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            fill="toself" if fill else None,
            fillcolor=fill,
            line={"color": line_color, "width": line_width, "simplify": False},
            name=name,
            showlegend=name is not None,
            hoverinfo="skip",
        )
    )


df = df.reset_index(drop=True)
values = df[VARIABLES].to_numpy(dtype=float)
span = np.nanmax(values, axis=0) - np.nanmin(values, axis=0)
norm = np.nan_to_num((values - np.nanmin(values, axis=0)) / np.where(span == 0, 1, span), nan=0.5)
norm = np.hstack([norm, np.full((len(norm), max(0, 4 - norm.shape[1])), 0.5)])

groups = list(df.groupby(SPECIES, sort=False))
n_rows = len(groups)
n_cols = max(len(rows) for _, rows in groups)
cell_w, cell_h, radius = 2.3, 2.6, 1.0

fig = go.Figure()
eyes, pupils, noses, strokes = [], [], [], []
for r, (species, rows) in enumerate(groups):
    color = IMPRINT_PALETTE[r % len(IMPRINT_PALETTE)]
    cy = (n_rows - 1 - r) * cell_h + cell_h / 2
    faces = []
    fig.add_annotation(
        x=-0.15, y=cy, text=f"<b>{species}</b>", showarrow=False, font={"size": 11, "color": INK}, xanchor="right"
    )
    for c, i in enumerate(rows.index):
        cx = c * cell_w + cell_w / 2
        width_n, height_n, eye_n, mouth_n = norm[i, :4]
        face_w = radius * (0.55 + 0.45 * width_n)
        face_h = radius * (0.65 + 0.35 * height_n)
        eye_rx = face_w * (0.10 + 0.12 * eye_n)
        eye_ry = eye_rx * 0.7
        eye_dx, eye_y = face_w * 0.38, cy + face_h * 0.22

        faces.append(ellipse(cx, cy, face_w, face_h))
        for side in (-1, 1):
            eyes.append(ellipse(cx + side * eye_dx, eye_y, eye_rx, eye_ry))
            pupils.append(ellipse(cx + side * eye_dx, eye_y, eye_ry * 0.5, eye_ry * 0.5))
            brow_y = eye_y + eye_ry + face_h * 0.1
            strokes.append(([cx + side * eye_dx - eye_rx, cx + side * eye_dx + eye_rx, None], [brow_y, brow_y, None]))

        nose_h, nose_w = face_h * 0.15, face_w * 0.1
        noses.append(
            (
                [cx, cx - nose_w, cx + nose_w, cx, None],
                [cy + nose_h / 2, cy - nose_h / 2, cy - nose_h / 2, cy + nose_h / 2, None],
            )
        )

        mouth_x = np.linspace(cx - face_w * 0.5, cx + face_w * 0.5, 40)
        bow = 1 - ((mouth_x - cx) / (face_w * 0.5)) ** 2  # positive depth = smile, negative = frown
        # Curve scales with face height; the strongest frown peaks below the nose, the widest smile stays in the face
        mouth_y = cy - face_h * 0.55 + (mouth_n - 0.5) * 0.5 * face_h * bow
        strokes.append((list(mouth_x) + [None], list(mouth_y) + [None]))

        fig.add_annotation(
            x=cx,
            y=cy - cell_h / 2 + 0.12,
            text=str(df.loc[i, OBSERVATION]),
            showarrow=False,
            font={"size": 9, "color": INK_SOFT},
        )
    add_shape_trace(fig, faces, color, INK_SOFT, 1.5, name=str(species))

hover_x, hover_y, hover_text = [], [], []
for r, (species, rows) in enumerate(groups):
    for c, i in enumerate(rows.index):
        hover_x.append(c * cell_w + cell_w / 2)
        hover_y.append((n_rows - 1 - r) * cell_h + cell_h / 2)
        details = "<br>".join(f"{v}: {df.loc[i, v]:.1f}" for v in VARIABLES)
        hover_text.append(f"<b>{df.loc[i, OBSERVATION]}</b> ({species})<br>{details}")
fig.add_trace(
    go.Scatter(
        x=hover_x,
        y=hover_y,
        mode="markers",
        marker={"size": 60, "opacity": 0},
        hovertext=hover_text,
        hoverinfo="text",
        showlegend=False,
    )
)

add_shape_trace(fig, eyes, ELEVATED_BG, INK_SOFT, 1.5)
add_shape_trace(fig, pupils, INK, INK, 0.5)
add_shape_trace(fig, noses, INK_SOFT, INK_SOFT, 0.5)
add_shape_trace(fig, strokes, None, INK, 2)

mapping_text = "<b>Feature key</b><br>" + "<br>".join(
    f"{f}: {v}" for f, v in zip(FACE_FEATURES, VARIABLES, strict=False)
)
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=1.015,
    y=0.4,
    text=mapping_text,
    showarrow=False,
    font={"size": 9, "color": INK_SOFT},
    align="left",
    xanchor="left",
    yanchor="top",
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=5,
)

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "chernoff-basic · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={"range": [-1.6, n_cols * cell_w], "visible": False, "constrain": "domain"},
    yaxis={"range": [0, n_rows * cell_h], "visible": False, "scaleanchor": "x", "scaleratio": 1, "constrain": "domain"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "title": {"text": f"<b>{SPECIES}</b>", "font": {"size": 11, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "x": 1.015,
        "y": 1.0,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 20, "r": 215, "t": 50, "b": 15},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
