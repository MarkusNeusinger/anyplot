"""anyplot.ai
swarm-basic: Basic Swarm Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import sys


# Remove the script directory from sys.path so this file (plotly.py) does not
# shadow the installed plotly package.
sys.path.pop(0)

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26, 26, 23, 0.15)" if THEME == "light" else "rgba(240, 239, 232, 0.15)"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
CLASSROOM = "Classroom"  # role: category
SCORE = "Test Score (points)"  # role: value

# Canvas geometry (pre-scale coordinates; scale=4 gives 3200 x 1800)
CANVAS_W, CANVAS_H = 800, 450
MARGIN = {"l": 70, "r": 40, "t": 60, "b": 55}
MARKER_SIZE = 9
SEP_PX = MARKER_SIZE * 1.2  # minimum center-to-center distance in pixels
MAX_OFFSET = 0.42  # data units; keeps a swarm clear of its neighbours

# Data
np.random.seed(42)
df = pd.DataFrame(
    {
        CLASSROOM: ["Room A"] * 45 + ["Room B"] * 50 + ["Room C"] * 45 + ["Room D"] * 40,
        SCORE: np.concatenate(
            [
                np.random.normal(75, 8, 35),
                np.random.normal(90, 5, 10),
                np.random.normal(68, 12, 50),
                np.random.normal(60, 6, 20),
                np.random.normal(82, 6, 25),
                np.random.normal(78, 6, 40),
            ]
        ),
    }
)

# Plot
# Layout scales derived from the data
n_cats = df[CLASSROOM].nunique()
x_range = (-0.6, n_cats - 1 + 0.6)
pad = (df[SCORE].max() - df[SCORE].min()) * 0.1
y_range = (df[SCORE].min() - pad, df[SCORE].max() + pad)
x_scale = (CANVAS_W - MARGIN["l"] - MARGIN["r"]) / (x_range[1] - x_range[0])  # px per x unit
y_scale = (CANVAS_H - MARGIN["t"] - MARGIN["b"]) / (y_range[1] - y_range[0])  # px per y unit


def swarm_offsets(y_values):
    """Greedy beeswarm packing: each point, in value order, takes the offset
    nearest the category center whose marker does not touch a placed marker."""
    offsets = np.zeros(len(y_values))
    step = (SEP_PX / 6.0) / x_scale
    max_steps = int(np.ceil(MAX_OFFSET / step)) + 1
    placed = []
    for idx in np.argsort(y_values):
        y = y_values[idx]
        chosen = None
        for k in range(max_steps + 1):
            for cand in [0.0] if k == 0 else [k * step, -k * step]:
                if abs(cand) > MAX_OFFSET:
                    continue
                if all(((cand - off) * x_scale) ** 2 + ((y - py) * y_scale) ** 2 >= SEP_PX**2 for off, py in placed):
                    chosen = cand
                    break
            if chosen is not None:
                break
        if chosen is None:
            chosen = MAX_OFFSET if len(placed) % 2 == 0 else -MAX_OFFSET
        placed.append((chosen, y))
        offsets[idx] = chosen
    return offsets


fig = go.Figure()
names = []
for i, (name, rows) in enumerate(df.groupby(CLASSROOM, sort=False)):
    names.append(str(name))
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    scores = rows[SCORE].to_numpy()
    fig.add_trace(
        go.Scatter(
            x=i + swarm_offsets(scores),
            y=scores,
            mode="markers",
            name=str(name),
            showlegend=False,
            marker={"color": color, "size": MARKER_SIZE, "line": {"width": 1, "color": PAGE_BG}},
            hovertemplate=f"{name}<br>Score: %{{y:.1f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[i],
            y=[float(scores.mean())],
            mode="markers",
            marker={"symbol": "line-ew", "size": 30, "opacity": 0.65, "line": {"width": 2, "color": INK}},
            name="Group mean",
            legendgroup="mean",
            showlegend=i == 0,
            hovertemplate=f"{name} mean<br>Score: %{{y:.1f}}<extra></extra>",
        )
    )

fig.update_layout(
    autosize=False,
    width=CANVAS_W,
    height=CANVAS_H,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": "swarm-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": CLASSROOM, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": list(range(n_cats)),
        "ticktext": names,
        "range": list(x_range),
        "linecolor": INK_SOFT,
        "zeroline": False,
        "showgrid": False,
    },
    yaxis={
        "title": {"text": SCORE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "range": list(y_range),
    },
    showlegend=True,
    legend={
        "orientation": "h",
        "x": 1,
        "xanchor": "right",
        "y": 1.02,
        "yanchor": "bottom",
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": "rgba(0,0,0,0)",
    },
    margin=MARGIN,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=CANVAS_W, height=CANVAS_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
