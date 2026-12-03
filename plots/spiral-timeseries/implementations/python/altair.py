"""anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-12-03
"""

import calendar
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

# Imprint palette (continuous marks ramp below carries the temperature)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
BASE_R = 1.5  # radius of the first revolution's start, in spiral units
SPACING = 1.2  # constant radial gap between revolutions (Archimedean)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMPERATURE = "Temperature (°C)"  # role: value
CYCLE = "Year"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
# Daily average temperatures over 5 years; one spiral revolution per calendar year
rng = np.random.default_rng(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
day_of_year = dates.day_of_year.to_numpy()
year_length = np.where(dates.is_leap_year, 366, 365)
df = pd.DataFrame(
    {
        DATE: dates,
        CYCLE: dates.year.astype(str),
        TEMPERATURE: (
            12.0
            + 14.0 * np.cos(2 * np.pi * (day_of_year - 15) / year_length)
            + (dates.year - dates.year.min()).to_numpy() * 0.08
            + rng.normal(0, 2.5, len(dates))
        ).round(2),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
years = list(df[CYCLE].unique())
cycle_idx = df[CYCLE].map({y: i for i, y in enumerate(years)})
cycle_frac = df.groupby(CYCLE).cumcount() / df.groupby(CYCLE)[CYCLE].transform("size")
radius = BASE_R + SPACING * (cycle_idx + cycle_frac)
angle = np.pi / 2 - 2 * np.pi * cycle_frac  # Jan 1 at the top, clockwise
df["x"] = radius * np.cos(angle)
df["y"] = radius * np.sin(angle)

# Radial grid lines at each month start, from the center to the outer rim
outer_r = BASE_R + SPACING * len(years)
label_r = outer_r + 0.7
month_frac = np.array([(pd.Timestamp(2021, m, 1).day_of_year - 1) / 365 for m in range(1, 13)])
month_angle = np.pi / 2 - 2 * np.pi * month_frac
grid_df = pd.DataFrame(
    {
        "x": np.ravel(np.column_stack([np.zeros(12), outer_r * np.cos(month_angle)])),
        "y": np.ravel(np.column_stack([np.zeros(12), outer_r * np.sin(month_angle)])),
        "seg": np.repeat(np.arange(12), 2),
    }
)
month_label_df = pd.DataFrame(
    {"x": label_r * np.cos(month_angle), "y": label_r * np.sin(month_angle), "label": list(calendar.month_abbr)[1:]}
)

# Year label sits inside each revolution's start, just right of the Jan 1 line
year_label_df = pd.DataFrame({"x": 0.12, "y": BASE_R + SPACING * np.arange(len(years)) - SPACING / 2, "label": years})

# Equal-axis domain so the spiral stays circular; the title takes height from the fitted view,
# so the y domain stretches by the same share to keep both axes at one scale
PAD = 10
VIEW = 600
TITLE_H = 24
domain_x = label_r + 0.8
domain_y = domain_x * (VIEW - 2 * PAD - TITLE_H) / (VIEW - 2 * PAD)
x_scale = alt.Scale(domain=[-domain_x, domain_x])
y_scale = alt.Scale(domain=[-domain_y, domain_y])
temp_lo, temp_hi = df[TEMPERATURE].min(), df[TEMPERATURE].max()

grid_chart = (
    alt.Chart(grid_df)
    .mark_line(strokeWidth=0.6, opacity=0.14)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        detail=alt.Detail("seg", type="nominal"),
        color=alt.value(INK_SOFT),
    )
)

spiral_chart = (
    alt.Chart(df)
    .mark_circle(size=11, opacity=1)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        color=alt.Color(
            TEMPERATURE.translate(ESCAPE),
            type="quantitative",
            title=TEMPERATURE,
            scale=alt.Scale(
                domain=[temp_lo + p * (temp_hi - temp_lo) for p, _ in SEQ_MARKS],
                range=[c for _, c in SEQ_MARKS],
                interpolate="rgb",
            ),
            legend=alt.Legend(
                titleFontSize=11,
                labelFontSize=10,
                gradientLength=80,
                gradientThickness=10,
                orient="none",
                legendX=VIEW - 2 * PAD - 100,
                legendY=0,
                titleColor=INK,
                labelColor=INK_SOFT,
            ),
        ),
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE),
            alt.Tooltip(TEMPERATURE.translate(ESCAPE), type="quantitative", title=TEMPERATURE, format=".1f"),
        ],
    )
)

month_labels_chart = (
    alt.Chart(month_label_df)
    .mark_text(fontSize=12, align="center", baseline="middle")
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        text=alt.Text("label", type="nominal"),
        color=alt.value(INK_SOFT),
    )
)

year_labels_chart = (
    alt.Chart(year_label_df)
    .mark_text(fontSize=11, fontWeight="bold", align="left", baseline="middle", dx=3)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        text=alt.Text("label", type="nominal"),
        color=alt.value(INK),
    )
)

chart = (
    alt.layer(grid_chart, spiral_chart, month_labels_chart, year_labels_chart)
    .properties(
        width=VIEW,
        height=VIEW,
        padding=PAD,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.TitleParams(
            "Daily Temperatures 2019–2023 · spiral-timeseries · python · altair · anyplot.ai",
            fontSize=14,
            color=INK,
            anchor="start",
            offset=8,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=6)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
