"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — selected positions for semantic roles
BRAND = "#009E73"  # Imprint position 1 — main curve (Mild Steel)
BLUE = "#4467A3"  # Imprint position 3 — 0.2% offset reference line
OCHRE = "#BD8233"  # Imprint position 4 — UTS marker
RED = "#AE3030"  # Imprint position 5 — fracture (semantic: failure)
AMBER = "#DDCC77"  # semantic anchor — yield point (warning threshold)

# Constants
OFFSET = 0.002  # the 0.2% offset of the yield determination, as strain

# Columns: set these to your table's column names
STRAIN = "Engineering Strain"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
modulus, yield_stress, uts, uts_strain, fracture_strain, fracture_stress = 210000, 240, 400, 0.24, 0.36, 310
yield_strain = yield_stress / modulus
plateau_end = 0.02

strain_elastic = np.linspace(0, yield_strain, 50)
stress_elastic = modulus * strain_elastic

strain_plateau = np.linspace(yield_strain, plateau_end, 30)
stress_plateau = np.full_like(strain_plateau, yield_stress)

# Strain hardening: rounded start, steep rise, zero slope at the UTS
strain_hardening = np.linspace(plateau_end, uts_strain, 220)[1:]
t = (strain_hardening - plateau_end) / (uts_strain - plateau_end)
stress_hardening = yield_stress + (uts - yield_stress) * (1 - (1 - t) ** 2.5) * (1 - np.exp(-t / 0.03))

# Necking: zero slope at the UTS, falling faster and faster to the fracture point
strain_necking = np.linspace(uts_strain, fracture_strain, 90)[1:]
t_neck = (strain_necking - uts_strain) / (fracture_strain - uts_strain)
stress_necking = uts - (uts - fracture_stress) * t_neck**2

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([strain_elastic, strain_plateau, strain_hardening, strain_necking]),
        STRESS: np.concatenate([stress_elastic, stress_plateau, stress_hardening, stress_necking]),
    }
)

# Plot: reads only df and the constants above
strain = df[STRAIN].to_numpy()
stress = df[STRESS].to_numpy()
top = stress.max()

# Elastic modulus: slope of the clean first segment; the elastic region ends where the curve leaves that line
modulus = (stress[1] - stress[0]) / (strain[1] - strain[0])
elastic_end = int(np.argmax(np.abs(stress - modulus * strain) > 1.0)) - 1

# Yield point: where the 0.2% offset line meets the curve (linear interpolation at the sign change)
gap = stress - modulus * (strain - OFFSET)
i = int(np.argmax(gap <= 0))
w = gap[i - 1] / (gap[i - 1] - gap[i])
yield_x = strain[i - 1] + w * (strain[i] - strain[i - 1])
yield_y = stress[i - 1] + w * (stress[i] - stress[i - 1])
offset_x = np.linspace(OFFSET, OFFSET + yield_y * 1.3 / modulus, 50)
offset_y = modulus * (offset_x - OFFSET)

# Ultimate tensile strength: the highest stress; fracture: the last row
peak = int(np.argmax(stress))
uts_x, uts_y = strain[peak], stress[peak]
fracture_x, fracture_y = strain[-1], stress[-1]

# Region label positions follow the curve
hardening_x = 0.55 * uts_x
necking_x = (uts_x + fracture_x) / 2
x_max = strain.max()
x_pad = 0.03 * x_max
y_pad = 0.025 * top

fig = go.Figure()

# Main stress-strain curve — Imprint position 1 (brand green)
fig.add_trace(
    go.Scatter(
        x=df[STRAIN],
        y=df[STRESS],
        mode="lines",
        line={"color": BRAND, "width": 3.5},
        name="Mild Steel",
        hovertemplate="Strain: %{x:.4f}<br>Stress: %{y:.1f} MPa<extra></extra>",
    )
)

# 0.2% offset line — Imprint position 3 (blue reference line)
fig.add_trace(
    go.Scatter(
        x=offset_x,
        y=offset_y,
        mode="lines",
        line={"color": BLUE, "width": 2, "dash": "dash"},
        name="0.2% Offset Line",
        hoverinfo="skip",
    )
)

# Yield point marker — amber (semantic: warning threshold)
fig.add_trace(
    go.Scatter(
        x=[yield_x],
        y=[yield_y],
        mode="markers",
        marker={"size": 14, "color": AMBER, "symbol": "diamond", "line": {"color": INK, "width": 1.5}},
        name="Yield Point",
        hovertemplate="Yield Point<br>Strain: %{x:.4f}<br>Stress: %{y:.1f} MPa<extra></extra>",
    )
)

