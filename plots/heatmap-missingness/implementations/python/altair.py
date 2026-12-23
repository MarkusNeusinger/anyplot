""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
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
BRAND = "#009E73"  # Imprint palette position 1: the present cells

# Constants
PRESENT = "Present"
MISSING = "Missing"
VARIABLE = "Variable"  # name of the long-form column that holds the variable names
STATE = "State"  # name of the long-form column that holds present / missing

# Columns: set these to your table's column names
RECORD = "Record"  # role: record
VARIABLES = [
    "Age (years)",
    "Sex",
    "BMI (kg/m²)",
    "Systolic BP (mmHg)",
    "HbA1c (%)",
    "Fasting glucose (mg/dL)",
    "LDL cholesterol (mg/dL)",
    "eGFR (mL/min)",
    "Smoker",
    "Insulin dose (units/day)",
    "Visit date",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("clinic_registry.csv")
# An invented diabetes-clinic registry of 200 patient visits; the lab feed was down for records 121-138
np.random.seed(42)
n_records = 200
lab_outage = np.zeros(n_records, dtype=bool)
lab_outage[120:138] = True
on_insulin = np.random.rand(n_records) < 0.35
values = [
    np.random.randint(28, 86, n_records).astype(float),  # age, the one complete variable
    np.random.choice(["F", "M"], n_records).astype(object),
    np.round(np.random.normal(30.5, 5.2, n_records), 1),
    np.round(np.random.normal(134, 16, n_records)),
    np.round(np.random.normal(7.6, 1.3, n_records), 1),
    np.round(np.random.normal(152, 38, n_records)),
    np.round(np.random.normal(104, 30, n_records)),
    np.round(np.random.normal(78, 20, n_records)),
    (np.random.rand(n_records) < 0.22).astype(object),  # False is a present value
    np.where(on_insulin, np.random.randint(10, 80, n_records), 0).astype(float),  # 0 is a present value
    pd.Timestamp("2026-01-05") + pd.to_timedelta(np.arange(n_records) // 2, unit="D"),
]
gap_rates = [0.0, 0.01, 0.05, 0.03, 0.04, 0.06, 0.09, 0.04, 0.12, 0.03, 0.015]
from_lab = [False, False, False, False, True, True, True, True, False, False, False]
table = {RECORD: np.arange(1, n_records + 1)}
for name, column, rate, lab in zip(VARIABLES, values, gap_rates, from_lab, strict=True):
    gaps = (np.random.rand(n_records) < rate) | (lab & lab_outage)
    table[name] = pd.Series(column).mask(gaps)
df = pd.DataFrame(table)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
presence = df[VARIABLES].notna()
cells = (
    pd.concat([df[[RECORD]], presence], axis=1)
    .melt(id_vars=RECORD, var_name=VARIABLE, value_name=STATE)
    .replace({STATE: {True: PRESENT, False: MISSING}})
)
shares = pd.DataFrame({VARIABLE: VARIABLES, "share": [f"{p:.0%}" for p in presence.mean()]})
tick_step = max(1, len(df) // 10)
record_ticks = df[RECORD].iloc[::tick_step].dropna().tolist()

title = "Diabetes Clinic Registry · heatmap-missingness · python · altair · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

x_shared = alt.X(
    VARIABLE,
    type="nominal",
    sort=VARIABLES,
    title=None,
    scale=alt.Scale(paddingInner=0.14, paddingOuter=0.05),
    axis=alt.Axis(labelAngle=-30, labelLimit=220, ticks=False, domain=False, labelPadding=6),
)

# Each cell is stroked in its own fill, so neighbouring records join without hairline seams
state_scale = alt.Scale(domain=[PRESENT, MISSING], range=[BRAND, PAGE_BG])
matrix = (
    alt.Chart(cells)
    .mark_rect(strokeWidth=0.5)
    .encode(
        x=x_shared,
        y=alt.Y(
            RECORD.translate(ESCAPE),
            type="ordinal",
            sort=None,
            title=f"{RECORD} (table order)",
            scale=alt.Scale(paddingInner=0, paddingOuter=0),
            axis=alt.Axis(values=record_ticks, ticks=False, domain=False, labelPadding=6),
        ),
        color=alt.Color(
            STATE,
            type="nominal",
            title="Cell",
            scale=state_scale,
            legend=alt.Legend(
                orient="right",
                symbolType="square",
                symbolSize=260,
                symbolStrokeColor=INK_SOFT,
                symbolStrokeWidth=1,
                padding=8,
            ),
        ),
        stroke=alt.condition(alt.datum[STATE] == PRESENT, alt.value(BRAND), alt.value(PAGE_BG)),
        tooltip=[
            alt.Tooltip(VARIABLE, title=VARIABLE),
            alt.Tooltip(RECORD.translate(ESCAPE), title=RECORD),
            alt.Tooltip(STATE, title=STATE),
        ],
    )
)

share_labels = (
    alt.Chart(shares)
    .mark_text(baseline="bottom", dy=-6, fontSize=11, fontWeight="bold", color=INK)
    .encode(x=x_shared, y=alt.value(0), text="share:N")
)

chart = (
    alt.layer(matrix, share_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle="Green cells hold a value, empty cells are missing; percentages give each variable's share present",
            fontSize=title_size,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            offset=26,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(labelColor=INK_SOFT, titleColor=INK, labelFontSize=10, titleFontSize=12, grid=False)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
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
