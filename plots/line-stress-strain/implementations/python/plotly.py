"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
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
OFFSET = 0.002  # the 0.2% offset strain of the yield method (spec Notes)

# Columns: set these to your table's column names
STRAIN = "Engineering Strain"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# Mild steel tensile test simulation
np.random.seed(42)
modulus = 210000  # MPa
yield_stress = 250  # MPa
peak_stress = 400  # MPa
fracture_strain = 0.35
peak_strain = 0.22
yield_strain = yield_stress / modulus

# Elastic region (steep linear rise)
strain_elastic = np.linspace(0, yield_strain, 50)
stress_elastic = modulus * strain_elastic

# Yield plateau and early plastic deformation
strain_plateau = np.linspace(yield_strain, 0.02, 20)
stress_plateau = yield_stress + 5000 * (strain_plateau - yield_strain)

# Strain hardening (concave down curve toward UTS)
strain_hardening = np.linspace(0.02, peak_strain, 100)
t = (strain_hardening - 0.02) / (peak_strain - 0.02)
stress_hardening = stress_plateau[-1] + (peak_stress - stress_plateau[-1]) * (1 - (1 - t) ** 2)

# Necking (stress drops from UTS to fracture)
strain_necking = np.linspace(peak_strain, fracture_strain, 50)
t_neck = (strain_necking - peak_strain) / (fracture_strain - peak_strain)
stress_necking = peak_stress - (peak_stress - 310) * t_neck**1.5

strain = np.concatenate([strain_elastic, strain_plateau, strain_hardening, strain_necking])
stress = np.concatenate([stress_elastic, stress_plateau, stress_hardening, stress_necking])

# Slight noise for realism (elastic region stays clean for a precise slope)
noise = np.random.normal(0, 1.0, len(strain))
noise[:50] = 0
df = pd.DataFrame({STRAIN: strain, STRESS: np.maximum(stress + noise, 0)})

# Plot
x = df[STRAIN].to_numpy()
y = df[STRESS].to_numpy()

# Young's modulus: slope of the first rows (the elastic region)
slope = np.polyfit(x[:10], y[:10], 1)[0]

# Yield point: first crossing of the curve with the line parallel to the elastic slope, shifted by OFFSET
gap = y - slope * (x - OFFSET)
cross = int(np.argmax(gap <= 0))
frac = gap[cross - 1] / (gap[cross - 1] - gap[cross])
offset_yield_strain = x[cross - 1] + frac * (x[cross] - x[cross - 1])
offset_yield_stress = y[cross - 1] + frac * (y[cross] - y[cross - 1])
elastic_limit = offset_yield_stress / slope  # strain where the elastic line reaches the yield stress

# 0.2% offset line, drawn up to 1.3 x the yield stress
offset_line_strain = np.linspace(OFFSET, OFFSET + 1.3 * elastic_limit, 50)
offset_line_stress = slope * (offset_line_strain - OFFSET)

# Ultimate tensile strength: the highest stress; fracture: the last row
uts_row = int(np.argmax(y))
uts_strain, uts = x[uts_row], y[uts_row]
fracture_plot_strain, fracture_plot_stress = x[-1], y[-1]

# Axis limits from the data
x_range = [-0.03 * x.max(), 1.09 * x.max()]
y_range = [-0.025 * y.max(), 1.15 * y.max()]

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
        x=offset_line_strain,
        y=offset_line_stress,
        mode="lines",
        line={"color": BLUE, "width": 2, "dash": "dash"},
        name="0.2% Offset Line",
        hoverinfo="skip",
    )
)

# Yield point marker — amber (semantic: warning threshold)
fig.add_trace(
    go.Scatter(
        x=[offset_yield_strain],
        y=[offset_yield_stress],
        mode="markers",
        marker={"size": 14, "color": AMBER, "symbol": "diamond", "line": {"color": INK, "width": 1.5}},
        name="Yield Point",
        hovertemplate="Yield Point<br>Strain: %{x:.4f}<br>Stress: %{y:.1f} MPa<extra></extra>",
    )
)

# UTS marker — Imprint position 4 (ochre)
fig.add_trace(
    go.Scatter(
        x=[uts_strain],
        y=[uts],
        mode="markers",
        marker={"size": 14, "color": OCHRE, "symbol": "star", "line": {"color": INK, "width": 1.5}},
        name="Ultimate Tensile Strength",
        hovertemplate="UTS<br>Strain: %{x:.4f}<br>Stress: %{y:.1f} MPa<extra></extra>",
    )
)

# Fracture point marker — Imprint position 5 / semantic red (failure)
fig.add_trace(
    go.Scatter(
        x=[fracture_plot_strain],
        y=[fracture_plot_stress],
        mode="markers",
        marker={"size": 14, "color": RED, "symbol": "x", "line": {"color": INK, "width": 2}},
        name="Fracture Point",
        hovertemplate="Fracture<br>Strain: %{x:.4f}<br>Stress: %{y:.1f} MPa<extra></extra>",
    )
)

# Young's modulus annotation — offset up-right to avoid crowding near origin
fig.add_annotation(
    x=elastic_limit * 0.45,
    y=slope * elastic_limit * 0.45,
    text=f"E = {slope / 1000:.0f} GPa",
    showarrow=True,
    arrowhead=2,
    arrowcolor=BRAND,
    ax=60,
    ay=-35,
    font={"size": 12, "color": BRAND},
    bgcolor=PAGE_BG,
    borderpad=2,
)

# Yield point annotation — offset up-right to avoid overlap with E annotation
fig.add_annotation(
    x=offset_yield_strain,
    y=offset_yield_stress,
    text="Yield Point<br>(0.2% offset)",
    showarrow=True,
    arrowhead=2,
    arrowcolor=AMBER,
    ax=170,
    ay=5,
    font={"size": 12, "color": AMBER},
    bgcolor=PAGE_BG,
    borderpad=2,
)

# UTS annotation
fig.add_annotation(
    x=uts_strain,
    y=uts,
    text=f"UTS = {uts:.0f} MPa",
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
    x=fracture_plot_strain,
    y=fracture_plot_stress,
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

# Region labels — tertiary ink for structural readability
fig.add_annotation(
    x=0.045 * x.max(), y=0.1 * uts, text="Elastic", showarrow=False, font={"size": 11, "color": INK_MUTED}
)
fig.add_annotation(
    x=0.55 * uts_strain, y=0.8 * uts, text="Strain Hardening", showarrow=False, font={"size": 11, "color": INK_MUTED}
)
fig.add_annotation(
    x=(uts_strain + x.max()) / 2, y=1.075 * uts, text="Necking", showarrow=False, font={"size": 11, "color": INK_MUTED}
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
        "range": x_range,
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
        "range": y_range,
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
            "x": 0.0,
            "y": 1.10,
            "xanchor": "left",
            "yanchor": "top",
            "showactive": True,
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
            "font": {"color": INK_SOFT, "size": 10},
            "buttons": [
                {
                    "label": "Full Curve",
                    "method": "relayout",
                    "args": [{"xaxis.range": x_range, "yaxis.range": y_range}],
                },
                {
                    "label": "Elastic Detail",
                    "method": "relayout",
                    "args": [
                        {
                            "xaxis.range": [-0.05 * elastic_limit, 1.25 * elastic_limit],
                            "yaxis.range": [-0.04 * offset_yield_stress, 1.2 * offset_yield_stress],
                        }
                    ],
                },
            ],
        }
    ],
    margin={"l": 80, "r": 40, "t": 100, "b": 60},
    width=800,
    height=450,
)

# Save — 3200×1800 px landscape (width=800 × scale=4, height=450 × scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
