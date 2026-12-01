""" anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"


# Imprint palette: surface cells fill the plot, so the continuous ramp takes the fields stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Columns
EASTING = "Easting (km)"  # role: x
NORTHING = "Northing (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
# A smooth synthetic terrain (sum of Gaussian hills) over a 10x10 km tile, one row per grid point.
n_points = 45
easting = np.linspace(0, 10, n_points)
northing = np.linspace(0, 10, n_points)
X, Y = np.meshgrid(easting, northing)
# Each hill: (centre_x, centre_y, peak_height_m, spread); the last is a basin.
hills = [(3.0, 3.2, 720, 1.7), (7.0, 6.4, 540, 1.9), (5.2, 8.4, 360, 1.3), (8.4, 2.4, 300, 1.4), (4.6, 5.6, -220, 1.2)]
elevation = 480 + sum(
    height * np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * spread**2)) for cx, cy, height, spread in hills
)
df = pd.DataFrame({EASTING: X.ravel(), NORTHING: Y.ravel(), ELEVATION: elevation.ravel()})

# Plot
# Back to grids: rows are northing, columns are easting
grid = df.pivot_table(index=NORTHING, columns=EASTING, values=ELEVATION, sort=True)
X, Y = np.meshgrid(grid.columns.to_numpy(), grid.index.to_numpy())
elevation = grid.to_numpy()
n_rows, n_cols = elevation.shape
elev_min, elev_max = np.nanmin(elevation), np.nanmax(elevation)

# Vertical geometry: normalise elevation into the x/y coordinate range so the
# isometric projection isn't crushed or exaggerated. Colour still uses metres.
z_visual = (elevation - elev_min) / (elev_max - elev_min) * 5.0

# 3D -> 2D isometric projection (elevation 28 deg, azimuth 45 deg)
elev_rad = np.radians(28)
azim_rad = np.radians(45)

Xc, Yc = X - X.mean(), Y - Y.mean()
X_rot = Xc * np.cos(azim_rad) - Yc * np.sin(azim_rad)
Y_rot = Xc * np.sin(azim_rad) + Yc * np.cos(azim_rad)
X_proj = X_rot
Z_proj = Y_rot * np.sin(elev_rad) + z_visual * np.cos(elev_rad)

# Build one quad per grid cell, with depth + colour from the cell average
quads = []
for i in range(n_rows - 1):
    for j in range(n_cols - 1):
        xs = [X_proj[i, j], X_proj[i, j + 1], X_proj[i + 1, j + 1], X_proj[i + 1, j]]
        ys = [Z_proj[i, j], Z_proj[i, j + 1], Z_proj[i + 1, j + 1], Z_proj[i + 1, j]]
        avg_elev = (elevation[i, j] + elevation[i, j + 1] + elevation[i + 1, j + 1] + elevation[i + 1, j]) / 4
        if not np.isfinite(avg_elev):
            continue  # a missing grid point leaves its cells undrawn
        depth = (Y_rot[i, j] + Y_rot[i, j + 1] + Y_rot[i + 1, j + 1] + Y_rot[i + 1, j]) / 4
        quads.append((depth, xs, ys, avg_elev))

# Painter's algorithm: draw back (far) quads first
quads.sort(key=lambda q: q[0], reverse=True)
quad_xs = [q[1] for q in quads]
quad_ys = [q[2] for q in quads]
quad_idx = [int((q[3] - elev_min) / (elev_max - elev_min) * 255) for q in quads]
quad_fill = [IMPRINT_SEQ256[max(0, min(255, k))] for k in quad_idx]

p = figure(
    width=3200,
    height=1800,
    title="surface-basic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    tools="",
    min_border_top=110,
    min_border_left=60,
    min_border_bottom=80,
    min_border_right=80,
)

# Surface: filled quads with subtle edges to read the mesh and aid depth
p.patches(xs=quad_xs, ys=quad_ys, fill_color=quad_fill, line_color=INK_SOFT, line_alpha=0.22, line_width=0.6)


# Projected axes: easting along the front-right base edge, northing along the front-left
# edge, elevation on a vertical axis at the left corner; ticks run outward from each.
def project(e, n, z_m):
    """Screen position of the point (easting, northing, elevation in m) under the surface's projection."""
    xr = (e - X.mean()) * np.cos(azim_rad) - (n - Y.mean()) * np.sin(azim_rad)
    yr = (e - X.mean()) * np.sin(azim_rad) + (n - Y.mean()) * np.cos(azim_rad)
    return xr, yr * np.sin(elev_rad) + (z_m - elev_min) / (elev_max - elev_min) * 5.0 * np.cos(elev_rad)


