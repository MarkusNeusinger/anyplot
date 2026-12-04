""" anyplot.ai
campbell-basic: Campbell Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per mode in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CRITICAL_COLOR = "#AE3030"  # semantic red for resonance

# Constants
ENGINE_ORDERS = [1, 2, 3]  # excitation orders drawn as lines from the origin
LINE_DASHES = ["solid", "dash", "dot", "dashdot"]  # second cue besides hue, cycled per mode

# Columns: set these to your table's column names
SPEED = "Rotational Speed (RPM)"  # role: speed
MODES = ["1st Bending", "2nd Bending", "1st Torsional", "Axial"]  # role: frequency_mode_
ENGINE_ORDER = "EO"  # role: engine_order
CRITICAL_SPEEDS = "Critical Speed"  # role: critical_speeds
FREQUENCY = "Frequency (Hz)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("modes.csv")
rpm = np.linspace(0, 4000, 80)
df = pd.DataFrame(
    {
        SPEED: rpm,
        MODES[0]: 22 + 0.004 * rpm + np.sin(rpm / 1200) * 1.2,
        MODES[1]: 48 - 0.003 * rpm + np.cos(rpm / 1800) * 1.4,
        MODES[2]: 70 + 0.0005 * rpm,
        MODES[3]: 92 - 0.002 * rpm + np.sin(rpm / 1000) * 2.0,
    }
)

# Plot: reads only df and the constants above
speed = df[SPEED].to_numpy()
y_top = float(df[MODES].max().max()) * 1.12

# Critical speeds: sign changes of (mode - engine order line), interpolated linearly
critical_speeds, critical_freqs, critical_labels = [], [], []
for order in ENGINE_ORDERS:
    eo_freq = order * speed / 60
    for mode in MODES:
        diff = df[mode].to_numpy() - eo_freq
        for idx in np.where(np.diff(np.sign(diff)))[0]:
            frac = abs(diff[idx]) / (abs(diff[idx]) + abs(diff[idx + 1]))
            crit_rpm = speed[idx] + frac * (speed[idx + 1] - speed[idx])
            critical_speeds.append(crit_rpm)
            critical_freqs.append(order * crit_rpm / 60)
            critical_labels.append(f"{mode} × {order}x")

fig = go.Figure()

# Shaded zones around the three highest-frequency critical speeds
for i in np.argsort(critical_freqs)[::-1][:3]:
    fig.add_vrect(
        x0=critical_speeds[i] - 40,
        x1=critical_speeds[i] + 40,
        fillcolor="rgba(174,48,48,0.08)",
        line_width=0,
        layer="below",
    )

# Natural frequency curves
for i, mode in enumerate(MODES):
    fig.add_trace(
        go.Scatter(
            x=speed,
            y=df[mode],
            mode="lines",
            name=mode,
            line={"color": IMPRINT_PALETTE[i], "width": 3.5, "dash": LINE_DASHES[i % len(LINE_DASHES)]},
            hovertemplate=f"<b>{mode}</b><br>Speed: %{{x:.0f}} RPM<br>Freq: %{{y:.1f}} Hz<extra></extra>",
        )
    )

# Engine order lines, clipped where they leave the plot, with a direct label near their upper end
for order in ENGINE_ORDERS:
    eo_y = order * speed / 60
    visible = eo_y <= y_top
    fig.add_trace(
        go.Scatter(
            x=speed[visible],
            y=eo_y[visible],
            mode="lines",
            name=f"{ENGINE_ORDER} {order}x",
            line={"color": INK_SOFT, "width": 2, "dash": "dash"},
            hovertemplate=f"<b>EO {order}x</b><br>Speed: %{{x:.0f}} RPM<br>Freq: %{{y:.1f}} Hz<extra></extra>",
        )
    )
    # The steepest order labels left of its line, between two crossings, so its chip clears every curve and marker
    steepest = order == max(ENGINE_ORDERS)
    label_idx = np.where(visible)[0][int(visible.sum() * (0.78 if steepest else 0.9)) - 1]
    fig.add_annotation(
        x=speed[label_idx],
        y=eo_y[label_idx],
        text=f"<b>{order}x</b>",
        showarrow=False,
        xanchor="right" if steepest else "left",
        yanchor="bottom",
        xshift=-8 if steepest else 8,
        yshift=4,
        font={"size": 11, "color": INK_SOFT},
        bgcolor=ELEVATED_BG,
        borderpad=2,
    )

# Critical speed markers
fig.add_trace(
    go.Scatter(
        x=critical_speeds,
        y=critical_freqs,
        mode="markers",
        name=CRITICAL_SPEEDS,
        marker={"size": 14, "color": CRITICAL_COLOR, "symbol": "diamond", "line": {"width": 2, "color": PAGE_BG}},
        customdata=critical_labels,
        hovertemplate="<b>Critical Speed</b><br>%{customdata}<br>Speed: %{x:.0f} RPM<br>Freq: %{y:.1f} Hz<extra></extra>",
    )
)

# Style
title = "campbell-basic · python · plotly · anyplot.ai"
axis_style = {
    "tickfont": {"size": 10, "color": INK_SOFT},
    "showgrid": True,
    "gridcolor": GRID,
    "gridwidth": 1,
    "zeroline": False,
    "showline": True,
    "linecolor": INK_SOFT,
    "linewidth": 1,
}

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        **axis_style,
        "title": {"text": SPEED, "font": {"size": 12, "color": INK}, "standoff": 10},
        "range": [0, speed.max() * 1.02],
    },
    yaxis={
        **axis_style,
        "title": {"text": FREQUENCY, "font": {"size": 12, "color": INK}, "standoff": 10},
        "range": [0, y_top],
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "x": 0.5,
        "y": -0.2,
        "xanchor": "center",
        "yanchor": "top",
        "itemsizing": "constant",
    },
    margin={"l": 80, "r": 40, "t": 60, "b": 90},
    hovermode="closest",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
