""" anyplot.ai
bubble-basic: Basic Bubble Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Created: 2026-12-03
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

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FUNDING = "Funding ($M)"  # role: x
REVENUE = "Revenue ($M)"  # role: y
SEGMENT_SHARE = "Segment Share (%)"  # role: size
STAGE = "Stage"  # role: extra

# Data: tech startup metrics, funding vs revenue, sized by segment share, colored by stage.
# Replace this block with your own table, for example df = pd.read_csv("startups.csv")
np.random.seed(42)
n = 49
stage_order = ["Seed", "Series A", "Series B", "Growth"]

stages = np.random.choice(stage_order, size=n, p=[0.25, 0.30, 0.25, 0.20])

stage_funding = {"Seed": (6, 3.5), "Series A": (15, 5.5), "Series B": (40, 9), "Growth": (60, 12)}
funding_m = np.array([np.random.normal(*stage_funding[s]) for s in stages])
funding_m = np.clip(funding_m, 1, 80)

revenue_m = funding_m * np.random.uniform(0.6, 1.6, size=n) + np.random.normal(5, 3.5, size=n)
revenue_m = np.clip(revenue_m, 2, 118)

# Segment share (%) of each company's own addressable segment, drawn independently of
# Stage so bubble size carries information the color does not.
segment_share = np.clip(np.random.normal(30, 13, size=n), 8, 62)

# Two counter-examples appended so funding and revenue don't form one near-linear cloud:
# a high-funded, low-revenue laggard and a capital-efficient, low-funded high-revenue climber.
df = pd.DataFrame(
    {
        FUNDING: np.append(np.round(funding_m, 1), [68.5, 11.0]),
        REVENUE: np.append(np.round(revenue_m, 1), [7.2, 54.0]),
        SEGMENT_SHARE: np.append(np.round(segment_share, 1), [22.0, 31.0]),
        STAGE: pd.Categorical(np.append(stages, ["Series B", "Series A"]), categories=stage_order, ordered=True),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
fx, fy, fs, fg = (c.translate(ESCAPE) for c in (FUNDING, REVENUE, SEGMENT_SHARE, STAGE))
stage_levels = df[STAGE].dropna().drop_duplicates().sort_values().astype(str).tolist()
size_values = df[SEGMENT_SHARE].quantile([0, 1 / 3, 2 / 3, 1]).round(-1).astype(int).unique().tolist()

# Legend-bound selection: clicking a Stage in the saved HTML spotlights that cohort.
# The default all-selected state leaves the static PNG at one uniform opacity.
stage_selection = alt.selection_point(fields=[fg], bind="legend")

bubbles = (
    alt.Chart(df)
    .mark_circle(stroke=PAGE_BG, strokeWidth=2)
    .encode(
        # Largest bubbles first (behind), smallest on top, so dense clusters stay legible
        order=alt.Order(fs, type="quantitative", sort="descending"),
        x=alt.X(
            fx,
            type="quantitative",
            title=FUNDING,
            scale=alt.Scale(domain=[0, df[FUNDING].max() * 1.08], nice=False),
            axis=alt.Axis(domain=False, ticks=False),
        ),
        y=alt.Y(
            fy,
            type="quantitative",
            title=REVENUE,
            scale=alt.Scale(domain=[0, df[REVENUE].max() * 1.08], nice=False),
            axis=alt.Axis(domain=False, ticks=False),
        ),
        size=alt.Size(
            fs,
            type="quantitative",
            scale=alt.Scale(range=[0, 1600], domain=[0, df[SEGMENT_SHARE].max()], zero=True),  # area = k * value
            legend=alt.Legend(
                title=SEGMENT_SHARE,
                values=size_values,
                symbolFillColor=INK_SOFT,  # neutral: the size legend applies to every Stage
                symbolStrokeColor=PAGE_BG,
                symbolOpacity=0.65,
                direction="vertical",
            ),
        ),
        color=alt.Color(
            fg,
            type="nominal",
            title=STAGE,
            sort=None,
            scale=alt.Scale(domain=stage_levels, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                title=STAGE, symbolType="circle", symbolSize=260, symbolStrokeWidth=0, symbolOpacity=0.65
            ),
        ),
        opacity=alt.condition(stage_selection, alt.value(0.5), alt.value(0.1)),
        tooltip=[
            alt.Tooltip(fg, type="nominal", title=STAGE),
            alt.Tooltip(fx, type="quantitative", title=FUNDING),
            alt.Tooltip(fy, type="quantitative", title=REVENUE),
            alt.Tooltip(fs, type="quantitative", title=SEGMENT_SHARE),
        ],
    )
    .add_params(stage_selection)
)

chart = (
    bubbles.properties(
        width=800,
        height=450,
        background=PAGE_BG,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(
            "bubble-basic · python · altair · anyplot.ai",
            fontSize=20,
            fontWeight="bold",
            color=INK,
            anchor="middle",
            subtitle="Tech Startup Metrics — Funding vs Revenue by Stage & Segment Share",
            subtitleFontSize=14,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        gridColor=INK, gridOpacity=0.15, labelColor=INK_SOFT, titleColor=INK, labelFontSize=14, titleFontSize=16
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeWidth=0,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=14,
        titleFontSize=14,
        orient="right",
        padding=10,
    )
)

# Save PNG
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad only (never crop) to the exact canvas
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML
chart.save(f"plot-{THEME}.html")
