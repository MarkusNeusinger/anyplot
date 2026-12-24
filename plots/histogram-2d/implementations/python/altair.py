"""anyplot.ai
histogram-2d: 2D Histogram Heatmap
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-17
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

# Imprint palette, sequential ramp for fields (colored cells fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
BINS_PER_AXIS = 26  # fine enough for both clusters, coarse enough for a density gradient

# Columns: set these to your table's column names
FLOOR_AREA = "Floor area (m²)"  # role: x
HEATING_DEMAND = "Heating demand (kWh per year)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("homes.csv")
rng = np.random.default_rng(42)
n_standard, n_insulated = 4200, 1800
area_standard = rng.normal(135, 38, n_standard).clip(35, None)
demand_standard = area_standard * rng.normal(150, 26, n_standard).clip(70, None)
area_insulated = rng.normal(115, 26, n_insulated).clip(35, None)
demand_insulated = area_insulated * rng.normal(42, 9, n_insulated).clip(15, None)
df = pd.DataFrame(
    {
        FLOOR_AREA: np.concatenate([area_standard, area_insulated]),
        HEATING_DEMAND: np.concatenate([demand_standard, demand_insulated]),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Count the homes per bin; empty bins are left out so the page shows through
valid = df[[FLOOR_AREA, HEATING_DEMAND]].dropna()
counts, x_edges, y_edges = np.histogram2d(valid[FLOOR_AREA], valid[HEATING_DEMAND], bins=BINS_PER_AXIS)
ix, iy = np.nonzero(counts)
cells = pd.DataFrame(
    {
        "x0": x_edges[ix],
        "x1": x_edges[ix + 1],
        "y0": y_edges[iy],
        "y1": y_edges[iy + 1],
        "count": counts[ix, iy].astype(int),
    }
)

# Square-root color scale: the stops sit evenly in root space, so rim, flanks and core each get colors
lo, hi = cells["count"].min(), cells["count"].max()
root_lo, root_hi = np.sqrt(lo), np.sqrt(hi)
color_domain = [float((root_lo + p * (root_hi - root_lo)) ** 2) for p, _ in SEQ_FIELDS]

# Color bar ticks: the lowest count plus round counts spread evenly in root space
round_counts = [int(m * 10**k) for k in range(1, 7) for m in (1, 2.5, 5)]
count_ticks = [int(lo)] + [v for v in round_counts if lo < v <= hi]

chart = (
    alt.Chart(cells)
    .mark_rect()
    .encode(
        x=alt.X(
            "x0",
            type="quantitative",
            title=FLOOR_AREA,
            scale=alt.Scale(zero=False, nice=False, domain=[float(x_edges[0]), float(x_edges[-1])]),
        ),
        x2="x1",
        y=alt.Y(
            "y0",
            type="quantitative",
            title=HEATING_DEMAND,
            scale=alt.Scale(zero=False, nice=False, domain=[float(y_edges[0]), float(y_edges[-1])]),
        ),
        y2="y1",
        color=alt.Color(
            "count",
            type="quantitative",
            title="Homes per bin",
            scale=alt.Scale(type="sqrt", domain=color_domain, range=[c for _, c in SEQ_FIELDS], interpolate="rgb"),
            legend=alt.Legend(
                values=count_ticks, titleFontSize=14, labelFontSize=12, gradientLength=240, gradientThickness=16
            ),
        ),
        tooltip=[
            alt.Tooltip("x0", type="quantitative", format=".0f", title=f"{FLOOR_AREA}, from"),
            alt.Tooltip("x1", type="quantitative", format=".0f", title=f"{FLOOR_AREA}, to"),
            alt.Tooltip("y0", type="quantitative", format=",.0f", title=f"{HEATING_DEMAND}, from"),
            alt.Tooltip("y1", type="quantitative", format=",.0f", title=f"{HEATING_DEMAND}, to"),
            alt.Tooltip("count", type="quantitative", title="Homes per bin"),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("histogram-2d · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
        background=PAGE_BG,
    )
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        tickSize=0,
        domainColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        grid=False,
        format="~s",
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=1)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

# Save: PNG padded (never cropped) to the 3200 x 1800 canvas, plus interactive HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    scale = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
