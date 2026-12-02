"""anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import altair as alt
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — semantic exception applied: green=gain, matte red=loss, blue=total/baseline
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
POSITIVE_COLOR = IMPRINT_PALETTE[0]  # brand green, always first
NEGATIVE_COLOR = IMPRINT_PALETTE[4]  # semantic anchor for loss
TOTAL_COLOR = IMPRINT_PALETTE[2]  # blue for the start and end totals

# Columns: set these to your table's column names
STEP = "Category"  # role: category
AMOUNT = "Amount ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("steps.csv")
# The first row is the start total, the last row the end total (its amount is computed).
df = pd.DataFrame(
    {
        STEP: ["Revenue", "Cost of Goods", "Operating Expenses", "Other Income", "Taxes", "Net Income"],
        AMOUNT: [500, -200, -150, 25, -45, None],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
changes = df[AMOUNT].fillna(0)
changes.iloc[-1] = 0
running = changes.cumsum()
before = running - changes
is_total = pd.Series(False, index=df.index)
is_total.iloc[[0, -1]] = True
kind = ["negative" if c < 0 else "positive" for c in changes]
kind = ["total" if t else k for t, k in zip(is_total, kind, strict=True)]

steps = pd.DataFrame(
    {
        "step": df[STEP],
        "low": before.where(~is_total, 0).combine(running, min),
        "high": before.where(~is_total, 0).combine(running, max),
        "kind": kind,
        "level": running,
    }
)
steps["mid"] = (steps["low"] + steps["high"]) / 2
steps["label"] = [
    f"${v:,.0f}" if t else f"{'+' if c > 0 else '-'}${abs(c):,.0f}"
    for t, v, c in zip(is_total, running, changes, strict=True)
]

x_step = alt.X("step", type="nominal", sort=None, title=STEP, axis=alt.Axis(labelAngle=-20, grid=False))
color_scale = alt.Scale(domain=["total", "positive", "negative"], range=[TOTAL_COLOR, POSITIVE_COLOR, NEGATIVE_COLOR])

bars = (
    alt.Chart(steps)
    .mark_bar(size=70, stroke=INK_SOFT, strokeWidth=1)
    .encode(
        x=x_step,
        y=alt.Y("low", type="quantitative", title=AMOUNT, axis=alt.Axis(gridOpacity=0.12)),
        y2="high",
        color=alt.Color("kind", type="nominal", scale=color_scale, legend=None),
    )
)

# Value labels sit centered on their own fill: white on the blue and red fills, ink on the green one;
# the totals are bold and larger so the start and end read first.
label_style = {
    "total": {"fontSize": 15, "fontWeight": "bold", "color": "#FFFFFF"},
    "positive": {"fontSize": 13, "fontWeight": "normal", "color": "#1A1A17"},
    "negative": {"fontSize": 13, "fontWeight": "normal", "color": "#FFFFFF"},
}
labels = [
    alt.Chart(steps)
    .transform_filter(alt.datum.kind == name)
    .mark_text(**style)
    .encode(x=alt.X("step", type="nominal", sort=None), y=alt.Y("mid", type="quantitative"), text="label")
    for name, style in label_style.items()
]

# Running total of each change bar, just outside the bar's end: below a loss, above a gain
steps["running"] = [f"${v:,.0f}" for v in running]
running_style = {"positive": {"baseline": "bottom", "dy": -4}, "negative": {"baseline": "top", "dy": 4}}
labels += [
    alt.Chart(steps)
    .transform_filter(alt.datum.kind == name)
    .mark_text(fontSize=13, color=INK, **style)
    .encode(x=alt.X("step", type="nominal", sort=None), y=alt.Y("level", type="quantitative"), text="running")
    for name, style in running_style.items()
]

# Dashed connectors carry each running level to the next bar
connectors = (
    alt.Chart(
        pd.DataFrame({"from": steps["step"][:-1].to_numpy(), "to": steps["step"][1:].to_numpy(), "level": running[:-1]})
    )
    .mark_rule(color=INK_SOFT, strokeDash=[5, 3], strokeWidth=1.2)
    .encode(x=alt.X("from", type="nominal", sort=None), x2="to", y=alt.Y("level", type="quantitative"))
)

title = "waterfall-basic · python · altair · anyplot.ai"
chart = (
    alt.layer(connectors, bars, *labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title, fontSize=18, color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=14,
    )
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
