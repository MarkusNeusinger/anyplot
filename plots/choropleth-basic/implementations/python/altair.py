"""anyplot.ai
choropleth-basic: Choropleth Map with Regional Coloring
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os

import altair as alt
from altair.datasets import data
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint imprint_seq ramp, fields stops (colored regions fill the plot), low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
NO_DATA = "#8A8A84"

# Colour scale: 2 % to an open last step "16 % or more", so a few extreme counties
# (up to ~30 %) do not push the ordinary ones into one shade
RATE_LOW, RATE_HIGH = 0.02, 0.16
LEGEND_TICKS = [0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16]

# Column constants
COUNTY_ID = "id"  # role: join key to the county shapes
RATE = "Unemployment rate"  # role: value shaded on the map

# Data - US unemployment rate by county, 2009: US Bureau of Labor Statistics (LAUS), via vega-datasets
counties = alt.topo_feature(data.us_10m.url, "counties")
df = data.unemployment().rename(columns={"rate": RATE})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
rate_field = RATE.translate(ESCAPE)
title = "US County Unemployment · choropleth-basic · python · altair · anyplot.ai"
title_fontsize = round(18 * min(1.0, 67 / len(title)))

chart = (
    alt.Chart(counties)
    .mark_geoshape(stroke=PAGE_BG, strokeWidth=0.3)
    .encode(
        color=alt.condition(
            f"isValid(datum['{RATE}'])",
            alt.Color(
                rate_field,
                type="quantitative",
                title="Unemployment rate, 2009",
                scale=alt.Scale(
                    domain=[RATE_LOW + p * (RATE_HIGH - RATE_LOW) for p, _ in SEQ_FIELDS],
                    range=[c for _, c in SEQ_FIELDS],
                    interpolate="rgb",
                    clamp=True,
                ),
                legend=alt.Legend(
                    values=LEGEND_TICKS,
                    labelExpr=f"datum.value >= {RATE_HIGH} ? '{RATE_HIGH:.0%} or more' : format(datum.value, '.0%')",
                    gradientLength=300,
                    gradientThickness=16,
                ),
            ),
            alt.value(NO_DATA),
        ),
        tooltip=[
            alt.Tooltip(COUNTY_ID, type="nominal", title="County ID"),
            alt.Tooltip(rate_field, type="quantitative", title=RATE, format=".1%"),
        ],
    )
    .transform_lookup(lookup="id", from_=alt.LookupData(df, COUNTY_ID, [RATE]))
    .project(type="albersUsa")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(title, fontSize=title_fontsize, anchor="middle"),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure(background=PAGE_BG)
    .configure_title(color=INK, fontWeight="bold")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=13,
        orient="right",
        offset=10,
        padding=8,
    )
)

# Save as PNG and HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.interactive().save(f"plot-{THEME}.html")

# Pad (never crop) to the canonical landscape canvas
TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    scale = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
