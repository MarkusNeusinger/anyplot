""" anyplot.ai
heatmap-loss-triangle: Actuarial Loss Development Triangle
Library: altair 6.3.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-11-30
"""

import os
import sys as _sys


# Prevent this file from shadowing the installed altair package.
# Python inserts the script's directory as sys.path[0] when running `python altair.py`.
_self_dir = os.path.dirname(os.path.abspath(__file__))
if _self_dir in _sys.path:
    _sys.path.remove(_self_dir)
del _sys, _self_dir

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (brand green first) and the amber semantic anchor for the IBNR boundary
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"

# Imprint sequential ramp for colored cells (fields), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Canvas: square 2400x2400 for the symmetric triangle
TW, TH = 2400, 2400

# Column names: change these to match your table
ACCIDENT_YEAR = "Accident Year"  # role: accident_year
DEV_PERIOD = "Development Period"  # role: development_period
CUMULATIVE = "Cumulative Amount (USD)"  # role: cumulative_amount
IS_PROJECTED = "Projected"  # role: is_projected

# Data: replace this block with your own table, one row per accident year and development period
np.random.seed(42)
accident_years = list(range(2015, 2025))
dev_periods = list(range(1, 11))
base_claims = np.array([3200, 3500, 3800, 4100, 3900, 4300, 4600, 4200, 4800, 5100]) * 1000
age_factors = [2.50, 1.45, 1.22, 1.12, 1.07, 1.04, 1.025, 1.015, 1.008]

triangle = np.zeros((len(accident_years), len(dev_periods)))
for i in range(len(accident_years)):
    triangle[i, 0] = base_claims[i] + np.random.normal(0, base_claims[i] * 0.05)
    for j in range(1, len(dev_periods)):
        triangle[i, j] = triangle[i, j - 1] * age_factors[j - 1] * (1 + np.random.normal(0, 0.01))

df = pd.DataFrame(
    {
        ACCIDENT_YEAR: np.repeat(accident_years, len(dev_periods)),
        DEV_PERIOD: np.tile(dev_periods, len(accident_years)),
        CUMULATIVE: np.round(triangle.ravel()),
        IS_PROJECTED: (
            np.add.outer(np.arange(len(accident_years)), np.arange(len(dev_periods))) >= len(accident_years)
        ).ravel(),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
STATUS = "Status"
LABEL = "Label"
FACTOR = "Factor"
FACTOR_ROW = "Dev Factor"

projected = df[IS_PROJECTED].fillna(False).astype(bool)
cells = df.copy()
cells[ACCIDENT_YEAR] = df[ACCIDENT_YEAR].astype(str)
cells[STATUS] = np.where(projected, "Projected (IBNR)", "Actual")
cells[LABEL] = [f"{v / 1e6:.1f}M" if v >= 1e6 else f"{v / 1e3:.0f}K" for v in df[CUMULATIVE]]
year_order = list(dict.fromkeys(cells[ACCIDENT_YEAR]))

# Volume-weighted chain-ladder age-to-age factors from the observed cells only
amounts = df.pivot(index=ACCIDENT_YEAR, columns=DEV_PERIOD, values=CUMULATIVE).to_numpy()
observed = ~df.pivot(index=ACCIDENT_YEAR, columns=DEV_PERIOD, values=IS_PROJECTED).fillna(False).to_numpy().astype(bool)
both = observed[:, 1:] & observed[:, :-1]
factors = np.where(both, amounts[:, 1:], 0).sum(axis=0) / np.where(both, amounts[:, :-1], 0).sum(axis=0)
df_factors = pd.DataFrame(
    {
        ACCIDENT_YEAR: FACTOR_ROW,
        DEV_PERIOD: sorted(df[DEV_PERIOD].unique())[: len(factors)],
        FACTOR: [f"{f:.3f}" for f in factors],
    }
)

lo, hi = df[CUMULATIVE].min(), df[CUMULATIVE].max()
stop_domain = [lo + p * (hi - lo) for p, _ in SEQ_FIELDS]
# Cell text flips to the page color where the ramp is dark (light theme) or light (dark theme)
cut = lo + (0.55 if THEME == "light" else 0.22) * (hi - lo)
# Faded projected cells sit between ramp and page, so they always take the plain ink
on_light_cell = (cells[CUMULATIVE] <= cut) | projected

x_enc = alt.X(
    DEV_PERIOD.translate(ESCAPE),
    type="ordinal",
    title=DEV_PERIOD,
    axis=alt.Axis(labelFontSize=10, titleFontSize=12, labelAngle=0, orient="top", titlePadding=10),
)
y_enc = alt.Y(
    ACCIDENT_YEAR.translate(ESCAPE),
    type="nominal",
    title=ACCIDENT_YEAR,
    sort=year_order + [FACTOR_ROW],
    axis=alt.Axis(labelFontSize=10, titleFontSize=12, titlePadding=10),
)

# Heatmap cells: Imprint sequential ramp encodes claim size; opacity marks the projected region
heatmap = (
    alt.Chart(cells)
    .mark_rect(stroke=PAGE_BG, strokeWidth=1.5, cornerRadius=1)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            CUMULATIVE.translate(ESCAPE),
            type="quantitative",
            title=CUMULATIVE,
            scale=alt.Scale(domain=stop_domain, range=[c for _, c in SEQ_FIELDS], interpolate="rgb"),
            legend=alt.Legend(
                titleFontSize=10,
                labelFontSize=10,
                gradientLength=200,
                gradientThickness=12,
                orient="right",
                padding=6,
                offset=12,
                format="~s",
            ),
        ),
        opacity=alt.when(alt.datum[STATUS] == "Actual").then(alt.value(1.0)).otherwise(alt.value(0.6)),
        tooltip=[
            alt.Tooltip(ACCIDENT_YEAR.translate(ESCAPE), type="nominal", title=ACCIDENT_YEAR),
            alt.Tooltip(DEV_PERIOD.translate(ESCAPE), type="ordinal", title=DEV_PERIOD),
            alt.Tooltip(CUMULATIVE.translate(ESCAPE), type="quantitative", format=",.0f", title=CUMULATIVE),
            alt.Tooltip(STATUS, type="nominal"),
        ],
    )
)

