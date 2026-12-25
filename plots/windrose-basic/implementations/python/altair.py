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
# One invented year of hourly winds on a small island in the trade winds: mostly NE and E
np.random.seed(42)
n_samples = 8760
sector_share = np.array([9, 26, 28, 15, 4.5, 4, 5, 8.5])  # % of hours per sector, N to NW clockwise
weibull_scale = np.array([5.0, 8.2, 8.0, 5.8, 4.6, 4.6, 5.0, 5.0])  # m/s; the strong winds come from NE and E
sector = np.random.choice(len(COMPASS), size=n_samples, p=sector_share / sector_share.sum())
directions = (sector * 360 / len(COMPASS) + np.random.normal(0, 8, n_samples)) % 360
speeds = weibull_scale[sector] * np.random.weibull(2.6, n_samples)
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

# Rings at round values (1, 2, 5 or 10 times a power of ten) up to the first ring beyond the longest spoke
raw_step = max_freq / 3
magnitude = 10 ** np.floor(np.log10(raw_step))
circle_step = magnitude * next(m for m in (1, 2, 5, 10) if m >= raw_step / magnitude)
circle_radii = np.arange(circle_step, np.ceil(max_freq / circle_step) * circle_step + 1e-9, circle_step)
ring_max = circle_radii[-1]
half_range = ring_max * 1.4  # data units from the centre to the edge of the view
axis_range = [-half_range, half_range]
px_per_unit = VIEW / (2 * half_range)

# Stacked wedges as arcs, in view pixels from the centre; theta is clockwise from north
seg_dir, seg_speed = np.nonzero(freq > 0)
centre_rad = np.radians(sector_angle[seg_dir])
half_width = np.radians(SECTOR_WIDTH / 2)
wedge_df = pd.DataFrame(
    {
        "theta0": centre_rad - half_width,
        "theta1": centre_rad + half_width,
        "r0": inner[seg_dir, seg_speed] * px_per_unit,
        "r1": outer[seg_dir, seg_speed] * px_per_unit,
        "direction": np.array(COMPASS)[seg_dir],
        "speed_range": np.array(speed_labels)[seg_speed],
        "frequency": freq[seg_dir, seg_speed],
    }
)

# Frequency rings and sector spokes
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
        "x2": ring_max * np.sin(np.radians(sector_angle)),
        "y2": ring_max * np.cos(np.radians(sector_angle)),
    }
)

# Compass labels around the rim
label_radius = ring_max * 1.1
label_df = pd.DataFrame(
    {
        "label": COMPASS,
        "x": label_radius * np.sin(np.radians(sector_angle)),
        "y": label_radius * np.cos(np.radians(sector_angle)),
    }
)

# Ring labels sit centred on their ring midway between the two sectors with the shortest totals
# neighbouring each other, where no wedge or spoke comes near; the page-colored halo breaks the ring line
totals = outer[:, -1]
pair_total = totals + np.roll(totals, -1)
quiet = int(np.argmin(pair_total))
gap_angle = np.radians(sector_angle[quiet] + 180 / n_sectors)
pct_df = pd.DataFrame(
    {
        "label": [f"{r:g}%" for r in circle_radii],
        "x": circle_radii * np.sin(gap_angle),
        "y": circle_radii * np.cos(gap_angle),
    }
)

# Scale title and its explanation in the bottom-left corner, outside every ring
corner_x = -half_range + 1.5
axis_title_df = pd.DataFrame(
    {
        "label": ["Frequency (%)", "Wind from each direction (% of hours)"],
        "x": corner_x,
        "y": [-half_range + 6.0, -half_range + 2.5],
    }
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
    .mark_arc(stroke=PAGE_BG, strokeWidth=1)
    .encode(
        theta=alt.Theta("theta0:Q").scale(None),
        theta2="theta1:Q",
        radius=alt.Radius("r0:Q").scale(None),
        radius2="r1:Q",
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
        tooltip=[
            alt.Tooltip("direction:N", title="Direction"),
            alt.Tooltip("speed_range:N", title=SPEED),
            alt.Tooltip("frequency:Q", format=".1f", title="Share of hours (%)"),
        ],
    )
)

compass_labels = (
    alt.Chart(label_df).mark_text(fontSize=24, fontWeight="bold", color=INK).encode(x=x_enc, y=y_enc, text="label:N")
)

pct_halo = (
    alt.Chart(pct_df)
    .mark_text(fontSize=16, color=PAGE_BG, stroke=PAGE_BG, strokeWidth=8, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="label:N")
)

pct_labels = (
    alt.Chart(pct_df).mark_text(fontSize=16, color=INK_SOFT, fontWeight="bold").encode(x=x_enc, y=y_enc, text="label:N")
)

axis_title = (
    alt.Chart(axis_title_df.iloc[[0]])
    .mark_text(fontSize=18, align="left", baseline="middle", color=INK, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="label:N")
)

axis_note = (
    alt.Chart(axis_title_df.iloc[[1]])
    .mark_text(fontSize=16, align="left", baseline="middle", color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, text="label:N")
)

# Combine all layers - order matters: grid first, then data, then labels
chart = (
    alt.layer(circles, spokes, wedges, compass_labels, pct_halo, pct_labels, axis_title, axis_note)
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
