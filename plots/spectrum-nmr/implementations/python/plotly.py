"""anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import hex_to_rgb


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

# Constants: the ethanol 1H signal groups (label, ppm window, Imprint position, label lift in px)
SIGNALS = [
    {"text": "<b>TMS</b>", "window": (-0.05, 0.05), "color": 0, "ay": -55},
    {"text": "<b>CH₃</b> triplet", "window": (1.05, 1.32), "color": 2, "ay": -50},
    {"text": "<b>OH</b> singlet", "window": (2.53, 2.69), "color": 1, "ay": -55},
    {"text": "<b>CH₂</b> quartet", "window": (3.55, 3.84), "color": 3, "ay": -50},
]

# Columns: set these to your table's column names
SHIFT = "Chemical Shift <i>δ</i> (ppm)"  # role: chemical_shift
INTENSITY = "Intensity (a.u.)"  # role: intensity

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
np.random.seed(42)
shift = np.linspace(-0.5, 5.0, 6000)
w = 0.012  # peak width (standard deviation)
# (center ppm, height, width): TMS singlet, CH3 triplet 1:2:1, OH singlet, CH2 quartet 1:3:3:1
lines = [
    (0.0, 0.4, w),
    (1.11, 0.55, w),
    (1.18, 1.10, w),
    (1.25, 0.55, w),
    (2.61, 0.35, 0.015),
    (3.585, 0.25, w),
    (3.655, 0.75, w),
    (3.725, 0.75, w),
    (3.795, 0.25, w),
]
signal = sum(h * np.exp(-((shift - c) ** 2) / (2 * sd**2)) for c, h, sd in lines)
signal = np.clip(signal + np.random.normal(0, 0.003, len(shift)), 0, None)
df = pd.DataFrame({SHIFT: shift, INTENSITY: signal})

# Plot: reads only df and the constants above
fill_alpha = 0.07 if THEME == "light" else 0.12
region_alpha = 0.07 if THEME == "light" else 0.13  # slightly higher on dark for perceptibility


def rgba(hex_color, alpha):
    r, g, b = hex_to_rgb(hex_color)
    return f"rgba({r},{g},{b},{alpha})"


fig = go.Figure()

# Main spectrum trace — Imprint brand green
fig.add_trace(
    go.Scatter(
        x=df[SHIFT],
        y=df[INTENSITY],
        mode="lines",
        line={"color": BRAND, "width": 2.5, "shape": "spline"},
        fill="tozeroy",
        fillcolor=rgba(BRAND, fill_alpha),
        hovertemplate="δ %{x:.2f} ppm<br>Intensity: %{y:.3f}<extra></extra>",
        showlegend=False,
    )
)

# Region shadings and color-coded annotations, one per signal group; label position comes from the data
shapes = []
styled_annotations = []
for sig in SIGNALS:
    lo, hi = sig["window"]
    rows = df[(df[SHIFT] >= lo) & (df[SHIFT] <= hi)]
    color = IMPRINT_PALETTE[sig["color"]]
    tall = rows[rows[INTENSITY] >= 0.6 * rows[INTENSITY].max()]
    center = tall[SHIFT].mean()  # middle of the multiplet's tallest lines
    shapes.append(
        {
            "type": "rect",
            "xref": "x",
            "yref": "paper",
            "x0": lo,
            "x1": hi,
            "y0": 0,
            "y1": 1,
            "fillcolor": rgba(color, region_alpha),
            "line": {"width": 0},
            "layer": "below",
        }
    )
    styled_annotations.append(
        {
            "x": center,
            "y": rows[INTENSITY].max() + 0.03,
            "text": f"{sig['text']}<br><i>δ</i> {center:.2f}",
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
        "title": {"text": SHIFT, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [df[SHIFT].max(), df[SHIFT].min()],  # reversed: high ppm on the left
        "dtick": 0.5,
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
        "rangemode": "tozero",
    },
    template=None,
    annotations=styled_annotations,
    shapes=shapes,
    showlegend=False,
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": BRAND, "font": {"size": 11, "color": INK}},
    hovermode="x unified",
)

# Save — landscape 3200×1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
