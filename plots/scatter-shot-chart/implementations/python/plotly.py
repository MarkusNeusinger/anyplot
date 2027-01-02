"""anyplot.ai
scatter-shot-chart: Basketball Shot Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Court aesthetics — warm hardwood (light) / dark parquet (dark)
COURT_FLOOR = "#FDF3E3" if THEME == "light" else "#1E1509"
PAINT_FILL = "#F5E5C5" if THEME == "light" else "#281C0A"
COURT_LINE = "#6B6A63" if THEME == "light" else "#9A9992"
SHADOW_CLR = "rgba(80,60,40,0.08)" if THEME == "light" else "rgba(0,0,0,0)"

# Annotation background — theme-adaptive elevated surface with alpha
ANN_BG = "rgba(255,253,246,0.88)" if THEME == "light" else "rgba(36,36,32,0.88)"

# Imprint palette: green = made (success), red = missed (error) — spec + semantic roles
BRAND = "#009E73"  # Imprint pos 1 — made shots
MISS_CLR = "#AE3030"  # Imprint pos 5 — missed shots

# Constants: NBA half-court dimensions in feet, measured from the basket centre (0, 0)
COURT_HALF_WIDTH = 25
BASELINE_Y = -5.25  # baseline sits 5.25 ft behind the basket centre
COURT_TOP_Y = 41.75  # half-court line: 47 ft deep
LANE_HALF_WIDTH = 8
FT_LINE_Y = 13.75  # 15 ft from the backboard
FT_RADIUS = 6
RESTRICTED_RADIUS = 4
THREE_TOP = 23.75
THREE_CORNER_X = 22
RIM_RADIUS = 0.75
BACKBOARD_Y = -1.25
MARGIN_X = 0.5  # empty floor shown beside the court
MARGIN_Y = 0.5  # empty floor shown above and below the court
FREE_THROWS = 33  # free-throw attempts
FREE_THROWS_MADE = 24
FREE_THROW = "free-throw"  # shot_type labels
THREE_POINTER = "3-pointer"

# Columns: set these to your table's column names
X = "Court x (ft)"  # role: x
Y = "Court y (ft)"  # role: y
MADE = "Shot made"  # role: made
SHOT_TYPE = "Shot type"  # role: shot_type

# Data: replace this block with your own table, for example df = pd.read_csv("shots.csv")
np.random.seed(15981)

# Field goals: paint, mid-range, corner threes and wings, top of the key
x = np.concatenate(
    [
        np.random.normal(0, 4, 107),
        np.random.normal(0, 8, 130),
        np.random.uniform(-22, 22, 70),
        np.random.normal(0, 10, 80),
    ]
)
y = np.concatenate(
    [
        np.random.uniform(-3.5, 8, 107),
        np.random.uniform(5, 17, 130),
        np.random.uniform(-4.5, 9, 70),
        np.random.uniform(20, 28, 80),
    ]
)
# Wing shots stay off the baseline strip so the zone label there covers no shot
wing = np.zeros(len(x), dtype=bool)
wing[237:307] = True
y = np.where(wing & (np.abs(x) < 21) & (y < -1.5), np.random.uniform(-1.5, 9, len(x)), y)
x = np.clip(x, -24.5, 24.5)
y = np.clip(y, BASELINE_Y + 0.5, COURT_TOP_Y - 0.5)
# Shots of the lane behind the backboard lie mirrored in front of it
y = np.where((np.abs(x) < LANE_HALF_WIDTH) & (y < BACKBOARD_Y), 2 * BACKBOARD_Y - y, y)

dist = np.sqrt(x**2 + y**2)
make_prob = np.clip(0.65 - dist * 0.012, 0.25, 0.70)
made = np.random.random(len(x)) < make_prob
line_dist = np.where(np.abs(x) >= THREE_CORNER_X, THREE_CORNER_X, THREE_TOP)
kind = np.where(dist > line_dist, THREE_POINTER, "2-pointer")

# Free throws: 33 attempts stacked on the line, 24 of them go in
ft_made = np.random.permutation(np.arange(FREE_THROWS) < FREE_THROWS_MADE)
ft_y = np.full(FREE_THROWS, FT_LINE_Y) + np.random.normal(0, 0.15, FREE_THROWS)

df = pd.DataFrame(
    {
        X: np.concatenate([x, np.zeros(FREE_THROWS)]),
        Y: np.concatenate([y, ft_y]),
        MADE: np.concatenate([made, ft_made]),
        SHOT_TYPE: np.concatenate([kind, np.full(FREE_THROWS, FREE_THROW)]),
    }
)

# Plot: reads only df and the constants above
distance = np.hypot(df[X], df[Y])
free_throw = df[SHOT_TYPE] == FREE_THROW
three = df[SHOT_TYPE] == THREE_POINTER
paint = (df[X].abs() < LANE_HALF_WIDTH) & (df[Y] < FT_LINE_Y) & ~free_throw & ~three
mid = ~paint & ~three & ~free_throw


def pct(rows):
    return df.loc[rows, MADE].mean() * 100


paint_pct, mid_pct, three_pct, overall_pct = pct(paint), pct(mid), pct(three), pct(~free_throw)
ft_pct = pct(free_throw)

# Court shapes
court_shapes = [
    # Shadow for depth (light only)
    {
        "type": "rect",
        "x0": -COURT_HALF_WIDTH + 0.3,
        "y0": BASELINE_Y - 0.5,
        "x1": COURT_HALF_WIDTH + 0.3,
        "y1": COURT_TOP_Y + 0.5,
        "line": {"width": 0},
        "fillcolor": SHADOW_CLR,
        "layer": "below",
    },
    # Court floor (warm hardwood tone)
    {
        "type": "rect",
        "x0": -COURT_HALF_WIDTH,
        "y0": BASELINE_Y,
        "x1": COURT_HALF_WIDTH,
        "y1": COURT_TOP_Y,
        "line": {"color": COURT_LINE, "width": 2.5},
        "fillcolor": COURT_FLOOR,
        "layer": "below",
    },
    # Paint / key area (slightly highlighted)
    {
        "type": "rect",
        "x0": -LANE_HALF_WIDTH,
        "y0": BASELINE_Y,
        "x1": LANE_HALF_WIDTH,
        "y1": FT_LINE_Y,
        "line": {"color": COURT_LINE, "width": 2},
        "fillcolor": PAINT_FILL,
        "layer": "below",
    },
    # Backboard
    {
        "type": "line",
        "x0": -3,
        "y0": BACKBOARD_Y,
        "x1": 3,
        "y1": BACKBOARD_Y,
        "line": {"color": COURT_LINE, "width": 3},
        "layer": "below",
    },
]

# Curved court geometry
angle_3pt = np.arccos(THREE_CORNER_X / THREE_TOP)
theta_3pt = np.linspace(angle_3pt, np.pi - angle_3pt, 200)
arc_x = THREE_TOP * np.cos(theta_3pt)
arc_y = THREE_TOP * np.sin(theta_3pt)
corner_y = THREE_TOP * np.sin(angle_3pt)

theta_ft_top = np.linspace(0, np.pi, 100)
ft_top_x = FT_RADIUS * np.cos(theta_ft_top)
ft_top_y = FT_LINE_Y + FT_RADIUS * np.sin(theta_ft_top)

theta_ft_bot = np.linspace(np.pi, 2 * np.pi, 100)
ft_bot_x = FT_RADIUS * np.cos(theta_ft_bot)
ft_bot_y = FT_LINE_Y + FT_RADIUS * np.sin(theta_ft_bot)

theta_ra = np.linspace(0, np.pi, 100)
ra_x = RESTRICTED_RADIUS * np.cos(theta_ra)
ra_y = RESTRICTED_RADIUS * np.sin(theta_ra)

theta_rim = np.linspace(0, 2 * np.pi, 50)
rim_x = RIM_RADIUS * np.cos(theta_rim)
rim_y = RIM_RADIUS * np.sin(theta_rim)

fig = go.Figure()
cline = {"color": COURT_LINE, "width": 2}

# Three-point arc connected to corner three lines
fig.add_trace(
    go.Scatter(
        x=np.concatenate([[-THREE_CORNER_X, -THREE_CORNER_X], arc_x[::-1], [THREE_CORNER_X, THREE_CORNER_X]]),
        y=np.concatenate([[BASELINE_Y, corner_y], arc_y[::-1], [corner_y, BASELINE_Y]]),
        mode="lines",
        line={"color": COURT_LINE, "width": 2.5},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Free-throw circle (top solid, bottom dashed)
fig.add_trace(go.Scatter(x=ft_top_x, y=ft_top_y, mode="lines", line=cline, showlegend=False, hoverinfo="skip"))
fig.add_trace(
    go.Scatter(
        x=ft_bot_x,
        y=ft_bot_y,
        mode="lines",
        line={"color": COURT_LINE, "width": 2, "dash": "dash"},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Restricted area arc
fig.add_trace(go.Scatter(x=ra_x, y=ra_y, mode="lines", line=cline, showlegend=False, hoverinfo="skip"))

# Basket rim (orange — domain-appropriate structural element)
fig.add_trace(
    go.Scatter(
        x=rim_x, y=rim_y, mode="lines", line={"color": "#CC5500", "width": 2.5}, showlegend=False, hoverinfo="skip"
    )
)

# Marker sizes — small so the basket, backboard and restricted arc stay visible
marker_sizes = (7 - distance * 0.075).clip(4, 7).fillna(4)

# Missed shots (x markers), then made shots (circles)
for outcome, label, color, symbol, line_color, opacity, line_width in [
    (False, "Missed", MISS_CLR, "x", MISS_CLR, 0.7, 1),
    (True, "Made", BRAND, "circle", PAGE_BG, 0.8, 0.6),
]:
    rows = df[MADE] == outcome
    fig.add_trace(
        go.Scatter(
            x=df.loc[rows, X],
            y=df.loc[rows, Y],
            mode="markers",
            marker={
                "size": marker_sizes[rows],
                "color": color,
                "symbol": symbol,
                "line": {"width": line_width, "color": line_color},
                "opacity": opacity,
            },
            name=label,
            hovertemplate="x: %{x:.1f} ft<br>y: %{y:.1f} ft<br>" + label + "<extra></extra>",
        )
    )

# Zone shooting percentage annotations (data storytelling)
ann_font = {"size": 14, "color": INK, "family": "Arial, sans-serif"}
for xp, yp, txt in [
    (0, -3.25, f"Paint <b>{paint_pct:.0f}%</b>"),
    (-15.5, -3.3, f"Mid <b>{mid_pct:.0f}%</b>"),
    (0, 32, f"3-Point <b>{three_pct:.0f}%</b>"),
]:
    fig.add_annotation(
        x=xp,
        y=yp,
        text=txt,
        showarrow=False,
        font=ann_font,
        bgcolor=ANN_BG,
        borderpad=6,
        bordercolor=INK_SOFT,
        borderwidth=1,
    )

# Style
title_text = "scatter-shot-chart · python · plotly · anyplot.ai"  # 49 chars < 67 baseline
subtitle = (
    f"FG {int(df.loc[~free_throw, MADE].sum())}/{(~free_throw).sum()} ({overall_pct:.1f}%)"
    f" · Paint {paint_pct:.0f}% · Mid {mid_pct:.0f}% · 3PT {three_pct:.0f}%"
    f" · FT {int(df.loc[free_throw, MADE].sum())}/{free_throw.sum()} ({ft_pct:.1f}%)"
)

fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin={"l": 15, "r": 15, "t": 80, "b": 15},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial, sans-serif"},
    title={
        "text": f"{title_text}<br><span style='font-size:12px;color:{INK_SOFT}'>{subtitle}</span>",
        "font": {"size": 16, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "range": [-COURT_HALF_WIDTH - MARGIN_X, COURT_HALF_WIDTH + MARGIN_X],
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "scaleanchor": "y",
        "scaleratio": 1,
    },
    yaxis={
        "range": [BASELINE_Y - MARGIN_Y, COURT_TOP_Y + MARGIN_Y],
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
    },
    shapes=court_shapes,
    legend={
        "font": {"size": 14, "color": INK_SOFT, "family": "Arial, sans-serif"},
        "x": 0.85,
        "y": 0.97,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
