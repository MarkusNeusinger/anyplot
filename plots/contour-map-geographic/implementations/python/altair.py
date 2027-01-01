""" anyplot.ai
contour-map-geographic: Contour Lines on Geographic Map
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os
import sys


# Prevent altair.py (this file) from shadowing the installed altair package
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p and os.path.abspath(p) != _script_dir]

import altair as alt
import numpy as np
import pandas as pd
from contourpy import contour_generator
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous ramp for fields (filled cells), (position, hex) stops low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
CONTOUR_STEP = 5  # isoline interval in the variable's unit (°C)

# Columns: set these to your table's column names
LON = "Longitude (°E)"  # role: lon
LAT = "Latitude (°N)"  # role: lat
TEMP = "Temperature (°C)"  # role: value

# Data: replace this block with your own grid, for example df = pd.read_csv("grid.csv")
# Latitudes are spaced evenly in Mercator y, so each grid cell is square on the map
y_lo = np.log(np.tan(np.pi / 4 + np.radians(30) / 2))
y_hi = np.log(np.tan(np.pi / 4 + np.radians(68) / 2))
lat_axis = np.degrees(2 * np.arctan(np.exp(np.linspace(y_lo, y_hi, 105))) - np.pi / 2)
lon_axis = np.linspace(-30, 60, 190)
lon_grid, lat_grid = np.meshgrid(lon_axis, lat_axis)
summer_temp = (
    30
    - 0.6 * (lat_grid - 30)
    + 3 * np.sin((lon_grid + 10) / 15)
    + 2 * np.cos(lat_grid / 10)
    + 1.2 * np.sin(lon_grid / 6 + lat_grid / 9) * np.cos(lat_grid / 7)
    - 5 * np.exp(-((lat_grid - 47) ** 2 + (lon_grid - 10) ** 2) / 100)
    - 3 * np.exp(-((lat_grid - 65) ** 2 + (lon_grid - 25) ** 2) / 150)
)
df = pd.DataFrame({LON: lon_grid.ravel(), LAT: lat_grid.ravel(), TEMP: summer_temp.ravel()})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
lon_f, lat_f, temp_f = LON.translate(ESCAPE), LAT.translate(ESCAPE), TEMP.translate(ESCAPE)


def mercator_y(lat_deg):
    return np.log(np.tan(np.pi / 4 + np.radians(lat_deg) / 2))


# Isolines: true paths of the gridded field, one per level and segment
grid = df.pivot(index=LAT, columns=LON, values=TEMP)
lo, hi = df[TEMP].min(), df[TEMP].max()
levels = np.arange(np.ceil(lo / CONTOUR_STEP) * CONTOUR_STEP, hi, CONTOUR_STEP)
gen = contour_generator(x=grid.columns.to_numpy(), y=grid.index.to_numpy(), z=grid.to_numpy())

line_rows, label_rows = [], []
seg_id = 0
for i, level in enumerate(levels):
    best = None
    for seg in gen.lines(level):
        line_rows += [
            {LON: lon, LAT: lat, "level": level, "seg_id": seg_id, "order": k} for k, (lon, lat) in enumerate(seg)
        ]
        # label anchor: the point of the longest in-view run closest to a staggered target longitude
        in_view = (seg[:, 0] > -18) & (seg[:, 0] < 48) & (seg[:, 1] > 37) & (seg[:, 1] < 63)
        target_lon = 5 + 14 * (i % 3)
        if in_view.sum() > 10:
            k = np.flatnonzero(in_view)[np.abs(seg[in_view, 0] - target_lon).argmin()]
            score = abs(seg[k, 0] - target_lon)
            if best is None or score < best[0]:
                a, b = seg[max(k - 3, 0)], seg[min(k + 3, len(seg) - 1)]
                angle = np.degrees(np.arctan2(-(mercator_y(b[1]) - mercator_y(a[1])), np.radians(b[0] - a[0])))
                angle = angle - 180 if angle > 90 else angle + 180 if angle < -90 else angle
                best = (score, seg[k, 0], seg[k, 1], angle)
        seg_id += 1
    if best is not None:
        label_rows.append({LON: best[1], LAT: best[2], "label": f"{level:.0f}°C", "angle": best[3]})

line_df = pd.DataFrame(line_rows)
label_df = pd.DataFrame(label_rows)

# Canvas: the whole chart (title, color bar included) is 800 x 450, saved at 4x
W, H = 800, 450
proj = {"type": "mercator", "scale": 450, "center": [14, 52]}
countries = alt.topo_feature("https://cdn.jsdelivr.net/npm/vega-datasets@2/data/world-110m.json", "countries")


def lonlat(chart):
    return chart.project(**proj).properties(width=W, height=H)


heat = lonlat(
    alt.Chart(df)
    .mark_square(size=64, opacity=1, clip=True)
    .encode(
        longitude=alt.Longitude(lon_f, type="quantitative"),
        latitude=alt.Latitude(lat_f, type="quantitative"),
        color=alt.Color(
            temp_f,
            type="quantitative",
            title=TEMP,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                titleFontSize=12, labelFontSize=10, gradientLength=220, gradientThickness=16, orient="right"
            ),
        ),
        tooltip=[
            alt.Tooltip(lon_f, type="quantitative", format=".1f", title=LON),
            alt.Tooltip(lat_f, type="quantitative", format=".1f", title=LAT),
            alt.Tooltip(temp_f, type="quantitative", format=".1f", title=TEMP),
        ],
    )
)

# Country borders: a page-colored halo under a grey line keeps them legible on every field color
border_halo = lonlat(
    alt.Chart(countries).mark_geoshape(filled=False, stroke=PAGE_BG, strokeWidth=1.8, strokeOpacity=0.55, clip=True)
)
borders = lonlat(
    alt.Chart(countries).mark_geoshape(filled=False, stroke=INK_SOFT, strokeWidth=0.6, strokeOpacity=0.9, clip=True)
)

line_enc = {
    "longitude": alt.Longitude(lon_f, type="quantitative"),
    "latitude": alt.Latitude(lat_f, type="quantitative"),
    "detail": alt.Detail("seg_id", type="nominal"),
    "order": alt.Order("order", type="quantitative"),
}
iso_halo = lonlat(
    alt.Chart(line_df).mark_line(color=PAGE_BG, strokeWidth=3.4, opacity=0.85, clip=True).encode(**line_enc)
)
isolines = lonlat(alt.Chart(line_df).mark_line(color=INK, strokeWidth=1.5, clip=True).encode(**line_enc))

label_enc = {
    "longitude": alt.Longitude(lon_f, type="quantitative"),
    "latitude": alt.Latitude(lat_f, type="quantitative"),
    "text": alt.Text("label", type="nominal"),
    "angle": alt.Angle("angle", type="quantitative", scale=None),
}
label_halo = lonlat(
    alt.Chart(label_df)
    .mark_text(fontSize=12, fontWeight="bold", color=PAGE_BG, stroke=PAGE_BG, strokeWidth=4, strokeJoin="round")
    .encode(**label_enc)
)
labels = lonlat(alt.Chart(label_df).mark_text(fontSize=12, fontWeight="bold", color=INK).encode(**label_enc))

chart = (
    alt.layer(heat, border_halo, borders, iso_halo, isolines, label_halo, labels)
    .properties(
        width=W,
        height=H,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("contour-map-geographic · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
    )
    .configure_title(color=INK)
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0.5)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

# Save: PNG at 4x, then fit to the exact canvas (never crop)
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
