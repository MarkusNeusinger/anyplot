""" anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: altair 6.3.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-04
"""

import importlib
import os
import sys

import numpy as np
import pandas as pd
from PIL import Image


# Drop script directory from sys.path so `altair` resolves the package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PHASES = ["Solid", "Gas", "Liquid"]  # phase regions, colored by Imprint positions 1-3
POINT_SHAPES = ["diamond", "square", "triangle-up", "circle"]  # one distinct marker per special point

# Columns (the two point columns hold True on their own row): set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
PHASE_BOUNDARY = "Phase boundary"  # role: phase_boundary
TRIPLE_POINT = "Triple point"  # flag column: True on the triple point row
CRITICAL_POINT = "Critical point"  # flag column: True on the critical point row

# Data: replace this block with your own table, for example df = pd.read_csv("water.csv")
# Rows with a Phase boundary are curve points; rows flagged in the point columns are the two special points.
T_triple, P_triple = 273.16, 611.73  # K, Pa
T_critical, P_critical = 647.1, 2.2064e7  # K, Pa
L_sub, L_vap, R = 51059, 40700, 8.314  # J/mol sublimation, J/mol vaporization, gas constant

# Solid-gas boundary (sublimation), Clausius-Clapeyron approximation
T_sg = np.linspace(210, T_triple, 80)
P_sg = P_triple * np.exp((L_sub / R) * (1 / T_triple - 1 / T_sg))
# Liquid-gas boundary (vaporization), triple point to critical point
T_lg = np.linspace(T_triple, T_critical, 100)
P_lg = P_triple * np.exp((L_vap / R) * (1 / T_triple - 1 / T_lg))
# Solid-liquid boundary (melting), negative slope is water's anomaly
# Real slope of ice Ih melting, about -7.4e-8 K/Pa, up to its ice-Ih limit near 210 MPa
P_sl = np.linspace(P_triple, 2.1e8, 80)
T_sl = T_triple - (P_sl - P_triple) * 7.4e-8

curves = pd.DataFrame(
    {
        TEMPERATURE: np.concatenate([T_sg, T_lg, T_sl]),
        PRESSURE: np.concatenate([P_sg, P_lg, P_sl]),
        PHASE_BOUNDARY: ["Solid–Gas"] * len(T_sg) + ["Liquid–Gas"] * len(T_lg) + ["Solid–Liquid"] * len(T_sl),
        TRIPLE_POINT: False,
        CRITICAL_POINT: False,
    }
)
points = pd.DataFrame(
    {
        TEMPERATURE: [T_triple, T_critical],
        PRESSURE: [P_triple, P_critical],
        PHASE_BOUNDARY: None,
        TRIPLE_POINT: [True, False],
        CRITICAL_POINT: [False, True],
    }
)
df = pd.concat([curves, points], ignore_index=True)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
T_F, P_F = TEMPERATURE.translate(ESCAPE), PRESSURE.translate(ESCAPE)
B_F = PHASE_BOUNDARY.translate(ESCAPE)

boundaries = df[df[PHASE_BOUNDARY].notna()]
flagged_triple = df[df[TRIPLE_POINT].eq(True)] if TRIPLE_POINT in df else df.iloc[0:0]
flagged_critical = df[df[CRITICAL_POINT].eq(True)] if CRITICAL_POINT in df else df.iloc[0:0]
# Fall back to the curves' extremes when a table carries no flagged row
triple = flagged_triple.iloc[0] if len(flagged_triple) else boundaries.loc[boundaries[PRESSURE].idxmin()]
critical = flagged_critical.iloc[0] if len(flagged_critical) else boundaries.loc[boundaries[TEMPERATURE].idxmax()]
specials = pd.DataFrame([triple, critical]).reset_index(drop=True)
specials["name"] = [TRIPLE_POINT, CRITICAL_POINT]
specials["label"] = [
    f"{name}\n{t:.2f} K, {p / 1e6:.2f} MPa" if p >= 1e6 else f"{name}\n{t:.2f} K, {p:.1f} Pa"
    for name, t, p in zip(specials["name"], specials[TEMPERATURE], specials[PRESSURE], strict=True)
]

