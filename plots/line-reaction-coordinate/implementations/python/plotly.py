""" anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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
REACTION_COORDINATE = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Potential Energy (kJ/mol)"  # role: energy

# Data — single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
# (replace with your own table, for example df = pd.read_csv("profile.csv"))
coordinate = np.linspace(0, 1, 500)
smooth_step = 3 * coordinate**2 - 2 * coordinate**3
baseline = 50.0 + (20.0 - 50.0) * smooth_step
bump = np.exp(-((coordinate - 0.4) ** 2) / (2 * 0.018))
bump = bump - (bump[0] + (bump[-1] - bump[0]) * coordinate)  # tails removed: the curve starts and ends on its levels
bump = bump * (120.0 - baseline[np.argmax(bump)]) / bump.max()
df = pd.DataFrame({REACTION_COORDINATE: coordinate, ENERGY: baseline + bump})

# Plot
x_start, x_end = df[REACTION_COORDINATE].min(), df[REACTION_COORDINATE].max()
span = x_end - x_start
peak_idx = int(df[ENERGY].idxmax())
peak_x = df[REACTION_COORDINATE][peak_idx]
reactant_energy = df[ENERGY].iloc[0]
product_energy = df[ENERGY].iloc[-1]
transition_energy = df[ENERGY][peak_idx]
activation_energy = transition_energy - reactant_energy
enthalpy_change = product_energy - reactant_energy
energy_top = np.ceil(transition_energy * 1.1 / 20) * 20
ea_x = x_start + 0.14 * span
dh_x = x_start + 0.88 * span

fig = go.Figure()

# Filled area under curve with brand green tint
fig.add_trace(
    go.Scatter(
        x=df[REACTION_COORDINATE],
        y=df[ENERGY],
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
        x=df[REACTION_COORDINATE],
        y=df[ENERGY],
        mode="lines",
        line={"color": BRAND, "width": 4, "shape": "spline"},
        showlegend=False,
        hovertemplate="Reaction Coordinate: %{x:.2f}<br>Energy: %{y:.1f} kJ/mol<extra></extra>",
    )
)

# Transition state peak marker dot
fig.add_trace(
    go.Scatter(
        x=[peak_x],
        y=[transition_energy],
        mode="markers",
        marker={"color": BRAND, "size": 12, "symbol": "circle", "line": {"color": PAGE_BG, "width": 2}},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Horizontal dashed lines at reactant and product energy levels
for x0, x1, y_level in [
    (x_start - 0.05 * span, x_start + 0.28 * span, reactant_energy),
    (x_start + 0.72 * span, x_end + 0.05 * span, product_energy),
]:
    fig.add_shape(
        type="line", x0=x0, x1=x1, y0=y_level, y1=y_level, line={"color": INK_SOFT, "width": 1.5, "dash": "dash"}
    )

# Reference dotted lines: reactant level on the ΔH side, transition state level for Ea
for x0, x1, y_level in [
    (x_start + 0.82 * span, x_start + 0.94 * span, reactant_energy),
    (ea_x - 0.02 * span, peak_x + 0.08 * span, transition_energy),
]:
    fig.add_shape(
        type="line", x0=x0, x1=x1, y0=y_level, y1=y_level, line={"color": INK_SOFT, "width": 1, "dash": "dot"}
    )

# Double-headed arrows: activation energy (Ea) and enthalpy change (ΔH)
for arrow_x, y_from, y_to, color, label, side, shift in [
    (
        ea_x,
        reactant_energy,
        transition_energy,
        EA_COLOR,
        f"<b>E<sub>a</sub> = {activation_energy:.0f} kJ/mol</b>",
        "right",
        -14,
    ),
    (
        dh_x,
        reactant_energy,
        product_energy,
        DH_COLOR,
        f"<b>ΔH = {enthalpy_change:.0f} kJ/mol</b>".replace("-", "−"),
        "left",
        14,
    ),
]:
    fig.add_annotation(
        x=arrow_x,
        y=y_to,
        ax=arrow_x,
        ay=y_from,
        axref="x",
        ayref="y",
        text="",
        showarrow=True,
        arrowside="end+start",
        arrowhead=2,
        arrowsize=1.5,
        arrowwidth=2.5,
        arrowcolor=color,
    )
    fig.add_annotation(
        x=arrow_x,
        y=(y_from + y_to) / 2,
        text=label,
        showarrow=False,
        xanchor=side,
        xshift=shift,
        font={"size": 12, "color": color, "family": "Arial, sans-serif"},
    )

# Labels — Reactants, Transition State, Products
fig.add_annotation(
    x=x_start + 0.02 * span,
    y=reactant_energy,
    text=f"<b>Reactants</b><br>{reactant_energy:.0f} kJ/mol",
    showarrow=False,
    yshift=34,
    xanchor="left",
    font={"size": 12, "color": INK, "family": "Arial, sans-serif"},
)

fig.add_annotation(
    x=peak_x,
    y=transition_energy,
    text=f"<b>Transition State</b><br>{transition_energy:.0f} kJ/mol",
    showarrow=True,
    ay=-55,
    ax=45,
    arrowhead=2,
    arrowsize=1,
    arrowwidth=1.5,
    arrowcolor=INK_SOFT,
    font={"size": 12, "color": INK, "family": "Arial, sans-serif"},
)

fig.add_annotation(
    x=x_end - 0.02 * span,
    y=product_energy,
    text=f"<b>Products</b><br>{product_energy:.0f} kJ/mol",
    showarrow=False,
    yshift=-22,
    xanchor="right",
    font={"size": 12, "color": INK, "family": "Arial, sans-serif"},
)

title = "line-reaction-coordinate · python · plotly · anyplot.ai"

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial, sans-serif", "color": INK},
    title={
        "text": title,
        "font": {"size": 16, "family": "Arial, sans-serif", "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {
            "text": REACTION_COORDINATE,
            "font": {"size": 12, "family": "Arial, sans-serif", "color": INK},
            "standoff": 15,
        },
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showticklabels": False,
        "zeroline": False,
        "range": [x_start - 0.08 * span, x_end + 0.08 * span],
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
        "range": [0, energy_top],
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
