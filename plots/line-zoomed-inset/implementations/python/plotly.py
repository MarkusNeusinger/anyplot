"""anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.12)" if THEME == "light" else "rgba(240,239,232,0.12)"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # Imprint muted anchor: frame, connectors, inset border

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DASHES = ["solid", "dash", "dot", "dashdot"]

# Constants: the magnified window as shares of the x span and padding on y,
# and the inset's place in the empty lower right of the plot area (paper units)
WINDOW_X_START = 0.84
WINDOW_X_END = 0.96
WINDOW_Y_PAD = 0.25
INSET_X = (0.40, 0.97)
INSET_Y = (0.10, 0.56)

# Columns: set these to your table's column names
REQUESTS = "Requests served (millions)"  # role: x
HIT_RATIO = "Cache hit ratio"  # role: y
POLICY = "Eviction policy"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("cache_hits.csv")
np.random.seed(42)
requests = np.linspace(0, 500, 401)
warm_up = {"LRU": (0.910, 58), "LFU": (0.904, 74), "ARC": (0.915, 66)}
frames = []
for policy, (ceiling, tau) in warm_up.items():
    ratio = ceiling - (ceiling - 0.42) * np.exp(-requests / tau) + np.random.normal(0, 0.0014, requests.size)
    frames.append(pd.DataFrame({REQUESTS: requests, HIT_RATIO: ratio, POLICY: policy}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
x_min, x_max = df[REQUESTS].min(), df[REQUESTS].max()
x_span = x_max - x_min
win_x = (x_min + WINDOW_X_START * x_span, x_min + WINDOW_X_END * x_span)
in_window = df[REQUESTS].between(*win_x)
y_lo, y_hi = df.loc[in_window, HIT_RATIO].min(), df.loc[in_window, HIT_RATIO].max()
y_pad = WINDOW_Y_PAD * (y_hi - y_lo)
win_y = (y_lo - y_pad, y_hi + y_pad)

y_min, y_max = df[HIT_RATIO].min(), df[HIT_RATIO].max()
main_x = (x_min - 0.02 * x_span, x_max + 0.02 * x_span)
main_y = (y_min - 0.06 * (y_max - y_min), y_max + 0.06 * (y_max - y_min))

fig = go.Figure()
# Opaque inset card: a filled trace on the inset axes, wider than the window and clipped
# to it, covers the main plot's gridlines beneath the inset
card_x = [win_x[0] - x_span, win_x[1] + x_span, win_x[1] + x_span, win_x[0] - x_span]
card_y = [main_y[0] - 1, main_y[0] - 1, main_y[1] + 1, main_y[1] + 1]
fig.add_trace(
    go.Scatter(
        x=card_x,
        y=card_y,
        fill="toself",
        fillcolor=ELEVATED_BG,
        mode="none",
        hoverinfo="skip",
        showlegend=False,
        xaxis="x2",
        yaxis="y2",
    )
)
for i, (policy, rows) in enumerate(df.groupby(POLICY, sort=False)):
    line = {"color": IMPRINT_PALETTE[i], "width": 2.5, "dash": DASHES[i % len(DASHES)]}
    fig.add_trace(go.Scatter(x=rows[REQUESTS], y=rows[HIT_RATIO], mode="lines", name=str(policy), line=line))
    fig.add_trace(
        go.Scatter(
            x=rows[REQUESTS],
            y=rows[HIT_RATIO],
            mode="lines",
            name=str(policy),
            line=line,
            xaxis="x2",
            yaxis="y2",
            showlegend=False,
        )
    )

# Frame around the window in data units, and the inset's border
fig.add_shape(
    type="rect",
    x0=win_x[0],
    x1=win_x[1],
    y0=win_y[0],
    y1=win_y[1],
    xref="x",
    yref="y",
    line={"color": MUTED, "width": 1.5},
    fillcolor="rgba(0,0,0,0)",
)
fig.add_shape(
    type="rect",
    x0=INSET_X[0],
    x1=INSET_X[1],
    y0=INSET_Y[0],
    y1=INSET_Y[1],
    xref="paper",
    yref="paper",
    line={"color": MUTED, "width": 1.5},
    fillcolor="rgba(0,0,0,0)",
    layer="above",
)

# Connectors: upper left to upper left and upper right to upper right, in paper units
frame_px = [(w - main_x[0]) / (main_x[1] - main_x[0]) for w in win_x]
frame_py = (win_y[1] - main_y[0]) / (main_y[1] - main_y[0])
for fx, ix in zip(frame_px, INSET_X, strict=True):
    fig.add_shape(
        type="line",
        x0=fx,
        y0=frame_py,
        x1=ix,
        y1=INSET_Y[1],
        xref="paper",
        yref="paper",
        line={"color": MUTED, "width": 1},
    )

axis_style = {
    "tickfont": {"size": 10, "color": INK_SOFT},
    "gridcolor": GRID,
    "linecolor": INK_SOFT,
    "zeroline": False,
    "showline": True,
    "ticks": "",
}
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
    template="plotly_white",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=bool(df[POLICY].nunique() > 1),
    title={
        "text": "line-zoomed-inset · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    # plotly layers every subplot's grid above all traces, so the main grid stays off to keep the inset clean
    xaxis=dict(
        title={"text": REQUESTS, "font": {"size": 12, "color": INK}}, range=main_x, showgrid=False, **axis_style
    ),
    yaxis=dict(
        title={"text": HIT_RATIO, "font": {"size": 12, "color": INK}},
        range=main_y,
        tickformat=".2f",
        showgrid=False,
        **axis_style,
    ),
    xaxis2=dict(domain=INSET_X, anchor="y2", range=win_x, nticks=6, **axis_style),
    yaxis2=dict(domain=INSET_Y, anchor="x2", range=win_y, nticks=6, tickformat=".3f", **axis_style),
    legend={
        "title": {"text": POLICY, "font": {"size": 10, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.02,
        "y": 0.98,
        "xanchor": "left",
        "yanchor": "top",
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
