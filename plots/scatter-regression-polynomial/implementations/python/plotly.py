"""anyplot.ai
scatter-regression-polynomial: Scatter Plot with Polynomial Regression
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette - first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TEMPERATURE = "Outdoor Temperature (°C)"  # role: x
ENERGY = "Energy Consumption (kWh/day)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("energy.csv")
# Heating/cooling season: consumption follows a U-shaped curve (heating in winter, cooling in summer)
np.random.seed(42)
_temp = np.linspace(-10, 40, 100)
df = pd.DataFrame({TEMPERATURE: _temp, ENERGY: 0.12 * (_temp - 15) ** 2 + 30 + np.random.normal(0, 5, len(_temp))})

# Plot
outdoor_temp = df[TEMPERATURE].to_numpy()
energy_consumption = df[ENERGY].to_numpy()

# Polynomial regression (degree 2 - quadratic, capturing the U-shaped curve)
valid = ~(np.isnan(outdoor_temp) | np.isnan(energy_consumption))  # rows with a missing value stay out of the fit
coeffs = np.polyfit(outdoor_temp[valid], energy_consumption[valid], 2)
poly = np.poly1d(coeffs)
x_fit = np.linspace(np.nanmin(outdoor_temp), np.nanmax(outdoor_temp), 200)
y_fit = poly(x_fit)

# Calculate R²
residuals = energy_consumption[valid] - poly(outdoor_temp[valid])
ss_res = np.sum(residuals**2)
ss_tot = np.sum((energy_consumption[valid] - np.mean(energy_consumption[valid])) ** 2)
r_squared = 1 - (ss_res / ss_tot)

# Band of ±1.96 residual standard deviations around the fit (a prediction-style band)
residual_std = np.std(residuals)
y_upper = y_fit + 1.96 * residual_std
y_lower = y_fit - 1.96 * residual_std

# Format polynomial equation with explicit sign handling (avoids "+ -3.63x")
a, b, c = coeffs
sign_b = "-" if b < 0 else "+"
sign_c = "-" if c < 0 else "+"
equation = f"y = {a:.4f}x² {sign_b} {abs(b):.2f}x {sign_c} {abs(c):.1f}"

# Curve vertex - the "balance point" temperature where energy use is minimized
vertex_x = -b / (2 * a)
vertex_y = poly(vertex_x)

# Create figure
fig = go.Figure()

# Residual band (drawn first so it sits behind the scatter and fit line)
fig.add_trace(
    go.Scatter(
        x=np.concatenate([x_fit, x_fit[::-1]]),
        y=np.concatenate([y_upper, y_lower[::-1]]),
        fill="toself",
        fillcolor="rgba(196, 117, 253, 0.15)",
        line={"width": 0},
        hoverinfo="skip",
        name="95% band (±1.96 σ residual)",
    )
)

# Scatter points with brand color
fig.add_trace(
    go.Scatter(
        x=outdoor_temp,
        y=energy_consumption,
        mode="markers",
        name="Measured Data",
        marker={"size": 10, "color": IMPRINT_PALETTE[0], "opacity": 0.6, "line": {"width": 1, "color": PAGE_BG}},
        hovertemplate="%{x:.1f}°C, %{y:.1f} kWh/day<extra></extra>",
    )
)

# Polynomial regression curve
fig.add_trace(
    go.Scatter(
        x=x_fit,
        y=y_fit,
        mode="lines",
        name="Polynomial Fit (degree 2)",
        line={"color": IMPRINT_PALETTE[1], "width": 3.5},
        hovertemplate="Fit: %{x:.1f}°C, %{y:.1f} kWh/day<extra></extra>",
    )
)

# Highlight the curve's minimum - the real-world "balance point" insight
fig.add_trace(
    go.Scatter(
        x=[vertex_x],
        y=[vertex_y],
        mode="markers",
        name="Balance Point",
        showlegend=False,
        marker={"size": 13, "symbol": "diamond", "color": INK, "line": {"width": 2, "color": IMPRINT_PALETTE[1]}},
        hovertemplate=f"Balance point: {vertex_x:.1f}°C, {vertex_y:.1f} kWh/day<extra></extra>",
    )
)

# Title fontsize scaled from the 16px/67-char baseline
title_text = (
    "Energy vs. Temperature: Quadratic Regression · scatter-regression-polynomial · python · plotly · anyplot.ai"
)
title_fontsize = max(round(16 * 67 / len(title_text)), 11)

# Layout with theme-adaptive chrome
fig.update_layout(
    autosize=False,
    title={"text": title_text, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": TEMPERATURE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": ENERGY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    legend={"font": {"size": 10, "color": INK_SOFT}, "x": 0.36, "y": 0.98, "bgcolor": ELEVATED_BG, "borderwidth": 0},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    annotations=[
        {
            "x": vertex_x,
            "y": vertex_y,
            "xref": "x",
            "yref": "y",
            "text": "Balance point",
            "showarrow": True,
            "arrowhead": 2,
            "arrowcolor": INK_SOFT,
            "ax": 0,
            "ay": -36,
            "font": {"size": 10, "color": INK},
            "bgcolor": ELEVATED_BG,
            "borderwidth": 0,
            "borderpad": 4,
        },
        {
            "x": 0.98,
            "y": 0.05,
            "xref": "paper",
            "yref": "paper",
            "text": f"R² = {r_squared:.4f}<br>{equation}",
            "showarrow": False,
            "font": {"size": 11, "color": INK},
            "bgcolor": ELEVATED_BG,
            "borderwidth": 0,
            "borderpad": 10,
            "xanchor": "right",
            "yanchor": "bottom",
        },
    ],
)

# Save as PNG and HTML with theme-suffixed filenames — canonical 3200×1800 canvas
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
