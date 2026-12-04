"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import sys


# Prevent this file from shadowing the plotly package (same-name script workaround)
sys.path = [p for p in sys.path if p != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the first position is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging ramp for marks (soft blue -> grey midpoint -> loud red)
VEL_SCALE = [[0.0, "#4467A3"], [0.5, "#6B6A63" if THEME == "light" else "#686762"], [1.0, "#AE3030"]]

# Constants
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BLACK_KEY_INDICES = {1, 3, 6, 8, 10}
BEATS_PER_MEASURE = 4  # 4/4 time
CHORD_TEMPLATES = {"maj": (0, 4, 7), "min": (0, 3, 7)}  # pitch-class sets above the root
VELOCITY_TICK_STEP = 20  # round colorbar ticks at multiples of this

# Columns: set these to your table's column names
START = "Start (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "Pitch (MIDI number)"  # role: pitch
VELOCITY = "Velocity (MIDI 0-127)"  # role: velocity

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# C major chord progression (I-V-vi-IV) with a melody over 4 measures
df = pd.DataFrame(
    [
        # (start_beat, duration, midi_pitch, velocity)
        # Measure 1 - C major chord
        (0.0, 2.0, 48, 80),
        (0.0, 2.0, 55, 75),
        (0.0, 2.0, 60, 70),
        (0.0, 2.0, 64, 72),
        (0.0, 0.5, 72, 100),
        (0.5, 0.5, 74, 95),
        (1.0, 1.0, 76, 110),
        (2.0, 2.0, 48, 78),
        (2.0, 2.0, 55, 73),
        (2.0, 2.0, 60, 68),
        (2.0, 2.0, 64, 70),
        (2.0, 0.75, 79, 105),
        (2.75, 0.25, 76, 85),
        (3.0, 1.0, 77, 100),
        # Measure 2 - G major chord
        (4.0, 2.0, 47, 82),
        (4.0, 2.0, 55, 76),
        (4.0, 2.0, 59, 72),
        (4.0, 2.0, 62, 74),
        (4.0, 0.5, 76, 108),
        (4.5, 0.5, 74, 90),
        (5.0, 1.0, 72, 100),
        (6.0, 2.0, 47, 80),
        (6.0, 2.0, 55, 74),
        (6.0, 2.0, 59, 70),
        (6.0, 2.0, 62, 72),
        (6.0, 1.0, 67, 95),
        (7.0, 0.5, 69, 88),
        (7.5, 0.5, 71, 92),
        # Measure 3 - A minor chord
        (8.0, 2.0, 45, 85),
        (8.0, 2.0, 52, 78),
        (8.0, 2.0, 57, 72),
        (8.0, 2.0, 60, 74),
        (8.0, 1.0, 72, 112),
        (9.0, 0.5, 74, 96),
        (9.5, 0.5, 76, 90),
        (10.0, 2.0, 45, 83),
        (10.0, 2.0, 52, 76),
        (10.0, 2.0, 57, 70),
        (10.0, 2.0, 64, 72),
        (10.0, 1.5, 76, 105),
        (11.5, 0.5, 74, 88),
        # Measure 4 - F major chord
        (12.0, 2.0, 53, 88),
        (12.0, 2.0, 57, 80),
        (12.0, 2.0, 60, 74),
        (12.0, 2.0, 65, 76),
        (12.0, 1.0, 72, 115),
        (13.0, 0.5, 71, 92),
        (13.5, 0.5, 69, 85),
        (14.0, 2.0, 53, 86),
        (14.0, 2.0, 57, 78),
        (14.0, 2.0, 60, 72),
        (14.0, 2.0, 65, 74),
        (14.0, 2.0, 72, 120),
    ],
    columns=[START, DURATION, PITCH, VELOCITY],
)

# Plot: reads only df and the constants above
pitch_min = int(np.floor(df[PITCH].min())) - 1
pitch_max = int(np.ceil(df[PITCH].max())) + 1
n_measures = int(np.ceil((df[START] + df[DURATION]).max() / BEATS_PER_MEASURE))
total_beats = n_measures * BEATS_PER_MEASURE

# Melody = highest pitch per onset, accompaniment = the rest
is_melody = df.index.isin(df.groupby(START)[PITCH].idxmax())

# Chord of each measure: the longest notes sounding at the downbeat, matched to a root + quality
chord_names = []
for m in range(n_measures):
    onset = df[df[START] == m * BEATS_PER_MEASURE]
    held = onset[onset[DURATION] == onset[DURATION].max()]
    pitch_classes = set(held[PITCH] % 12)
    label = ""
    for root in range(12):
        for quality, shape in CHORD_TEMPLATES.items():
            if pitch_classes == {(root + step) % 12 for step in shape}:
                label = f"{NOTE_NAMES[root]} {quality}"
    chord_names.append(label)

# Theme-adaptive structural colors
black_key_fill = "rgba(26,26,23,0.07)" if THEME == "light" else "rgba(240,239,232,0.07)"
measure_line = "rgba(26,26,23,0.35)" if THEME == "light" else "rgba(240,239,232,0.35)"
beat_line = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
pitch_line = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"

fig = go.Figure()

# Chrome behind the notes: each family of rows or lines is one path shape
x_lo, x_hi = -0.3, total_beats + 0.3
y_lo, y_hi = pitch_min - 0.8, pitch_max + 0.8
black_rows = [p for p in range(pitch_min, pitch_max + 1) if (p % 12) in BLACK_KEY_INDICES]
measure_xs = [b for b in range(total_beats + 1) if b % BEATS_PER_MEASURE == 0]
beat_xs = [b for b in range(total_beats + 1) if b % BEATS_PER_MEASURE != 0]
chrome = [
    (
        "".join(f"M{x_lo},{p - 0.5}H{x_hi}V{p + 0.5}H{x_lo}Z" for p in black_rows),
        {"fillcolor": black_key_fill, "line": {"width": 0}},
    ),
    (
        "".join(f"M{x_lo},{p - 0.5}H{x_hi}" for p in range(pitch_min, pitch_max + 2)),
        {"line": {"color": pitch_line, "width": 0.5}},
    ),
    ("".join(f"M{b},{y_lo}V{y_hi}" for b in beat_xs), {"line": {"color": beat_line, "width": 0.75, "dash": "dot"}}),
    ("".join(f"M{b},{y_lo}V{y_hi}" for b in measure_xs), {"line": {"color": measure_line, "width": 2}}),
]
for path, style in chrome:
    if path:
        fig.add_shape(type="path", path=path, layer="below", **style)

# Measure number labels above the roll
for m in range(n_measures):
    fig.add_annotation(
        x=m * BEATS_PER_MEASURE + BEATS_PER_MEASURE / 2,
        y=pitch_max + 1.4,
        text=f"<b>Measure {m + 1}</b>",
        showarrow=False,
        font={"size": 10, "color": INK_MUTED, "family": "Arial"},
    )

# Chord labels below the roll
for m, chord in enumerate(chord_names):
    fig.add_annotation(
        x=m * BEATS_PER_MEASURE + BEATS_PER_MEASURE / 2,
        y=pitch_min - 1.6,
        text=f"<i>{chord}</i>",
        showarrow=False,
        font={"size": 10, "color": INK_MUTED, "family": "Arial"},
    )

# Velocity colorbar: round ticks plus the soft and loud ends named
vel_min, vel_max = int(df[VELOCITY].min()), int(df[VELOCITY].max())
round_ticks = list(range(-(-vel_min // VELOCITY_TICK_STEP) * VELOCITY_TICK_STEP, vel_max + 1, VELOCITY_TICK_STEP))
tick_vals = sorted({vel_min, vel_max, *round_ticks})
tick_text = [f"{v} soft" if v == vel_min else f"{v} loud" if v == vel_max else str(v) for v in tick_vals]

# Notes: one horizontal bar per note, from its onset over its duration; melody drawn taller and outlined
hover_labels = [
    f"{'♪ ' if mel else ''}{NOTE_NAMES[int(p) % 12]}{int(p) // 12 - 1}"
    f"<br>Beat: {s:.2f}<br>Duration: {d:.2g} beats<br>Velocity: {v}"
    f"<br>{'Melody' if mel else 'Accompaniment'}"
    for s, d, p, v, mel in zip(df[START], df[DURATION], df[PITCH], df[VELOCITY], is_melody, strict=True)
]
fig.add_trace(
    go.Bar(
        base=df[START],
        x=df[DURATION],
        y=df[PITCH],
        orientation="h",
        width=np.where(is_melody, 0.84, 0.64),
        marker={
            "color": df[VELOCITY],
            "colorscale": VEL_SCALE,
            "cmin": vel_min,
            "cmax": vel_max,
            "line": {
                "color": np.where(is_melody, "rgba(255,255,255,0.9)", "rgba(255,255,255,0.6)"),
                "width": np.where(is_melody, 2.0, 1.0),
            },
            "colorbar": {
                "title": {"text": "Velocity<br>(MIDI 0–127)", "font": {"size": 10, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "tickvals": tick_vals,
                "ticktext": tick_text,
                "thickness": 18,
                "len": 0.6,
                "outlinewidth": 0,
                "y": 0.5,
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
            },
        },
        hovertext=hover_labels,
        hoverinfo="text",
        textposition="none",
        showlegend=False,
    )
)

# Y-axis: every other white key to avoid crowding at half-step pairs
white_keys = [p for p in range(pitch_min, pitch_max + 1) if (p % 12) not in BLACK_KEY_INDICES]
display_pitches = white_keys[::2]
display_labels = [f"{NOTE_NAMES[int(p) % 12]}{int(p) // 12 - 1}" for p in display_pitches]

# X-axis: measure.beat labels
beat_ticks = list(range(total_beats + 1))
beat_labels = [f"M{b // BEATS_PER_MEASURE + 1}.{b % BEATS_PER_MEASURE + 1}" for b in beat_ticks]

title_text = "piano-roll-midi · python · plotly · anyplot.ai"
title_n = len(title_text)
title_fontsize = round(16 * 67 / title_n) if title_n > 67 else 16

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": title_text,
        "font": {"size": title_fontsize, "family": "Arial, sans-serif", "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": "Beat Position (Measure.Beat)", "font": {"size": 12, "color": INK}},
        "tickvals": beat_ticks,
        "ticktext": beat_labels,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-0.5, total_beats + 0.5],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "Pitch (MIDI Note Name)", "font": {"size": 12, "color": INK}},
        "tickvals": display_pitches,
        "ticktext": display_labels,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [pitch_min - 2.2, pitch_max + 2.0],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial, Helvetica, sans-serif", "color": INK},
    margin={"l": 80, "r": 110, "t": 45, "b": 55},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
