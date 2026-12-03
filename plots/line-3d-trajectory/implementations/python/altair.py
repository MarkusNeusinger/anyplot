"""anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-16
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous ramp for marks (lines on the page), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
AZIMUTH_DEG = 135
ELEVATION_DEG = 20

X = "X"  # role: x
Y = "Y"  # role: y
Z = "Z"  # role: z
TIME = "Time step"  # role: color

# Data - Lorenz attractor trajectory (chaotic system), Euler integration
sigma, rho, beta = 10.0, 28.0, 8.0 / 3.0
n_points = 1500
dt = 0.01
traj = np.zeros((n_points, 3))
traj[0] = (1.0, 1.0, 1.0)
for i in range(1, n_points):
    px, py, pz = traj[i - 1]
    traj[i] = (px + sigma * (py - px) * dt, py + (px * (rho - pz) - py) * dt, pz + (px * py - beta * pz) * dt)
df = pd.DataFrame({X: traj[:, 0], Y: traj[:, 1], Z: traj[:, 2], TIME: np.arange(n_points)})

# Plot


# Oblique projection: rotate around z (azimuth), tilt by elevation
def project(x, y, z):
    azim, elev = np.radians(AZIMUTH_DEG), np.radians(ELEVATION_DEG)
    x_rot = x * np.cos(azim) - y * np.sin(azim)
    y_rot = x * np.sin(azim) + y * np.cos(azim)
    return x_rot, y_rot * np.sin(elev) + z * np.cos(elev)


# One rule per path segment, colored by time step
u, v = project(df[X].to_numpy(), df[Y].to_numpy(), df[Z].to_numpy())
seg = pd.DataFrame({"u": u[:-1], "v": v[:-1], "u2": u[1:], "v2": v[1:]})
for col in (X, Y, Z, TIME):
    seg[col] = df[col].to_numpy()[:-1]

lo, hi = df[TIME].min(), df[TIME].max()
trajectory = (
    alt.Chart(seg)
    .mark_rule(strokeWidth=2.2, strokeCap="round", opacity=0.85)
    .encode(
        x=alt.X("u:Q", axis=None, scale=alt.Scale(zero=False, nice=False, padding=45)),
        y=alt.Y("v:Q", axis=None, scale=alt.Scale(zero=False, nice=False, padding=45)),
        x2="u2:Q",
        y2="v2:Q",
        color=alt.Color(
            TIME.translate(ESCAPE),
            type="quantitative",
            title=TIME,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
            ),
            legend=alt.Legend(titleFontSize=18, labelFontSize=16, gradientLength=300, gradientThickness=18),
        ),
        tooltip=[alt.Tooltip(c.translate(ESCAPE), type="quantitative", title=c, format=".2f") for c in (X, Y, Z)]
        + [alt.Tooltip(TIME.translate(ESCAPE), type="quantitative", title=TIME)],
    )
    .add_params(alt.selection_interval(bind="scales", encodings=["x", "y"]))
)

# Projected x, y, z axes from the lower corner of the data's bounding box
lows = df[[X, Y, Z]].min().to_numpy()
highs = df[[X, Y, Z]].max().to_numpy()
rows = []
for k, name in enumerate((X, Y, Z)):
    end = lows.copy()
    end[k] = lows[k] + 0.6 * (highs[k] - lows[k])
    (u0,), (v0,) = project(*lows[:, None])
    (u1,), (v1,) = project(*end[:, None])
    rows.append({"u": u0, "v": v0, "u2": u1, "v2": v1, "label": name})
axes_df = pd.DataFrame(rows)

axis_lines = (
    alt.Chart(axes_df)
    .mark_rule(strokeWidth=3, color=INK_SOFT)
    .encode(x=alt.X("u:Q", axis=None), y=alt.Y("v:Q", axis=None), x2="u2:Q", y2="v2:Q")
)
axis_labels = (
    alt.Chart(axes_df)
    .mark_text(fontSize=26, fontWeight="bold", color=INK, dy=-14)
    .encode(x="u2:Q", y="v2:Q", text="label:N")
)

chart = (
    alt.layer(axis_lines, trajectory, axis_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="Lorenz attractor · line-3d-trajectory · python · altair · anyplot.ai", fontSize=18, color=INK
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=10)
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
