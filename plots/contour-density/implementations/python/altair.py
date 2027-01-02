"""anyplot.ai
contour-density: Density Contour Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import altair as alt
import contourpy
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import gaussian_kde


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for filled areas (fields), as (position, hex) stops, low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
GRID_SIZE = 200  # KDE evaluation grid points per axis
N_LEVELS = 7  # nested density levels
LEVEL_SHARE = (0.08, 0.9)  # lowest and highest level as a share of the peak density
TICK_STEP = 10  # round ticks on both axes
HUMIDITY_LIMITS = (0, 100)  # relative humidity is a percentage

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (°C)"  # role: x
HUMIDITY = "Humidity (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("climate.csv")
np.random.seed(42)
temp1 = np.random.normal(15, 4, 150)
humidity1 = np.random.normal(30, 8, 150)
temp2 = np.random.normal(25, 5, 200)
humidity2 = np.random.normal(55, 10, 200)
temp3 = np.random.normal(38, 4, 150)
humidity3 = np.random.normal(75, 8, 150)
df = pd.DataFrame(
    {TEMPERATURE: np.concatenate([temp1, temp2, temp3]), HUMIDITY: np.concatenate([humidity1, humidity2, humidity3])}
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

points = df[[TEMPERATURE, HUMIDITY]].dropna()

# Axis domains on round tick values; humidity stays inside 0-100 %
x_domain = [
    float(np.floor((points[TEMPERATURE].min() - 2) / TICK_STEP) * TICK_STEP),
    float(np.ceil((points[TEMPERATURE].max() + 2) / TICK_STEP) * TICK_STEP),
]
y_domain = [float(HUMIDITY_LIMITS[0]), float(HUMIDITY_LIMITS[1])]
x_ticks = np.arange(x_domain[0], x_domain[1] + 1, TICK_STEP).tolist()
y_ticks = np.arange(y_domain[0], y_domain[1] + 1, TICK_STEP).tolist()

# Kernel density estimate on a grid covering the whole plot area
kde = gaussian_kde(points.to_numpy().T)
x_grid = np.linspace(x_domain[0], x_domain[1], GRID_SIZE)
y_grid = np.linspace(y_domain[0], y_domain[1], GRID_SIZE)
xx, yy = np.meshgrid(x_grid, y_grid)
z = kde(np.vstack([xx.ravel(), yy.ravel()])).reshape(xx.shape)

# Nested filled levels: the region above each level, drawn low to high so inner rings sit on top
levels = z.max() * np.linspace(LEVEL_SHARE[0], LEVEL_SHARE[1], N_LEVELS)
stop_pos = np.array([p for p, _ in SEQ_FIELDS])
stop_rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for _, c in SEQ_FIELDS], dtype=float)
level_pos = np.linspace(0, 1, N_LEVELS)
level_rgb = np.column_stack([np.interp(level_pos, stop_pos, channel) for channel in stop_rgb.T]).round().astype(int)
level_colors = [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in level_rgb]
level_labels = [f"{lv * 1e4:.1f}" for lv in levels]

generator = contourpy.contour_generator(x_grid, y_grid, z, fill_type=contourpy.FillType.OuterOffset)
rows = []
for i, lv in enumerate(levels):
    polygons, offsets = generator.filled(lv, np.inf)
    for poly, off in zip(polygons, offsets, strict=True):
        ring = poly[off[0] : off[1]]  # outer ring of each region
        ring_id = len(rows)
        rows.extend(
            {"ring": ring_id, "step": k, "level": level_labels[i], TEMPERATURE: px, HUMIDITY: py}
            for k, (px, py) in enumerate(ring)
        )
contours = pd.DataFrame(rows)

DENSITY_TITLE = "Density (×10⁻⁴ per °C·%)"
x_enc = alt.X(
    TEMPERATURE.translate(ESCAPE),
    type="quantitative",
    title=TEMPERATURE,
    scale=alt.Scale(domain=x_domain, nice=False),
    axis=alt.Axis(values=x_ticks, grid=False, tickMinStep=TICK_STEP),
)
y_enc = alt.Y(
    HUMIDITY.translate(ESCAPE),
    type="quantitative",
    title=HUMIDITY,
    scale=alt.Scale(domain=y_domain, nice=False),
    axis=alt.Axis(values=y_ticks, grid=False, tickMinStep=TICK_STEP),
)

bands = (
    alt.Chart(contours)
    .mark_line(filled=True, interpolate="linear-closed", stroke=INK_SOFT, strokeWidth=0.8, clip=True)
    .encode(
        x=x_enc,
        y=y_enc,
        detail=alt.Detail("ring", type="nominal"),
        order=alt.Order("step", type="quantitative"),
        fill=alt.Fill(
            "level",
            type="ordinal",
            title=DENSITY_TITLE,
            sort=level_labels,
            scale=alt.Scale(domain=level_labels, range=level_colors),
            legend=alt.Legend(
                orient="right",
                symbolType="square",
                symbolSize=200,
                symbolStrokeColor=INK_SOFT,
                symbolStrokeWidth=0.8,
                padding=8,
                titleLimit=200,
            ),
        ),
        tooltip=[alt.Tooltip("level", type="ordinal", title="Density level (≥, ×10⁻⁴)")],
    )
)

dots = (
    alt.Chart(points)
    .mark_circle(size=12, color=INK, opacity=0.3)
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[
            alt.Tooltip(TEMPERATURE.translate(ESCAPE), type="quantitative", title=TEMPERATURE, format=".1f"),
            alt.Tooltip(HUMIDITY.translate(ESCAPE), type="quantitative", title=HUMIDITY, format=".1f"),
        ],
    )
)

chart = (
    alt.layer(bands, dots)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(text="contour-density · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_legend(
        titleFontSize=12,
        labelFontSize=10,
        titleColor=INK,
        labelColor=INK_SOFT,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
    )
)

# Save outputs
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) the PNG up to the canonical 3200 x 1800 canvas
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
