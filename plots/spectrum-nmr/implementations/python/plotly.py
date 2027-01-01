""" anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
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

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # #009E73 — spectrum line

# Constants
# Signal windows of the molecule (ppm): label, region, Imprint position
SIGNALS = [
    {"name": "TMS", "x0": -0.05, "x1": 0.05, "color": 0, "ay": -55},
    {"name": "CH₃", "text": "triplet", "x0": 1.05, "x1": 1.32, "color": 2, "ay": -50},
    {"name": "OH", "text": "singlet", "x0": 2.53, "x1": 2.69, "color": 1, "ay": -55},
    {"name": "CH₂", "text": "quartet", "x0": 3.55, "x1": 3.84, "color": 3, "ay": -50},
]

# Columns: set these to your table's column names
CHEMICAL_SHIFT = "Chemical Shift <i>δ</i> (ppm)"  # role: chemical_shift
INTENSITY = "Intensity (a.u.)"  # role: intensity

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Synthetic 1H NMR spectrum of ethanol; line areas follow the 3 : 2 : 1 proton ratio (CH3 : CH2 : OH)
np.random.seed(42)
shift = np.linspace(-0.5, 5.0, 6000)
w = 0.012  # line width (standard deviation)
# (center ppm, height, width): TMS, CH3 triplet 1:2:1, OH singlet, CH2 quartet 1:3:3:1
lines = [
    (0.0, 0.4, w),
    (1.11, 0.75, w),
    (1.18, 1.50, w),
    (1.25, 0.75, w),
    (2.61, 0.80, 0.015),
    (3.585, 0.25, w),
    (3.655, 0.75, w),
    (3.725, 0.75, w),
    (3.795, 0.25, w),
]
signal = sum(h * np.exp(-((shift - c) ** 2) / (2 * sd**2)) for c, h, sd in lines)
signal = np.clip(signal + np.random.normal(0, 0.003, len(shift)), 0, None)
df = pd.DataFrame({CHEMICAL_SHIFT: shift, INTENSITY: signal})

# Plot
x_min, x_max = df[CHEMICAL_SHIFT].min(), df[CHEMICAL_SHIFT].max()
y_top = df[INTENSITY].max() * 1.35  # headroom for the label boxes


def hex_to_rgba(hex_color, alpha):
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    return f"rgba({r},{g},{b},{alpha})"


fig = go.Figure()

# Main spectrum trace — Imprint brand green
fill_alpha = 0.07 if THEME == "light" else 0.12
fig.add_trace(
    go.Scatter(
        x=df[CHEMICAL_SHIFT],
        y=df[INTENSITY],
        mode="lines",
        line={"color": BRAND, "width": 2.5, "shape": "spline"},
        fill="tozeroy",
        fillcolor=hex_to_rgba(BRAND, fill_alpha),
        hovertemplate="<i>δ</i> %{x:.2f} ppm<br>Intensity: %{y:.3g} a.u.<extra></extra>",
        showlegend=False,
    )
)

# Region shadings and label boxes, one per signal window; shift and peak height come from df
region_alpha = 0.07 if THEME == "light" else 0.13
shapes = []
annotations = []
for sig in SIGNALS:
    color = IMPRINT_PALETTE[sig["color"]]
    window = df[(df[CHEMICAL_SHIFT] >= sig["x0"]) & (df[CHEMICAL_SHIFT] <= sig["x1"])]
    if window[INTENSITY].fillna(0).sum() <= 0:
        continue  # no signal of this window in the table
    window = window.dropna(subset=[INTENSITY])
    center = np.average(window[CHEMICAL_SHIFT], weights=window[INTENSITY])  # intensity-weighted shift
    shapes.append(
        {
            "type": "rect",
            "xref": "x",
            "yref": "paper",
            "x0": sig["x0"],
            "x1": sig["x1"],
            "y0": 0,
            "y1": 1,
            "fillcolor": hex_to_rgba(color, region_alpha),
            "line": {"width": 0},
            "layer": "below",
        }
    )
    kind = f" {sig['text']}" if "text" in sig else ""
    annotations.append(
        {
            "x": center,
            "y": window[INTENSITY].max() * 1.04,
            "text": f"<b>{sig['name']}</b>{kind}<br><i>δ</i> {center:.2f}",
            "showarrow": True,
            "arrowhead": 3,
            "arrowsize": 1.2,
            "arrowwidth": 2,
            "arrowcolor": color,
            "font": {"size": 11, "color": INK, "family": "Arial, sans-serif"},
            "ax": 0,
            "ay": sig["ay"],
            "bgcolor": ELEVATED_BG,
            "bordercolor": color,
            "borderwidth": 1.5,
            "borderpad": 4,
        }
    )

# Title — n=60 < 67 baseline, use default 16px
title_text = "Ethanol ¹H NMR · spectrum-nmr · python · plotly · anyplot.ai"

# Layout
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial, sans-serif"},
    title={
        "text": title_text,
        "font": {"size": 16, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": CHEMICAL_SHIFT, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [x_max, x_min],  # reversed: high ppm on the left
        "dtick": 0.5,
        "hoverformat": ".2f",  # unified-hover header: shift in ppm
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1.5,
        "ticks": "outside",
        "ticklen": 8,
        "tickwidth": 1.5,
        "tickcolor": INK_SOFT,
        "minor": {"dtick": 0.1, "ticks": "outside", "ticklen": 4, "tickcolor": INK_MUTED},
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": INK_MUTED,
        "spikedash": "dot",
    },
    yaxis={
        "title": {"text": INTENSITY, "font": {"size": 12, "color": INK}, "standoff": 8},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, y_top],
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "griddash": "dot",
        "zeroline": True,
        "zerolinecolor": INK_SOFT,
        "zerolinewidth": 1.5,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1.5,
        "ticks": "outside",
        "ticklen": 8,
        "tickwidth": 1.5,
        "tickcolor": INK_SOFT,
    },
    template=None,
    annotations=annotations,
    shapes=shapes,
    showlegend=False,
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": BRAND, "font": {"size": 11, "color": INK}},
    hovermode="x unified",
)

# Save — landscape 3200×1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
