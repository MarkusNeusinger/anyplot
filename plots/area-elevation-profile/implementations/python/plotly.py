"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SAMPLE_STEP_KM = 0.25  # spacing of the height samples
GENTLE_BELOW = 100  # m/km (10 %)
STEEP_FROM = 300  # m/km (30 %)
CANVAS_W, CANVAS_H = 800, 450  # plotly layout units; the PNG is scaled x4
MARGIN = {"l": 80, "r": 40, "t": 80, "b": 70}

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
LANDMARK = "Landmark"  # role: landmark_name
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Ground heights from swisstopo along a line across Lake Lucerne, one value every 0.25 km from km 0
heights = [
    "2128 2058 1953 1918 1875 1792 1779 1797 1693 1650 1442 1301 1067 920 835 795 757 693 632 558 524 474 435 434",
    "434 434 434 434 434 434 434 434 434 434 434 434 434 464 486 594 694 767 845 844 826 918 946 993 1041 1106 749",
    "465 434 434 434 434 434 434 434 434 434 434 434 434 434 434 434 434 449 541 686 873 947 1008 1222 1384 1423",
    "1454 1557 1600 1503 1505 1585 1662 1762 1791 1624 1532 1452 1333 1157 1000 834 719 595 537 494 499 461 484",
    "456 470 484 493 504 510 510 511 509 494 471 464 464 458 453 452 448 447 447 447 447 447 447 447 447 447 447",
    "447 449 457 461 474 492 515 540 571 603 636 653 719 775 840 888 948 1018 1096 1208 1553 1818",
]
elevation = np.array(" ".join(heights).split(), dtype=float)
distance = np.arange(len(elevation)) * SAMPLE_STEP_KM
landmark_at = {  # km: (name, height in m); a landmark between two samples is an extra row at its own km
    0: ("Pilatus", 2128),
    12.31: ("Bürgenstock", 1126),
    15.25: ("Lake Lucerne", 434),
    21.43: ("Rigi Kulm", 1797),
    26.46: ("Goldau", 508),
    30.66: ("Lake Lauerz", 447),
    37.32: ("Grosser Mythen", 1896),
}
extra = [km for km in landmark_at if km not in distance]
distance = np.concatenate([distance, extra])
elevation = np.concatenate([elevation, [landmark_at[km][1] for km in extra]])
order = np.argsort(distance)
distance, elevation = distance[order], elevation[order]
df = pd.DataFrame(
    {
        DISTANCE: distance,
        ELEVATION: elevation,
        LANDMARK: [landmark_at[d][0] if d in landmark_at else None for d in distance],
        START_NAME: landmark_at[0][0],
        END_NAME: landmark_at[max(landmark_at)][0],
    }
)

# Plot
x = df[DISTANCE].to_numpy()
y = df[ELEVATION].to_numpy()
landmarks = df[df[LANDMARK].notna()]

# Slope class of each stretch between two neighbouring rows, from its own steepness
abs_slope = np.abs(np.diff(y) / np.diff(x))
slope_labels = np.where(abs_slope < GENTLE_BELOW, "gentle", np.where(abs_slope < STEEP_FROM, "moderate", "steep"))

# Slope palette — ordered levels: green pole, imprint_div marks grey midpoint, red pole
slope_palette = {
    "gentle": IMPRINT_PALETTE[0],  # #009E73 brand green
    "moderate": "#6B6A63" if THEME == "light" else "#686762",  # imprint_div marks midpoint
    "steep": IMPRINT_PALETTE[4],  # #AE3030 matte red
}

# Axis ranges from the data
x_pad = (np.nanmax(x) - np.nanmin(x)) * 0.02
x_range = [np.nanmin(x) - x_pad, np.nanmax(x) + 2 * x_pad]
y_range = [0, np.nanmax(y) * 1.19]

# Vertical exaggeration: horizontal metres per pixel over vertical metres per pixel of the inner plot area
plot_w_px = CANVAS_W - MARGIN["l"] - MARGIN["r"]
plot_h_px = CANVAS_H - MARGIN["t"] - MARGIN["b"]
vert_exag = round(((x_range[1] - x_range[0]) * 1000 / plot_w_px) / ((y_range[1] - y_range[0]) / plot_h_px))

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
        hovertemplate="Distance: %{x:.1f} km<br>Elevation: %{y:.0f} m<extra></extra>",
    )
)

