""" anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # Imprint "muted" anchor: frame, connectors, inset border

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DASHES = [[1, 0], [10, 4], [3, 3], [12, 3, 3, 3]]

# Constants: the magnified window (x from, x to, y from, y to) and where the inset sits,
# as fractions of the main plot area (left, right, top, bottom; 0 is the left or top edge)
WINDOW_X0, WINDOW_X1, WINDOW_Y0, WINDOW_Y1 = 200, 240, 3.19, 3.24
INSET_LEFT, INSET_RIGHT, INSET_TOP, INSET_BOTTOM = 0.20, 0.74, 0.05, 0.40

# Columns: set these to your table's column names
DAY = "Days since test launch"  # role: x
CONVERSION = "Cumulative conversion rate (%)"  # role: y
DESIGN = "Checkout design"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("checkout_test.csv")
rng = np.random.default_rng(8)
days = np.arange(1, 241)
frames = []
# Each design: long-run daily conversion rate (%). A short novelty bump decays in the first days; the
# cumulative rate is total orders over total visitors, so early values scatter and then settle
for design, final in [("One-page checkout", 3.222), ("Three-step checkout", 3.204), ("Guest checkout", 3.212)]:
    daily_rate = (final + 0.5 * np.exp(-days / 8)) / 100
    visitors = rng.poisson(6000, days.size)
    orders = rng.binomial(visitors, daily_rate)
    rate = 100 * np.cumsum(orders) / np.cumsum(visitors)
    frames.append(pd.DataFrame({DAY: days, CONVERSION: rate, DESIGN: design}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
designs = list(dict.fromkeys(df[DESIGN].dropna()))
lines = df.dropna(subset=[DAY, CONVERSION]).sort_values([DESIGN, DAY], kind="stable")

# Main domain: a margin past the window keeps every side of the frame clear of the axis line,
# a margin before the first day keeps the lines off the y axis,
# and the room above the curves belongs to the inset
x_lo = min(lines[DAY].min(), WINDOW_X0)
x_hi = max(lines[DAY].max(), WINDOW_X1)
x_domain = [x_lo - 0.03 * (x_hi - x_lo), x_hi + 0.04 * (x_hi - x_lo)]
y_lo = min(lines[CONVERSION].min(), WINDOW_Y0)
y_hi = max(lines[CONVERSION].max(), WINDOW_Y1)
y_domain = [y_lo - 0.05 * (y_hi - y_lo), y_hi + 0.75 * (y_hi - y_lo)]

# Inset rectangle in main data units, from its fractions of the plot area
inset_x0 = x_domain[0] + INSET_LEFT * (x_domain[1] - x_domain[0])
inset_x1 = x_domain[0] + INSET_RIGHT * (x_domain[1] - x_domain[0])
inset_y1 = y_domain[1] - INSET_TOP * (y_domain[1] - y_domain[0])
inset_y0 = y_domain[1] - INSET_BOTTOM * (y_domain[1] - y_domain[0])

# Inset rows: every row inside the window plus each line's crossing of the window's x edges,
# so a line runs from edge to edge of the inset
zoom_parts = []
for design, rows in lines.groupby(DESIGN, sort=False):
    edges = pd.DataFrame(
        {
            DAY: [WINDOW_X0, WINDOW_X1],
            CONVERSION: np.interp([WINDOW_X0, WINDOW_X1], rows[DAY], rows[CONVERSION]),
            DESIGN: design,
        }
    )
    inside = rows[(rows[DAY] > WINDOW_X0) & (rows[DAY] < WINDOW_X1)]
    zoom_parts.append(pd.concat([edges.iloc[:1], inside, edges.iloc[1:]], ignore_index=True))
zoom = pd.concat(zoom_parts, ignore_index=True)

color = alt.Color(
    DESIGN.translate(ESCAPE),
    type="nominal",
    title=DESIGN,
    sort=designs,
    scale=alt.Scale(domain=designs, range=IMPRINT_PALETTE),
    legend=alt.Legend(orient="top", direction="horizontal", titleOrient="left", symbolStrokeWidth=4)
    if len(designs) > 1
    else None,
)
dash = alt.StrokeDash(
    DESIGN.translate(ESCAPE), type="nominal", sort=designs, legend=None, scale=alt.Scale(domain=designs, range=DASHES)
)
x_main = alt.Scale(domain=x_domain, nice=False, zero=False)
y_main = alt.Scale(domain=y_domain, nice=False, zero=False)

x_enc = alt.X(DAY.translate(ESCAPE), type="quantitative", title=DAY, scale=x_main, axis=alt.Axis(grid=False))
y_enc = alt.Y(
    CONVERSION.translate(ESCAPE),
    type="quantitative",
    title=CONVERSION,
    scale=y_main,
    axis=alt.Axis(format=".1f", grid=True),
)
main_lines = (
    alt.Chart(lines)
    .mark_line(strokeWidth=3)
    .encode(x=x_enc, y=y_enc, color=color, strokeDash=dash, detail=alt.Detail(DESIGN.translate(ESCAPE), type="nominal"))
)

# Frame, connectors (lower left to lower left, upper right to upper right, so with the inset
# left of the frame they run through neither rectangle) and the inset's opaque card,
# on the main plot's own fields so they share its scales and axes
label_pad_x = 0.055 * (x_domain[1] - x_domain[0])
label_pad_y = 0.075 * (y_domain[1] - y_domain[0])
boxes = pd.DataFrame(
    {
        DAY: [inset_x0 - label_pad_x, WINDOW_X0, inset_x0],
        "x_end": [inset_x1 + label_pad_x / 3, WINDOW_X1, inset_x1],
        CONVERSION: [inset_y0, WINDOW_Y0, inset_y0],
        "y_end": [inset_y1 + label_pad_y, WINDOW_Y1, inset_y1],
        "fill": [PAGE_BG, "transparent", ELEVATED_BG],
        "stroke": ["transparent", INK_MUTED, INK_MUTED],
    }
)
connectors = pd.DataFrame(
    {
        DAY: [WINDOW_X0, WINDOW_X1],
        CONVERSION: [WINDOW_Y0, WINDOW_Y1],
        "x_end": [inset_x0, inset_x1],
        "y_end": [inset_y0, inset_y1],
    }
)
frame_and_card = (
    alt.Chart(boxes)
    .mark_rect(strokeWidth=1.8)
    .encode(
        x=x_enc,
        x2="x_end",
        y=y_enc,
        y2="y_end",
        fill=alt.Fill("fill", type="nominal", scale=None),
        stroke=alt.Stroke("stroke", type="nominal", scale=None),
    )
)
connector_lines = (
    alt.Chart(connectors).mark_rule(color=INK_MUTED, strokeWidth=1.4).encode(x=x_enc, x2="x_end", y=y_enc, y2="y_end")
)
# Connectors above the card, so its label backing cannot hide their ends at the inset corners
main_layer = alt.layer(main_lines, frame_and_card, connector_lines)

# Inset: the same rows on scales whose domain is the window and whose range is the inset rectangle
inset_lines = (
    alt.Chart(zoom)
    .mark_line(strokeWidth=3.5)
    .encode(
        x=alt.X(
            DAY.translate(ESCAPE),
            type="quantitative",
            scale=alt.Scale(
                domain=[WINDOW_X0, WINDOW_X1],
                range=[{"expr": f"width * {INSET_LEFT}"}, {"expr": f"width * {INSET_RIGHT}"}],
                nice=False,
                zero=False,
            ),
            axis=alt.Axis(
                orient="top",
                offset={"expr": f"-height * {INSET_TOP}"},
                title=None,
                zindex=1,
                grid=False,
                tickCount=5,
                format="d",
            ),
        ),
        y=alt.Y(
            CONVERSION.translate(ESCAPE),
            type="quantitative",
            scale=alt.Scale(
                domain=[WINDOW_Y0, WINDOW_Y1],
                range=[{"expr": f"height * {INSET_BOTTOM}"}, {"expr": f"height * {INSET_TOP}"}],
                nice=False,
                zero=False,
                clamp=True,
            ),
            axis=alt.Axis(
                orient="left",
                offset={"expr": f"-width * {INSET_LEFT}"},
                title=None,
                zindex=1,
                grid=False,
                tickCount=4,
                format=".2f",
            ),
        ),
        color=color,
        strokeDash=dash,
        detail=alt.Detail(DESIGN.translate(ESCAPE), type="nominal"),
    )
)

title = "Checkout Test · line-zoomed-inset · python · altair · anyplot.ai"
chart = (
    alt.layer(main_layer, inset_lines)
    .resolve_scale(x="independent", y="independent", color="shared", strokeDash="shared")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title))), fontWeight="bold", anchor="start"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
    )
    .configure_title(color=INK)
    .configure_legend(labelColor=INK_SOFT, titleColor=INK, labelFontSize=10, titleFontSize=10, symbolSize=300)
)

# Save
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
