""" anyplot.ai
wireframe-3d-basic: Basic 3D Wireframe Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os
import sys


# Prevent self-import: this file is named altair.py, so remove its directory
# from sys.path before importing the altair package.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p and os.path.abspath(p) != _this_dir]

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

# Imprint palette (diverging ramp uses positions 5 and 3 around a theme-adaptive grey for marks)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DIV_MARKS_RANGE = [IMPRINT_PALETTE[4], "#6B6A63" if THEME == "light" else "#686762", IMPRINT_PALETTE[2]]

# Constants
ELEVATION, AZIMUTH = 30, 45  # viewing angle the spec suggests


def isometric_projection(x, y, z):
    """Project 3D coordinates to 2D using an isometric view."""
    el_rad, az_rad = np.radians(ELEVATION), np.radians(AZIMUTH)
    x_2d = x * np.cos(az_rad) - y * np.sin(az_rad)
    y_2d = (x * np.sin(az_rad) + y * np.cos(az_rad)) * np.sin(el_rad) + z * np.cos(el_rad)
    return x_2d, y_2d


# Columns: set these to your table's column names
X = "X"  # role: x
Y = "Y"  # role: y
Z = "Z"  # role: z

# Data: replace this block with your own table of grid points, one row per (x, y) vertex
grid_size = 30
x_vals = np.linspace(-5, 5, grid_size)
y_vals = np.linspace(-5, 5, grid_size)
X_grid, Y_grid = np.meshgrid(x_vals, y_vals)
df = pd.DataFrame({X: X_grid.ravel(), Y: Y_grid.ravel(), Z: np.sin(np.sqrt(X_grid**2 + Y_grid**2)).ravel()})

# Plot: reads only df and the constants above
x_axis_vals = np.sort(df[X].unique())
y_axis_vals = np.sort(df[Y].unique())
grid = df.pivot_table(index=Y, columns=X, values=Z, sort=True)
Z_grid = grid.to_numpy()
X_grid, Y_grid = np.meshgrid(grid.columns.to_numpy(), grid.index.to_numpy())
x_proj, y_proj = isometric_projection(X_grid, Y_grid, Z_grid)

# Wireframe edges: one segment between every pair of neighbouring vertices, in both grid directions
segments = []
for a_x, a_y, a_z, b_x, b_y, b_z in (
    (x_proj[:, :-1], y_proj[:, :-1], Z_grid[:, :-1], x_proj[:, 1:], y_proj[:, 1:], Z_grid[:, 1:]),
    (x_proj[:-1, :], y_proj[:-1, :], Z_grid[:-1, :], x_proj[1:, :], y_proj[1:, :], Z_grid[1:, :]),
):
    segments.append(
        pd.DataFrame(
            {
                "x_proj": a_x.ravel(),
                "y_proj": a_y.ravel(),
                "x_proj_next": b_x.ravel(),
                "y_proj_next": b_y.ravel(),
                Z: ((a_z + b_z) / 2).ravel(),
            }
        )
    )
mesh_df = pd.concat(segments, ignore_index=True).dropna()

# Reference axes sit outside the mesh footprint; Z gets its own, farther-out corner
x_lo, x_hi = x_axis_vals.min(), x_axis_vals.max()
y_lo, y_hi = y_axis_vals.min(), y_axis_vals.max()
z_lo, z_hi = np.nanmin(Z_grid), np.nanmax(Z_grid)
x_span, y_span, z_span = x_hi - x_lo, y_hi - y_lo, z_hi - z_lo
x_off = x_lo - 0.3 * x_span
y_off = y_lo - 0.3 * y_span
x_off_z = x_lo - 0.55 * x_span
y_off_z = y_lo - 0.55 * y_span


def tick_values(lo, hi):
    return [lo, (lo + hi) / 2, hi]


def fmt(v):
    return f"{round(v, 1) + 0:g}"


def segment(p0, p1):
    (xa, ya), (xb, yb) = isometric_projection(*p0), isometric_projection(*p1)
    return {"x_proj": xa, "y_proj": ya, "x_proj_next": xb, "y_proj_next": yb}


axis_df = pd.DataFrame(
    [
        segment((x_lo, y_off, 0), (x_hi, y_off, 0)),
        segment((x_off, y_lo, 0), (x_off, y_hi, 0)),
        segment((x_off_z, y_off_z, z_lo - 0.15 * z_span), (x_off_z, y_off_z, z_hi + 0.15 * z_span)),
    ]
)


def point(p, label):
    xp, yp = isometric_projection(*p)
    return {"x_proj": xp, "y_proj": yp, "label": label}


ticks_df = pd.DataFrame(
    [point((t, y_off, 0), fmt(t)) for t in tick_values(x_lo, x_hi)]
    + [point((x_off, t, 0), fmt(t)) for t in tick_values(y_lo, y_hi)]
)
z_ticks_df = pd.DataFrame([point((x_off_z, y_off_z, t), fmt(t)) for t in tick_values(z_lo, z_hi)])
axis_names_df = pd.DataFrame([point((x_hi + 0.13 * x_span, y_off, 0), X), point((x_off, y_hi + 0.13 * y_span, 0), Y)])
z_name_df = pd.DataFrame([point((x_off_z, y_off_z, z_hi + 0.3 * z_span), Z)])

title = "wireframe-3d-basic · python · altair · anyplot.ai"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
XP = alt.X("x_proj:Q", axis=None)
YP = alt.Y("y_proj:Q", axis=None)

# Height (Z) mapped through the Imprint diverging ramp: the surface oscillates around 0
mesh = (
    alt.Chart(mesh_df)
    .mark_line(strokeWidth=1.1, opacity=0.75)
    .encode(
        x=XP,
        y=YP,
        x2="x_proj_next:Q",
        y2="y_proj_next:Q",
        color=alt.Color(
            Z.translate(ESCAPE),
            type="quantitative",
            scale=alt.Scale(range=DIV_MARKS_RANGE, domainMid=0, interpolate="rgb"),
            title=f"Height ({Z})",
        ),
    )
)

axes = (
    alt.Chart(axis_df)
    .mark_line(strokeWidth=1.5, color=INK_SOFT, opacity=0.6)
    .encode(x=XP, y=YP, x2="x_proj_next:Q", y2="y_proj_next:Q")
)

# X/Y ticks hang below their axis (dy); Z ticks sit left of the near-vertical axis (dx)
tick_labels = alt.Chart(ticks_df).mark_text(fontSize=10, color=INK_SOFT, dy=18).encode(x=XP, y=YP, text="label:N")
z_tick_labels = alt.Chart(z_ticks_df).mark_text(fontSize=10, color=INK_SOFT, dx=-20).encode(x=XP, y=YP, text="label:N")
axis_names = (
    alt.Chart(axis_names_df)
    .mark_text(fontSize=13, fontWeight="bold", color=INK, dy=16)
    .encode(x=XP, y=YP, text="label:N")
)
z_axis_name = (
    alt.Chart(z_name_df).mark_text(fontSize=13, fontWeight="bold", color=INK, dx=-16).encode(x=XP, y=YP, text="label:N")
)

chart = (
    alt.layer(mesh, axes, tick_labels, z_tick_labels, axis_names, z_axis_name)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title, fontSize=16),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        padding=10,
    )
)

# Save PNG, then fit to the exact canvas without cropping
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML
chart.save(f"plot-{THEME}.html")