# Axis limits from the data: temperature a little outside the curves, pressure to whole decades
t_lo = boundaries[TEMPERATURE].min() * 0.95
t_hi = critical[TEMPERATURE] * 1.08
p_lo = 10 ** np.floor(np.log10(boundaries[PRESSURE].min()))
p_hi = boundaries[PRESSURE].max() * 2
x_scale = alt.Scale(domain=[float(t_lo), float(t_hi)])
y_scale = alt.Scale(type="log", domain=[float(p_lo), float(p_hi)])
x_enc = alt.X(T_F, type="quantitative", title=TEMPERATURE, scale=x_scale)
y_enc = alt.Y(P_F, type="quantitative", title=PRESSURE, scale=y_scale)

boundary_names = list(boundaries[PHASE_BOUNDARY].unique())

# Phase regions: each tinted between the boundary curves that bound it (curve T as a function of pressure)
p_grid = np.unique(np.concatenate([np.geomspace(p_lo, p_hi, 300), [triple[PRESSURE], critical[PRESSURE]]]))
edges = {name: boundaries[boundaries[PHASE_BOUNDARY] == name].sort_values(PRESSURE) for name in boundary_names}
# Solid-gas, liquid-gas and solid-liquid curves in table order (cycled when a table has fewer boundaries)
sg_lg_sl = (boundary_names * 3)[:3]
t_sg, t_lg, t_sl = (np.interp(p_grid, edges[name][PRESSURE], edges[name][TEMPERATURE]) for name in sg_lg_sl)
# The solid-liquid line continues straight past the end of its curve so the tint reaches the top edge
slope = np.polyfit(edges[sg_lg_sl[2]][PRESSURE], edges[sg_lg_sl[2]][TEMPERATURE], 1)[0]
beyond = p_grid > edges[sg_lg_sl[2]][PRESSURE].max()
t_sl = np.where(beyond, edges[sg_lg_sl[2]][TEMPERATURE].iloc[-1] + slope * (p_grid - p_grid[~beyond][-1]), t_sl)
below_triple = p_grid <= triple[PRESSURE]
below_critical = p_grid <= critical[PRESSURE]
t_solid_hi = np.where(below_triple, t_sg, t_sl)
t_gas_lo = np.where(below_triple, t_sg, t_lg)
t_liquid_hi = np.where(below_critical, t_lg, critical[TEMPERATURE])
regions = pd.concat(
    [
        pd.DataFrame({"p": p_grid, "t1": t_lo, "t2": t_solid_hi, "phase": PHASES[0]}),
        pd.DataFrame({"p": p_grid[below_critical], "t1": t_gas_lo[below_critical], "t2": t_hi, "phase": PHASES[1]}),
        pd.DataFrame(
            {
                "p": p_grid[~below_triple],
                "t1": t_sl[~below_triple],
                "t2": t_liquid_hi[~below_triple],
                "phase": PHASES[2],
            }
        ),
    ],
    ignore_index=True,
)
# Region labels inside each region's own area
labels = pd.DataFrame(
    {
        "t": [
            (t_lo + triple[TEMPERATURE]) / 2,
            (triple[TEMPERATURE] + critical[TEMPERATURE]) / 2 + 40,
            (triple[TEMPERATURE] + critical[TEMPERATURE]) / 2 - 40,
        ],
        "p": [np.sqrt(p_lo * p_hi) * 4, np.sqrt(p_lo * triple[PRESSURE]), np.sqrt(critical[PRESSURE] * p_hi)],
        "phase": [p.upper() for p in PHASES],  # solid, gas, liquid
    }
)
phase_scale = alt.Scale(domain=[p.upper() for p in PHASES], range=IMPRINT_PALETTE)
region_scale = alt.Scale(domain=PHASES, range=IMPRINT_PALETTE)

