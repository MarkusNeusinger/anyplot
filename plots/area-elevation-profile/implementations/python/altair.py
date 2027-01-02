"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Remove script directory from sys.path to avoid shadowing the altair library
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)

import altair as alt
import numpy as np
import pandas as pd


# Theme-adaptive tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Landmark type -> Imprint semantic color (peak=blue, glacier=cyan, built=muted)
LM_TYPES = ["summit", "glacier", "town"]
LM_COLORS = [IMPRINT_PALETTE[2], IMPRINT_PALETTE[5], INK_MUTED]
LM_SHAPES = ["triangle-up", "diamond", "circle"]
# Approximate size in px of the plotting area inside the fitted 800 x 450 chart, for the exaggeration note
VIEW_W_PX, VIEW_H_PX = 723, 355
# Label metrics in px: average bold glyph width at 12 px, line height, clear gap to the terrain
CHAR_PX, LINE_PX, GAP_PX = 7.5, 16, 6

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name
LANDMARK_TYPE = "Landmark type"  # role: extra

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
D, E, L, T = (c.translate(ESCAPE) for c in (DISTANCE, ELEVATION, LANDMARK, LANDMARK_TYPE))

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Ground heights (m) from swisstopo on a line from Schilthorn to Fiesch, one value every 0.2 km from km 0;
# landmark rows sit at their own km and carry a name and a type, all other rows leave them empty.
heights = " ".join(
    [
        "2967 2881 2755 2720 2573 2464 2366 2355 2315 2286 2306 2282 2221 2082 2001 1981 1956 1924 1872 1785 1725 1679 1643 1617 1204 893",
        "859 862 982 1191 1378 1818 1966 2190 2298 2334 2423 2383 2416 2536 2714 3055 3180 3278 3410 3560 3688 3562 3579 3749 3906 4024",
        "4126 3835 3714 3753 3522 3453 3416 3377 3355 3299 3222 3196 3146 3103 3051 3032 3017 3001 2952 2945 2893 2844 2797 2777 2774 2767",
        "2749 2722 2704 2695 2685 2676 2671 2665 2658 2653 2646 2637 2632 2623 2612 2604 2594 2579 2555 2537 2527 2513 2494 2477 2464 2450",
        "2437 2426 2421 2408 2395 2382 2369 2365 2360 2355 2345 2333 2317 2300 2289 2280 2277 2270 2251 2239 2218 2198 2298 2384 2506 2613",
        "2700 2828 2862 2709 2654 2569 2485 2408 2330 2309 2225 2135 2034 1995 1940 1873 1779 1661 1551 1413 1315 1218 1119 1064 1047",
    ]
).split()
profile = pd.DataFrame({DISTANCE: np.arange(len(heights)) * 0.2, ELEVATION: np.array(heights, dtype=float)})
places = pd.DataFrame(
    [
        ("Schilthorn", 0.0, 2967, "summit"),
        ("Mürren", 4.37, 1649, "town"),
        ("Jungfrau", 10.36, 4158, "summit"),
        ("Konkordiaplatz", 17.05, 2662, "glacier"),
        ("Eggishorn", 26.32, 2927, "summit"),
        ("Fiesch", 30.81, 1048, "town"),
    ],
    columns=[LANDMARK, DISTANCE, ELEVATION, LANDMARK_TYPE],
)
for frame in (profile, places):
    frame[START_NAME], frame[END_NAME] = places[LANDMARK].iloc[0], places[LANDMARK].iloc[-1]
df = pd.concat([profile, places]).sort_values(DISTANCE, kind="stable", ignore_index=True)

# Plot: reads only df and the constants above
landmarks = df.dropna(subset=[LANDMARK]).copy()
x_min, x_max = df[DISTANCE].min(), df[DISTANCE].max()
is_start = landmarks[DISTANCE] == x_min
is_end = landmarks[DISTANCE] == x_max
tag = np.where(is_start, "\n(Start)", np.where(is_end, "\n(End)", ""))
landmarks["label"] = landmarks[LANDMARK] + tag + "\n" + landmarks[ELEVATION].round().astype(int).astype(str) + " m"

