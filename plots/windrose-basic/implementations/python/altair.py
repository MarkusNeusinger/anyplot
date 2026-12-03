"""anyplot.ai
windrose-basic: Wind Rose Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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

# Imprint palette: ordered speed bins take discrete steps of the imprint_seq marks ramp, calm to strong
if THEME == "light":
    SEQ_MARKS = [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
else:
    SEQ_MARKS = [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]

# Constants
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]  # eight sectors, clockwise from north
SPEED_UNIT = "m/s"
SPEED_STEP = 3  # width of one speed bin
SPEED_BINS = 5  # the last bin is open-ended
SECTOR_WIDTH = 30  # drawn width of a wedge in degrees, leaves a gap between neighbours
VIEW = 500  # side of the square plotting area in px, so that rings stay circles

# Columns: set these to your table's column names
DIRECTION = "Wind direction (degrees)"  # role: direction
SPEED = "Wind speed (m/s)"  # role: speed

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Simulated hourly wind measurements for one year with a prevailing south-westerly / westerly pattern
np.random.seed(42)
n_samples = 8760
direction_weights = np.array([0.05, 0.04, 0.06, 0.08, 0.12, 0.18, 0.22, 0.15, 0.06, 0.04])
direction_centers = np.array([0, 45, 90, 135, 180, 225, 270, 315, 337.5, 22.5])
directions = (
    direction_centers[
        np.random.choice(len(direction_centers), size=n_samples, p=direction_weights / direction_weights.sum())
    ]
    + np.random.normal(0, 15, n_samples)
) % 360
speeds = np.random.weibull(2, n_samples) * 8  # Weibull-like speeds, typical for wind
df = pd.DataFrame({DIRECTION: directions, SPEED: speeds})

# Plot: reads only df and the constants above
valid = df.dropna(subset=[DIRECTION, SPEED])
n_sectors = len(COMPASS)
sector_angle = np.arange(n_sectors) * 360 / n_sectors  # compass bearing of each sector centre
sector_idx = np.round(valid[DIRECTION].to_numpy() / (360 / n_sectors)).astype(int) % n_sectors
speed_idx = np.minimum((valid[SPEED].to_numpy() // SPEED_STEP).astype(int), SPEED_BINS - 1)
speed_labels = [f"{i * SPEED_STEP}-{(i + 1) * SPEED_STEP} {SPEED_UNIT}" for i in range(SPEED_BINS - 1)]
speed_labels.append(f">{(SPEED_BINS - 1) * SPEED_STEP} {SPEED_UNIT}")
ramp_pos, ramp_hex = zip(*SEQ_MARKS, strict=True)
ramp_rgb = np.array([[int(h[i : i + 2], 16) for i in (1, 3, 5)] for h in ramp_hex])
step_rgb = [np.interp(np.linspace(0, 1, SPEED_BINS), ramp_pos, ramp_rgb[:, c]) for c in range(3)]
speed_colors = ["#" + "".join(f"{round(step_rgb[c][i]):02X}" for c in range(3)) for i in range(SPEED_BINS)]

counts = np.zeros((n_sectors, SPEED_BINS))
np.add.at(counts, (sector_idx, speed_idx), 1)
freq = counts / len(valid) * 100  # percent of all observations
outer = freq.cumsum(axis=1)
inner = outer - freq
max_freq = outer[:, -1].max()
max_radius = max_freq * 1.15
axis_range = [-max_radius - 5, max_radius + 5]

# Stacked wedges as closed polygons: inner arc left to right, outer arc right to left
seg_dir, seg_speed = np.nonzero(freq > 0)
sweep = np.linspace(-0.5, 0.5, 21) * SECTOR_WIDTH
theta = np.radians(sector_angle[seg_dir][:, None] + np.concatenate([sweep, sweep[::-1]]))
radius = np.where(
    np.arange(2 * len(sweep)) < len(sweep), inner[seg_dir, seg_speed][:, None], outer[seg_dir, seg_speed][:, None]
)
wedge_df = pd.DataFrame(
    {
        "x": (radius * np.sin(theta)).ravel(),
        "y": (radius * np.cos(theta)).ravel(),
        "path_order": np.tile(np.arange(theta.shape[1]), len(seg_dir)),
        "segment_id": np.repeat(np.arange(len(seg_dir)), theta.shape[1]),
        "direction": np.repeat(np.array(COMPASS)[seg_dir], theta.shape[1]),
        "speed_range": np.repeat(np.array(speed_labels)[seg_speed], theta.shape[1]),
        "frequency": np.repeat(freq[seg_dir, seg_speed], theta.shape[1]),
    }
)

# Frequency rings and sector spokes
circle_step = 5 if max_freq > 15 else 3
circle_radii = np.arange(circle_step, max_freq + 1e-9, circle_step)
ring_angle = np.radians(np.linspace(0, 360, 181))
circle_df = pd.DataFrame(
    {
        "x": (circle_radii[:, None] * np.cos(ring_angle)).ravel(),
        "y": (circle_radii[:, None] * np.sin(ring_angle)).ravel(),
        "radius": np.repeat(circle_radii, len(ring_angle)),
        "point_order": np.tile(np.arange(len(ring_angle)), len(circle_radii)),
    }
)
spoke_df = pd.DataFrame(
    {
        "x": 0.0,
        "y": 0.0,
        "x2": (max_freq + 1) * np.sin(np.radians(sector_angle)),
        "y2": (max_freq + 1) * np.cos(np.radians(sector_angle)),
    }
)

# Compass labels around the rim
label_radius = max_radius + 3
label_df = pd.DataFrame(
    {
        "label": COMPASS,
        "x": label_radius * np.sin(np.radians(sector_angle)),
        "y": label_radius * np.cos(np.radians(sector_angle)),
    }
)

# Ring labels and axis title run along the spoke of the shortest sector, starting just outside each
# ring and beyond that sector's tip, so they stay clear of the wedges
totals = outer[:, -1]
shortest = np.argmin(totals)
gap_angle = np.radians(sector_angle[shortest])
label_start = np.maximum(circle_radii, totals[shortest]) + 0.8
pct_df = pd.DataFrame(
    {
        "label": [f"{r:g}%" for r in circle_radii],
        "x": label_start * np.sin(gap_angle),
        "y": label_start * np.cos(gap_angle),
    }
)
title_radius = label_start.max() + 5
axis_title_df = pd.DataFrame(
    {"label": ["Frequency (%)"], "x": [title_radius * np.sin(gap_angle)], "y": [title_radius * np.cos(gap_angle)]}
)

x_enc = alt.X("x:Q").scale(domain=axis_range).axis(None)
y_enc = alt.Y("y:Q").scale(domain=axis_range).axis(None)

circles = (
    alt.Chart(circle_df)
    .mark_line(strokeWidth=1, color=INK_SOFT, opacity=0.3)
    .encode(x=x_enc, y=y_enc, detail="radius:O", order="point_order:O")
)

spokes = (
    alt.Chart(spoke_df)
    .mark_rule(strokeWidth=1, color=INK_SOFT, opacity=0.3)
    .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
)

wedges = (
    alt.Chart(wedge_df)
    .mark_line(strokeWidth=1, stroke=PAGE_BG, filled=True)
    .encode(
        x=x_enc,
        y=y_enc,
        fill=alt.Fill(
            "speed_range:N",
            title=SPEED,
            sort=speed_labels,
            scale=alt.Scale(domain=speed_labels, range=speed_colors),
            legend=alt.Legend(
                titleFontSize=16,
                labelFontSize=14,
                orient="bottom",
                direction="horizontal",
                titleOrient="top",
                columns=SPEED_BINS,
                symbolSize=260,
                symbolType="square",
                padding=8,
            ),
        ),
        order="path_order:O",
        detail="segment_id:N",
        tooltip=[
            alt.Tooltip("direction:N", title="Direction"),
            alt.Tooltip("speed_range:N", title=SPEED),
            alt.Tooltip("frequency:Q", format=".1f", title="Frequency (%)"),
        ],
    )
)

compass_labels = (
    alt.Chart(label_df).mark_text(fontSize=24, fontWeight="bold", color=INK).encode(x=x_enc, y=y_enc, text="label:N")
)

pct_labels = (
    alt.Chart(pct_df)
    .mark_text(fontSize=16, align="left", color=INK_SOFT, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="label:N")
)

axis_title = (
    alt.Chart(axis_title_df)
    .mark_text(fontSize=18, align="center", color=INK, fontWeight="bold", dy=-28)
    .encode(x=x_enc, y=y_enc, text="label:N")
)

# Combine all layers - order matters: grid first, then data, then labels
chart = (
    alt.layer(circles, spokes, wedges, compass_labels, pct_labels, axis_title)
    .properties(
        width=VIEW,
        height=VIEW,
        padding=10,
        background=PAGE_BG,
        title=alt.Title("windrose-basic · python · altair · anyplot.ai", fontSize=22, anchor="middle", color=INK),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Equal axes need a square view, which "fit" cannot give next to a legend: scale an overshoot down
# as a whole, then centre the chart on the square 2400x2400 canvas (never crop).
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
