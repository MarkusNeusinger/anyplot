""" anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
EQUALITY_LABEL = "Line of equality"

# Columns: set these to your table's column names
REGION = "Region"  # role: group
HOUSEHOLD_SHARE = "Cumulative share of households, lowest emitters first"  # role: population_share
EMISSION_SHARE = "Cumulative share of household CO₂ emissions"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("emissions_lorenz.csv")
# Invented household CO₂ footprints (t per year) for three invented regions, 40 households each,
# sorted from the lowest to the highest emitter and accumulated into shares
rng = np.random.default_rng(42)
regions = {"Veldania": 0.55, "Corvessa": 0.85, "Lunmark": 1.25}
frames = []
for name, spread in regions.items():
    footprints = np.sort(rng.lognormal(mean=1.8, sigma=spread, size=40))
    frames.append(
        pd.DataFrame(
            {
                REGION: name,
                HOUSEHOLD_SHARE: np.linspace(0, 1, len(footprints) + 1),
                EMISSION_SHARE: np.concatenate([[0.0], np.cumsum(footprints) / footprints.sum()]),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SERIES = "Series"

# Gini = 1 − 2 × area under the curve (trapezoidal rule), per group in data order
groups = list(dict.fromkeys(df[REGION].dropna()))
labels = {}
ginis = {}
for group in groups:
    curve = df[df[REGION] == group].dropna(subset=[HOUSEHOLD_SHARE, EMISSION_SHARE]).sort_values(HOUSEHOLD_SHARE)
    ginis[group] = 1 - 2 * np.trapezoid(curve[EMISSION_SHARE], curve[HOUSEHOLD_SHARE])
    labels[group] = f"{group} · Gini {ginis[group]:.2f}"

plot_df = df.copy()
plot_df[SERIES] = plot_df[REGION].map(labels)
# Largest gap drawn first, so each smaller nested gap keeps its own tint on top
area_df = plot_df.iloc[np.argsort(-plot_df[REGION].map(ginis).to_numpy(dtype=float), kind="stable")]
equality_df = pd.DataFrame({HOUSEHOLD_SHARE: [0.0, 1.0], EMISSION_SHARE: [0.0, 1.0], SERIES: EQUALITY_LABEL})

series_domain = [labels[g] for g in groups] + [EQUALITY_LABEL]
color_scale = alt.Scale(domain=series_domain, range=[IMPRINT_PALETTE[i] for i in range(len(groups))] + [INK_SOFT])
dash_scale = alt.Scale(domain=series_domain, range=[[1, 0]] * len(groups) + [[7, 5]])


def tint(hex_color, strength):
    """Mix a curve color into the page background, so a nested gap shows its own curve's hue."""
    rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)])
    bg = np.array([int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)])
    return "#" + "".join(f"{round(v):02X}" for v in strength * rgb + (1 - strength) * bg)


# Each gap is filled with a light tint of its curve's color; drawn largest first, the next smaller
# gap covers it, so every band between neighbouring curves reads in the color of its upper curve
fill_scale = alt.Scale(
    domain=[labels[g] for g in groups],
    range=[tint(IMPRINT_PALETTE[i], 0.22 if THEME == "light" else 0.3) for i in range(len(groups))],
)

x_field = HOUSEHOLD_SHARE.translate(ESCAPE)
y_field = EMISSION_SHARE.translate(ESCAPE)
x_enc = alt.X(
    x_field,
    type="quantitative",
    title=HOUSEHOLD_SHARE,
    scale=alt.Scale(domain=[0, 1], nice=False),
    axis=alt.Axis(format=".0%", values=list(np.linspace(0, 1, 11)), titlePadding=10),
)
y_enc = alt.Y(
    y_field,
    type="quantitative",
    title=EMISSION_SHARE,
    scale=alt.Scale(domain=[0, 1], nice=False),
    axis=alt.Axis(format=".0%", values=list(np.linspace(0, 1, 11)), titlePadding=10),
)
legend = alt.Legend(
    title=None,
    orient="top-left",
    offset=16,
    padding=12,
    cornerRadius=4,
    symbolType="stroke",
    symbolSize=500,
    symbolStrokeWidth=3,
    symbolOpacity=1,
    labelFontSize=12,
    labelLimit=320,
)
tooltip = [
    alt.Tooltip(REGION.translate(ESCAPE), type="nominal", title=REGION),
    alt.Tooltip(x_field, type="quantitative", title=HOUSEHOLD_SHARE, format=".1%"),
    alt.Tooltip(y_field, type="quantitative", title=EMISSION_SHARE, format=".1%"),
]

# Gap between each curve and the diagonal, shaded in the curve's color
gaps = (
    alt.Chart(area_df)
    .mark_area(opacity=0.8, interpolate="linear")
    .encode(
        x=x_enc,
        y=alt.Y(y_field, type="quantitative", stack=None, title=EMISSION_SHARE),
        y2=alt.Y2(x_field),
        fill=alt.Fill(SERIES, type="nominal", scale=fill_scale, legend=None, sort=None),
        detail=alt.Detail(SERIES, type="nominal"),
    )
)

curves = (
    alt.Chart(plot_df)
    .mark_line(strokeWidth=3, point=alt.OverlayMarkDef(size=28, filled=True, opacity=0.9))
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(SERIES, type="nominal", scale=color_scale, legend=legend, sort=None),
        strokeDash=alt.StrokeDash(SERIES, type="nominal", scale=dash_scale, legend=legend, sort=None),
        order=alt.Order(x_field, type="quantitative"),
        tooltip=tooltip,
    )
)

equality = (
    alt.Chart(equality_df)
    .mark_line(strokeWidth=2.2)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(SERIES, type="nominal", scale=color_scale, legend=legend, sort=None),
        strokeDash=alt.StrokeDash(SERIES, type="nominal", scale=dash_scale, legend=legend, sort=None),
    )
)

title = "Household CO₂ Emissions · line-lorenz · python · altair · anyplot.ai"
title_size = round(16 * (67 / len(title) if len(title) > 67 else 1.0))

chart = (
    alt.layer(gaps, equality, curves)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, anchor="middle", offset=14),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
        titleFontWeight="normal",
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
