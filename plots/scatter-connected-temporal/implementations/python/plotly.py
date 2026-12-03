"""anyplot.ai
scatter-connected-temporal: Connected Scatter Plot with Temporal Path
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import plotly.colors as pc
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (single series: the first position is the brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (points and lines on the page), low -> high
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
UNEMPLOYMENT = "Unemployment Rate (%)"  # role: x
INFLATION = "Inflation Rate (%)"  # role: y
YEAR = "Year"  # role: time

# Data: replace this block with your own table, for example df = pd.read_csv("phillips.csv")
# US Phillips curve: annual unemployment vs inflation, 1990-2023, in time order
df = pd.DataFrame(
    {
        YEAR: np.arange(1990, 2024),
        UNEMPLOYMENT: [5.6, 6.8, 7.5, 6.9, 6.1, 5.6, 5.4, 4.9, 4.5, 4.2]  # 1990s recovery
        + [4.0, 4.7, 5.8, 6.0, 5.5, 5.1, 4.6, 4.6, 5.8, 9.3]  # 2000s + recession
        + [9.6, 8.9, 8.1, 7.4, 6.2, 5.3, 4.9, 4.4, 3.9, 3.7]  # 2010s recovery
        + [8.1, 5.4, 3.6, 3.6],  # 2020s pandemic
        INFLATION: [5.4, 4.2, 3.0, 3.0, 2.6, 2.8, 3.0, 2.3, 1.6, 2.2]  # 1990s
        + [3.4, 2.8, 1.6, 2.3, 2.7, 3.4, 3.2, 2.8, 3.8, -0.4]  # 2000s
        + [1.6, 3.2, 2.1, 1.5, 1.6, 0.1, 1.3, 2.1, 2.4, 1.8]  # 2010s
        + [1.2, 4.7, 8.0, 4.1],  # 2020s
    }
)

# Plot: reads only df and the constants above
n = len(df)
year_lo, year_hi = df[YEAR].min(), df[YEAR].max()
x = df[UNEMPLOYMENT].to_numpy()
y = df[INFLATION].to_numpy()
t_norm = ((df[YEAR] - year_lo) / (year_hi - year_lo)).to_numpy()

fig = go.Figure()

# One trace per segment, colored by the ramp at the segment's start (plotly has no per-segment line color)
seg_colors = pc.sample_colorscale(SEQ_MARKS, list(t_norm[:-1]))
for i in range(n - 1):
    r, g, b = pc.unlabel_rgb(seg_colors[i])
    fig.add_trace(
        go.Scatter(
            x=x[i : i + 2],
            y=y[i : i + 2],
            mode="lines",
            line={"color": f"rgb({r}, {g}, {b})", "width": 3.5},
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Markers on the same ramp, with a year colorbar
fig.add_trace(
    go.Scatter(
        x=x,
        y=y,
        mode="markers",
        marker={
            "size": 14,
            "color": df[YEAR],
            "colorscale": SEQ_MARKS,
            "line": {"color": PAGE_BG, "width": 2},
            "colorbar": {
                "title": {"text": YEAR, "font": {"size": 12, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "len": 0.75,
                "thickness": 18,
                "outlinewidth": 0,
                "x": 1.02,
                "bgcolor": PAGE_BG,
            },
        },
        customdata=df[[YEAR, UNEMPLOYMENT, INFLATION]].to_numpy(),
        hovertemplate=(
            "<b>%{customdata[0]:.0f}</b><br>"
            f"{UNEMPLOYMENT}: %{{customdata[1]:.1f}}<br>"
            f"{INFLATION}: %{{customdata[2]:.1f}}"
            "<extra></extra>"
        ),
        showlegend=False,
    )
)

# Pixel-space geometry of the path (approximate plot area), used to keep labels and arrows clear of it
px_x = x * 620 / np.ptp(x) / 1.08
px_y = -y * 330 / np.ptp(y) / 1.08
pts = np.column_stack([px_x, px_y])


def clearance(p, skip):
    """Smallest pixel distance from point p to any marker or segment not in skip."""
    best = np.inf
    for j in range(n):
        if j not in skip:
            best = min(best, np.hypot(*(pts[j] - p)))
    for j in range(n - 1):
        if j in skip or j + 1 in skip:
            continue
        a, b = pts[j], pts[j + 1]
        u = np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1)
        best = min(best, np.hypot(*(p - (a + u * (b - a)))))
    return best


# Key years, chosen by rule: start, end, unemployment peak, inflation peak, biggest one-year jump in unemployment
key_rows = sorted({0, n - 1, int(np.argmax(x)), int(np.argmax(y)), 1 + int(np.argmax(np.diff(x)))})
placed = []
for idx in key_rows:
    # Label sits 62 px from its marker, in the direction with the most room around the label box
    best_angle, best_room = 0.0, -1.0
    for angle in np.radians(np.arange(0, 360, 15)):
        spot = pts[idx] + 62 * np.array([np.cos(angle), -np.sin(angle)])
        room = clearance(spot, {idx})
        if placed:
            room = min(room, min(np.hypot(*(spot - q)) for q in placed))
        if room > best_room:
            best_angle, best_room = angle, room
    placed.append(pts[idx] + 62 * np.array([np.cos(best_angle), -np.sin(best_angle)]))
    fig.add_annotation(
        x=x[idx],
        y=y[idx],
        text=f"<b>{df[YEAR].iloc[idx]}</b>",
        showarrow=True,
        arrowhead=0,
        arrowcolor=INK_MUTED,
        arrowwidth=1.5,
        ax=62 * np.cos(best_angle),
        ay=-62 * np.sin(best_angle),
        font={"size": 11, "color": INK},
        bgcolor=ELEVATED_BG,
        borderpad=4,
    )

# Direction arrows on the two long single segments whose middle is farthest from every other marker and segment
seg_len = np.hypot(np.diff(px_x), np.diff(px_y))
long_segs = np.argsort(seg_len)[-8:]
mid_room = {int(i): clearance((pts[i] + pts[i + 1]) / 2, {int(i), int(i) + 1}) for i in long_segs}
for i in sorted(mid_room, key=mid_room.get)[-2:]:
    fig.add_annotation(
        x=x[i] + 0.58 * (x[i + 1] - x[i]),
        y=y[i] + 0.58 * (y[i + 1] - y[i]),
        ax=x[i] + 0.4 * (x[i + 1] - x[i]),
        ay=y[i] + 0.4 * (y[i + 1] - y[i]),
        xref="x",
        yref="y",
        axref="x",
        ayref="y",
        showarrow=True,
        arrowhead=2,
        arrowsize=1.1,
        arrowwidth=1.5,
        arrowcolor=INK_SOFT,
    )

# Layout
title_text = "scatter-connected-temporal · python · plotly · anyplot.ai"
title_n = len(title_text)
title_size = max(round(16 * (67 / title_n if title_n > 67 else 1.0)), 11)

fig.update_layout(
    autosize=False,
    title={"text": title_text, "font": {"size": title_size, "color": INK}, "x": 0.5},
    xaxis={
        "title": {"text": UNEMPLOYMENT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "griddash": "dot",
        "zeroline": False,
        "showline": False,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": INFLATION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "griddash": "dot",
        "zeroline": False,
        "showline": False,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 100, "t": 60, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
