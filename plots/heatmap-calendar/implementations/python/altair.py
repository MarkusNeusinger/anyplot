""" anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: altair 6.3.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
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

# Imprint sequential ramp for colored cells that fill the plot, as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

DATE = "Date"  # role: date
VALUE = "Contributions"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv", parse_dates=["Date"])
np.random.seed(42)
all_days = pd.date_range("2024-01-01", "2024-12-31", freq="D")
# A short break (Jul 4-8) has no rows, so those cells stay neutral
days = all_days.difference(pd.date_range("2024-07-04", "2024-07-08", freq="D"))
# GitHub-style activity: busier on weekdays, quieter on weekends
counts = []
for day in days:
    if day.weekday() < 5:
        base = np.random.choice([0, 2, 5, 8, 12], p=[0.2, 0.25, 0.3, 0.15, 0.1])
    else:
        base = np.random.choice([0, 1, 3, 5], p=[0.5, 0.25, 0.15, 0.1])
    counts.append(max(0, base + np.random.randint(-1, 2)))
df = pd.DataFrame({DATE: days, VALUE: counts})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
WEEK, WEEKDAY, MONTH = "Week", "Weekday", "Month"

# Calendar position of every day: week column counted from the first day, weekday row
first_day = df[DATE].min()
cal = df.copy()
cal[WEEK] = (df[DATE] - first_day).dt.days // 7
cal[WEEKDAY] = df[DATE].dt.day_of_week.map(lambda i: WEEKDAY_NAMES[i])
# One month label per month, at the week column where the month's first day sits
month_labels = pd.DataFrame(
    {
        MONTH: df.groupby(df[DATE].dt.month)[DATE].min().dt.strftime("%b").to_numpy(),
        WEEK: cal.groupby(df[DATE].dt.month)[WEEK].min().to_numpy(),
        WEEKDAY: WEEKDAY_NAMES[0],
    }
)
# The busiest day of the year is the focal point
peak_day = cal.loc[[cal[VALUE].idxmax()]]
peak_text = f"{peak_day[DATE].dt.strftime('%b %-d').iloc[0]} ({peak_day[VALUE].iloc[0]} contributions)"

lo, hi = cal[VALUE].min(), cal[VALUE].max()
x_week = alt.X(WEEK.translate(ESCAPE), type="ordinal")
y_weekday = alt.Y(WEEKDAY.translate(ESCAPE), type="ordinal", sort=WEEKDAY_NAMES)

heatmap = (
    alt.Chart(cal)
    .mark_rect()
    .encode(
        x=x_week.axis(labels=False, ticks=False, domain=False).title(None),
        y=y_weekday.title(WEEKDAY).axis(labelFontSize=11, titleFontSize=12, domain=False, ticks=False),
        color=alt.Color(
            VALUE.translate(ESCAPE),
            type="quantitative",
            title=VALUE,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(titleFontSize=11, labelFontSize=10),
        ),
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%Y-%m-%d"),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE),
            alt.Tooltip(WEEKDAY.translate(ESCAPE), type="nominal", title=WEEKDAY),
        ],
    )
)

# Month names sit just above the top (Monday) row, at the week each month begins
month_text = (
    alt.Chart(month_labels)
    .mark_text(fontSize=11, align="left", baseline="bottom", dy=-4, fontWeight="bold", color=INK)
    .encode(
        x=x_week.bandPosition(0), y=y_weekday.bandPosition(0), text=alt.Text(MONTH.translate(ESCAPE), type="nominal")
    )
)

# Ring around the busiest day
peak_highlight = alt.Chart(peak_day).mark_rect(filled=False, stroke=INK, strokeWidth=2).encode(x=x_week, y=y_weekday)

title_text = "Daily Contributions 2024 · heatmap-calendar · python · altair · anyplot.ai"
chart = (
    alt.layer(heatmap, month_text, peak_highlight)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            title_text,
            fontSize=16,
            anchor="start",
            offset=24,
            subtitle=f"Outlined cell marks the busiest day: {peak_text}",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, grid=False, labelColor=INK_SOFT, titleColor=INK)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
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
