""" anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-31
"""

import os
import sys


# Prevent this file from shadowing the installed altair package when run from its own directory
_thisdir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _thisdir]
del _thisdir

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (Imprint palette + theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (the plot is one continuous velocity ramp, so only position 1 anchors it)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (bars sit on the page): (position, hex) stops, soft -> loud
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Piano key row shading (theme-adaptive alternating background)
WHITE_KEY_BG = "#F0EDE6" if THEME == "light" else "#2E2E29"
BLACK_KEY_BG = "#D8D4CC" if THEME == "light" else "#1A1A17"

# Constants
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BLACK_SEMITONES = {1, 3, 6, 8, 10}  # C#, D#, F#, G#, A#
BEATS_PER_MEASURE = 4
BASS_MAX_PITCH = 55  # below: bass layer
CHORD_MAX_PITCH = 70  # below: chord layer, above: melody

# Columns: set these to your table's column names
START = "Start (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "MIDI pitch"  # role: pitch
VELOCITY = "Velocity (0-127)"  # role: velocity

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# C major progression with bass, chords and melody over 8 measures (32 beats)
np.random.seed(42)
notes = []

# Bass line (A2-F3)
bass_pattern = [
    (0, 2, 48),
    (2, 2, 52),
    (4, 2, 53),
    (6, 2, 48),
    (8, 2, 50),
    (10, 2, 48),
    (12, 2, 45),
    (14, 2, 47),
    (16, 2, 48),
    (18, 2, 52),
    (20, 2, 53),
    (22, 2, 48),
    (24, 2, 50),
    (26, 2, 48),
    (28, 2, 47),
    (30, 2, 48),
]
for start, dur, pitch in bass_pattern:
    notes.append({START: start, DURATION: dur, PITCH: pitch, VELOCITY: np.random.randint(60, 80)})

# Chord voicings (B3-A4)
chord_hits = [
    (0, [60, 64, 67]),
    (4, [60, 65, 69]),
    (8, [62, 65, 69]),
    (12, [59, 62, 67]),
    (16, [60, 64, 67]),
    (20, [60, 65, 69]),
    (24, [62, 65, 69]),
    (28, [59, 64, 67]),
]
for start, pitches in chord_hits:
    for p in pitches:
        notes.append({START: start, DURATION: 3.5, PITCH: p, VELOCITY: np.random.randint(50, 75)})

# Melody (B4-G5, varying rhythms and dynamics)
melody = [
    (0, 1, 72, 100),
    (1, 0.5, 74, 90),
    (1.5, 0.5, 76, 85),
    (2, 1, 77, 105),
    (3, 1, 76, 95),
    (4, 1.5, 74, 100),
    (5.5, 0.5, 72, 80),
    (6, 1, 71, 90),
    (7, 0.5, 72, 85),
    (7.5, 0.5, 74, 80),
    (8, 2, 76, 110),
    (10, 1, 74, 90),
    (11, 1, 72, 85),
    (12, 1.5, 71, 95),
    (13.5, 0.5, 72, 80),
    (14, 1, 74, 100),
    (15, 1, 76, 95),
    (16, 1, 77, 115),
    (17, 0.5, 79, 100),
    (17.5, 0.5, 77, 90),
    (18, 1, 76, 105),
    (19, 0.5, 74, 85),
    (19.5, 0.5, 72, 80),
    (20, 1.5, 74, 100),
    (21.5, 0.5, 76, 90),
    (22, 2, 77, 110),
    (24, 1, 79, 120),
    (25, 1, 77, 105),
    (26, 1, 76, 100),
    (27, 1, 74, 90),
    (28, 1.5, 72, 95),
    (29.5, 0.5, 74, 85),
    (30, 2, 72, 110),
]
for start, dur, pitch, vel in melody:
    notes.append({START: start, DURATION: dur, PITCH: pitch, VELOCITY: vel})

df = pd.DataFrame(notes)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
NOTE_END = "End (beats)"
NOTE = "Note"
LAYER = "Layer"

df[NOTE_END] = df[START] + df[DURATION]
df[NOTE] = df[PITCH].round().astype(int).apply(lambda p: f"{NOTE_NAMES[p % 12]}{p // 12 - 1}")
df[LAYER] = df[PITCH].apply(lambda p: "Bass" if p < BASS_MAX_PITCH else ("Chords" if p < CHORD_MAX_PITCH else "Melody"))
total_beats = int(np.ceil(df[NOTE_END].max()))

# Displayed pitch rows: every semitone from one below the lowest to one above the highest pitch
rounded_pitches = df[PITCH].round().astype(int)
lowest_row = rounded_pitches.min() - 1
all_pitches = list(range(lowest_row, min(rounded_pitches.max() + 2, lowest_row + 128)))
# Name every row up to 40 rows; on a wider range only every 2nd or 3rd row keeps its name
label_step = 1 if len(all_pitches) <= 40 else 2 if len(all_pitches) <= 80 else 3
pitch_labels = [f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" for p in reversed(all_pitches)]  # low pitch at the bottom
named_rows = pitch_labels[::label_step]
pitch_labels = [f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" for p in reversed(all_pitches)]  # low pitch at the bottom

# Piano key background rows
bg_df = pd.DataFrame(
    {
        NOTE: [f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" for p in all_pitches],
        "is_black": [(p % 12) in BLACK_SEMITONES for p in all_pitches],
        START: 0.0,
        NOTE_END: float(total_beats),
    }
)

# Selection: measure brush (HTML only)
brush = alt.selection_interval(encodings=["x"])

# Layer 1: alternating piano key row shading
background = (
    alt.Chart(bg_df)
    .mark_bar()
    .encode(
        x=alt.X(START.translate(ESCAPE), type="quantitative", scale=alt.Scale(domain=[0, total_beats])),
        x2=alt.X2(NOTE_END.translate(ESCAPE)),
        y=alt.Y(NOTE.translate(ESCAPE), type="nominal", sort=pitch_labels),
        color=alt.condition(alt.datum.is_black, alt.value(BLACK_KEY_BG), alt.value(WHITE_KEY_BG)),
    )
)

# Layer 2: beat grid lines (dashed, subtle)
beat_grid = (
    alt.Chart(pd.DataFrame({"beat": list(range(total_beats + 1))}))
    .mark_rule(strokeDash=[3, 3], opacity=0.25, color=INK_SOFT)
    .encode(x=alt.X("beat:Q"))
)

# Layer 3: measure boundary lines (solid, stronger)
measure_grid = (
    alt.Chart(pd.DataFrame({"beat": list(range(0, total_beats + 1, BEATS_PER_MEASURE))}))
    .mark_rule(opacity=0.6, color=INK, strokeWidth=1.5)
    .encode(x=alt.X("beat:Q"))
)

# Layer 4: note bars, Imprint sequential velocity (soft = green, loud = deep blue / pale on dark)
lo, hi = df[VELOCITY].min(), df[VELOCITY].max()
note_bars = (
    alt.Chart(df)
    .mark_bar(cornerRadius=3, stroke=INK, strokeWidth=0.5)
    .encode(
        x=alt.X(
            START.translate(ESCAPE),
            type="quantitative",
            title="Measure",
            axis=alt.Axis(
                labelFontSize=10,
                titleFontSize=12,
                values=list(range(0, total_beats + 1, BEATS_PER_MEASURE)),
                labelExpr=f"'M' + (datum.value / {BEATS_PER_MEASURE} + 1)",
            ),
        ),
        x2=alt.X2(NOTE_END.translate(ESCAPE)),
        y=alt.Y(
            NOTE.translate(ESCAPE),
            type="nominal",
            sort=pitch_labels,
            title="Pitch",
            axis=alt.Axis(labelFontSize=9, titleFontSize=12, values=named_rows),
        ),
        color=alt.Color(
            VELOCITY.translate(ESCAPE),
            type="quantitative",
            title=["Velocity", "soft → loud"],
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
            ),
            legend=alt.Legend(titleFontSize=10, labelFontSize=10, orient="right", gradientLength=150, padding=8),
        ),
        tooltip=[
            alt.Tooltip(NOTE.translate(ESCAPE), title="Note"),
            alt.Tooltip(LAYER.translate(ESCAPE), title="Layer"),
            alt.Tooltip(START.translate(ESCAPE), title=START),
            alt.Tooltip(DURATION.translate(ESCAPE), title=DURATION),
            alt.Tooltip(VELOCITY.translate(ESCAPE), title=VELOCITY),
        ],
    )
)

# Layer 5: layer names at the right margin, each on the displayed row nearest the layer's median pitch
layer_names = ["Bass", "Chords", "Melody"]
label_rows = []
for name in layer_names:
    median_pitch = df.loc[df[LAYER] == name, PITCH].median()
    nearest = min(all_pitches, key=lambda p: abs(p - median_pitch))
    label_rows.append({NOTE: f"{NOTE_NAMES[nearest % 12]}{nearest // 12 - 1}", "x": total_beats, "label": name})
layer_labels = (
    alt.Chart(pd.DataFrame(label_rows))
    .mark_text(align="left", dx=8, fontSize=10, fontWeight="bold", color=INK_MUTED, fontStyle="italic")
    .encode(x=alt.X("x:Q"), y=alt.Y(NOTE.translate(ESCAPE), type="nominal", sort=pitch_labels), text="label:N")
)

# Title: 46 chars < 67 baseline, so fontSize=16 needs no scaling
title = "piano-roll-midi · python · altair · anyplot.ai"

chart = (
    (background + beat_grid + measure_grid + note_bars + layer_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text=title, fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(grid=False, domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save PNG and pad to the exact canvas target (3200 x 1800); never crop
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save interactive HTML (adds the measure brush selection)
chart.add_params(brush).save(f"plot-{THEME}.html")