# Slope-colored line overlay — group consecutive same-category segments
i = 0
while i < len(x) - 1:
    label = slope_labels[i]
    j = i + 1
    while j < len(slope_labels) and slope_labels[j] == label:
        j += 1
    fig.add_trace(
        go.Scatter(
            x=x[i : j + 1],
            y=y[i : j + 1],
            mode="lines",
            line={"color": slope_palette[label], "width": 3},
            showlegend=False,
            hoverinfo="skip",
        )
    )
    i = j

# Landmark circle markers
fig.add_trace(
    go.Scatter(
        x=landmarks[DISTANCE],
        y=landmarks[ELEVATION],
        mode="markers",
        marker={"size": 12, "color": IMPRINT_PALETTE[2], "line": {"color": PAGE_BG, "width": 2}, "symbol": "circle"},
        showlegend=False,
        hovertemplate="%{text}<br>Distance: %{x:.1f} km<br>Elevation: %{y:.0f} m<extra></extra>",
        text=landmarks[LANDMARK],
    )
)

# Annotations and vertical reference lines
annotations = []
last = len(landmarks) - 1
for idx, (_, lm) in enumerate(landmarks.iterrows()):
    name = lm[START_NAME] if idx == 0 else lm[END_NAME] if idx == last else lm[LANDMARK]
    fig.add_shape(
        type="line",
        x0=lm[DISTANCE],
        x1=lm[DISTANCE],
        y0=0,
        y1=lm[ELEVATION],
        line={"color": ref_line_color, "width": 1, "dash": "dot"},
    )
    annotations.append(
        {
            "x": lm[DISTANCE],
            "y": lm[ELEVATION] + 50,
            "text": f"<b>{name}</b><br>{lm[ELEVATION]:,.0f} m",
            "showarrow": True,
            "arrowhead": 0,
            "arrowwidth": 1,
            "arrowcolor": arrow_color,
            "ax": 0,
            "ay": -40,
            "font": {"size": 11, "color": INK},
            "align": "center",
            "xanchor": "left" if idx == 0 else "right" if idx == last else "center",
            "yanchor": "bottom",
        }
    )

# Slope key and vertical-exaggeration note, at the top of the widest gap between two landmark lines
gaps = landmarks[DISTANCE].diff().to_numpy()
if np.isnan(gaps).all():
    key_x = np.nanmean(x)
else:
    widest = int(np.nanargmax(gaps))
    key_x = landmarks[DISTANCE].iloc[widest - 1 : widest + 1].mean()
key_limits = {"gentle": f"under {GENTLE_BELOW / 10:g}%", "steep": f"over {STEEP_FROM / 10:g}%"}
key_limits["moderate"] = f"{GENTLE_BELOW / 10:g}–{STEEP_FROM / 10:g}%"
key_lines = [
    f'<span style="color:{slope_palette[name]}">█</span> {name.capitalize()} ({key_limits[name]})'
    for name in ("gentle", "moderate", "steep")
]
annotations.append(
    {
        "x": key_x,
        "y": 0.98,
        "xref": "x",
        "yref": "paper",
        "text": "<br>".join(key_lines) + f"<br>Vertical exaggeration: ~{vert_exag}x",
        "showarrow": False,
        "font": {"size": 10, "color": INK_SOFT},
        "align": "left",
        "xanchor": "center",
        "yanchor": "top",
    }
)
annotations.append(
    {
        "x": 1,
        "y": 0,
        "yshift": -50,
        "xref": "paper",
        "yref": "paper",
        "text": "Heights: ©swisstopo",
        "showarrow": False,
        "font": {"size": 10, "color": INK_SOFT},
        "xanchor": "right",
        "yanchor": "top",
    }
)

# Title font size scaled to title length (floor: 11px per plotly guide)
title = "Lake Lucerne Transect · area-elevation-profile · python · plotly · anyplot.ai"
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
fig.write_image(f"plot-{THEME}.png", width=CANVAS_W, height=CANVAS_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
