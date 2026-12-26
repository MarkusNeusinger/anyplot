""" anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: plotly 7.1.0 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.18)" if THEME == "light" else "rgba(240,239,232,0.18)"

# Imprint marks ramp (lines on the page): ordered energy levels take steps of one ramp
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
ENERGY = "Proton energy"  # role: color
X = "Distance along the field (m)"  # role: x
Y = "Sideways (m)"  # role: y
Z = "Height (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("paths.csv")
# Three protons in a 5 mT field along x, each starting at 80 degrees to the field and turning six times
CHARGE = 1.602176634e-19  # C
MASS = 1.67262192e-27  # kg
FIELD = 5e-3  # T, along +x
PITCH = np.radians(80)
TURNS = 6
ENERGIES_EV = [25, 100, 225]
SIDEWAYS_OFFSETS = [-1.0, 0.0, 1.0]  # m, side-by-side lanes so the loops stay apart

gyro_rate = CHARGE * FIELD / MASS  # rad/s
time = np.linspace(0, TURNS * 2 * np.pi / gyro_rate, 721)
frames = []
for energy, lane in zip(ENERGIES_EV, SIDEWAYS_OFFSETS, strict=True):
    speed = np.sqrt(2 * energy * CHARGE / MASS)
    radius = speed * np.sin(PITCH) / gyro_rate
    # A proton turns clockwise when the field points at the viewer: angle falls with time
    frames.append(
        pd.DataFrame(
            {
                ENERGY: f"{energy} eV",
                X: speed * np.cos(PITCH) * time,
                Y: lane + radius * np.cos(gyro_rate * time),
                Z: -radius * np.sin(gyro_rate * time),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
title = "Protons in a Magnetic Field · line-3d-trajectory · python · plotly · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

groups = df.groupby(ENERGY, sort=False)
steps = sample_colorscale(SEQ_MARKS, np.linspace(0, 1, groups.ngroups))
fig = go.Figure()
for i, (name, rows) in enumerate(groups):
    fig.add_trace(
        go.Scatter3d(
            x=rows[X],
            y=rows[Y],
            z=rows[Z],
            mode="lines",
            name=str(name),
            line={"color": steps[i], "width": 4},
            hovertemplate=(f"{name}<br>{X}: %{{x:.2f}}<br>{Y}: %{{y:.2f}}<br>{Z}: %{{z:.2f}}<extra></extra>"),
        )
    )

fig.update_scenes(
    xaxis_title={"text": X, "font": {"size": 12, "color": INK}},
    yaxis_title={"text": Y, "font": {"size": 12, "color": INK}},
    zaxis_title={"text": Z, "font": {"size": 12, "color": INK}},
    xaxis_tickfont={"size": 10, "color": INK_SOFT},
    yaxis_tickfont={"size": 10, "color": INK_SOFT},
    zaxis_tickfont={"size": 10, "color": INK_SOFT},
    xaxis_gridcolor=GRID,
    yaxis_gridcolor=GRID,
    zaxis_gridcolor=GRID,
    xaxis_zerolinecolor=GRID,
    yaxis_zerolinecolor=GRID,
    zaxis_zerolinecolor=GRID,
    xaxis_linecolor=INK_SOFT,
    yaxis_linecolor=INK_SOFT,
    zaxis_linecolor=INK_SOFT,
    xaxis_showbackground=True,
    yaxis_showbackground=True,
    zaxis_showbackground=True,
    xaxis_backgroundcolor=PAGE_BG,
    yaxis_backgroundcolor=PAGE_BG,
    zaxis_backgroundcolor=PAGE_BG,
    camera={"eye": {"x": 1.05, "y": 1.45, "z": 0.85}, "center": {"x": 0, "y": 0, "z": -0.3}},
    aspectmode="data",
)

fig.update_layout(
    autosize=False,
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "x": 0.02,
        "y": 0.95,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK},
        "title": {"text": ENERGY, "font": {"size": 10, "color": INK}},
    },
    margin={"l": 20, "r": 20, "t": 60, "b": 20},
    hovermode="closest",
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", config={"displayModeBar": False})
