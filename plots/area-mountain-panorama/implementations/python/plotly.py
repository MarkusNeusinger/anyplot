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
ROCK = "#024582"  # dark Imprint ramp stop — solid silhouette fill, dark per spec
AMBER = "#DDCC77"  # semantic anchor — focal peak (Matterhorn) spotlight

# Sky fill — Imprint cyan (light) / Imprint blue (dark) for atmospheric mood per spec
SKY_FILL = "rgba(42,188,205,0.12)" if THEME == "light" else "rgba(68,103,163,0.22)"

# Constants
FOCAL_PEAK = "Matterhorn"  # the anchor summit that gets the amber spotlight
Y_FLOOR = 2500  # lower bound of the elevation axis in m, so the ridgeline sits in the upper part
LABEL_GAP = 150  # m between the highest summit and the lowest label bottom
TIER_STEP = 190  # m between two label tiers
MAX_TIERS = 14  # label tiers available to the greedy stagger
CHAR_DEG = 1.65  # approximate label width in degrees per character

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

# Rocky detail: subdivide every segment and jitter the inner points, tapering to zero at the vertices
STEPS = 14  # sub-segments per ridge segment
detailed = []
for (x0, y0, name0), (x1, y1, _) in zip(rows[:-1], rows[1:], strict=True):
    detailed.append((x0, y0, name0))
    for k in range(1, STEPS):
        frac_k = k / STEPS
        taper = np.sin(np.pi * frac_k)
        detailed.append((x0 + (x1 - x0) * frac_k, y0 + (y1 - y0) * frac_k + np.random.normal(0, 38) * taper, None))
detailed.append(rows[-1])
rows = detailed
df = pd.DataFrame(rows, columns=[ANGLE, ELEVATION, PEAK])

# Plot: reads only df and the constants above
peaks = df[df[PEAK].notna()].reset_index(drop=True)
top_summit = df[ELEVATION].max()
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()

# Greedy label stagger (a label spans two tiers): lowest tier whose label box and leader stay clear of every placed label and leader
half_w = [max(9.5, CHAR_DEG * len(n) * (1.25 if n == FOCAL_PEAK else 1.0)) / 2 for n in peaks[PEAK]]
px = peaks[ANGLE].tolist()
tiers = {}
for i in sorted(range(len(peaks)), key=lambda k: -half_w[k]):  # widest labels claim their tier first
    for t in range(MAX_TIERS):
        clear = True
        for j, tj in tiers.items():
            dx = abs(px[i] - px[j])
            if abs(tj - t) <= 1 and dx < half_w[i] + half_w[j] + 1.0:
                clear = False
            if tj > t and dx < half_w[i] + 1.0:
                clear = False
            if t > tj and dx < half_w[j] + 1.0:
                clear = False
        if clear:
            break
    tiers[i] = t
label_y = [top_summit + LABEL_GAP + TIER_STEP * tiers[i] for i in range(len(peaks))]
y_top = max(label_y) + 380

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

# Mountain silhouette (first categorical series — Imprint brand green)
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

# Subtitle annotation
annotations.append(
    {
        "x": 0.5,
        "y": 1.01,
        "xref": "paper",
        "yref": "paper",
        "text": f"<span style='color:{INK_SOFT}'>Wallis panorama — {len(peaks)} peaks of the Pennine Alps</span>",
        "showarrow": False,
        "font": {"size": 15},
        "xanchor": "center",
        "yanchor": "bottom",
    }
)

fig.update_layout(
    autosize=False,
    title={
        "text": "area-mountain-panorama · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.98,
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
    margin={"l": 100, "r": 60, "t": 62, "b": 50},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