# Each label stands above the highest terrain under its own width
y_min = np.floor(df[ELEVATION].min() / 100) * 100
px_per_km = VIEW_W_PX / (x_max - x_min)
lines = landmarks["label"].str.split("\n")
width_km = (lines.map(lambda s: max(map(len, s))) * CHAR_PX + 2 * GAP_PX) / px_per_km
left = landmarks[DISTANCE] - np.where(is_start, 0, np.where(is_end, width_km, width_km / 2))
peak = [
    max(
        df.loc[df[DISTANCE].between(lo, lo + w), ELEVATION].max(), *np.interp([lo, lo + w], df[DISTANCE], df[ELEVATION])
    )
    for lo, w in zip(left, width_km, strict=True)
]
m_per_px = (df[ELEVATION].max() * 1.25 - y_min) / VIEW_H_PX
landmarks["label_y"] = np.array(peak) + GAP_PX * m_per_px
text_px = lines.map(len) * LINE_PX
y_range = ((landmarks["label_y"] - y_min) / (1 - text_px / VIEW_H_PX)).max()
y_max = y_min + y_range * 1.02
exaggeration = (VIEW_H_PX / (y_max - y_min)) / (VIEW_W_PX / ((x_max - x_min) * 1000))

landmarks["text_y"] = landmarks["label_y"] + text_px * (y_max - y_min) / VIEW_H_PX

# Terrain silhouette: plain Imprint green at low opacity under the profile line
area = (
    alt.Chart(df)
    .mark_area(
        clip=True, color=IMPRINT_PALETTE[0], fillOpacity=0.25, line={"color": IMPRINT_PALETTE[0], "strokeWidth": 2.5}
    )
    .encode(
        x=alt.X(D, type="quantitative", title=DISTANCE, scale=alt.Scale(domain=[x_min, x_max], nice=False)),
        y=alt.Y(
            E, type="quantitative", title=ELEVATION, stack=None, scale=alt.Scale(domain=[y_min, y_max], nice=False)
        ),
        tooltip=[
            alt.Tooltip(D, type="quantitative", title=DISTANCE, format=".1f"),
            alt.Tooltip(E, type="quantitative", title=ELEVATION, format=".0f"),
        ],
    )
)

# Dashed vertical rules from each landmark up to just below its label
landmark_rules = (
    alt.Chart(landmarks)
    .mark_rule(strokeWidth=1, strokeDash=[5, 4], opacity=0.35, color=INK_MUTED)
    .encode(x=alt.X(D, type="quantitative"), y=alt.Y(E, type="quantitative"), y2="label_y:Q")
)

# Landmark points: color and shape by type
landmark_points = (
    alt.Chart(landmarks)
    .mark_point(size=120, filled=True, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=alt.X(D, type="quantitative"),
        y=alt.Y(E, type="quantitative"),
        shape=alt.Shape(T, type="nominal", legend=None, scale=alt.Scale(domain=LM_TYPES, range=LM_SHAPES)),
        color=alt.Color(T, type="nominal", legend=None, scale=alt.Scale(domain=LM_TYPES, range=LM_COLORS)),
    )
)

# Labels sit on their computed height; the start and end labels hang inward from their own ends
text_style = {"fontSize": 12, "fontWeight": "bold", "lineBreak": "\n", "lineHeight": LINE_PX, "color": INK}
text_style |= {"baseline": "top", "dy": -3}
text_enc = {"x": alt.X(D, type="quantitative"), "y": alt.Y("text_y", type="quantitative"), "text": "label:N"}
is_mid = ~(is_start | is_end)
label_start = alt.Chart(landmarks[is_start]).mark_text(align="left", dx=4, **text_style).encode(**text_enc)
label_end = alt.Chart(landmarks[is_end]).mark_text(align="right", dx=-4, **text_style).encode(**text_enc)
label_mid = alt.Chart(landmarks[is_mid]).mark_text(align="center", **text_style).encode(**text_enc)

# Style
title = "Bernese Alps Transect · area-elevation-profile · python · altair · anyplot.ai"
title_fontsize = round(16 * 67 / len(title)) if len(title) > 67 else 16
subtitle = (
    f"{x_max - x_min:.0f} km transect from {df[START_NAME].iloc[0]} to {df[END_NAME].iloc[0]}"
    f"  ·  Vertical exaggeration ~{exaggeration:.1f}×  ·  Heights: ©swisstopo"
)

chart = (
    alt.layer(area, landmark_rules, landmark_points, label_start, label_mid, label_end)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            fontSize=title_fontsize,
            subtitle=subtitle,
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=10,
            color=INK,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        gridOpacity=0.15,
        grid=True,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_axisX(grid=False)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.interactive().save(f"plot-{THEME}.html")
