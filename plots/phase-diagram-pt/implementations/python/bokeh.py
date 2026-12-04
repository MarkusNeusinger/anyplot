"""anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import io
import os
import sys


# Prevent self-import: this file is named bokeh.py, so Python adds its directory
# to sys.path[0] and finds this script instead of the installed bokeh package.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not (p and os.path.abspath(p) == _here)]
del _here

import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, HoverTool, Label, NormalHead, Span
from bokeh.plotting import figure
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — 8 hues, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SUBLIMATION = "Sublimation"  # solid-gas boundary
VAPORIZATION = "Vaporization"  # liquid-gas boundary
MELTING = "Melting"  # solid-liquid boundary
TRIPLE = "Triple point"  # label of the special-point row
CRITICAL = "Critical point"  # label of the special-point row

# Column constants
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Phase boundary"  # role: phase_boundary

# Data: replace this block with your own table, for example df = pd.read_csv("water_phase_boundaries.csv")
# Water phase diagram from Clausius-Clapeyron curves. The triple point (273.16 K, 611.73 Pa) and the
# critical point (647.1 K, 22.064 MPa) are the last two rows, the three boundary curves the rows before.
triple_T, triple_P = 273.16, 611.73
critical_T, critical_P = 647.1, 22.064e6
R = 8.314  # J/(mol K)

T_sub = np.linspace(200, triple_T, 100)
P_sub = triple_P * np.exp((51059 / R) * (1 / triple_T - 1 / T_sub))  # sublimation enthalpy 51059 J/mol

T_vap = np.linspace(triple_T, critical_T, 150)
L_vap = (
    R * np.log(critical_P / triple_P) / (1 / triple_T - 1 / critical_T)
)  # ~41 kJ/mol, ends exactly at the critical point
P_vap = triple_P * np.exp((L_vap / R) * (1 / triple_T - 1 / T_vap))

P_melt = np.logspace(np.log10(triple_P), np.log10(critical_P * 5), 100)
dP = np.maximum(P_melt - triple_P, 0)
T_melt = triple_T - dP * 7.4e-8 + np.power(dP / 1e9, 1.5) * 5  # negative slope: the water anomaly

df = pd.DataFrame(
    {
        TEMPERATURE: np.concatenate([T_sub, T_vap, T_melt]),
        PRESSURE: np.concatenate([P_sub, P_vap, P_melt]),
        BOUNDARY: [SUBLIMATION] * len(T_sub) + [VAPORIZATION] * len(T_vap) + [MELTING] * len(T_melt),
    }
)

# Plot
# Boundaries in table order: solid-gas, liquid-gas, solid-liquid (a missing last one leaves the melting line out)
curves = [rows for _, rows in df.groupby(BOUNDARY, sort=False)]
sub = curves[0]
vap = curves[1] if len(curves) > 1 else sub  # a missing liquid-gas boundary reuses the first curve
melt = curves[2] if len(curves) > 2 else vap.iloc[:1]
tp = vap.iloc[0]  # the liquid-gas curve starts at the triple point
cp = vap.iloc[-1]  # and ends at the critical point

# Axis window around the data: the pressure axis spans the full range of the curves
x_lo, x_hi = df[TEMPERATURE].min() * 0.9, cp[TEMPERATURE] * 1.24
y_lo, y_hi = df[PRESSURE].min() * 0.8, cp[PRESSURE] * 22.7
y_ref = tp[PRESSURE] / 12.2  # anchor of the label layout below
x_span = x_hi - x_lo
log_span = np.log(y_hi / y_ref)

title = "phase-diagram-pt · python · bokeh · anyplot.ai"


def x_at(frac):
    """Data x at a fraction of the temperature axis."""
    return x_lo + frac * x_span


def y_at(frac):
    """Data y at a fraction of the log pressure axis."""
    return y_ref * np.exp(frac * log_span)


p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=TEMPERATURE,
    y_axis_label=PRESSURE,
    y_axis_type="log",
    toolbar_location=None,
    tools="",
    x_range=(x_lo, x_hi),
    y_range=(y_lo, y_hi),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Phase region fills — Imprint palette with semantic color cues
# Ice → cyan, water → blue, steam → ochre, supercritical → purple; stronger alpha on the dark page
fill_alpha = 0.18 if THEME == "light" else 0.30
sc_alpha = 0.15 if THEME == "light" else 0.26

solid_T = [x_lo, x_lo] + sub[TEMPERATURE].tolist() + melt[TEMPERATURE].tolist() + [melt[TEMPERATURE].iloc[-1]]
solid_P = [y_hi, y_lo] + sub[PRESSURE].tolist() + melt[PRESSURE].tolist() + [y_hi]
p.patch(solid_T, solid_P, fill_color="#2ABCCD", fill_alpha=fill_alpha, line_color=None)

gas_T = sub[TEMPERATURE].tolist() + [tp[TEMPERATURE]] + vap[TEMPERATURE].tolist() + [x_hi, x_hi, x_lo]
gas_P = sub[PRESSURE].tolist() + [tp[PRESSURE]] + vap[PRESSURE].tolist() + [cp[PRESSURE], y_lo, y_lo]
p.patch(gas_T, gas_P, fill_color="#BD8233", fill_alpha=fill_alpha, line_color=None)

liquid_T = (
    [tp[TEMPERATURE]]
    + vap[TEMPERATURE].tolist()
    + [cp[TEMPERATURE], melt[TEMPERATURE].iloc[-1]]
    + melt[TEMPERATURE].tolist()[::-1]
)
liquid_P = [tp[PRESSURE]] + vap[PRESSURE].tolist() + [y_hi, y_hi] + melt[PRESSURE].tolist()[::-1]
p.patch(liquid_T, liquid_P, fill_color="#4467A3", fill_alpha=fill_alpha, line_color=None)

sc_T = [cp[TEMPERATURE], x_hi, x_hi, cp[TEMPERATURE]]
sc_P = [cp[PRESSURE], cp[PRESSURE], y_hi, y_hi]
p.patch(sc_T, sc_P, fill_color="#C475FD", fill_alpha=sc_alpha, line_color=None)

# Phase boundary lines — INK_SOFT (structural chrome, same weight for all boundaries)
for curve in (sub, vap, melt):
    p.line(curve[TEMPERATURE], curve[PRESSURE], line_width=4, line_color=INK_SOFT, line_alpha=0.85)

# Boundary curve labels — italic, secondary ink, theme-adaptive background fill
for name, fx, fy, angle in (
    (SUBLIMATION, 0.0565, 0.068, 0.7),
    (VAPORIZATION, 0.326, 0.397, 0.42),
    (MELTING, 0.158, 0.825, 0),
):
    p.add_layout(
        Label(
            x=x_at(fx),
            y=y_at(fy),
            text=name,
            text_font_size="28pt",
            text_color=INK_MUTED,
            text_font_style="italic",
            angle=angle,
            background_fill_color=PAGE_BG,
            background_fill_alpha=0.75,
            level="overlay",
        )
    )

# Special points — triple point (matte red) and critical point (blue diamond), each with a glow ring
tp_rows = vap.iloc[[0]].copy()
tp_rows[BOUNDARY] = TRIPLE
cp_rows = vap.iloc[[-1]].copy()
cp_rows[BOUNDARY] = CRITICAL
tp_src = ColumnDataSource(tp_rows)
cp_src = ColumnDataSource(cp_rows)
p.scatter(x=TEMPERATURE, y=PRESSURE, source=tp_src, size=52, color="#AE3030", alpha=0.15, marker="circle")
tp_glyph = p.scatter(
    x=TEMPERATURE,
    y=PRESSURE,
    source=tp_src,
    size=34,
    color="#AE3030",
    marker="circle",
    line_color=PAGE_BG,
    line_width=3,
)
p.scatter(x=TEMPERATURE, y=PRESSURE, source=cp_src, size=56, color="#4467A3", alpha=0.15, marker="diamond")
cp_glyph = p.scatter(
    x=TEMPERATURE,
    y=PRESSURE,
    source=cp_src,
    size=40,
    color="#4467A3",
    marker="diamond",
    line_color=PAGE_BG,
    line_width=3,
)

# HoverTool — Bokeh-specific interactive feature for special points
hover = HoverTool(
    renderers=[tp_glyph, cp_glyph],
    tooltips=[
        ("Point", f"@{{{BOUNDARY}}}"),
        (TEMPERATURE, f"@{{{TEMPERATURE}}}{{0.2f}}"),
        (PRESSURE, f"@{{{PRESSURE}}}{{0,0.00}}"),
    ],
    point_policy="snap_to_data",
)
p.add_tools(hover)

# Span reference lines at critical coordinates — Bokeh distinctive feature
p.add_layout(
    Span(
        location=cp[PRESSURE],
        dimension="width",
        line_color=INK_MUTED,
        line_width=1.5,
        line_alpha=0.3,
        line_dash="dotted",
    )
)
p.add_layout(
    Span(
        location=cp[TEMPERATURE],
        dimension="height",
        line_color=INK_MUTED,
        line_width=1.5,
        line_alpha=0.3,
        line_dash="dotted",
    )
)

# Dashed extension above the critical point marking where the liquid-gas boundary terminates
p.line(
    [cp[TEMPERATURE], cp[TEMPERATURE]],
    [cp[PRESSURE], y_hi],
    line_width=3,
    line_color=INK_SOFT,
    line_alpha=0.4,
    line_dash="dashed",
)

# Phase region labels — bold, INK color, placed within each region
for name, fx, fy in (("SOLID", 0.040, 0.714), ("LIQUID", 0.339, 0.857), ("GAS", 0.5, 0.164)):
    p.add_layout(
        Label(
            x=x_at(fx),
            y=y_at(fy),
            text=name,
            text_font_size="30pt",
            text_color=INK,
            text_alpha=0.5,
            text_font_style="bold",
        )
    )
p.add_layout(
    Label(
        x=x_at(0.771),
        y=y_at(0.894),
        text="SUPERCRITICAL\nFLUID",
        text_font_size="30pt",
        text_color=INK_SOFT,
        text_alpha=0.65,
        text_font_style="bold",
    )
)

# Triple point annotation with arrow (INK text for contrast on both pages, red arrow)
p.add_layout(
    Label(
        x=tp[TEMPERATURE] + 0.0355 * x_span,
        y=tp[PRESSURE] * 0.12,
        text=f"Triple Point\n({tp[TEMPERATURE]:.2f} K, {tp[PRESSURE]:.2f} Pa)",
        text_font_size="28pt",
        text_color=INK,
        text_font_style="bold",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.88,
    )
)
p.add_layout(
    Arrow(
        end=NormalHead(size=12, fill_color="#AE3030", line_color="#AE3030"),
        x_start=tp[TEMPERATURE] + 0.0355 * x_span,
        y_start=tp[PRESSURE] * 0.58,
        x_end=tp[TEMPERATURE] + 0.003 * x_span,
        y_end=tp[PRESSURE] * 0.95,
        line_color="#AE3030",
        line_alpha=0.7,
        line_width=2,
    )
)

# Critical point annotation with arrow
p.add_layout(
    Label(
        x=cp[TEMPERATURE] - 0.258 * x_span,
        y=cp[PRESSURE] * 4,
        text=f"Critical Point\n({cp[TEMPERATURE]:.1f} K, {cp[PRESSURE] / 1e6:.2f} MPa)",
        text_font_size="28pt",
        text_color=INK,
        text_font_style="bold",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.88,
    )
)
p.add_layout(
    Arrow(
        end=NormalHead(size=12, fill_color="#4467A3", line_color="#4467A3"),
        x_start=cp[TEMPERATURE] - 0.089 * x_span,
        y_start=cp[PRESSURE] * 3.5,
        x_end=cp[TEMPERATURE] - 0.003 * x_span,
        y_end=cp[PRESSURE] * 1.1,
        line_color="#4467A3",
        line_alpha=0.7,
        line_width=2,
    )
)

# Style — Imprint sizing standards (50pt/42pt/34pt) + theme-adaptive chrome
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save HTML (interactive catalog artifact) then screenshot via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H + 200}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H + 200)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the browser page in the theme's page color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
raw = driver.get_screenshot_as_png()
driver.quit()
Image.open(io.BytesIO(raw)).crop((0, 0, W, H)).save(f"plot-{THEME}.png")