e_lo, e_hi, n_lo, n_hi = X.min(), X.max(), Y.min(), Y.max()
span_e, span_n = e_hi - e_lo, n_hi - n_lo
tick_len = 0.03 * span_e
base = elev_min
e_ticks = np.linspace(e_lo, e_hi, 6)
n_ticks = np.linspace(n_lo, n_hi, 6)
z_ticks = np.arange(np.ceil(elev_min / 200) * 200, elev_max, 200)

axis_segments = [(project(e_lo, n_lo, base), project(e_hi, n_lo, base))]  # easting axis
axis_segments.append((project(e_lo, n_lo, base), project(e_lo, n_hi, base)))  # northing axis
axis_segments.append((project(e_lo, n_hi, base), project(e_lo, n_hi, elev_max)))  # elevation axis
tick_segments = [(project(e, n_lo, base), project(e, n_lo - tick_len, base)) for e in e_ticks]
tick_segments += [(project(e_lo, n, base), project(e_lo - tick_len, n, base)) for n in n_ticks]
tick_segments += [
    (project(e_lo, n_hi, z), (project(e_lo, n_hi, z)[0] - 0.25, project(e_lo, n_hi, z)[1])) for z in z_ticks
]
segments = axis_segments + tick_segments
p.segment(
    x0=[s[0][0] for s in segments],
    y0=[s[0][1] for s in segments],
    x1=[s[1][0] for s in segments],
    y1=[s[1][1] for s in segments],
    line_color=INK_SOFT,
    line_width=3,
)

tick_font = "30pt"
e_lab = [project(e, n_lo - 0.07 * span_n, base) for e in e_ticks]
n_lab = [project(e_lo - 0.07 * span_e, n, base) for n in n_ticks]
z_lab = [project(e_lo, n_hi, z) for z in z_ticks]
for (xs, ys), vals, align, base_line in (
    (zip(*e_lab, strict=True), e_ticks, "left", "top"),
    (zip(*n_lab, strict=True), n_ticks, "right", "top"),
):
    p.text(
        x=list(xs),
        y=list(ys),
        text=[f"{v:g}" for v in vals],
        text_font_size=tick_font,
        text_color=INK_SOFT,
        text_align=align,
        text_baseline=base_line,
    )
p.text(
    x=[v[0] - 0.4 for v in z_lab],
    y=[v[1] for v in z_lab],
    text=[f"{v:g}" for v in z_ticks],
    text_font_size=tick_font,
    text_color=INK_SOFT,
    text_align="right",
    text_baseline="middle",
)

# Axis titles, aligned with their edges
for (tx, ty), text, ang, align in (
    (project((e_lo + e_hi) / 2, n_lo - 0.30 * span_n, base), EASTING, 25, "center"),
    (project(e_lo - 0.30 * span_e, (n_lo + n_hi) / 2, base), NORTHING, -25, "center"),
):
    p.text(
        x=[tx],
        y=[ty],
        text=[text],
        text_font_size="38pt",
        text_color=INK_SOFT,
        text_align=align,
        text_baseline="middle",
        angle=np.radians(ang),
    )
zt = project(e_lo, n_hi, (elev_min + elev_max) / 2)
p.text(
    x=[zt[0] - 2.1],
    y=[zt[1]],
    text=[ELEVATION],
    text_font_size="38pt",
    text_color=INK_SOFT,
    text_align="center",
    text_baseline="middle",
    angle=np.radians(90),
)

# Colorbar for the elevation scale
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=elev_min, high=elev_max)
color_bar = ColorBar(
    color_mapper=color_mapper,
    width=42,
    padding=18,
    title=ELEVATION,
    title_text_font_size="34pt",
    title_text_color=INK,
    title_text_font_style="normal",
    title_standoff=16,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.0,
)
p.add_layout(color_bar, "right")

# Style - clean, frameless projection
p.x_range.range_padding = 0.10
p.y_range.range_padding = 0.12
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save - interactive HTML (catalog artifact) + headless-Chrome screenshot
output_file(f"plot-{THEME}.html", title="surface-basic · python · bokeh · anyplot.ai")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")

# Headless Chrome reserves some window chrome, so the inner viewport ends up
# shorter than the requested window. Grow the window by that delta so the inner
# viewport is exactly W x H and the screenshot captures the full bokeh canvas.
inner_w, inner_h = driver.execute_script("return [window.innerWidth, window.innerHeight]")
driver.set_window_size(W + (W - inner_w), H + (H - inner_h))
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme colour so the anti-aliased canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)

time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
