""" anyplot.ai
climograph-walter-lieth: Walter-Lieth Climate Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent the local plotly.py from shadowing the installed plotly package.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p != _here]

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.interpolate import PchipInterpolator


# Theme tokens — Imprint style guide
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (full list); this diagram uses two semantic roles from it
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
TEMP_COLOR = IMPRINT_PALETTE[4]  # matte red — temperature / heat
PRECIP_COLOR = IMPRINT_PALETTE[2]  # blue — water / precipitation
ARID_ALPHA = 0.22 if THEME == "light" else 0.36  # keeps the red fill visible on the dark page

# Constants — the Walter-Lieth convention, true for any station
P_BREAK_MM = 100  # precipitation above this is drawn compressed 10:1
Y_MIN, Y_MAX = -10.0, 62.0  # temperature-axis range that holds frost marks and the compressed band
RAXIS_MM = [0, 20, 40, 60, 80, 100, 150]  # right-axis ticks, in mm


def p_to_y(mm):
    """Walter-Lieth transform: precipitation mm → temperature-axis units.
    2:1 scale up to 100 mm (10°C ↔ 20 mm); compressed 10:1 above 100 mm."""
    return mm / 2.0 if mm <= P_BREAK_MM else P_BREAK_MM / 2.0 + (mm - P_BREAK_MM) / 10.0


# Columns: set these to your table's column names
MONTH = "Month"  # role: month
TEMPERATURE = "Temperature (°C)"  # role: temperature
PRECIPITATION = "Precipitation (mm)"  # role: precipitation
STATION = "Station"  # role: station_name
ELEVATION = "Elevation (m a.s.l.)"  # role: elevation

# Data: replace this block with your own table, for example df = pd.read_csv("climate.csv")
# Naples, Italy — 1991–2020 climate normals (Mediterranean, dry summer)
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        TEMPERATURE: [9.2, 9.7, 11.5, 14.7, 19.2, 23.6, 26.8, 27.1, 23.8, 18.5, 14.1, 10.4],
        PRECIPITATION: [97, 80, 72, 63, 38, 22, 14, 26, 80, 142, 148, 120],
        STATION: "Naples, Italy",
        ELEVATION: 17,
    }
)

# Plot: reads only df and the constants above
n_months = len(df)
station = df[STATION].iloc[0]
temp_mean = df[TEMPERATURE].mean()
precip_total = df[PRECIPITATION].sum()
p_break_y = p_to_y(P_BREAK_MM)  # the 100 mm line in temperature-axis units

# Smooth curves via PCHIP interpolation in original units, then transform
xi = np.arange(n_months, dtype=float)
xf = np.linspace(0, n_months - 1, 100 * n_months)

t_vals = df[TEMPERATURE].to_numpy(dtype=float)
p_vals = df[PRECIPITATION].to_numpy(dtype=float)
t_ok, p_ok = np.isfinite(t_vals), np.isfinite(p_vals)  # a missing month is bridged, not drawn as zero
t_fine = PchipInterpolator(xi[t_ok], t_vals[t_ok])(xf)
p_fine_mm = np.clip(PchipInterpolator(xi[p_ok], p_vals[p_ok])(xf), 0, None)
p_fine = np.array([p_to_y(v) for v in p_fine_mm])


def extract_segs(x, lo, hi, mask):
    """Split arrays into contiguous segments where mask is True."""
    segs, n, i = [], len(mask), 0
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            segs.append((x[i:j], lo[i:j], hi[i:j]))
            i = j
        else:
            i += 1
    return segs


# Classify each fine-grid point
humid_mask = p_fine > t_fine
perhumid_mask = p_fine > p_break_y

humid_segs = extract_segs(xf, t_fine, p_fine, humid_mask)
arid_segs = extract_segs(xf, p_fine, t_fine, ~humid_mask)
perhumid_segs = extract_segs(xf, np.full_like(p_fine, p_break_y), p_fine, perhumid_mask)

fig = go.Figure()

# Humid fill — blue, between temp curve and precipitation curve (below 100 mm)
for sx, sl, sh in humid_segs:
    sh_clip = np.minimum(sh, p_break_y)
    if np.any(sh_clip > sl + 0.05):
        px = np.concatenate([sx, sx[::-1]]).tolist()
        py = np.concatenate([sh_clip, sl[::-1]]).tolist()
        fig.add_trace(
            go.Scatter(
                x=px,
                y=py,
                fill="toself",
                fillcolor="rgba(68,103,163,0.28)",
                line={"width": 0},
                showlegend=False,
                hoverinfo="skip",
            )
        )

# Perhumid fill — solid blue above the 100 mm threshold line
for sx, sl, sh in perhumid_segs:
    px = np.concatenate([sx, sx[::-1]]).tolist()
    py = np.concatenate([sh, sl[::-1]]).tolist()
    fig.add_trace(
        go.Scatter(
            x=px,
            y=py,
            fill="toself",
            fillcolor="rgba(68,103,163,0.78)",
            line={"width": 0},
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Arid fill — red, between precipitation curve and temperature curve
for sx, sl, sh in arid_segs:
    px = np.concatenate([sx, sx[::-1]]).tolist()
    py = np.concatenate([sh, sl[::-1]]).tolist()
    fig.add_trace(
        go.Scatter(
            x=px,
            y=py,
            fill="toself",
            fillcolor=f"rgba(174,48,48,{ARID_ALPHA})",
            line={"width": 0},
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Legend swatches for fill regions
for label, swatch in [
    ("Humid period", "rgba(68,103,163,0.45)"),
    ("Perhumid (> 100 mm)", "rgba(68,103,163,0.85)"),
    ("Arid period", f"rgba(174,48,48,{ARID_ALPHA + 0.2})"),
]:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            name=label,
            marker={"symbol": "square", "size": 13, "color": swatch},
            showlegend=True,
        )
    )

# Precipitation curve (values transformed to temperature-axis units)
fig.add_trace(
    go.Scatter(
        x=list(range(n_months)),
        y=[p_to_y(p) for p in df[PRECIPITATION]],
        mode="lines+markers",
        name="Precipitation",
        line={"color": PRECIP_COLOR, "width": 3},
        marker={"color": PRECIP_COLOR, "size": 7, "line": {"color": PAGE_BG, "width": 1.5}},
        customdata=df[PRECIPITATION],
        hovertemplate="%{customdata} mm<extra>Precipitation</extra>",
        showlegend=True,
    )
)

# Temperature curve
fig.add_trace(
    go.Scatter(
        x=list(range(n_months)),
        y=df[TEMPERATURE],
        mode="lines+markers",
        name="Temperature",
        line={"color": TEMP_COLOR, "width": 3},
        marker={"color": TEMP_COLOR, "size": 7, "line": {"color": PAGE_BG, "width": 1.5}},
        hovertemplate="%{y:.1f} °C<extra>Temperature</extra>",
        showlegend=True,
    )
)

# Ghost trace to anchor the right (precipitation) y-axis
fig.add_trace(
    go.Scatter(
        x=[0, n_months - 1],
        y=[Y_MIN, Y_MAX],
        yaxis="y2",
        mode="markers",
        marker={"color": "rgba(0,0,0,0.01)", "size": 1},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Reference lines: the 100 mm threshold and the zero baseline
for y_ref, ref_line in [
    (p_break_y, {"color": INK_MUTED, "width": 1, "dash": "dot"}),
    (0, {"color": INK_SOFT, "width": 1}),
]:
    fig.add_shape(type="line", x0=-0.5, x1=n_months - 0.5, y0=y_ref, y1=y_ref, line=ref_line)

# Frost bands — months with mean temperature below 0°C (none for Naples)
for i, t in enumerate(df[TEMPERATURE]):
    if t < 0:
        fig.add_shape(
            type="rect",
            x0=i - 0.4,
            x1=i + 0.4,
            y0=Y_MIN,
            y1=Y_MIN + 2,
            fillcolor=PRECIP_COLOR,
            line={"width": 0},
            opacity=0.85,
        )

# Title — scaled for length per style-guide formula
title_str = f"{station} · climograph-walter-lieth · python · plotly · anyplot.ai"
n = len(title_str)
title_fs = max(round(16 * 67 / n), 11) if n > 67 else 16

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial, sans-serif"},
    title={"text": title_str, "font": {"size": title_fs, "color": INK}, "x": 0.5, "xanchor": "center"},
    margin={"l": 80, "r": 85, "t": 75, "b": 55},
    xaxis={
        "tickvals": list(range(n_months)),
        "ticktext": df[MONTH].tolist(),
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "showgrid": False,
        "zeroline": False,
        "range": [-0.5, n_months - 0.5],
        "title": {"text": MONTH, "font": {"size": 12, "color": INK}},
    },
    yaxis={
        "title": {"text": TEMPERATURE, "font": {"size": 12, "color": INK}},
        "tickvals": [-10, 0, 10, 20, 30],
        "ticktext": ["-10", "0", "10", "20", "30"],
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "zerolinewidth": 1.5,
        "range": [Y_MIN, Y_MAX],
        "showgrid": True,
    },
    yaxis2={
        "overlaying": "y",
        "side": "right",
        "range": [Y_MIN, Y_MAX],
        "tickvals": [p_to_y(m) for m in RAXIS_MM],
        "ticktext": [f"{m}" for m in RAXIS_MM],
        "title": {"text": PRECIPITATION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 10},
        "orientation": "h",
        "x": 0.5,
        "y": 0.015,
        "xanchor": "center",
        "yanchor": "bottom",
    },
)

# Station metadata annotation — top-left inside the plot area
meta_text = (
    f"<b>{station}</b><br>{df[ELEVATION].iloc[0]} m a.s.l.<br>T = {temp_mean:.1f}°C  ·  P = {precip_total:.0f} mm"
)
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0.01,
    y=0.99,
    text=meta_text,
    showarrow=False,
    align="left",
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    font={"size": 11, "color": INK},
    xanchor="left",
    yanchor="top",
    opacity=0.95,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
