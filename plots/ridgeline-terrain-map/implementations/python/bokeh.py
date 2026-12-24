""" anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Label, Range1d
from bokeh.plotting import figure
from scipy.ndimage import gaussian_filter
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1, the one line color of the map

# Constants
W, H = 3200, 1800
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 110, 110, 150, 60
NOTE_BAND = 90  # screen px kept free at the bottom of the frame for the notes
RIDGE_ROWS = 22  # the highest point rises this many profile spacings above its baseline

# Columns: set these to your table's column names
X_KM = "Distance east (km)"  # role: x_km
Y_KM = "Distance north (km)"  # role: y_km
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
# An invented volcanic island: a tall summit cone, a lower caldera holding a lake, and two ridges
np.random.seed(42)
x_grid = np.linspace(0, 64, 320)
y_grid = np.linspace(0, 30, 72)
gx, gy = np.meshgrid(x_grid, y_grid)
peaks = [(26, 17, 2500, 3.2), (43, 12, 1300, 3.6), (14, 19, 900, 2.6), (34, 22, 700, 2.2), (52, 17, 600, 2.8)]
terrain = sum(h * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * s**2)) for px, py, h, s in peaks)
dome = np.exp(-(((gx - 32) / 24) ** 2 + ((gy - 16) / 11) ** 2))
terrain += 900 * dome - 280
terrain += 500 * dome * gaussian_filter(np.random.normal(size=gx.shape), sigma=(1.2, 3))
caldera = np.hypot(gx - 43, gy - 12)
terrain -= 1000 * np.exp(-(caldera**2) / (2 * 1.5**2))
lake_level = 640.0
terrain[(caldera < 2.2) & (terrain < lake_level + 150)] = lake_level
terrain[terrain <= 0] = np.nan
df = pd.DataFrame({X_KM: gx.ravel(), Y_KM: gy.ravel(), ELEVATION: terrain.ravel().round(1)})

# Plot: reads only df and the constants above
elev = df[ELEVATION].to_numpy(dtype=float, na_value=np.nan)
baselines = np.sort(df[Y_KM].unique())[::-1]  # north first, so each nearer ridge is drawn over the one behind
spacing = np.median(np.abs(np.diff(baselines))) if len(baselines) > 1 else 1.0
top_elev = np.nanmax(elev) if np.isfinite(elev).any() else 1.0
lift = RIDGE_ROWS * spacing / top_elev  # page km per m of height, the same for every profile
exaggeration = lift * 1000  # page length of 1 km of height over page length of 1 km west to east

land = df[np.isfinite(elev)] if np.isfinite(elev).any() else df  # frame the island, not the open sea
x_lo, x_hi = land[X_KM].min(), land[X_KM].max()
y_lo = land[Y_KM].min()
y_hi = max(land[Y_KM].max(), np.nanmax(df[Y_KM].to_numpy(dtype=float) + elev * lift))
frame_w, frame_h = W - BORDER_LEFT - BORDER_RIGHT, H - BORDER_TOP - BORDER_BOTTOM
# One km is the same page length on both axes; the bottom band stays free for the two notes
km_px = min(frame_w / (x_hi - x_lo), (frame_h - NOTE_BAND) / (y_hi - y_lo)) / 1.02
x_mid = (x_lo + x_hi) / 2
y_mid = (y_lo + y_hi) / 2 - NOTE_BAND / km_px / 2

title = "Mount Lumen Island · ridgeline-terrain-map · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    title=title,
    toolbar_location=None,
    x_range=Range1d(x_mid - frame_w / km_px / 2, x_mid + frame_w / km_px / 2),
    y_range=Range1d(y_mid - frame_h / km_px / 2, y_mid + frame_h / km_px / 2),
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
)

line_width = max(1.5, min(4.0, 220 / len(baselines)))
for base in baselines:
    rows = df[df[Y_KM] == base].sort_values(X_KM)
    xs = rows[X_KM].to_numpy(dtype=float)
    heights = rows[ELEVATION].to_numpy(dtype=float, na_value=np.nan)
    ridge = base + heights * lift
    land = np.isfinite(heights)
    edges = np.flatnonzero(np.diff(np.r_[0, land.astype(int), 0]))
    runs = [(a, b) for a, b in zip(edges[::2], edges[1::2], strict=True)]
    if not runs:
        continue
    # Page-colored fill from the ridge line down to its baseline hides the terrain behind it
    p.patches(
        xs=[np.r_[xs[a:b], xs[a:b][::-1]] for a, b in runs],
        ys=[np.r_[ridge[a:b], np.full(b - a, base)] for a, b in runs],
        fill_color=PAGE_BG,
        line_alpha=0,
    )
    # The line breaks at the coast: NaN heights over the sea leave gaps
    p.line(x="x", y="y", source=ColumnDataSource({"x": xs, "y": ridge}), line_color=BRAND, line_width=line_width)

# Style: no axes, ticks or gridlines
p.axis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_font_size = f"{round(50 * min(1.0, 67 / len(title)))}pt"
p.title.text_color = INK
p.title.align = "center"

note_style = {"x_units": "screen", "y_units": "screen", "text_font_size": "30pt", "text_color": INK_SOFT}
p.add_layout(Label(x=10, y=10, text="Invented landscape: a fictional volcanic island", **note_style))
p.add_layout(
    Label(
        x=frame_w - 10,
        y=10,
        text=f"Vertical exaggeration ×{exaggeration:.1f}: 1 km of height is drawn {exaggeration:.1f}× as long as 1 km west–east",
        text_align="right",
        **note_style,
    )
)

# Save
output_file(f"plot-{THEME}.html")
save(p)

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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