# Dashed amber border on projected cells: the latest-evaluation boundary
projected_border = (
    alt.Chart(cells[projected])
    .mark_rect(stroke=AMBER, strokeWidth=2.5, strokeDash=[6, 3], filled=False, cornerRadius=1)
    .encode(x=x_enc, y=y_enc)
)

# Cell amounts: ink flips with the ramp so the label stays readable on each cell
text = alt.layer(
    *[
        alt.Chart(cells[flag])
        .mark_text(fontSize=11, fontWeight="bold", color=ink)
        .encode(x=x_enc, y=y_enc, text=alt.Text(LABEL, type="nominal"))
        for flag, ink in ((on_light_cell, INK), (~on_light_cell, PAGE_BG))
    ]
)

# Age-to-age factors as a separate row below the triangle
factor_bg = (
    alt.Chart(df_factors)
    .mark_rect(fill=ELEVATED_BG, stroke=INK_SOFT, strokeWidth=1, cornerRadius=1)
    .encode(x=x_enc, y=y_enc)
)
factor_text = (
    alt.Chart(df_factors)
    .mark_text(fontSize=11, fontWeight="bold", color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, text=alt.Text(FACTOR, type="nominal"))
)

# Status legend at the bottom, apart from the right-side color legend
status_legend = (
    alt.Chart(pd.DataFrame({"legend_label": ["Actual (Observed)", "Projected (IBNR)"]}))
    .mark_square(size=0, opacity=0)
    .encode(
        opacity=alt.Opacity(
            "legend_label",
            type="nominal",
            scale=alt.Scale(domain=["Actual (Observed)", "Projected (IBNR)"], range=[1.0, 0.6]),
            legend=alt.Legend(
                title="Status",
                titleFontSize=10,
                labelFontSize=10,
                orient="bottom",
                padding=6,
                offset=12,
                symbolType="square",
                symbolSize=150,
                symbolStrokeWidth=1.5,
                symbolFillColor=IMPRINT_PALETTE[0],
            ),
        )
    )
)

chart = (
    (heatmap + projected_border + text + factor_bg + factor_text + status_legend)
    .properties(
        width=TW // 4,
        height=TH // 4,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "heatmap-loss-triangle · python · altair · anyplot.ai",
            subtitle=[
                "Cumulative paid claims development triangle with chain-ladder projections.",
                "Full opacity = actual observed  |  Faded + dashed border = projected (IBNR)  |  Bottom row = age-to-age factors.",
            ],
            fontSize=16,
            subtitleFontSize=11,
            subtitleColor=INK_MUTED,
            color=INK,
            anchor="start",
            offset=12,
        ),
    )
    .configure_axis(grid=False, domainWidth=0, labelColor=INK_SOFT, titleColor=INK, tickColor=INK_SOFT)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
