"""anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — curve + scientific annotation colors
BRAND = "#009E73"  # brand green — main reaction curve (Imprint position 1)
EA_COLOR = "#4467A3"  # blue — activation energy (Imprint position 3, kinetic)
DH_COLOR = "#BD8233"  # ochre — enthalpy change (Imprint position 4, thermodynamic)
FILL_COLOR = "rgba(0,158,115,0.10)" if THEME == "light" else "rgba(0,158,115,0.15)"

# Columns: set these to your table's column names
REACTION_COORD = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Potential Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
reactant_energy = 50.0
transition_energy = 120.0
product_energy = 20.0
peak_pos = 0.4
coord = np.linspace(0, 1, 500)
smooth_step = 3 * coord**2 - 2 * coord**3
baseline = reactant_energy + (product_energy - reactant_energy) * smooth_step
gauss = np.exp(-((coord - peak_pos) ** 2) / (2 * 0.018))
gauss = gauss - gauss[0] * (1 - coord) - gauss[-1] * coord  # tails vanish: ends stay on the stated levels
peak_i = int(np.argmax(gauss))
bump = (transition_energy - baseline[peak_i]) * gauss / gauss[peak_i]
df = pd.DataFrame({REACTION_COORD: coord, ENERGY: baseline + bump})

# Plot
reaction_coord = df[REACTION_COORD].to_numpy()
energy = df[ENERGY].to_numpy()
peak_idx = int(np.argmax(energy))
reactant_level = energy[0]
product_level = energy[-1]
peak_level = energy[peak_idx]
peak_x = reaction_coord[peak_idx]
x_min, x_span = reaction_coord.min(), np.ptp(reaction_coord)
ea_x = x_min + 0.14 * x_span
dh_x = x_min + 0.88 * x_span
ea_value = peak_level - reactant_level
dh_value = product_level - reactant_level

fig = go.Figure()

# Filled area under curve with brand green tint
fig.add_trace(
    go.Scatter(
        x=reaction_coord,
        y=energy,
        mode="lines",
        line={"color": "rgba(0,0,0,0)", "width": 0},
        fill="tozeroy",
        fillcolor=FILL_COLOR,
        showlegend=False,
        hoverinfo="skip",
    )
)

# Main reaction energy curve
fig.add_trace(
    go.Scatter(
        x=reaction_coord,
        y=energy,
        mode="lines",
        line={"color": BRAND, "width": 4, "shape": "spline"},
        showlegend=False,
        hovertemplate="Reaction Coordinate: %{x:.2f}<br>Energy: %{y:.1f} kJ/mol<extra></extra>",
    )
)

# Transition state peak marker dot
fig.add_trace(
    go.Scatter(
        x=[reaction_coord[peak_idx]],
        y=[energy[peak_idx]],
        mode="markers",
        marker={"color": BRAND, "size": 12, "symbol": "circle", "line": {"color": PAGE_BG, "width": 2}},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Horizontal dashed lines at reactant and product energy levels
for x0, x1, y_level in [
    (x_min - 0.05 * x_span, x_min + 0.28 * x_span, reactant_level),
    (x_min + 0.72 * x_span, x_min + 1.05 * x_span, product_level),
]:
    fig.add_shape(
        type="line", x0=x0, x1=x1, y0=y_level, y1=y_level, line={"color": INK_SOFT, "width": 1.5, "dash": "dash"}
    )

# Reference dotted line at reactant level on ΔH side
fig.add_shape(
    type="line",
    x0=dh_x - 0.06 * x_span,
    x1=dh_x + 0.06 * x_span,
    y0=reactant_level,
    y1=reactant_level,
    line={"color": INK_SOFT, "width": 1, "dash": "dot"},
)

# Reference dotted line at transition state level for Ea
fig.add_shape(
    type="line",
    x0=ea_x - 0.02 * x_span,
    x1=peak_x + 0.08 * x_span,
    y0=peak_level,
    y1=peak_level,
    line={"color": INK_SOFT, "width": 1, "dash": "dot"},
)

# Activation energy (Ea) double-headed arrow
fig.add_shape(type="line", x0=ea_x, y0=reactant_level, x1=ea_x, y1=peak_level, line={"color": EA_COLOR, "width": 2.5})
fig.add_annotation(
    x=ea_x,
    y=peak_level,
    ax=0,
    ay=-14,
    text="",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.5,
    arrowwidth=2.5,
    arrowcolor=EA_COLOR,
)
fig.add_annotation(
    x=ea_x,
    y=reactant_level,
    ax=0,
    ay=14,
    text="",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.5,
    arrowwidth=2.5,
    arrowcolor=EA_COLOR,
)
fig.add_annotation(
    x=ea_x,
    y=(reactant_level + peak_level) / 2,
    text=f"<b>E<sub>a</sub> = {ea_value:.0f} kJ/mol</b>",
    showarrow=False,
    xanchor="right",
    xshift=-14,
    font={"size": 14, "color": EA_COLOR, "family": "Arial, sans-serif"},
)

# Enthalpy change (ΔH) double-headed arrow
fig.add_shape(
    type="line", x0=dh_x, y0=product_level, x1=dh_x, y1=reactant_level, line={"color": DH_COLOR, "width": 2.5}
)
fig.add_annotation(
    x=dh_x,
    y=reactant_level,
    ax=0,
    ay=-14,
    text="",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.5,
    arrowwidth=2.5,
    arrowcolor=DH_COLOR,
)
fig.add_annotation(
    x=dh_x,
    y=product_level,
    ax=0,
    ay=14,
    text="",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.5,
    arrowwidth=2.5,
    arrowcolor=DH_COLOR,
)
fig.add_annotation(
    x=dh_x,
    y=(reactant_level + product_level) / 2,
    text=f"<b>ΔH = {dh_value:.0f} kJ/mol</b>".replace("-", "−"),
    showarrow=False,
    xanchor="left",
    xshift=14,
    font={"size": 14, "color": DH_COLOR, "family": "Arial, sans-serif"},
)

# Labels — Reactants, Transition State, Products
fig.add_annotation(
    x=x_min + 0.02 * x_span,
    y=reactant_level,
    text=f"<b>Reactants</b><br>{reactant_level:.0f} kJ/mol",
    showarrow=False,
    yshift=34,
    xanchor="left",
    font={"size": 14, "color": INK, "family": "Arial, sans-serif"},
)

fig.add_annotation(
    x=peak_x,
    y=peak_level,
    text=f"<b>Transition State</b><br>{peak_level:.0f} kJ/mol",
    showarrow=True,
    ay=-55,
    ax=45,
    arrowhead=2,
    arrowsize=1,
    arrowwidth=1.5,
    arrowcolor=INK_SOFT,
    font={"size": 14, "color": INK, "family": "Arial, sans-serif"},
)

fig.add_annotation(
    x=x_min + 0.84 * x_span,
    y=product_level,
    text=f"<b>Products</b><br>{product_level:.0f} kJ/mol",
    showarrow=False,
    yshift=-32,
    xanchor="right",
    font={"size": 14, "color": INK, "family": "Arial, sans-serif"},
)

# Title — length 55 chars < 67 baseline, no scaling needed
title = "line-reaction-coordinate · python · plotly · anyplot.ai"
title_len = len(title)
title_fontsize = round(16 * (67 / title_len)) if title_len > 67 else 16

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial, sans-serif", "color": INK},
    title={
        "text": title,
        "font": {"size": title_fontsize, "family": "Arial, sans-serif", "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {
            "text": REACTION_COORD,
            "font": {"size": 12, "family": "Arial, sans-serif", "color": INK},
            "standoff": 15,
        },
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showticklabels": False,
        "zeroline": False,
        "range": [x_min - 0.08 * x_span, x_min + 1.08 * x_span],
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
    },
    yaxis={
        "title": {"text": ENERGY, "font": {"size": 12, "family": "Arial, sans-serif", "color": INK}, "standoff": 10},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "range": [0, peak_level * 7 / 6],
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "dtick": 20,
    },
    margin={"l": 85, "r": 40, "t": 80, "b": 65},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
