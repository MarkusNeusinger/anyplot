""" anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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

# Imprint categorical palette — 8 hues, theme-independent, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # position 1: the underlying series; the spans take the positions after it

# Constants
VERTICAL = "vertical"  # a span along the x-axis, shaded over the full plot height
HORIZONTAL = "horizontal"  # a span along the y-axis, shaded over the full plot width
DATE_TICK_MONTHS = (1, 3, 6, 12)  # date-tick spacings in months, finest first; longer ranges tick in whole years
MAX_DATE_TICKS = 8


def month_label(year):
    """A Vega expression that writes the decimal year `year` as "Jan 2007": the nearest whole month, the year carried."""
    months = f"round({year} * 12)"
    return f"timeFormat(datetime(floor({months} / 12), {months} % 12, 1), '%b %Y')"


# Columns: set these to your table's column names
DATE = "Date"  # role: extra
PRICE = "Stock Price ($)"  # role: extra
START = "Start"  # role: start
END = "End"  # role: end
DIRECTION = "Direction"  # role: direction
LABEL = "Span"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("prices_and_spans.csv")
# The series' rows come first (date as a decimal year, and price), then one row per span (start, end, direction,
# label). A vertical span's start and end are decimal years too, a horizontal span's are prices.
np.random.seed(42)
months = np.arange(36)
drift = np.where((months >= 12) & (months < 24), -0.01, 0.008)
growth = 1 + drift[1:] + np.random.randn(len(months) - 1) * 0.03
series_rows = pd.DataFrame({DATE: 2007 + months / 12, PRICE: 100.0 * np.concatenate([[1.0], np.cumprod(growth)])})
# The recession runs from December 2007 to the end of June 2009; the warning zone from 85 to 95 $
span_rows = pd.DataFrame(
    {
        START: [2007 + 11 / 12, 85.0],
        END: [2009 + 6 / 12, 95.0],
        DIRECTION: [VERTICAL, HORIZONTAL],
        LABEL: ["Recession Period", "Warning Zone"],
    }
)
df = pd.concat([series_rows, span_rows], ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
date_field = DATE.translate(ESCAPE)
price_field = PRICE.translate(ESCAPE)
start_field = START.translate(ESCAPE)
end_field = END.translate(ESCAPE)
label_field = LABEL.translate(ESCAPE)

# A row with both coordinates is a point of the series, a row with a start and an end is a span.
# Each span label takes the next palette position after the series, in order of first appearance.
series = df.dropna(subset=[DATE, PRICE])
spans = df.dropna(subset=[START, END])
label_codes, _ = pd.factorize(spans[LABEL])
spans = spans.assign(
    span_color=[IMPRINT_PALETTE[(code + 1) % len(IMPRINT_PALETTE)] for code in label_codes],
    span_middle=(spans[START] + spans[END]) / 2,
)
# A span not marked horizontal is drawn as a vertical one, so every span row is drawn
is_horizontal = spans[DIRECTION].isin([HORIZONTAL])
vertical_spans = spans[~is_horizontal]
horizontal_spans = spans[is_horizontal]

# Each axis covers the series and the spans along it, with a little room
x_values = pd.concat([series[DATE], vertical_spans[START], vertical_spans[END]])
y_values = pd.concat([series[PRICE], horizontal_spans[START], horizontal_spans[END]])
x_pad = 0.02 * (x_values.max() - x_values.min())
y_pad = 0.06 * (y_values.max() - y_values.min())
x_lo, x_hi = x_values.min() - x_pad, x_values.max() + x_pad
x_scale = alt.Scale(domain=[x_lo, x_hi], nice=False, zero=False)
y_scale = alt.Scale(domain=[y_values.min() - y_pad, y_values.max() + y_pad], nice=False, zero=False)

# Date ticks on whole months: the finest spacing that keeps the axis to a few labels
range_months = (x_hi - x_lo) * 12
tick_step = next(
    (step for step in DATE_TICK_MONTHS if range_months / step <= MAX_DATE_TICKS),
    12 * np.ceil(range_months / 12 / MAX_DATE_TICKS),
)
tick_values = (np.arange(np.ceil(x_lo * 12 / tick_step), np.floor(x_hi * 12 / tick_step) + 1) * tick_step / 12).tolist()

x_enc = alt.X(
    date_field,
    type="quantitative",
    title=DATE,
    scale=x_scale,
    axis=alt.Axis(values=tick_values, labelExpr=month_label("datum.value"), grid=False),
)
y_enc = alt.Y(price_field, type="quantitative", title=PRICE, scale=y_scale)
series_tooltip = [
    alt.Tooltip("date_label", type="nominal", title=DATE),
    alt.Tooltip(price_field, type="quantitative", title=PRICE, format=".2f"),
]
span_color = alt.Color("span_color", type="nominal", scale=None)

# Vertical spans: fill over the full height, dashed edges, label at the top of the span.
# The tooltips show the axis's month labels, computed in Vega from each column's values (`!r` quotes its name).
vertical_base = (
    alt.Chart(vertical_spans)
    .transform_calculate(start_label=month_label(f"datum[{START!r}]"), end_label=month_label(f"datum[{END!r}]"))
    .encode(color=span_color)
)
vertical_fill = vertical_base.mark_rect(opacity=0.3).encode(
    x=alt.X(start_field, type="quantitative", title=DATE, scale=x_scale),
    x2=alt.X2(end_field),
    tooltip=[
        alt.Tooltip(label_field, type="nominal", title=LABEL),
        alt.Tooltip("start_label", type="nominal", title=START),
        alt.Tooltip("end_label", type="nominal", title=END),
    ],
)
vertical_start = vertical_base.mark_rule(strokeWidth=2, strokeDash=[6, 4]).encode(
    x=alt.X(start_field, type="quantitative", title=DATE, scale=x_scale)
)
vertical_end = vertical_base.mark_rule(strokeWidth=2, strokeDash=[6, 4]).encode(
    x=alt.X(end_field, type="quantitative", title=DATE, scale=x_scale)
)
vertical_labels = vertical_base.mark_text(fontSize=12, fontWeight="bold", baseline="top").encode(
    x=alt.X("span_middle", type="quantitative", title=DATE, scale=x_scale),
    y=alt.value(12),
    text=alt.Text(label_field, type="nominal"),
    color=alt.value(INK),
)

# Horizontal spans: fill over the full width, dashed edges, label at the left end of the span
horizontal_base = alt.Chart(horizontal_spans).encode(color=span_color)
horizontal_fill = horizontal_base.mark_rect(opacity=0.3).encode(
    y=alt.Y(start_field, type="quantitative", title=PRICE, scale=y_scale),
    y2=alt.Y2(end_field),
    tooltip=[
        alt.Tooltip(label_field, type="nominal", title=LABEL),
        alt.Tooltip(start_field, type="quantitative", title=START, format=".2f"),
        alt.Tooltip(end_field, type="quantitative", title=END, format=".2f"),
    ],
)
horizontal_start = horizontal_base.mark_rule(strokeWidth=2, strokeDash=[6, 4]).encode(
    y=alt.Y(start_field, type="quantitative", title=PRICE, scale=y_scale)
)
horizontal_end = horizontal_base.mark_rule(strokeWidth=2, strokeDash=[6, 4]).encode(
    y=alt.Y(end_field, type="quantitative", title=PRICE, scale=y_scale)
)
horizontal_labels = horizontal_base.mark_text(fontSize=12, fontWeight="bold", align="left", dx=8).encode(
    x=alt.value(0),
    y=alt.Y("span_middle", type="quantitative", title=PRICE, scale=y_scale),
    text=alt.Text(label_field, type="nominal"),
    color=alt.value(INK),
)

# The series, drawn over the spans
series_base = alt.Chart(series).transform_calculate(date_label=month_label(f"datum[{DATE!r}]"))
line = series_base.mark_line(strokeWidth=3, color=BRAND).encode(x=x_enc, y=y_enc, tooltip=series_tooltip)
points = series_base.mark_point(size=90, color=BRAND, filled=True).encode(x=x_enc, y=y_enc, tooltip=series_tooltip)

chart = (
    alt.layer(
        horizontal_fill,
        vertical_fill,
        horizontal_start,
        horizontal_end,
        vertical_start,
        vertical_end,
        line,
        points,
        vertical_labels,
        horizontal_labels,
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("span-basic · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK_SOFT,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK, fontSize=16)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    # Only a chart that does not fit lands here: scale an overshoot down as a whole, never crop,
    # then centre it on the canvas with the page colour
    shrink = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * shrink), round(img.height * shrink)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
