"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — ridgeline edge
AMBER = "#DDCC77"  # semantic anchor — focal peak (Matterhorn) spotlight

# Sky fill — Imprint cyan (light) / Imprint blue (dark) for atmospheric mood per spec
SKY_FILL = "rgba(42,188,205,0.14)" if THEME == "light" else "rgba(42,188,205,0.20)"
ROCK = "#024582"  # dark solid silhouette fill — Imprint ramp stop, same in both themes

# Constants
FOCAL_PEAK = "Matterhorn"  # the anchor summit that gets the amber spotlight
Y_FLOOR = 2500  # lower bound of the elevation axis in m, so the ridgeline sits in the upper part
Y_HEADROOM = 1400  # m above the highest summit kept free for the label tiers
LABEL_GAP = 150  # m between the highest summit and the lowest label bottom
TIER_STEP = 170  # m between two label tiers
TIER_ORDER = [0, 3, 5, 1, 4, 2]  # interleave low/high tiers so neighbouring labels never collide

# Columns: set these to your table's column names
ANGLE = "Viewing angle (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: name

# Data: replace this block with your own table, for example df = pd.read_csv("skyline.csv")
# One row per ridgeline vertex; summit rows carry the peak name, the other rows are flanks and saddles.
summits = [
    ("Weisshorn", 8, 4506),
    ("Zinalrothorn", 20, 4221),
    ("Ober Gabelhorn", 31, 4063),
    ("Dent Blanche", 42, 4358),
    ("Matterhorn", 58, 4478),
    ("Breithorn", 72, 4164),
    ("Pollux", 81, 4092),
    ("Castor", 89, 4223),
    ("Liskamm", 97, 4527),
    ("Dufourspitze", 109, 4634),
    ("Strahlhorn", 121, 4190),
    ("Rimpfischhorn", 132, 4199),
    ("Allalinhorn", 142, 4027),
    ("Alphubel", 152, 4206),
    ("Täschhorn", 162, 4491),
    ("Dom", 174, 4545),
]
# Piecewise-linear ridgeline: summits joined by straight, asymmetric flanks and V-shaped saddles
np.random.seed(42)
rows = [(-3.0, 3250.0, None)]
for i, (name, ang, el) in enumerate(summits):
    if i > 0:
        prev_x, prev_y = rows[-1][0], rows[-1][1]
        frac = np.random.uniform(0.65, 0.85)
        rows.append((prev_x + (ang - prev_x) * frac, prev_y + (el - prev_y) * np.random.uniform(0.15, 0.40), None))
    rows.append((float(ang), float(el), name))
    if i < len(summits) - 1:
        next_ang, next_el = summits[i + 1][1], summits[i + 1][2]
        col_ang = (ang + next_ang) / 2 + np.random.uniform(-1.5, 1.5)
        col_el = min(el, next_el) - np.random.uniform(420, 820)
        rows.append((float(col_ang), float(col_el), None))
rows.append((184.0, 3350.0, None))
# Midpoint displacement: four passes of shrinking jitter add small notches; summits are never moved
for amp in (110, 60, 30, 14):
    refined = []
    for a, b in zip(rows[:-1], rows[1:], strict=True):
        refined.append(a)
        mid_y = (a[1] + b[1]) / 2 + np.random.uniform(-amp, amp)
        mid_y = min(mid_y, max(a[1], b[1]) - 8)
        refined.append(((a[0] + b[0]) / 2 + np.random.uniform(-0.15, 0.15) * amp / 110, mid_y, None))
    refined.append(rows[-1])
    rows = refined
df = pd.DataFrame(rows, columns=[ANGLE, ELEVATION, PEAK])

# Plot: reads only df and the constants above
peaks = df[df[PEAK].notna()].reset_index(drop=True)
top_summit = df[ELEVATION].max()
y_top = top_summit + Y_HEADROOM
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
label_y = [top_summit + LABEL_GAP + TIER_STEP * TIER_ORDER[i % len(TIER_ORDER)] for i in range(len(peaks))]

# Silhouette polygon down to the axis floor, sky polygon up to the axis top
poly_x = np.concatenate([[x_min], df[ANGLE], [x_max]])
poly_y = np.concatenate([[Y_FLOOR], df[ELEVATION], [Y_FLOOR]])
sky_y = np.concatenate([[y_top], df[ELEVATION], [y_top]])

fig = go.Figure()

# Sky fill behind the silhouette — Imprint palette atmospheric tint
fig.add_trace(
    go.Scatter(
        x=poly_x,
        y=sky_y,
        mode="lines",
        line={"color": "rgba(0,0,0,0)", "width": 0},
        fill="toself",
        fillcolor=SKY_FILL,
        hoverinfo="skip",
        showlegend=False,
    )
)

# Mountain silhouette: dark solid rock with an Imprint brand-green ridgeline edge
fig.add_trace(
    go.Scatter(
        x=poly_x,
        y=poly_y,
        mode="lines",
        line={"color": BRAND, "width": 2},
        fill="toself",
        fillcolor=ROCK,
        hoverinfo="skip",
        showlegend=False,
    )
)

# Leader lines + peak markers + labels
annotations = []
for i, row in peaks.iterrows():
    name, ang, el = row[PEAK], row[ANGLE], row[ELEVATION]
    is_focal = name == FOCAL_PEAK

    fig.add_trace(
        go.Scatter(
            x=[ang, ang],
            y=[el + 25, label_y[i] - 15],
            mode="lines",
            line={"color": INK_SOFT, "width": 1},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[ang],
            y=[el],
            mode="markers",
            marker={"size": 12 if is_focal else 6, "color": AMBER if is_focal else INK_SOFT, "line": {"width": 0}},
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Label: name on top, elevation in meters below
    annotations.append(
        {
            "x": ang,
            "y": label_y[i],
            "text": (
                f"<span style='font-size:{12 if is_focal else 10}px;font-weight:{700 if is_focal else 600};"
                f"color:{INK}'>{name}</span><br>"
                f"<span style='font-size:9px;color:{INK_MUTED}'>{el:,.0f} m</span>"
            ),
            "showarrow": False,
            "align": "center",
            "xanchor": "center",
            "yanchor": "bottom",
        }
    )

fig.update_layout(
    autosize=False,
    title={
        "text": (
            "area-mountain-panorama · python · plotly · anyplot.ai<br>"
            f"<span style='font-size:14px;color:{INK_SOFT}'>Wallis panorama — {len(peaks)} peaks of the Pennine Alps</span>"
        ),
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.95,
        "yanchor": "top",
    },
    annotations=annotations,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "range": [x_min, x_max],
        "showgrid": False,
        "showticklabels": False,
        "ticks": "",
        "zeroline": False,
        "showline": False,
        "fixedrange": True,
    },
    yaxis={
        "title": {"text": ELEVATION, "font": {"size": 16, "color": INK}},
        "tickfont": {"size": 14, "color": INK_SOFT},
        "tickvals": np.arange(Y_FLOOR, y_top - 500, 500),
        "ticksuffix": "  ",
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "showgrid": True,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "range": [Y_FLOOR, y_top],
    },
    margin={"l": 100, "r": 60, "t": 85, "b": 50},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
