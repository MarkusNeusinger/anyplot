"""anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINE_WIDTH = 30  # px on the 600×600 logical canvas (→ 120 px in 2400×2400 output)
OUTER_RADIUS = 0.83  # outermost ring, in axis units
RING_PITCH = 0.25  # radius step between neighbouring rings
TRACK_ALPHA = 0.14 if THEME == "light" else 0.22  # higher in dark mode so track reads on near-black bg

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal
UNIT = "Unit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
# Daily fitness summary — first row is the outer ring
df = pd.DataFrame(
    {METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12], UNIT: ["kcal", "min", "hr"]}
)

# Plot: reads only df and the constants above
df["fraction"] = df[VALUE].astype(float) / df[GOAL].astype(float)
pitch = min(RING_PITCH, 0.8 / len(df))  # rings tighten when there are many, so the radius stays positive
radii = OUTER_RADIUS - pitch * np.arange(len(df))


def arc_xy(radius, fraction):
    """Points of a clockwise arc from 12 o'clock; fraction 1.0 gives the full circle."""
    n = max(400, int(600 / radius))  # more points for inner (smaller) rings to stay smooth
    angles = np.radians(np.linspace(90, 90 - np.fmin(fraction, 1.0) * 360, n))
    return (radius * np.cos(angles)).tolist(), (radius * np.sin(angles)).tolist()


# Title — 51 chars, below 67-char baseline → no shrink needed
title = "gauge-activity-rings · python · plotly · anyplot.ai"
n_chars = len(title)
title_size = max(11, round(16 * (67 / n_chars if n_chars > 67 else 1.0)))

fig = go.Figure()

for i, (_, row) in enumerate(df.iterrows()):
    radius, color, fraction = radii[i], IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], np.fmin(row["fraction"], 1.0)
    r, g, b = (int(color[k : k + 2], 16) for k in (1, 3, 5))

    # Background track (full circle, faint)
    cx, cy = arc_xy(radius, 1.0)
    fig.add_trace(
        go.Scatter(
            x=cx,
            y=cy,
            mode="lines",
            line={"color": f"rgba({r},{g},{b},{TRACK_ALPHA})", "width": LINE_WIDTH, "simplify": False},
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Progress arc (clockwise from 12 o'clock)
    ax, ay = arc_xy(radius, fraction)
    fig.add_trace(
        go.Scatter(
            x=ax,
            y=ay,
            mode="lines",
            line={
                "color": color,
                "width": LINE_WIDTH,
                "simplify": False,
            },  # simplify would flatten thick arcs to polygons
            name=f"{row[METRIC]}  {row[VALUE]}/{row[GOAL]} {row[UNIT]}",
            hovertemplate=(
                f"<b>{row[METRIC]}</b><br>{row[VALUE]} / {row[GOAL]} {row[UNIT]}<br>"
                f"{row['fraction'] * 100:.0f}% complete<extra></extra>"
            ),
        )
    )

    # Rounded end caps — markers matching line width at the arc's first and last point
    fig.add_trace(
        go.Scatter(
            x=[ax[0], ax[-1]],
            y=[ay[0], ay[-1]],
            mode="markers",
            marker={"color": color, "size": LINE_WIDTH, "line": {"width": 0}},
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Center annotation — average completion across all rings, kept inside the innermost ring
avg_pct = df["fraction"].mean() * 100
# Text shrinks with the hole of the innermost ring; the three-ring table keeps full size (28 / 13 px)
hole_scale = min(1.0, radii[-1] / (OUTER_RADIUS - 2 * RING_PITCH))
fig.add_annotation(
    x=0,
    y=radii[-1] * 0.27,
    text=f"<b>{avg_pct:.0f}%</b>",
    font={"size": 28 * hole_scale, "color": INK},
    showarrow=False,
    xanchor="center",
)
fig.add_annotation(
    x=0,
    y=-radii[-1] * 0.30,
    text="avg. complete",
    font={"size": 13 * hole_scale, "color": INK_MUTED},
    showarrow=False,
    xanchor="center",
)

# Layout — square canvas (2400×2400 via width=600 height=600 scale=4)
extent = OUTER_RADIUS + LINE_WIDTH / 600 + 0.05  # outer edge of the stroke plus a small margin
fig.update_layout(
    title={
        "text": title,
        "font": {"size": title_size, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.98,
        "yanchor": "top",
    },
    autosize=False,
    width=600,  # fixed square so the interactive page matches the picture
    height=600,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=True,
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 11},
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.04,
        "yanchor": "top",
        "traceorder": "normal",
        "itemsizing": "constant",
    },
    margin={"l": 75, "r": 75, "t": 70, "b": 95},
    xaxis={
        "range": [-extent, extent],
        "showgrid": False,
        "showticklabels": False,
        "zeroline": False,
        "showline": False,
        "scaleanchor": "y",
        "scaleratio": 1,
    },
    yaxis={
        "range": [-extent, extent],
        "showgrid": False,
        "showticklabels": False,
        "zeroline": False,
        "showline": False,
    },
)

# Save — square: width=600, height=600, scale=4 → 2400×2400 px
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
