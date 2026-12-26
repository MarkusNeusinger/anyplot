"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# The file is named altair.py; remove its own directory from sys.path so
# `import altair` resolves to the library, not this script.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != _HERE]
os.chdir(_HERE)  # saves (plot-*.png, plot-*.html) land in the implementations dir

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
NO_DATA = "#B9B7AD" if THEME == "light" else "#6B6A63"  # neutral tile for days without a reading

# Imprint sequential ramp for colored cells that fill the plot, as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
NO_DATA_LABEL = "No data"

DATE = "Date"  # role: date
VALUE = "Solar yield (kWh per day)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("yield.csv", parse_dates=["Date"])
rng = np.random.default_rng(42)
days = pd.date_range("2024-01-01", "2025-12-31", freq="D")
# Clear-sky yield: low in midwinter, high at midsummer
season = 0.5 * (1 - np.cos(2 * np.pi * (days.day_of_year.to_numpy() - 172 + 182.5) / 365.25))
yield_kwh = 6 + 38 * season + rng.normal(0, 1.8, len(days))
# Single cloudy days cut the yield, hazy days cut it a little
cloud = rng.random(len(days))
yield_kwh *= np.where(
    cloud < 0.12, rng.uniform(0.15, 0.55, len(days)), np.where(cloud < 0.35, rng.uniform(0.75, 0.95, len(days)), 1.0)
)
df = pd.DataFrame({DATE: days, VALUE: np.clip(yield_kwh, 0, 45).round(1)})
# The inverter was offline Jul 7-18, 2025: those days have no reading
df.loc[df[DATE].between("2025-07-07", "2025-07-18"), VALUE] = np.nan

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
WEEK, ROW, YEAR, STATUS = "Week", "Row", "Year", "Status"
X0, X1, Y0, Y1, XM, YM = "x0", "x1", "y0", "y1", "xm", "ym"
WEEKDAY, MONTH = "Weekday", "Month"
MONTH_ROW, YEAR_GAP, LEFT_MARGIN = 2.0, 2.0, 3.4  # grid units: month-name band, space between years, room for labels
GAP = 1.2  # px of page color between neighbouring tiles

# Calendar position of every day: one grid per year, columns are weeks starting on Monday
cal = df.copy()
cal[YEAR] = cal[DATE].dt.year
first_day = cal.groupby(YEAR)[DATE].transform("min")
cal[WEEK] = (cal[DATE] - (first_day - pd.to_timedelta(first_day.dt.day_of_week, unit="D"))).dt.days // 7
cal[ROW] = cal[DATE].dt.day_of_week
cal[WEEKDAY] = cal[ROW].map(lambda i: WEEKDAY_NAMES[i])
cal[STATUS] = NO_DATA_LABEL
block_top = (cal[YEAR].rank(method="dense") - 1) * (MONTH_ROW + 7 + YEAR_GAP)
cal[X0], cal[X1] = cal[WEEK], cal[WEEK] + 1
cal[Y0] = block_top + MONTH_ROW + cal[ROW]
cal[Y1] = cal[Y0] + 1

# Month names above each year's grid, at the week where the month begins
first_of_month = cal.groupby([YEAR, cal[DATE].dt.month]).first().reset_index(drop=True)
first_of_month[MONTH] = first_of_month[DATE].dt.strftime("%b")
first_of_month[XM] = first_of_month[X0]
first_of_month[YM] = first_of_month[Y0] - first_of_month[ROW] - 0.25  # just above the Monday row
# Year and weekday names at the left of each grid
years = cal.groupby(YEAR).agg(top=(Y0, "min"), bottom=(Y1, "max")).reset_index()
years[YM] = (years["top"] + years["bottom"]) / 2
years[XM] = -LEFT_MARGIN + 0.6
years[YEAR] = years[YEAR].astype(str)
weekday_labels = pd.concat(
    [
        pd.DataFrame({WEEKDAY: WEEKDAY_NAMES, XM: -0.45, YM: top + MONTH_ROW + np.arange(7) + 0.5})
        for top in years["top"] - MONTH_ROW
    ],
    ignore_index=True,
)