boundary_scale = alt.Scale(domain=boundary_names, range=IMPRINT_PALETTE)
point_names = list(specials["name"])
point_colors = [IMPRINT_PALETTE[(len(boundary_names) + i) % len(IMPRINT_PALETTE)] for i in range(len(point_names))]

hover = alt.selection_point(fields=[PHASE_BOUNDARY], on="pointerover", empty="all")

region_layer = (
    alt.Chart(regions)
    .mark_area(opacity=0.12, orient="horizontal")
    .encode(
        x=alt.X("t1:Q", scale=x_scale, axis=alt.Axis(grid=False)),
        x2="t2:Q",
        y=alt.Y("p:Q", scale=y_scale, axis=alt.Axis(grid=False)),
        detail="phase:N",
        color=alt.Color("phase:N", scale=region_scale, legend=None),
    )
)

phase_text = (
    alt.Chart(labels)
    .mark_text(fontSize=16, fontWeight="bold", opacity=0.95 if THEME == "dark" else 0.7)
    .encode(
        x=alt.X("t:Q", scale=x_scale),
        y=alt.Y("p:Q", scale=y_scale, axis=alt.Axis(grid=False)),
        text="phase:N",
        color=alt.Color("phase:N", scale=phase_scale, legend=None),
    )
)

lines = (
    alt.Chart(boundaries)
    .mark_line()
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(B_F, type="nominal", title=PHASE_BOUNDARY, scale=boundary_scale),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.5)),
        strokeWidth=alt.condition(hover, alt.value(5.0), alt.value(3.5)),
        tooltip=[
            alt.Tooltip(T_F, type="quantitative", title=TEMPERATURE, format=".1f"),
            alt.Tooltip(P_F, type="quantitative", title=PRESSURE, format=".2e"),
            alt.Tooltip(B_F, type="nominal", title=PHASE_BOUNDARY),
        ],
    )
    .add_params(hover)
)

point_layer = (
    alt.Chart(specials)
    .mark_point(size=300, filled=True, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        x=x_enc,
        y=y_enc,
        shape=alt.Shape("name:N", type="nominal", scale=alt.Scale(domain=point_names, range=POINT_SHAPES), legend=None),
        color=alt.Color("name:N", scale=alt.Scale(domain=point_names, range=point_colors), legend=None),
        tooltip=[alt.Tooltip("label:N", title="Point")],
    )
)

# Triple point label to the right, critical point label to the left of its marker
label_style = {"fontSize": 12, "fontWeight": "bold", "dy": -8, "lineBreak": "\n"}
triple_label = (
    alt.Chart(specials.iloc[[0]])
    .mark_text(align="left", dx=16, **label_style)
    .encode(x=x_enc, y=y_enc, text="label:N", color=alt.value(INK))
)
critical_label = (
    alt.Chart(specials.iloc[[-1]])
    .mark_text(align="right", dx=-16, **{**label_style, "dy": -26})
    .encode(x=x_enc, y=y_enc, text="label:N", color=alt.value(INK))
)

title_str = "phase-diagram-pt · python · altair · anyplot.ai"

chart = (
    alt.layer(region_layer, phase_text, lines, point_layer, triple_label, critical_label)
    .resolve_scale(color="independent", shape="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle="Water Pressure–Temperature Phase Diagram",
            subtitleFontSize=13,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        gridOpacity=0.12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        gridColor=INK,
    )
    .configure_legend(
        titleFontSize=10,
        labelFontSize=10,
        symbolSize=150,
        titleLimit=300,
        labelLimit=300,
        orient="bottom-right",
        padding=8,
        cornerRadius=4,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
)

# Save PNG at the 3200x1800 canvas
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save interactive HTML
chart.interactive().save(f"plot-{THEME}.html")
