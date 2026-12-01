""" anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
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
# Landmark type -> Imprint semantic color (water=cyan, peak=blue, earth=ochre, vegetation=lime, built=muted)
LM_TYPES = ["summit", "lake", "pass", "plateau", "town"]
LM_COLORS = [IMPRINT_PALETTE[2], IMPRINT_PALETTE[5], IMPRINT_PALETTE[3], IMPRINT_PALETTE[7], INK_MUTED]
LM_SHAPES = ["triangle-up", "diamond", "cross", "square", "circle"]
# Approximate size in px of the plotting area inside the fitted 800 x 450 chart, for the exaggeration note
VIEW_W_PX, VIEW_H_PX = 723, 355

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
# Alpine hiking trail of ~120 km; landmark rows carry a name and a type, all other rows leave them empty.
np.random.seed(42)
num_points = 480
distance = np.linspace(0, 120, num_points)

elevation = 900 + np.zeros(num_points)
elevation += 1000 * np.sin(distance * np.pi / 60) ** 2
elevation += 500 * np.sin(distance * np.pi / 30 + 1.2) ** 2
elevation += 250 * np.sin(distance * np.pi / 15 + 0.5)
elevation += np.cumsum(np.random.randn(num_points) * 3)
elevation += np.random.randn(num_points) * 15
elevation = np.convolve(elevation, np.ones(5) / 5, mode="same")
elevation = np.clip(elevation, 600, 2800)

names, kinds = [None] * num_points, [None] * num_points
for name, km, kind in [
    ("Grindelwald", 0.0, "town"),
    ("Bachsee Lake", 18.0, "lake"),
    ("Faulhorn Summit", 35.0, "summit"),
    ("Schynige Platte", 55.0, "plateau"),
    ("Kleine Scheidegg", 75.0, "pass"),
    ("Männlichen Summit", 95.0, "summit"),
    ("Wengen", 120.0, "town"),
]:
    row = int(np.abs(distance - km).argmin())
    names[row], kinds[row] = name, kind

df = pd.DataFrame(
    {
        DISTANCE: distance,
        ELEVATION: elevation,
        START_NAME: "Grindelwald",
        END_NAME: "Wengen",
        LANDMARK: names,
        LANDMARK_TYPE: kinds,
    }
)

# Plot: reads only df and the constants above
landmarks = df.dropna(subset=[LANDMARK]).copy()
is_start = landmarks[DISTANCE] == landmarks[DISTANCE].min()
is_end = landmarks[DISTANCE] == landmarks[DISTANCE].max()
suffix = np.where(is_start, " (Start)", np.where(is_end, " (End)", ""))
landmarks["label"] = landmarks[LANDMARK] + suffix + "\n" + landmarks[ELEVATION].round().astype(int).astype(str) + " m"

x_min, x_max = df[DISTANCE].min(), df[DISTANCE].max()
y_min = np.floor(df[ELEVATION].min() / 100) * 100
y_max = df[ELEVATION].max() * 1.05
exaggeration = (VIEW_H_PX / (y_max - y_min)) / (VIEW_W_PX / ((x_max - x_min) * 1000))

# Terrain silhouette: green at the valley floor fading to blue at the peaks
area = (
    alt.Chart(df)
    .mark_area(
        clip=True,
        line={"color": IMPRINT_PALETTE[0], "strokeWidth": 2.5},
        color=alt.Gradient(
            gradient="linear",
            stops=[
                alt.GradientStop(color="rgba(0,158,115,0.05)", offset=0),
                alt.GradientStop(color="rgba(0,158,115,0.28)", offset=0.35),
                alt.GradientStop(color="rgba(68,103,163,0.65)", offset=1),
            ],
            x1=1,
            x2=1,
            y1=1,
            y2=0,
        ),
    )
    .encode(
        x=alt.X(D, type="quantitative", title=DISTANCE, scale=alt.Scale(domain=[x_min, x_max])),
        y=alt.Y(E, type="quantitative", title=ELEVATION, scale=alt.Scale(domain=[y_min, y_max])),
        tooltip=[
            alt.Tooltip(D, type="quantitative", title=DISTANCE, format=".1f"),
            alt.Tooltip(E, type="quantitative", title=ELEVATION, format=".0f"),
        ],
    )
)

# Dashed vertical rules at each landmark
landmark_rules = (
    alt.Chart(landmarks)
    .mark_rule(strokeWidth=1, strokeDash=[5, 4], opacity=0.35, color=INK_MUTED)
    .encode(x=alt.X(D, type="quantitative"))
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

# Labels in four groups (start / end / low / high) so neighbours do not collide
lm_start = landmarks[landmarks[DISTANCE] == x_min]
lm_end = landmarks[landmarks[DISTANCE] == x_max]
lm_mid = landmarks[(landmarks[DISTANCE] > x_min) & (landmarks[DISTANCE] < x_max)]
split = (y_min + y_max) / 2
lm_mid_low = lm_mid[lm_mid[ELEVATION] < split]
lm_mid_high = lm_mid[lm_mid[ELEVATION] >= split]

text_style = {"fontSize": 12, "fontWeight": "bold", "lineBreak": "\n", "lineHeight": 16, "color": INK}
text_enc = {"x": alt.X(D, type="quantitative"), "y": alt.Y(E, type="quantitative"), "text": "label:N"}

label_start = alt.Chart(lm_start).mark_text(align="left", dx=8, dy=-55, **text_style).encode(**text_enc)
label_end = alt.Chart(lm_end).mark_text(align="right", dx=-10, dy=-55, **text_style).encode(**text_enc)
label_mid_low = alt.Chart(lm_mid_low).mark_text(align="center", dy=-68, **text_style).encode(**text_enc)
label_mid_high = alt.Chart(lm_mid_high).mark_text(align="center", dy=-35, **text_style).encode(**text_enc)

# Style
title = "Bernese Oberland Trail · area-elevation-profile · python · altair · anyplot.ai"
title_fontsize = round(16 * 67 / len(title)) if len(title) > 67 else 16
subtitle = f"{x_max - x_min:.0f} km hiking transect from {df[START_NAME].iloc[0]} to {df[END_NAME].iloc[0]}  ·  Vertical exaggeration ~{exaggeration:.0f}×"

chart = (
    alt.layer(area, landmark_rules, landmark_points, label_start, label_mid_low, label_mid_high, label_end)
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
