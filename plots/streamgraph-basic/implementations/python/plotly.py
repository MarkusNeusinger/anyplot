"""anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import sys


sys.path.pop(0)

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming hours"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("streaming.csv")
# Monthly streaming hours by music genre over 2 years. Each genre gets its own
# trend so the shape itself tells a story: Pop grows while Rock fades,
# Electronic pulses with the seasons, and Jazz/Classical stay steady.
np.random.seed(42)
months = pd.date_range(start="2022-01-01", periods=24, freq="ME")
genres = ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz", "Classical"]

data = {}
data["Pop"] = 40 + np.linspace(0, 32, 24) + np.random.randn(24) * 3
data["Rock"] = 38 - np.linspace(0, 16, 24) + np.random.randn(24) * 2.5
data["Hip-Hop"] = 28 + np.linspace(0, 18, 24) + np.random.randn(24) * 2.5
data["Electronic"] = 22 + 8 * np.sin(np.linspace(0, 4 * np.pi, 24) - np.pi / 2) + np.random.randn(24) * 2
data["Jazz"] = 16 + np.random.randn(24) * 2
data["Classical"] = 13 + np.random.randn(24) * 1.5

df = pd.DataFrame(
    {
        MONTH: np.tile(months.strftime("%Y-%m"), len(genres)),
        GENRE: np.repeat(genres, len(months)),
        HOURS: np.concatenate([np.maximum(data[genre], 5) for genre in genres]),
    }
)

# Plot: centered baseline (silhouette) computed from df
table = df.pivot_table(index=MONTH, columns=GENRE, values=HOURS, sort=False)
month_labels = table.index.tolist()
values_array = table.to_numpy().T  # (n_genres, n_time_points)
cumsum = np.vstack([np.zeros(values_array.shape[1]), np.cumsum(values_array, axis=0)])
total = cumsum[-1]
offset = total / 2

fig = go.Figure()

for i, genre in enumerate(table.columns):
    values = values_array[i]
    y_lower = cumsum[i] - offset
    y_upper = cumsum[i + 1] - offset
    share = values / total * 100

    x_fill = month_labels + month_labels[::-1]
    y_fill = list(y_upper) + list(y_lower)[::-1]

    fig.add_trace(
        go.Scatter(
            x=x_fill,
            y=y_fill,
            fill="toself",
            fillcolor=IMPRINT_PALETTE[i],
            opacity=1.0,
            line={"color": IMPRINT_PALETTE[i], "width": 0.5, "shape": "spline", "smoothing": 1.0},
            name=genre,
            mode="none",
            hoverinfo="skip",
        )
    )
    # Invisible points at each month, centered in the layer: they feed one unified hover box
    fig.add_trace(
        go.Scatter(
            x=month_labels,
            y=(y_lower + y_upper) / 2,
            mode="markers",
            marker={"size": 1, "opacity": 0},
            showlegend=False,
            name=genre,
            customdata=np.stack([values, share], axis=-1),
            hovertemplate=f"{genre}: %{{customdata[0]:.0f}} hrs (%{{customdata[1]:.0f}}% share)<extra></extra>",
        )
    )

subtitle = f"<span style='font-size:12px;color:{INK_SOFT}'>Monthly streaming hours by music genre, 2022–2023</span>"

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": f"streamgraph-basic · python · plotly · anyplot.ai<br>{subtitle}",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": MONTH, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [month_labels[0], month_labels[-1]],  # hover markers must not pad the range
        "hoverformat": "%b %Y",
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "mirror": False,  # bottom spine only — no top spine
        "zeroline": False,
    },
    yaxis={
        "title": {"text": f"{HOURS} (band thickness)", "font": {"size": 12, "color": INK}},
        "showticklabels": False,  # centered-offset values carry no meaning
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": True,
        "zerolinecolor": INK_SOFT,
        "zerolinewidth": 1,
        "showline": False,
        "mirror": False,
    },
    legend={
        "title": {"text": GENRE, "font": {"size": 10, "color": INK_SOFT}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "yanchor": "top",
        "y": -0.24,
        "xanchor": "center",
        "x": 0.5,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    hovermode="x unified",
    margin={"l": 60, "r": 40, "t": 90, "b": 110},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
