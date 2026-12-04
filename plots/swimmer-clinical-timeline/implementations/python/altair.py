"""anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys


# Remove this script's directory from sys.path so 'import altair' finds the installed package
_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _dir]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, arms take them in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants — event semantics: color and shape per clinical event type
EVENT_COLORS = {
    "Partial Response": "#BD8233",  # Imprint pos 4 — ochre, partial positive
    "Complete Response": "#2ABCCD",  # Imprint pos 6 — cyan, strong positive
    "Progressive Disease": "#AE3030",  # Imprint pos 5 — matte red, negative outcome
    "Ongoing": INK_MUTED,  # theme-adaptive neutral
}
EVENT_SHAPES = {
    "Partial Response": "triangle-up",
    "Complete Response": "cross",
    "Progressive Disease": "diamond",
    "Ongoing": "triangle-right",
}
ONGOING = "Ongoing"  # event type marking a patient still on treatment at data cutoff

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on Study (Weeks)"  # role: duration
ARM = "Treatment Arm"  # role: group
EVENT = "Clinical Event"  # role: event_type
EVENT_TIME = "Event Week"  # role: event_time

# Data: replace this block with your own table, one row per patient event
# (a patient without events has one row with empty event columns).
np.random.seed(42)
n_patients = 25
patient_ids = [f"PT-{i + 1:03d}" for i in range(n_patients)]
patient_arms = np.random.choice(["Arm A (Combo)", "Arm B (Mono)"], n_patients, p=[0.52, 0.48])
durations = np.sort(np.round(np.random.uniform(4, 48, n_patients), 1))[::-1]
ongoing_mask = np.random.choice([True, False], n_patients, p=[0.3, 0.7])

rows = []
for i, pid in enumerate(patient_ids):
    dur = durations[i]
    patient_events = []
    if dur > 8:
        patient_events.append(("Partial Response", np.round(np.random.uniform(4, min(dur * 0.5, 16)), 1)))
    if dur > 20 and np.random.random() > 0.5:
        patient_events.append(("Complete Response", np.round(np.random.uniform(12, min(dur * 0.7, 30)), 1)))
    if not ongoing_mask[i] and dur > 6:
        patient_events.append(("Progressive Disease", np.round(dur - np.random.uniform(0, 3), 1)))
    if ongoing_mask[i]:
        patient_events.append((ONGOING, dur))
    for event, time in patient_events or [(None, np.nan)]:
        rows.append({PATIENT: pid, DURATION: dur, ARM: patient_arms[i], EVENT: event, EVENT_TIME: time})
df = pd.DataFrame(rows)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
patient_f, duration_f, arm_f = PATIENT.translate(ESCAPE), DURATION.translate(ESCAPE), ARM.translate(ESCAPE)
event_f, time_f = EVENT.translate(ESCAPE), EVENT_TIME.translate(ESCAPE)

bars_df = df.drop_duplicates(subset=PATIENT)
events_df = df.dropna(subset=[EVENT])
sort_order = bars_df.sort_values(DURATION)[PATIENT].tolist()
arm_domain = sorted(bars_df[ARM].dropna().astype(str).unique())
event_domain = [e for e in EVENT_COLORS if e in set(events_df[EVENT])]

# Interactive arm highlight — click treatment arm in legend to focus
arm_selection = alt.selection_point(fields=[ARM], bind="legend")
fade = alt.condition(arm_selection, alt.value(1.0), alt.value(0.25))

# Bars — use fill (not color) so the arm legend stays separate from event color legend
bars = (
    alt.Chart(bars_df)
    .mark_bar(height=12, cornerRadiusEnd=3)
    .encode(
        x=alt.X(
            duration_f,
            type="quantitative",
            title=DURATION,
            axis=alt.Axis(titleFontSize=12, labelFontSize=10, tickSize=0, grid=True, gridOpacity=0.15, gridColor=INK),
        ),
        y=alt.Y(patient_f, type="nominal", title=None, sort=sort_order, axis=alt.Axis(labelFontSize=10, tickSize=0)),
        fill=alt.Fill(
            arm_f,
            type="nominal",
            title=ARM,
            scale=alt.Scale(domain=arm_domain, range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="right", symbolSize=120, symbolStrokeWidth=0),
        ),
        opacity=fade,
        tooltip=[
            alt.Tooltip(patient_f, title=PATIENT),
            alt.Tooltip(arm_f, title=ARM),
            alt.Tooltip(duration_f, type="quantitative", title=DURATION),
        ],
    )
    .add_params(arm_selection)
)

# Median reference line for population context
median_dur = float(bars_df[DURATION].median())
rule_df = pd.DataFrame({"median": [median_dur]})
median_rule = alt.Chart(rule_df).mark_rule(strokeDash=[6, 4], strokeWidth=1.2, color=INK_SOFT).encode(x="median:Q")
median_label = (
    alt.Chart(rule_df)
    .mark_text(align="left", dx=4, dy=-8, fontSize=9, color=INK_MUTED, fontStyle="italic")
    .encode(x="median:Q", y=alt.value(0), text=alt.value(f"Median: {median_dur:.0f} wk"))
)

# Event markers — shape + color both encode the event type; Vega-Lite merges into one legend
markers = (
    alt.Chart(events_df)
    .mark_point(filled=True, size=180, stroke=PAGE_BG, strokeWidth=1.0)
    .encode(
        x=alt.X(time_f, type="quantitative"),
        y=alt.Y(patient_f, type="nominal", sort=sort_order),
        shape=alt.Shape(
            event_f,
            type="nominal",
            title=EVENT,
            scale=alt.Scale(domain=event_domain, range=[EVENT_SHAPES[e] for e in event_domain]),
            legend=alt.Legend(orient="right", symbolSize=120, symbolStrokeWidth=0),
        ),
        color=alt.Color(
            event_f,
            type="nominal",
            title=EVENT,
            scale=alt.Scale(domain=event_domain, range=[EVENT_COLORS[e] for e in event_domain]),
            legend=alt.Legend(orient="right", symbolSize=120, symbolStrokeWidth=0),
        ),
        tooltip=[
            alt.Tooltip(patient_f, title=PATIENT),
            alt.Tooltip(event_f, title=EVENT),
            alt.Tooltip(time_f, type="quantitative", title=EVENT_TIME),
        ],
        opacity=fade,
    )
)

chart = (
    (bars + median_rule + median_label + markers)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "swimmer-clinical-timeline · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="normal",
            color=INK,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        padding=6,
        cornerRadius=3,
    )
    .configure_title(color=INK)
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
