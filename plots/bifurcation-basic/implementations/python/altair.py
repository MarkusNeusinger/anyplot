""" anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: altair 6.3.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic mapping: stable -> green, period-doubling -> amber (caution anchor), chaos -> red
STABLE_COLOR = IMPRINT_PALETTE[0]
PERIOD_COLOR = "#DDCC77"
CHAOS_COLOR = IMPRINT_PALETTE[4]

# Constants: period-doubling points of the logistic map and the y position of their labels
PERIOD_POINTS = [(2, 3.0, 0.02), (4, 3.449, 0.02), (8, 3.544, 0.02)]
CHAOS_ONSET = (3.5699, 0.02)  # accumulation point where the cascade runs into chaos

# Columns: set these to your table's column names
PARAMETER = "Growth rate (r)"  # role: parameter
STATE = "Steady-state population (x)"  # role: state

# Data: replace this block with your own table, for example df = pd.read_csv("orbits.csv")
# Logistic map x(n+1) = r * x(n) * (1 - x(n)): discard 200 transients, keep the next 100 states per r
r_grid = np.linspace(2.5, 4.0, 2000)
x = np.full_like(r_grid, 0.5)
for _ in range(200):
    x = r_grid * x * (1.0 - x)
states = []
for _ in range(100):
    x = r_grid * x * (1.0 - x)
    states.append(x)
df = pd.DataFrame({PARAMETER: np.tile(r_grid, 100), STATE: np.concatenate(states)})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
P, S = PARAMETER.translate(ESCAPE), STATE.translate(ESCAPE)
REGIME = "Regime"
r_min, r_max = float(df[PARAMETER].min()), float(df[PARAMETER].max())
first_split, last_split = PERIOD_POINTS[0][1], CHAOS_ONSET[0]
df[REGIME] = np.select(
    [df[PARAMETER] < first_split, df[PARAMETER] < last_split], ["Stable", "Period-doubling"], default="Chaotic"
)

# Labels at the bifurcation points
bifurcation_points = pd.DataFrame(
    {
        PARAMETER: [r for _, r, _ in PERIOD_POINTS] + [CHAOS_ONSET[0]],
        "label": [f"Period {n} (r≈{r:g})" for n, r, _ in PERIOD_POINTS] + ["Chaos onset"],
        "y": [y for _, _, y in PERIOD_POINTS] + [CHAOS_ONSET[1]],
    }
)

# Selection for interactive crosshair on nearest point
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[PARAMETER], empty=False)

region_color = alt.Scale(
    domain=["Stable", "Period-doubling", "Chaotic"], range=[STABLE_COLOR, PERIOD_COLOR, CHAOS_COLOR]
)

# Base scatter layer — density-adapted size and opacity for 200K points
points = (
    alt.Chart(df)
    .mark_circle(size=1.5, opacity=0.18)
    .encode(
        x=alt.X(
            P,
            type="quantitative",
            title=PARAMETER,
            scale=alt.Scale(domain=[r_min, r_max], nice=False),
            axis=alt.Axis(tickCount=7, titleColor=INK, labelColor=INK_SOFT, domain=False),
        ),
        y=alt.Y(
            S,
            type="quantitative",
            title=STATE,
            scale=alt.Scale(domain=[0, 1.0], nice=False),
            axis=alt.Axis(tickCount=6, titleColor=INK, labelColor=INK_SOFT, domain=False),
        ),
        color=alt.Color(
            REGIME,
            type="nominal",
            scale=region_color,
            legend=alt.Legend(
                title="Regime",
                titleFontSize=10,
                labelFontSize=10,
                orient="none",
                legendX=75,
                legendY=45,
                symbolOpacity=1,
                symbolSize=120,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                padding=8,
                cornerRadius=4,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        tooltip=[
            alt.Tooltip(P, type="quantitative", title=PARAMETER, format=".4f"),
            alt.Tooltip(S, type="quantitative", title=STATE, format=".4f"),
            alt.Tooltip(REGIME, type="nominal"),
        ],
    )
)

# Transparent layer for nearest-point selection (voronoi-like hover)
voronoi = (
    alt.Chart(df.sample(n=5000, random_state=42))
    .mark_point(size=1, opacity=0)
    .encode(x=alt.X(P, type="quantitative"), y=alt.Y(S, type="quantitative"))
    .add_params(nearest)
)

# Vertical crosshair following pointer
crosshair = (
    alt.Chart(df.sample(n=5000, random_state=42))
    .mark_rule(color=INK_SOFT, strokeWidth=1.5, opacity=0.5)
    .encode(x=alt.X(P, type="quantitative"))
    .transform_filter(nearest)
)

# Dashed vertical rules at bifurcation points
rules = (
    alt.Chart(bifurcation_points)
    .mark_rule(strokeDash=[5, 4], strokeWidth=1.2, opacity=0.30, color=INK_MUTED)
    .encode(x=alt.X(P, type="quantitative"))
)

# Rotated text labels at bifurcation points — fontSize=12 for clear readability at full res
labels = (
    alt.Chart(bifurcation_points)
    .mark_text(fontSize=12, fontWeight="bold", color=INK_SOFT, angle=270, align="left", dx=0, dy=-8)
    .encode(x=alt.X(P, type="quantitative"), y=alt.Y("y:Q"), text=alt.Text("label:N"))
    .transform_filter(alt.datum.label != "Chaos onset")
)
# The chaos-onset label sits right of its rule so it clears the neighbouring Period 8 label
onset_label = (
    alt.Chart(bifurcation_points)
    .mark_text(fontSize=12, fontWeight="bold", color=INK_SOFT, angle=270, align="left", dx=0, dy=14)
    .encode(x=alt.X(P, type="quantitative"), y=alt.Y("y:Q"), text=alt.Text("label:N"))
    .transform_filter(alt.datum.label == "Chaos onset")
)

# Compose layers with theme-adaptive chrome
chart = (
    (points + voronoi + crosshair + rules + labels + onset_label)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "bifurcation-basic · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle="Logistic map period-doubling cascade from stability to chaos",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titlePadding=10,
        grid=True,
        gridOpacity=0.15,
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

# Save PNG, then centre on the exact canvas if vl-convert is off by a few pixels
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save interactive HTML
chart.save(f"plot-{THEME}.html")