# UTS marker — Imprint position 4 (ochre)
fig.add_trace(
    go.Scatter(
        x=[uts_x],
        y=[uts_y],
        mode="markers",
        marker={"size": 14, "color": OCHRE, "symbol": "star", "line": {"color": INK, "width": 1.5}},
        name="Ultimate Tensile Strength",
        hovertemplate="UTS<br>Strain: %{x:.4f}<br>Stress: %{y:.1f} MPa<extra></extra>",
    )
)

# Fracture point marker — Imprint position 5 / semantic red (failure)
fig.add_trace(
    go.Scatter(
        x=[fracture_x],
        y=[fracture_y],
        mode="markers",
        marker={"size": 14, "color": RED, "symbol": "x", "line": {"color": INK, "width": 2}},
        name="Fracture Point",
        hovertemplate="Fracture<br>Strain: %{x:.4f}<br>Stress: %{y:.1f} MPa<extra></extra>",
    )
)

# Young's modulus annotation — offset up-right to avoid crowding near the origin
fig.add_annotation(
    x=strain[elastic_end] * 0.45,
    y=modulus * strain[elastic_end] * 0.45,
    text=f"E = {modulus / 1000:.0f} GPa",
    showarrow=True,
    arrowhead=2,
    arrowcolor=BRAND,
    ax=60,
    ay=-35,
    font={"size": 12, "color": BRAND},
    bgcolor=PAGE_BG,
    borderpad=2,
)

# Yield point annotation — in the empty space above the curve; the arrow keeps the amber role
fig.add_annotation(
    x=yield_x,
    y=yield_y,
    text="Yield Point<br>(0.2% offset)",
    showarrow=True,
    arrowhead=2,
    arrowcolor=AMBER,
    ax=60,
    ay=-90,
    font={"size": 12, "color": INK_SOFT},
    borderpad=2,
)

# UTS annotation
fig.add_annotation(
    x=uts_x,
    y=uts_y,
    text=f"UTS = {uts_y:.0f} MPa",
    showarrow=True,
    arrowhead=2,
    arrowcolor=OCHRE,
    ax=-50,
    ay=-35,
    font={"size": 12, "color": OCHRE},
    bgcolor=PAGE_BG,
    borderpad=2,
)

# Fracture annotation
fig.add_annotation(
    x=fracture_x,
    y=fracture_y,
    text="Fracture",
    showarrow=True,
    arrowhead=2,
    arrowcolor=RED,
    ax=-55,
    ay=30,
    font={"size": 12, "color": RED},
    bgcolor=PAGE_BG,
    borderpad=2,
)

# Region labels — tertiary ink; Elastic sits right of the offset line, the others beside their curve part
fig.add_annotation(
    x=yield_x * 2,
    y=yield_y * 0.4,
    text="Elastic",
    xanchor="left",
    showarrow=False,
    font={"size": 11, "color": INK_MUTED},
)
fig.add_annotation(
    x=hardening_x,
    y=np.interp(hardening_x, strain, stress) - 0.1 * top,
    text="Strain Hardening",
    showarrow=False,
    font={"size": 11, "color": INK_MUTED},
)
fig.add_annotation(
    x=necking_x,
    y=np.interp(necking_x, strain, stress) - 0.1 * top,
    text="Necking",
    showarrow=False,
    font={"size": 11, "color": INK_MUTED},
)

# Title — mandatory format with length-aware font scaling
title = "Mild Steel Tensile Test · line-stress-strain · python · plotly · anyplot.ai"
title_fontsize = round(16 * 67 / max(67, len(title)))

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_fontsize, "color": INK}},
    xaxis={
        "title": {"text": STRAIN, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "mirror": False,
        "linecolor": INK_SOFT,
        "range": [-x_pad, x_max + x_pad],
    },
    yaxis={
        "title": {"text": STRESS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": True,
        "mirror": False,
        "linecolor": INK_SOFT,
        "range": [-y_pad, top * 1.15],
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.98,
        "y": 0.05,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    updatemenus=[
        {
            "type": "buttons",
            "direction": "right",
            "x": 1.0,
            "y": 1.09,
            "xanchor": "right",
            "yanchor": "top",
            "showactive": False,
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
            "font": {"color": INK_SOFT, "size": 10},
            "buttons": [
                {
                    "label": "Full Curve",
                    "method": "relayout",
                    "args": [{"xaxis.range": [-x_pad, x_max + x_pad], "yaxis.range": [-y_pad, top * 1.15]}],
                },
                {
                    "label": "Elastic Detail",
                    "method": "relayout",
                    "args": [
                        {"xaxis.range": [-0.05 * yield_x, 1.6 * yield_x], "yaxis.range": [-y_pad, 1.25 * yield_y]}
                    ],
                },
            ],
        }
    ],
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
    width=800,
    height=450,
)

# Save — 3200×1800 px landscape (width=800 × scale=4, height=450 × scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
