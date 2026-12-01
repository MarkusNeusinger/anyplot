"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-16
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from contourpy import contour_generator
from PIL import Image


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — categorical, theme-independent, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
R_PRIM = np.sqrt(2) * np.sin(np.pi / 4)  # radius of the primitive circle in the Schmidt net
VIEW_LIMIT = 1.3 * R_PRIM  # half-width of the plotted domain, leaves room for labels and legend
KAMB_SIGMA = 3.0  # counting-circle size in standard deviations of a uniform fabric
CONTOUR_STEP = 2.0  # contour interval in sigma units

# Columns: set these to your table's column names
STRIKE = "Strike (°)"  # role: strike
DIP = "Dip (°)"  # role: dip
DIP_DIRECTION = "Dip direction (°)"  # role: dip_direction
FEATURE = "Feature type"  # role: feature_type

# Columns of the tables derived below the Data block (drawing geometry)
X, Y, ORDER = "x", "y", "order"
GC_ID, SEG_ID, LEVEL, TICK_ID, GRID_ID, LINE_ID = "gc_id", "seg_id", "level", "tick_id", "grid_id", "line_id"
LABEL, LABEL_X, LABEL_Y = "label", "label_x", "label_y"

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
np.random.seed(42)

bedding_strike = np.random.normal(45, 12, 25)
bedding_dip = np.random.normal(35, 8, 25)

fault_strike = np.random.normal(310, 15, 18)
fault_dip = np.random.normal(70, 10, 18)

joint_strike = np.random.normal(90, 10, 22)
joint_dip = np.random.normal(80, 7, 22)

strikes = np.concatenate([bedding_strike, fault_strike, joint_strike]) % 360
dips = np.clip(np.concatenate([bedding_dip, fault_dip, joint_dip]), 0, 90)
feature_types = ["Bedding"] * len(bedding_strike) + ["Fault"] * len(fault_strike) + ["Joint"] * len(joint_strike)

