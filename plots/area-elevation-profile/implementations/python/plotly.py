"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os
import sys


# Remove script dir from sys.path so 'import plotly' resolves to the installed package
_sd = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _sd]

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GENTLE_MAX = 15  # m of elevation per km below which a slope is gentle
MODERATE_MAX = 35  # m of elevation per km below which a slope is moderate
SLOPE_LEGEND = {"gentle": "Gentle", "moderate": "Moderate", "steep": "Steep"}
# Imprint semantic: green=easy, ochre=moderate, red=steep/difficult
SLOPE_COLORS = {"gentle": IMPRINT_PALETTE[0], "moderate": IMPRINT_PALETTE[3], "steep": IMPRINT_PALETTE[4]}

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK_NAME = "Landmark"  # role: landmark_name
LANDMARK_DISTANCE = "Landmark distance (km)"  # role: landmark_distance
LANDMARK_ELEVATION = "Landmark elevation (m)"  # role: landmark_elevation

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# One row per sample; the landmark columns are filled only on the row nearest each interior landmark.
np.random.seed(42)
distance = np.linspace(0, 120, 300)
keypoints_dist = [0, 10, 18, 28, 35, 45, 58, 68, 82, 92, 100, 110, 120]
keypoints_elev = [1034, 1200, 2265, 1800, 2681, 1900, 2076, 1400, 1100, 1600, 2061, 1500, 1274]
elevation = np.interp(distance, keypoints_dist, keypoints_elev)
elevation += np.random.normal(0, 12, len(distance))
df = pd.DataFrame({DISTANCE: distance, ELEVATION: elevation, START_NAME: "Grindelwald", END_NAME: "Wengen"})
df[[LANDMARK_NAME, LANDMARK_DISTANCE, LANDMARK_ELEVATION]] = pd.DataFrame(
    {LANDMARK_NAME: None, LANDMARK_DISTANCE: np.nan, LANDMARK_ELEVATION: np.nan}, index=df.index
)
for name, lm_dist, lm_elev in [
    ("Bachalpsee", 18.0, 2265),
    ("Faulhorn", 35.0, 2681),
    ("Schynige Platte", 58.0, 2076),
    ("Männlichen", 82.0, 1100),
    ("Kleine Scheidegg", 100.0, 2061),
]:
    df.loc[(df[DISTANCE] - lm_dist).abs().idxmin(), [LANDMARK_NAME, LANDMARK_DISTANCE, LANDMARK_ELEVATION]] = [
        name,
        lm_dist,
        lm_elev,
    ]
df = df.copy()

# Plot: reads only df and the constants above
x = df[DISTANCE].to_numpy()
y = df[ELEVATION].to_numpy()
x_min, x_max = np.nanmin(x), np.nanmax(x)
span = x_max - x_min
x_range = [x_min - 0.017 * span, x_max + 0.042 * span]
y_range = [0, np.nanmax(y) * 1.19]

# Slope categories from the profile
abs_slope = np.abs(np.gradient(y, x))
slope_labels = np.where(abs_slope < GENTLE_MAX, "gentle", np.where(abs_slope < MODERATE_MAX, "moderate", "steep"))

# Landmarks: start and end from the name columns, the rest from the landmark columns
inner = df.dropna(subset=[LANDMARK_NAME])
first, last = df.iloc[0], df.iloc[-1]
landmarks = pd.DataFrame(
    {
        "name": [first[START_NAME], *inner[LANDMARK_NAME], last[END_NAME]],
        "x": [first[DISTANCE], *inner[LANDMARK_DISTANCE], last[DISTANCE]],
        "y": [first[ELEVATION], *inner[LANDMARK_ELEVATION], last[ELEVATION]],
    }
)

# Vertical exaggeration from the inner plot area (layout margins below) in pixels
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 80, "r": 40, "t": 80, "b": 70}
plot_w_px = WIDTH - MARGIN["l"] - MARGIN["r"]
plot_h_px = HEIGHT - MARGIN["t"] - MARGIN["b"]
vert_exag_display = round(((x_range[1] - x_range[0]) * 1000 / plot_w_px) / ((y_range[1] - y_range[0]) / plot_h_px))

# Theme-adaptive fill opacities for terrain silhouette
fill_bot = 0.08 if THEME == "light" else 0.15
fill_top = 0.48 if THEME == "light" else 0.62
arrow_color = "rgba(68, 103, 163, 0.40)" if THEME == "light" else "rgba(68, 103, 163, 0.65)"
ref_line_color = "rgba(68, 103, 163, 0.22)" if THEME == "light" else "rgba(68, 103, 163, 0.45)"

