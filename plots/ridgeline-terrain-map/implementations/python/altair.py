""" anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one line color, the first position
BRAND = "#009E73"

# Columns: set these to your table's column names
EAST = "Distance east (km)"  # role: x_km
NORTH = "Distance north (km)"  # role: y_km
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("elevation_grid.csv")
rng = np.random.default_rng(7)
east = np.linspace(0, 60, 240)
north = np.linspace(0, 31.5, 64)
gx, gy = np.meshgrid(east, north)
peaks = [  # (east km, north km, height m, spread km): an invented island behind a harbour town
    (22, 19, 1350, 4.5),
    (30, 22, 980, 3.5),
    (40, 18, 1180, 4.0),
    (14, 14, 620, 3.0),
    (47, 12, 540, 3.5),
    (33, 10, 420, 5.0),
]
terrain = sum(h * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * s**2)) for px, py, h, s in peaks)
shore = np.hypot((gx - 31) / 25, (gy - 16) / 12.5)
terrain = terrain + 260 * (1 - shore**2)
noise = sum(
    a * np.sin(gx / w + rng.uniform(0, 2 * np.pi)) * np.cos(gy / w + rng.uniform(0, 2 * np.pi))
    for a, w in [(70, 1.1), (40, 0.6), (22, 0.3)]
)
terrain = terrain + noise
basin = np.exp(-(((gx - 29) / 2.4) ** 2 + ((gy - 14) / 1.5) ** 2) / 2)
terrain = terrain - 320 * basin
lake_level = terrain[basin > 0.95].min() + 90  # the town's reservoir floods the basin to this level
lake = (terrain < lake_level) & (basin > 0.2)
terrain[lake] = lake_level
terrain[terrain <= 0] = np.nan  # sea
df = pd.DataFrame({EAST: gx.ravel(), NORTH: gy.ravel(), ELEVATION: terrain.ravel().round(1)})

# Plot: reads only df and the constants above
VIEW_W, VIEW_H = 780, 430  # the fit view: 800 x 450 minus the 10 px padding, with no axes or title band
TOP_BAND, BOTTOM_PAD = 64, 12  # px kept free for the title and notes, and below the southern profile

profiles = np.sort(df[NORTH].dropna().unique())[::-1]  # north first, so nearer ridges are drawn last
x_lo, x_hi = df[EAST].min(), df[EAST].max()
px_per_km_east = VIEW_W / (x_hi - x_lo)
y_lo = profiles.min()
usable = VIEW_H - TOP_BAND - BOTTOM_PAD

peak_km = np.nanmax(df[ELEVATION]) / 1000
exaggeration = max(1, round(0.4 * usable / (peak_km * px_per_km_east)))
px_per_km_height = exaggeration * px_per_km_east

profile_peak = df.groupby(NORTH)[ELEVATION].max().reindex(profiles).fillna(0).to_numpy() / 1000
room = usable - profile_peak * px_per_km_height
offsets = profiles - y_lo
px_per_km_north = np.min(room[offsets > 0] / offsets[offsets > 0]) if (offsets > 0).any() else 0.0

# One closed path per stretch of land: up from the baseline at the coast, along the profile, back down.
# The fill closes it along the baseline without a stroke, and paths are drawn north to south.
ridge = df.dropna(subset=[NORTH, EAST]).sort_values([NORTH, EAST], ascending=[False, True])
ridge = ridge.assign(
    east=ridge[EAST], base_px=BOTTOM_PAD + (ridge[NORTH] - y_lo) * px_per_km_north, land=ridge[ELEVATION].notna()
)
ridge = ridge.assign(
    segment=((ridge["land"] != ridge["land"].shift()) | (ridge[NORTH] != ridge[NORTH].shift())).cumsum(),
    top_px=ridge["base_px"] + ridge[ELEVATION] / 1000 * px_per_km_height,
    step=1,
)
ridge = ridge[ridge["land"]]
ends = ridge.groupby("segment", sort=False)
coast = pd.concat([ends.head(1).assign(step=0), ends.tail(1).assign(step=2)]).assign(top_px=lambda t: t["base_px"])
paths = pd.concat([ridge, coast]).sort_values(["segment", "step", "east"], kind="stable")
paths = paths.assign(order=np.arange(len(paths)))[["east", "top_px", "segment", "order"]]

ridges = (
    alt.Chart(paths)
    .mark_line(fill=PAGE_BG, stroke=BRAND, strokeWidth=1.0, strokeJoin="round")
    .encode(
        x=alt.X("east", type="quantitative", scale=alt.Scale(domain=[x_lo, x_hi], nice=False, zero=False), axis=None),
        y=alt.Y("top_px", type="quantitative", scale=alt.Scale(domain=[0, VIEW_H], nice=False, zero=False), axis=None),
        detail=alt.Detail("segment", type="nominal"),
        order=alt.Order("order", type="quantitative"),
    )
)

title = "Kestrel Island · ridgeline-terrain-map · python · altair · anyplot.ai"
title_size = round(16 * (67 / len(title) if len(title) > 67 else 1.0))
notes = [
    "Invented landscape: an island with a harbour town's reservoir lake, computed from Gaussian peaks and smooth noise",
    f"Vertical exaggeration {exaggeration}×: 1 km of height is drawn {exaggeration} times as long as 1 km west to east",
]
heading = (
    alt.Chart(pd.DataFrame({"text": [title]}))
    .mark_text(x=VIEW_W / 2, y=16, align="center", baseline="middle", fontSize=title_size, fontWeight="bold", color=INK)
    .encode(text=alt.Text("text", type="nominal"))
)
note_lines = (
    alt.Chart(pd.DataFrame({"text": notes, "row": range(len(notes))}))
    .mark_text(x=VIEW_W / 2, align="center", baseline="middle", fontSize=11, color=INK_SOFT)
    .encode(
        text=alt.Text("text", type="nominal"),
        y=alt.Y("row", type="quantitative", scale=alt.Scale(domain=[0, 1], range=[36, 50]), axis=None),
    )
)

chart = (
    (ridges + heading + note_lines)
    .resolve_scale(y="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Only a compound chart lands here: scale an overshoot down as a whole (never crop), then centre it.
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
