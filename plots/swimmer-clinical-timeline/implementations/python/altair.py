""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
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

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (bars sit on the page), as (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants — event semantics: color and shape per clinical event type
DLT, RESPONSE, PROGRESSION, ONGOING = "Dose-limiting side effect", "Partial response", "Progression", "Ongoing"
EVENT_COLORS = {
    DLT: "#2ABCCD",  # Imprint pos 6 — cyan
    RESPONSE: "#BD8233",  # Imprint pos 4 — ochre
    PROGRESSION: "#AE3030",  # Imprint pos 5 — matte red, negative outcome
    ONGOING: INK_MUTED,  # theme-adaptive neutral
}
EVENT_SHAPES = {DLT: "cross", RESPONSE: "triangle-up", PROGRESSION: "diamond", ONGOING: "triangle-right"}
MARKER_SIZE = 90  # mark area in px²; the arrow is shifted by half its width so it starts at the bar end
ARROW_DX = 4.5

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on treatment (weeks)"  # role: duration
DOSE = "Dose level"  # role: group
EVENT = "Clinical event"  # role: event_type
EVENT_TIME = "Event week"  # role: event_time

# Data: replace this block with your own table, one row per patient event
# (a patient without events has one row with empty event columns).
# Invented dose-escalation study of a cancer drug: 24 patients, five dose levels, scans at weeks 8, 16, 24, ...
cohort = [
    ("10 mg", 24.0, [(PROGRESSION, 24.0)]),
    ("10 mg", 16.0, [(PROGRESSION, 16.0)]),
    ("10 mg", 8.0, [(PROGRESSION, 8.0)]),
    ("20 mg", 38.5, [(RESPONSE, 16.0), (ONGOING, 38.5)]),
    ("20 mg", 32.0, [(RESPONSE, 16.0), (PROGRESSION, 32.0)]),
    ("20 mg", 24.0, [(PROGRESSION, 24.0)]),
    ("20 mg", 16.0, [(PROGRESSION, 16.0)]),
    ("40 mg", 48.0, [(RESPONSE, 8.0), (PROGRESSION, 48.0)]),
    ("40 mg", 47.5, [(RESPONSE, 8.0), (ONGOING, 47.5)]),
    ("40 mg", 40.0, [(RESPONSE, 16.0), (PROGRESSION, 40.0)]),
    ("40 mg", 24.0, [(DLT, 3.5), (PROGRESSION, 24.0)]),
    ("40 mg", 6.0, [(DLT, 3.0)]),
    ("80 mg", 55.0, [(RESPONSE, 8.0), (ONGOING, 55.0)]),
    ("80 mg", 50.5, [(RESPONSE, 16.0), (ONGOING, 50.5)]),
    ("80 mg", 40.0, [(RESPONSE, 8.0), (PROGRESSION, 40.0)]),
    ("80 mg", 32.0, [(RESPONSE, 16.0), (PROGRESSION, 32.0)]),
    ("80 mg", 16.0, [(PROGRESSION, 16.0)]),
    ("80 mg", 3.0, [(DLT, 2.0)]),
    ("120 mg", 53.5, [(RESPONSE, 8.0), (ONGOING, 53.5)]),
    ("120 mg", 48.0, [(RESPONSE, 16.0), (PROGRESSION, 48.0)]),
    ("120 mg", 44.5, [(RESPONSE, 8.0), (ONGOING, 44.5)]),
    ("120 mg", 32.0, [(RESPONSE, 8.0), (PROGRESSION, 32.0)]),
    ("120 mg", 24.0, [(RESPONSE, 16.0), (PROGRESSION, 24.0)]),
    ("120 mg", 9.5, [(DLT, 3.5)]),
]
rows = []
for i, (dose, dur, patient_events) in enumerate(cohort):
    for event, time in patient_events or [(None, np.nan)]:
        rows.append({PATIENT: f"PT-{i + 1:03d}", DURATION: dur, DOSE: dose, EVENT: event, EVENT_TIME: time})
df = pd.DataFrame(rows)


# Plot
def ramp_color(p, stops):
    """Hex color at position p (0..1) of a piecewise-linear ramp given as (position, hex) stops."""
    pos = [s[0] for s in stops]
    rgb = [[int(s[1][k : k + 2], 16) for k in (1, 3, 5)] for s in stops]
    return "#" + "".join(f"{round(np.interp(p, pos, [c[j] for c in rgb])):02X}" for j in range(3))


ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
patient_f, duration_f, dose_f = PATIENT.translate(ESCAPE), DURATION.translate(ESCAPE), DOSE.translate(ESCAPE)
event_f, time_f = EVENT.translate(ESCAPE), EVENT_TIME.translate(ESCAPE)

bars_df = df.drop_duplicates(subset=PATIENT)
events_df = df.dropna(subset=[EVENT])
doses = list(dict.fromkeys(bars_df[DOSE]))  # the data's order: ascending dose
dose_colors = [ramp_color(p, SEQ_MARKS) for p in np.linspace(0, 1, len(doses))]
event_domain = [e for e in EVENT_COLORS if e in set(events_df[EVENT])]

# Row order: one labeled block per dose, each led by an empty row that carries the block label,
# patients sorted by duration with the longest at the top of the block
BLOCK = "#"  # a row name that starts with this is a block-label row and shows no tick label
order, block_rows = [], []
for dose in doses:
    members = bars_df[bars_df[DOSE] == dose].sort_values(DURATION, ascending=False)
    block_rows.append({PATIENT: f"{BLOCK} {dose}", DOSE: f"{dose}  (n = {len(members)})"})
    order += [block_rows[-1][PATIENT]] + members[PATIENT].tolist()
blocks_df = pd.DataFrame(block_rows)

x_scale = alt.Scale(domain=[0, bars_df[DURATION].max() * 1.04], nice=False)
y_axis = alt.Axis(
    labelFontSize=10, tickSize=0, labelExpr=f"substring(datum.value, 0, 1) == '{BLOCK}' ? '' : datum.value"
)

# Interactive dose highlight — click a dose level in the legend to focus
dose_selection = alt.selection_point(fields=[DOSE], bind="legend")
fade = alt.condition(dose_selection, alt.value(1.0), alt.value(0.25))

# Bars: fill (not color) keeps the dose legend separate from the event legend
bars = (
    alt.Chart(bars_df)
    .mark_bar(height=9, cornerRadiusEnd=3)
    .encode(
        x=alt.X(
            duration_f,
            type="quantitative",
            title=DURATION,
            scale=x_scale,
            axis=alt.Axis(
                titleFontSize=12, labelFontSize=10, tickSize=0, grid=True, gridOpacity=0.15, gridColor=INK, tickCount=12
            ),
        ),
        y=alt.Y(patient_f, type="nominal", title=None, sort=order, axis=y_axis),
        fill=alt.Fill(
            dose_f,
            type="nominal",
            title=DOSE,
            scale=alt.Scale(domain=doses, range=dose_colors),
            legend=alt.Legend(orient="right", symbolSize=120, symbolStrokeWidth=0),
        ),
        opacity=fade,
        tooltip=[
            alt.Tooltip(patient_f, title=PATIENT),
            alt.Tooltip(dose_f, title=DOSE),
            alt.Tooltip(duration_f, type="quantitative", title=DURATION),
        ],
    )
    .add_params(dose_selection)
)

# Block labels sit in their own empty rows, left-aligned at time zero, clear of every bar and marker
block_labels = (
    alt.Chart(blocks_df)
    .mark_text(align="left", baseline="middle", dx=2, fontSize=11, fontWeight="bold", color=INK)
    .encode(x=alt.value(0), y=alt.Y(patient_f, type="nominal", sort=order), text=alt.Text(dose_f, type="nominal"))
)


# Event markers: shape and color both encode the event type, so the marker and arrow layers share one legend
at_bar_end = events_df[EVENT] == ONGOING
markers = (
    alt.Chart(events_df[~at_bar_end])
    .mark_point(filled=True, size=MARKER_SIZE, stroke=PAGE_BG, strokeWidth=1.0)
    .encode(
        x=alt.X(time_f, type="quantitative", scale=x_scale),
        y=alt.Y(patient_f, type="nominal", sort=order),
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

# The arrow starts at the bar end: shifted by half its width, pointing onward
arrows = markers.properties(data=events_df[at_bar_end]).mark_point(
    filled=True, size=MARKER_SIZE, stroke=PAGE_BG, strokeWidth=1.0, dx=ARROW_DX
)

chart = (
    (bars + block_labels + markers + arrows)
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