fig = go.Figure()

# Terrain fill with vertical gradient — Imprint blue #4467A3 = rgb(68, 103, 163)
fig.add_trace(
    go.Scatter(
        x=x,
        y=y,
        fill="tozeroy",
        fillgradient={
            "type": "vertical",
            "colorscale": [
                [0.0, f"rgba(68, 103, 163, {fill_bot})"],
                [0.5, "rgba(68, 103, 163, 0.28)"],
                [1.0, f"rgba(68, 103, 163, {fill_top})"],
            ],
        },
        line={"color": IMPRINT_PALETTE[2], "width": 2},
        mode="lines",
        name=ELEVATION,
        hovertemplate=f"{DISTANCE}: %{{x:.1f}}<br>{ELEVATION}: %{{y:.0f}}<extra></extra>",
    )
)

# Slope-colored line overlay — group consecutive same-category segments
i = 0
while i < len(x) - 1:
    label = slope_labels[i]
    j = i + 1
    while j < len(x) - 1 and slope_labels[j] == label:
        j += 1
    fig.add_trace(
        go.Scatter(
            x=x[i : j + 1],
            y=y[i : j + 1],
            mode="lines",
            line={"color": SLOPE_COLORS[label], "width": 3},
            showlegend=False,
            hoverinfo="skip",
        )
    )
    i = j

# Landmark circle markers
fig.add_trace(
    go.Scatter(
        x=landmarks["x"],
        y=landmarks["y"],
        mode="markers",
        marker={"size": 12, "color": IMPRINT_PALETTE[2], "line": {"color": PAGE_BG, "width": 2}, "symbol": "circle"},
        showlegend=False,
        hovertemplate=f"%{{text}}<br>{DISTANCE}: %{{x:.1f}}<br>{ELEVATION}: %{{y:.0f}}<extra></extra>",
        text=landmarks["name"],
    )
)

# Annotations and vertical reference lines: a label sits below its point when the
# point is the lowest of the profile within 8 km, otherwise above
annotations = []
last_idx = len(landmarks) - 1
for idx, lm in landmarks.iterrows():
    fig.add_shape(
        type="line", x0=lm["x"], x1=lm["x"], y0=0, y1=lm["y"], line={"color": ref_line_color, "width": 1, "dash": "dot"}
    )
    near = np.abs(x - lm["x"]) <= span / 15
    near[np.nanargmin(np.abs(x - lm["x"]))] = True
    below = 0 < idx < last_idx and lm["y"] <= np.nanmin(y[near]) + 0.005 * y_range[1]
    sign = -1 if below else 1
    annotations.append(
        {
            "x": lm["x"],
            "y": lm["y"] + sign * 50,
            "text": f"<b>{lm['name']}</b><br>{lm['y']:,.0f} m",
            "showarrow": True,
            "arrowhead": 0,
            "arrowwidth": 1,
            "arrowcolor": arrow_color,
            "ax": 0,
            "ay": -sign * 40,
            "font": {"size": 11, "color": INK},
            "align": "center",
            "xanchor": "left" if idx == 0 else "right" if idx == last_idx else "center",
            "yanchor": "top" if below else "bottom",
        }
    )

# Vertical exaggeration note
annotations.append(
    {
        "x": 1.0,
        "y": 0.0,
        "xref": "paper",
        "yref": "paper",
        "text": f"Vertical exaggeration: ~{vert_exag_display}x",
        "showarrow": False,
        "font": {"size": 10, "color": INK_MUTED},
        "xanchor": "right",
        "yanchor": "bottom",
    }
)

# Slope legend
annotations.append(
    {
        "x": 0.0,
        "y": 0.0,
        "xref": "paper",
        "yref": "paper",
        "text": "  ".join(f'<span style="color:{SLOPE_COLORS[k]}">█</span> {v}' for k, v in SLOPE_LEGEND.items()),
        "showarrow": False,
        "font": {"size": 10, "color": INK_SOFT},
        "xanchor": "left",
        "yanchor": "bottom",
    }
)

# Title font size scaled to title length (floor: 11px per plotly guide)
title = "Bernese Oberland Traverse · area-elevation-profile · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(title)))

# Style
fig.update_layout(
    autosize=False,
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": DISTANCE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": x_range,
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "mirror": False,
        "linecolor": INK_SOFT,
        "ticks": "",
    },
    yaxis={
        "title": {"text": ELEVATION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": y_range,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": True,
        "mirror": False,
        "linecolor": INK_SOFT,
        "ticks": "",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    annotations=annotations,
    margin=MARGIN,
    template="plotly_white",
)

# Save (3200 × 1800 landscape canvas)
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