valid = cal[cal[VALUE].notna()]
missing = cal[cal[VALUE].isna()]
lo, hi = valid[VALUE].min(), valid[VALUE].max()
n_weeks, n_rows = cal[WEEK].max() + 1, cal[Y1].max()
x_scale = alt.Scale(domain=[-LEFT_MARGIN, n_weeks], nice=False, zero=False)
y_scale = alt.Scale(domain=[0, n_rows], reverse=True, nice=False, zero=False)

# Tiles: the colored days, with a thin page-colored stroke as the gap between them
tile_pos = {
    "x": alt.X(X0, type="quantitative", scale=x_scale, axis=None),
    "x2": alt.X2(X1),
    "y": alt.Y(Y0, type="quantitative", scale=y_scale, axis=None),
    "y2": alt.Y2(Y1),
}
tiles = (
    alt.Chart(valid)
    .mark_rect(stroke=PAGE_BG, strokeWidth=GAP)
    .encode(
        **tile_pos,
        color=alt.Color(
            VALUE.translate(ESCAPE),
            type="quantitative",
            title=VALUE,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                orient="bottom",
                direction="horizontal",
                gradientLength=320,
                gradientThickness=14,
                values=list(range(0, int(hi) + 1, 10)),
                titleFontSize=12,
                labelFontSize=11,
                titleLimit=400,
            ),
        ),
        tooltip=[
            alt.Tooltip(WEEKDAY, type="nominal", title=WEEKDAY),
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%Y-%m-%d"),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE, format=".1f"),
        ],
    )
)
no_data_tiles = (
    alt.Chart(missing)
    .mark_rect(stroke=PAGE_BG, strokeWidth=GAP)
    .encode(
        **tile_pos,
        color=alt.Color(
            STATUS,
            type="nominal",
            title=None,
            scale=alt.Scale(domain=[NO_DATA_LABEL], range=[NO_DATA]),
            legend=alt.Legend(orient="bottom", symbolType="square", symbolSize=260, labelFontSize=11),
        ),
        tooltip=[
            alt.Tooltip(WEEKDAY, type="nominal", title=WEEKDAY),
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%Y-%m-%d"),
            alt.Tooltip(STATUS, type="nominal", title=VALUE),
        ],
    )
)


# Text layers read their (xm, ym) grid positions from small label tables
label_pos = {
    "x": alt.X(XM, type="quantitative", scale=x_scale, axis=None),
    "y": alt.Y(YM, type="quantitative", scale=y_scale, axis=None),
}
month_text = (
    alt.Chart(first_of_month)
    .mark_text(color=INK, fontSize=11, align="left", baseline="bottom", fontWeight="bold")
    .encode(**label_pos, text=alt.Text(MONTH, type="nominal"))
)
weekday_text = (
    alt.Chart(weekday_labels)
    .mark_text(color=INK_SOFT, fontSize=10, align="right", baseline="middle")
    .encode(**label_pos, text=alt.Text(WEEKDAY, type="nominal"))
)
year_text = (
    alt.Chart(years)
    .mark_text(color=INK, fontSize=15, fontWeight="bold", angle=270, align="center", baseline="middle")
    .encode(**label_pos, text=alt.Text(YEAR, type="nominal"))
)

title_text = "Rooftop Solar Yield · heatmap-calendar · python · altair · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title_text)))
# Square tiles: the grid unit is the view width over the width in units; the rest is title, legend and padding
PAD, CHROME_H = 10, 112
unit = (800 - 2 * PAD) / (n_weeks + LEFT_MARGIN)
chart = (
    alt.layer(tiles, no_data_tiles, month_text, weekday_text, year_text)
    .properties(
        width=800,
        height=round(unit * n_rows + CHROME_H + 2 * PAD),
        padding=PAD,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=title_size, anchor="start", offset=16),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=12, columnPadding=24
    )
)

# Save: PNG at exactly 3200 x 1800, then the interactive HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
