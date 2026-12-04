""" anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os
import sys


# Prevent the script's own filename from shadowing the altair package
sys.path = [p for p in sys.path if p != os.path.dirname(os.path.abspath(__file__))]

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

# Imprint palette (continuous marks ramp for the temperature color, stops per theme)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
BASE_R = 1.5  # radius of the first day, leaves a hub in the middle
SPACING = 1.2  # radial gain per revolution (constant: Archimedean)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMP = "Temperature (°C)"  # role: value
CYCLE_PERIOD = "year"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv", parse_dates=[DATE])
# Daily average temperatures over 5 years of a northern-hemisphere city (warmest in mid-July)
rng = np.random.default_rng(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
season = np.cos(2 * np.pi * (dates.day_of_year - 196) / np.where(dates.is_leap_year, 366, 365))
df = pd.DataFrame(
    {DATE: dates, TEMP: (12.0 + 14.0 * season + (dates.year - 2019) * 0.08 + rng.normal(0, 2.5, len(dates))).round(2)}
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
n_days = np.where(df[DATE].dt.is_leap_year, 366, 365)
phase = (df[DATE].dt.day_of_year - 1) / n_days  # position within the cycle, 0 to 1
cycle_idx = df[DATE].dt.year - df[DATE].dt.year.min()
radius = BASE_R + SPACING * (cycle_idx + phase)
angle = 2 * np.pi * phase - np.pi / 2  # Jan 1 at the bottom, running counter-clockwise
spiral = df.assign(x=radius * np.cos(angle), y=radius * np.sin(angle), cycle=df[DATE].dt.year)

n_cycles = int(cycle_idx.max()) + 1
outer_r = BASE_R + SPACING * n_cycles
label_r = outer_r + 0.55
domain_max = label_r + 0.6
VIEW_H, VIEW_W = 540, 640  # square plot area plus a free column on the right for the color bar
axis_scale = alt.Scale(domain=[-domain_max, domain_max])
x_scale = alt.Scale(domain=[-domain_max, -domain_max + 2 * domain_max * VIEW_W / VIEW_H])

# Radial grid lines and labels: one per month, at the month's first day
month_starts = pd.date_range("2021-01-01", periods=12, freq="MS")
month_phase = ((month_starts.day_of_year - 1) / 365).to_numpy()
month_angle = 2 * np.pi * month_phase - np.pi / 2
grid_df = pd.DataFrame(
    {
        "x": np.column_stack([np.zeros(12), outer_r * np.cos(month_angle)]).ravel(),
        "y": np.column_stack([np.zeros(12), outer_r * np.sin(month_angle)]).ravel(),
        "seg": np.repeat(np.arange(12), 2),
    }
)
month_label_df = pd.DataFrame(
    {"x": label_r * np.cos(month_angle), "y": label_r * np.sin(month_angle), "label": month_starts.strftime("%b")}
)

# Cycle labels on the start of each revolution (Jan 1 spoke)
cycle_label_df = pd.DataFrame(
    {
        "x": 0.0,
        "y": -(BASE_R + SPACING * np.arange(n_cycles)) - 0.25,
        "label": [str(y) for y in sorted(spiral["cycle"].unique())],
    }
)

# Temperature ramp: the stops placed by their position inside the data's range, round ticks inside it
lo, hi = float(df[TEMP].min()), float(df[TEMP].max())
ticks = [int(t) for t in np.arange(np.ceil(lo / 10) * 10, hi + 1e-9, 10)]
temp_scale = alt.Scale(
    domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
)

grid_chart = (
    alt.Chart(grid_df)
    .mark_line(strokeWidth=1.2, opacity=0.25)
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("y:Q", scale=axis_scale, axis=None),
        detail="seg:N",
        color=alt.value(INK_SOFT),
    )
)

spiral_chart = (
    alt.Chart(spiral)
    .mark_circle(size=34)
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("y:Q", scale=axis_scale, axis=None),
        color=alt.Color(
            TEMP.translate(ESCAPE),
            type="quantitative",
            title=["Temperature", "(°C)"],
            scale=temp_scale,
            legend=alt.Legend(
                values=ticks,
                titleFontSize=15,
                labelFontSize=14,
                gradientLength=170,
                gradientThickness=16,
                orient="none",
                legendX=VIEW_H + 20,
                legendY=120,
                padding=8,
                titleColor=INK,
                labelColor=INK_SOFT,
            ),
        ),
        tooltip=[
            alt.Tooltip("cycle:O", title=CYCLE_PERIOD.capitalize()),
            alt.Tooltip(f"{DATE}:T".translate(ESCAPE), title=DATE, format="%b %d"),
            alt.Tooltip(TEMP.translate(ESCAPE), type="quantitative", title=TEMP, format=".1f"),
        ],
    )
)

month_labels_chart = (
    alt.Chart(month_label_df)
    .mark_text(fontSize=16, align="center", baseline="middle")
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("y:Q", scale=axis_scale, axis=None),
        text="label:N",
        color=alt.value(INK_SOFT),
    )
)

cycle_labels_chart = (
    alt.Chart(cycle_label_df)
    .mark_text(fontSize=14, fontWeight="bold", align="center", baseline="top")
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("y:Q", scale=axis_scale, axis=None),
        text="label:N",
        color=alt.value(INK),
    )
)

# The view stays square so the spiral stays circular; the saved PNG is centered on the 2400 x 2400 canvas below
chart = (
    alt.layer(grid_chart, spiral_chart, month_labels_chart, cycle_labels_chart)
    .properties(
        width=VIEW_W,
        height=VIEW_H,
        padding=10,
        background=PAGE_BG,
        title=alt.TitleParams(
            "Daily Temperatures 2019–2023 · spiral-timeseries · python · altair · anyplot.ai",
            fontSize=16,
            color=INK,
            anchor="middle",
            offset=8,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
