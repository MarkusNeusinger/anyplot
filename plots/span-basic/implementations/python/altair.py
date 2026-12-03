"""anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — 8 hues, theme-independent, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # semantic anchor — warning / caution (outside the categorical pool)

BRAND = IMPRINT_PALETTE[0]  # position 1 — always the primary series (price line)
# Semantic exception (see default-style-guide.md "Color Philosophy"): the recession
# is a bad/loss period, so it uses the deferred red anchor (position 5) rather than
# the next ordinal slot; the warning threshold band uses the dedicated amber anchor.
# Both spans carry an explicit text label ("Recession Period" / "Warning Zone") so
# the semantic mapping is unambiguous, per the style guide's requirement.
RECESSION_COLOR = IMPRINT_PALETTE[4]  # matte red — bad/loss semantic anchor
WARNING_COLOR = ANYPLOT_AMBER  # amber — warning semantic anchor
# Amber text on the pale-cream light bg falls below WCAG 3:1 (documented amber/light
# tension in the style guide); darken the "Warning Zone" label text only in light mode
# — the span fill/edge rules keep the true amber anchor in both themes.
RECESSION_LABEL_COLOR = RECESSION_COLOR if THEME == "light" else "#E58A8A"  # red lightened for the dark fill
WARNING_LABEL_COLOR = "#6B5518" if THEME == "light" else WARNING_COLOR

# Columns: set these to your table's column names
START = "Start"  # role: start
END = "End"  # role: end
DIRECTION = "Direction"  # role: direction
DATE = "Date"  # role: extra
PRICE = "Stock Price ($)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv", parse_dates=[DATE])
np.random.seed(42)
dates = pd.date_range(start="2007-01-01", periods=36, freq="MS")
prices = [100.0]
for i in range(1, 36):
    drift = -0.01 if 12 <= i < 24 else 0.008
    prices.append(prices[-1] * (1 + drift + np.random.randn() * 0.03))
# One row per month; the first two rows also carry one span each (a date range, then a price range)
span_rows = [(dates[12], dates[-1], "vertical"), (85.0, 95.0, "horizontal")]
df = pd.DataFrame(
    {
        DATE: dates,
        PRICE: prices,
        START: pd.Series([row[0] for row in span_rows] + [None] * (len(dates) - len(span_rows)), dtype=object),
        END: pd.Series([row[1] for row in span_rows] + [None] * (len(dates) - len(span_rows)), dtype=object),
        DIRECTION: [row[2] for row in span_rows] + [None] * (len(dates) - len(span_rows)),
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
date_field = DATE.translate(ESCAPE)
price_field = PRICE.translate(ESCAPE)

# Vertical span: from the first date of the dip to the last date of the data
spans = df.dropna(subset=[START, END])
vertical = spans.iloc[0]  # the first span row is the date range
horizontal = spans.iloc[1]  # the second is the price range
recession_start = pd.Timestamp(vertical[START])
recession_end = pd.Timestamp(vertical[END])
recession_middle = recession_start + (recession_end - recession_start) / 2
warning_low = float(horizontal[START])
warning_high = float(horizontal[END])

price_lo = min(df[PRICE].min(), warning_low) * 0.9
price_hi = df[PRICE].max() * 1.05
price_scale = alt.Scale(domain=[price_lo, price_hi], nice=False)
label_top = price_hi - 0.04 * (price_hi - price_lo)
warning_middle = (warning_low + warning_high) / 2

x_enc = alt.X(
    date_field,
    type="temporal",
    title=DATE,
    axis=alt.Axis(labelFontSize=10, titleFontSize=12, tickCount={"interval": "month", "step": 6}, format="%b %Y"),
)
y_enc = alt.Y(
    price_field, type="quantitative", title=PRICE, scale=price_scale, axis=alt.Axis(labelFontSize=10, titleFontSize=12)
)
tooltip = [
    alt.Tooltip(date_field, type="temporal", title=DATE, format="%b %Y"),
    alt.Tooltip(price_field, type="quantitative", title=PRICE, format=".2f"),
]

prices_only = df[[DATE, PRICE]]  # the span columns hold mixed types the chart spec cannot serialize
line = alt.Chart(prices_only).mark_line(strokeWidth=3, color=BRAND).encode(x=x_enc, y=y_enc, tooltip=tooltip)
points = alt.Chart(prices_only).mark_point(size=90, color=BRAND, filled=True).encode(x=x_enc, y=y_enc, tooltip=tooltip)

# Spans and their edge lines and labels
recession = pd.DataFrame({"start": [recession_start], "end": [recession_end]})
vertical_span = (
    alt.Chart(recession).mark_rect(opacity=0.30, color=RECESSION_COLOR).encode(x=alt.X("start:T"), x2=alt.X2("end:T"))
)
recession_edges = (
    alt.Chart(pd.DataFrame({"edge": [recession_start, recession_end]}))
    .mark_rule(strokeWidth=2, strokeDash=[6, 4], color=RECESSION_COLOR)
    .encode(x=alt.X("edge:T"))
)

warning = pd.DataFrame({"low": [warning_low], "high": [warning_high]})
horizontal_span = (
    alt.Chart(warning)
    .mark_rect(opacity=0.2, color=WARNING_COLOR)
    .encode(y=alt.Y("low:Q", scale=price_scale), y2=alt.Y2("high:Q"))
)
warning_edges = (
    alt.Chart(pd.DataFrame({"edge": [warning_low, warning_high]}))
    .mark_rule(strokeWidth=2, strokeDash=[6, 4], color=WARNING_COLOR)
    .encode(y=alt.Y("edge:Q", scale=price_scale))
)

recession_label = (
    alt.Chart(pd.DataFrame({"x": [recession_middle], "y": [label_top], "text": ["Recession Period"]}))
    .mark_text(fontSize=12, fontWeight="bold", color=RECESSION_LABEL_COLOR)
    .encode(x="x:T", y=alt.Y("y:Q", scale=price_scale), text="text:N")
)
warning_label = (
    alt.Chart(pd.DataFrame({"x": [df[DATE].min()], "y": [warning_middle], "text": ["Warning Zone"]}))
    .mark_text(fontSize=11, fontWeight="bold", color=WARNING_LABEL_COLOR, align="left", dx=8)
    .encode(x="x:T", y=alt.Y("y:Q", scale=price_scale), text="text:N")
)

chart = (
    alt.layer(
        horizontal_span, warning_edges, vertical_span, recession_edges, line, points, recession_label, warning_label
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
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.15, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
    .configure_title(color=INK, fontSize=16)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