df = pd.DataFrame(
    {
        STRIKE: np.round(strikes, 1),
        DIP: np.round(dips, 1),
        DIP_DIRECTION: np.round((strikes + 90) % 360, 1),
        FEATURE: feature_types,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
meas = df.dropna(subset=[STRIKE, DIP, FEATURE]).reset_index(drop=True)
features = list(dict.fromkeys(meas[FEATURE]))
color_scale = alt.Scale(domain=features, range=IMPRINT_PALETTE)
strike_rad = np.radians(meas[STRIKE].to_numpy())
dip_rad = np.radians(meas[DIP].to_numpy())

# Equal-area (Schmidt) projection: poles to planes sit opposite the dip direction
pole_trend = (strike_rad + np.pi / 2) % (2 * np.pi)
pole_r = np.sqrt(2) * np.sin(dip_rad / 2)
poles = meas.copy()
poles[X] = pole_r * np.sin(pole_trend)
poles[Y] = pole_r * np.cos(pole_trend)

# Great circle of every measurement
gc_rows = []
for i in range(len(meas)):
    s_rad, d_rad = strike_rad[i], dip_rad[i]
    dd_rad = s_rad + np.pi / 2
    v1 = np.array([np.sin(s_rad), np.cos(s_rad), 0.0])
    v2 = np.array([np.cos(d_rad) * np.sin(dd_rad), np.cos(d_rad) * np.cos(dd_rad), -np.sin(d_rad)])
    for j, rake in enumerate(np.linspace(0, np.pi, 61)):
        line = np.cos(rake) * v1 + np.sin(rake) * v2
        if line[2] > 0:
            line = -line
        plunge = np.arcsin(-line[2])
        trend = np.arctan2(line[0], line[1])
        r = np.sqrt(2) * np.sin((np.pi / 2 - plunge) / 2)
        gc_rows.append({X: r * np.sin(trend), Y: r * np.cos(trend), FEATURE: meas[FEATURE][i], GC_ID: i, ORDER: j})
great_circle_pts = pd.DataFrame(gc_rows)

# Primitive circle
theta_circ = np.linspace(0, 2 * np.pi, 361)
circle_pts = pd.DataFrame({X: R_PRIM * np.sin(theta_circ), Y: R_PRIM * np.cos(theta_circ), ORDER: range(361)})

# Tick marks every 10 degrees around the perimeter (longer at 30-degree marks)
tick_rows = []
for deg in range(0, 360, 10):
    rad = np.radians(deg)
    tick_len = 0.06 if deg % 30 == 0 else 0.04
    tick_rows.append({X: R_PRIM * np.sin(rad), Y: R_PRIM * np.cos(rad), TICK_ID: deg, ORDER: 0})
    tick_rows.append(
        {X: (R_PRIM - tick_len) * np.sin(rad), Y: (R_PRIM - tick_len) * np.cos(rad), TICK_ID: deg, ORDER: 1}
    )
tick_pts = pd.DataFrame(tick_rows)

# Cardinal labels
lbl_r = R_PRIM + 0.09
dir_pts = pd.DataFrame({X: [0, lbl_r, 0, -lbl_r], Y: [lbl_r + 0.03, 0, -lbl_r - 0.03, 0], LABEL: ["N", "E", "S", "W"]})

# Equal-area net grid circles at 30 and 60 degree dip, plus the N-S and E-W lines
grid_rows = []
for dip_g in [30, 60]:
    r_g = np.sqrt(2) * np.sin(np.radians(dip_g) / 2)
    for j, t in enumerate(np.linspace(0, 2 * np.pi, 181)):
        grid_rows.append({X: r_g * np.sin(t), Y: r_g * np.cos(t), GRID_ID: dip_g, ORDER: j})
grid_pts = pd.DataFrame(grid_rows)
cross_pts = pd.DataFrame(
    {X: [0, 0, -R_PRIM, R_PRIM], Y: [-R_PRIM, R_PRIM, 0, 0], LINE_ID: ["NS", "NS", "EW", "EW"], ORDER: [0, 1, 0, 1]}
)

# Density field via the Kamb (1959) counting-circle statistic: a counting circle of
# fixed angular radius is sized so that, for a uniform fabric, the expected count
# within it has a standard deviation of KAMB_SIGMA; the local density is the number
# of poles inside the circle, in sigma units above that uniform expectation.
n_grid = 160
gx = np.linspace(-R_PRIM, R_PRIM, n_grid)
gxx, gyy = np.meshgrid(gx, gx)

# Lower-hemisphere unit vectors of the poles and of the grid nodes
pole_th = 2.0 * np.arcsin(np.clip(pole_r / np.sqrt(2), 0.0, 1.0))
pole_vec = np.column_stack(
    [np.sin(pole_th) * np.sin(pole_trend), np.sin(pole_th) * np.cos(pole_trend), -np.cos(pole_th)]
)
node_r = np.hypot(gxx, gyy)
node_th = 2.0 * np.arcsin(np.clip(node_r / np.sqrt(2), 0.0, 1.0))
node_tr = np.arctan2(gxx, gyy)
node_vec = np.stack([np.sin(node_th) * np.sin(node_tr), np.sin(node_th) * np.cos(node_tr), -np.cos(node_th)], axis=-1)

n_poles = len(pole_vec)
kamb_cos = 1.0 - KAMB_SIGMA**2 / (n_poles + KAMB_SIGMA**2)
kamb_units = np.sqrt(n_poles * kamb_cos * (1.0 - kamb_cos))

# Count poles inside each node's counting circle, then convert to sigma units
# with a 0.5 continuity correction
counts = ((node_vec @ pole_vec.T) >= kamb_cos).sum(axis=-1)
density = np.clip((counts - 0.5) / kamb_units, 0.0, None)
density[gxx**2 + gyy**2 > R_PRIM**2] = 0.0

# Connected contour polylines via contourpy at integer-sigma steps; relative
# levels as a fallback for a near-uniform fabric
dmax = float(np.nanmax(density))
contour_levels = np.arange(CONTOUR_STEP, dmax, CONTOUR_STEP)
if len(contour_levels) < 2:
    contour_levels = np.linspace(dmax * 0.3, dmax * 0.9, 4)
cgen = contour_generator(gx, gx, density, line_type="Separate")
contour_rows = []
for li, level in enumerate(contour_levels):
    for si, seg in enumerate(cgen.lines(float(level))):
        for oi, (cx, cy) in enumerate(seg):
            if cx * cx + cy * cy <= R_PRIM**2 + 1e-9:
                contour_rows.append({X: cx, Y: cy, SEG_ID: f"{li}_{si}", LEVEL: float(li), ORDER: oi})
contour_pts = pd.DataFrame(contour_rows, columns=[X, Y, SEG_ID, LEVEL, ORDER])

# Mean orientation per feature type; labels pushed radially outward so they
# clear the dense pole clusters they annotate, capped so near-perimeter
# clusters don't push the text onto the cardinal labels
mean_rows = []
for ft in features:
    sel = poles[FEATURE] == ft
    mx, my = float(poles.loc[sel, X].mean()), float(poles.loc[sel, Y].mean())
    ms, md = float(poles.loc[sel, STRIKE].mean()), float(poles.loc[sel, DIP].mean())
    norm = np.hypot(mx, my)
    if norm > 1e-6:
        lr = min(norm + 0.30, 0.86 * R_PRIM)
        lx, ly = mx / norm * lr, my / norm * lr
    else:
        lx, ly = mx, my + 0.30
    mean_rows.append({X: mx, Y: my, LABEL_X: lx, LABEL_Y: ly, FEATURE: ft, LABEL: f"μ {ms:.0f}°/{md:.0f}°"})
mean_pts = pd.DataFrame(mean_rows)

# Shared encodings
view_scale = alt.Scale(domain=[-VIEW_LIMIT, VIEW_LIMIT])
x_enc = alt.X(X, type="quantitative", axis=None, scale=view_scale)
y_enc = alt.Y(Y, type="quantitative", axis=None, scale=view_scale)
order_enc = alt.Order(ORDER, type="ordinal")
feature_field = FEATURE.translate(ESCAPE)

# Interactive legend selection for highlighting by feature type
selection = alt.selection_point(fields=[feature_field], bind="legend")

# Density contours: neutral ink so they read apart from the feature colors,
# heavier strokes toward the denser cores
contour_layer = (
    alt.Chart(contour_pts)
    .mark_line(strokeCap="round", color=INK, opacity=0.8)
    .encode(
        x=x_enc,
        y=y_enc,
        detail=alt.Detail(SEG_ID, type="nominal"),
        order=order_enc,
        strokeWidth=alt.StrokeWidth(LEVEL, type="quantitative", scale=alt.Scale(range=[1.4, 3.6]), legend=None),
    )
)

grid_circles = (
    alt.Chart(grid_pts)
    .mark_line(strokeWidth=0.8, color=INK_SOFT, opacity=0.3)
    .encode(x=x_enc, y=y_enc, detail=alt.Detail(GRID_ID, type="nominal"), order=order_enc)
)

cross_lines = (
    alt.Chart(cross_pts)
    .mark_line(strokeWidth=0.8, color=INK_SOFT, opacity=0.3)
    .encode(x=x_enc, y=y_enc, detail=alt.Detail(LINE_ID, type="nominal"), order=order_enc)
)

great_circles = (
    alt.Chart(great_circle_pts)
    .mark_line(strokeWidth=1.1, opacity=0.32)
    .encode(
        x=x_enc,
        y=y_enc,
        detail=alt.Detail(GC_ID, type="nominal"),
        order=order_enc,
        color=alt.Color(feature_field, type="nominal", scale=color_scale),
    )
)

prim_circle = alt.Chart(circle_pts).mark_line(strokeWidth=2.5, color=INK).encode(x=x_enc, y=y_enc, order=order_enc)

tick_marks = (
    alt.Chart(tick_pts)
    .mark_line(strokeWidth=1.4, color=INK)
    .encode(x=x_enc, y=y_enc, detail=alt.Detail(TICK_ID, type="nominal"), order=order_enc)
)

dir_labels = (
    alt.Chart(dir_pts)
    .mark_text(fontSize=15, fontWeight="bold", color=INK)
    .encode(x=x_enc, y=y_enc, text=alt.Text(LABEL, type="nominal"))
)

poles_layer = (
    alt.Chart(poles)
    .mark_point(filled=True, size=130, stroke=PAGE_BG, strokeWidth=1.1)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(feature_field, type="nominal", scale=color_scale, title=FEATURE),
        opacity=alt.condition(selection, alt.value(0.92), alt.value(0.12)),
        tooltip=[
            alt.Tooltip(feature_field, type="nominal", title=FEATURE),
            alt.Tooltip(STRIKE.translate(ESCAPE), type="quantitative", title=STRIKE),
            alt.Tooltip(DIP.translate(ESCAPE), type="quantitative", title=DIP),
        ],
    )
    .add_params(selection)
)

# Mean orientation cross markers
mean_markers = (
    alt.Chart(mean_pts)
    .mark_point(shape="cross", size=260, strokeWidth=3)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(feature_field, type="nominal", scale=color_scale),
        opacity=alt.condition(selection, alt.value(1.0), alt.value(0.12)),
    )
    .add_params(selection)
)

mean_labels = (
    alt.Chart(mean_pts)
    .mark_text(fontSize=11, fontWeight="bold", color=INK)
    .encode(
        x=alt.X(LABEL_X, type="quantitative", axis=None, scale=view_scale),
        y=alt.Y(LABEL_Y, type="quantitative", axis=None, scale=view_scale),
        text=alt.Text(LABEL, type="nominal"),
        opacity=alt.condition(selection, alt.value(0.95), alt.value(0.1)),
    )
    .add_params(selection)
)

TITLE = "stereonet-equal-area · python · altair · anyplot.ai"
title_fontsize = round(16 * 67 / len(TITLE)) if len(TITLE) > 67 else 16

chart = (
    alt.layer(
        contour_layer,
        grid_circles,
        cross_lines,
        great_circles,
        prim_circle,
        tick_marks,
        dir_labels,
        poles_layer,
        mean_markers,
        mean_labels,
    )
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text=TITLE,
            subtitle="Lower-Hemisphere Equal-Area (Schmidt) Projection",
            fontSize=title_fontsize,
            subtitleFontSize=11,
            color=INK,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(
        titleFontSize=12,
        labelFontSize=11,
        symbolSize=140,
        symbolOpacity=1,
        orient="top-right",
        titleColor=INK,
        labelColor=INK_SOFT,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        cornerRadius=4,
    )
)

# Save: square 2400 x 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
