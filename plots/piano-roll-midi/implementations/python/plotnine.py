""" anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    geom_vline,
    ggplot,
    guide_colorbar,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Piano key shading and grid lines (theme-adaptive structure, not data colors)
WHITE_KEY_BG = "#EDE9DE" if THEME == "light" else "#272720"
BLACK_KEY_BG = "#D8D4C8" if THEME == "light" else "#0D0D0B"
BEAT_LINE = "#A29E92" if THEME == "light" else "#5C5C56"
MEASURE_LINE = "#4A4944" if THEME == "light" else "#9A9992"
OCTAVE_LINE = "#ABA89C" if THEME == "light" else "#363632"
CLIMAX = "#AE3030"  # Imprint red, semantic: the peak of the phrase

# Imprint sequential ramp for marks (note bars on the page), low -> high velocity
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
BEATS_PER_MEASURE = 4  # 4/4 time
MAX_MEASURES = 64  # beyond this the beat grid, chords and dynamics are left out
MAX_ROWS = 128  # MIDI has 128 pitches, so more shaded rows than this cannot be data
BLACK_KEYS = {1, 3, 6, 8, 10}  # semitones of the black keys within an octave
LABELED_SEMITONES = {0, 7}  # C and G rows carry a pitch label
NOTE_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
ROMAN = {0: "I", 5: "IV", 7: "V"}  # chord root, in semitones above the first chord
DYNAMICS = [(50, "pp"), (64, "p"), (80, "mp"), (96, "mf"), (112, "f"), (128, "ff")]  # upper velocity bound, mark

# Columns: set these to your table's column names
START = "Start (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "Pitch"  # role: pitch
VELOCITY = "Velocity"  # role: velocity
END = "End (beats)"  # role: extra
YMIN = "Row bottom"  # role: extra
YMAX = "Row top"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# C major -> F major -> G major -> C major chord progression with a melody on top
df = pd.DataFrame(
    [
        # Measure 1: C major chord + melody
        (0.0, 2.0, 48, 80),  # C3 bass
        (0.0, 2.0, 52, 70),  # E3
        (0.0, 2.0, 55, 70),  # G3
        (0.0, 1.0, 60, 100),  # C4 melody
        (1.0, 0.5, 62, 90),  # D4
        (1.5, 0.5, 64, 95),  # E4
        (2.0, 1.0, 65, 105),  # F4
        (3.0, 0.5, 64, 85),  # E4
        (3.5, 0.5, 62, 80),  # D4
        # Measure 2: F major chord + melody, rising to the climax
        (4.0, 2.0, 53, 75),  # F3 bass
        (4.0, 2.0, 57, 65),  # A3
        (4.0, 2.0, 60, 65),  # C4
        (4.0, 1.0, 65, 110),  # F4 melody
        (5.0, 0.5, 67, 95),  # G4
        (5.5, 0.5, 69, 100),  # A4
        (6.0, 1.5, 72, 115),  # C5 climax
        (7.5, 0.5, 69, 80),  # A4
        # Measure 3: G major chord (D in the bass) + descending melody
        (8.0, 2.0, 50, 85),  # D3 bass
        (8.0, 2.0, 55, 70),  # G3
        (8.0, 2.0, 59, 70),  # B3
        (8.0, 1.0, 71, 105),  # B4 melody
        (9.0, 0.5, 69, 90),  # A4
        (9.5, 0.5, 67, 85),  # G4
        (10.0, 1.0, 65, 95),  # F4
        (11.0, 0.5, 64, 80),  # E4
        (11.5, 0.5, 62, 75),  # D4
        # Measure 4: C major resolution, fading
        (12.0, 2.0, 48, 90),  # C3 bass
        (12.0, 2.0, 52, 75),  # E3
        (12.0, 2.0, 55, 75),  # G3
        (12.0, 3.0, 60, 110),  # C4 long resolution
        (14.0, 1.0, 64, 70),  # E4
        (15.0, 1.0, 60, 60),  # C4 soft fade
    ],
    columns=[START, DURATION, PITCH, VELOCITY],
)

# Plot: reads only df and the constants above
notes = df.copy()
notes[END] = df[START] + df[DURATION]
notes[YMIN] = df[PITCH] - 0.4
notes[YMAX] = df[PITCH] + 0.4

pitch_min = int(df[PITCH].min()) - 1
pitch_max = int(df[PITCH].max()) + 1
total_beats = int(np.ceil(notes[END].max() / BEATS_PER_MEASURE)) * BEATS_PER_MEASURE
x_pad = total_beats * 0.02
n_measures = total_beats // BEATS_PER_MEASURE
measure_step = BEATS_PER_MEASURE * -(-n_measures // MAX_MEASURES)  # thins the grid for very long pieces
measure_starts = np.arange(0, total_beats + 1, measure_step)
beat_starts = np.setdiff1d(np.arange(0, total_beats + 1), measure_starts) if n_measures <= MAX_MEASURES else []

# Background rows: black and white keys, at most one MIDI range of them
rows = np.arange(pitch_min, min(pitch_max, pitch_min + MAX_ROWS) + 1)
bg = pd.DataFrame({START: -x_pad, END: total_beats + x_pad, YMIN: rows - 0.5, YMAX: rows + 0.5})
bg_fill = [BLACK_KEY_BG if p % 12 in BLACK_KEYS else WHITE_KEY_BG for p in rows]

# Pitch axis: C and G rows only, which avoids crowding
label_pitches = [int(p) for p in rows if p % 12 in LABELED_SEMITONES]
label_names = [f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" for p in label_pitches]

# Beat lines span the key rows only, so chord names and dynamic marks stay clear of them
beat_lines = pd.DataFrame({START: beat_starts, YMIN: rows.min() - 0.5, YMAX: rows.max() + 0.5})

# Octave boundary lines at each C
octave_cs = [int(p) for p in rows if p % 12 == 0]
octaves = pd.DataFrame({START: -x_pad, END: total_beats + x_pad, PITCH: [c - 0.5 for c in octave_cs]})

# Chord per measure: the major triad contained in the pitch classes that start with the measure
chord_rows, dynamic_rows, first_root = [], [], None
for m_start in measure_starts[:-1] if n_measures <= MAX_MEASURES else []:
    in_measure = notes[(notes[START] >= m_start) & (notes[START] < m_start + BEATS_PER_MEASURE)]
    pitch_classes = set(notes.loc[notes[START] == m_start, PITCH] % 12)
    root = next((r for r in range(12) if {r, (r + 4) % 12, (r + 7) % 12} <= pitch_classes), None)
    first_root = root if first_root is None else first_root
    mid = m_start + BEATS_PER_MEASURE / 2
    if root is not None:
        chord_rows.append((mid, f"{ROMAN.get((root - first_root) % 12, '')}  ({NOTE_NAMES[root]})".strip()))
    peak_velocity = in_measure[VELOCITY].max()
    dynamic_rows.append((mid, next((mark for bound, mark in DYNAMICS if peak_velocity < bound), DYNAMICS[-1][1])))
chords = pd.DataFrame(chord_rows, columns=[START, LABEL])
chords[PITCH] = pitch_max + 1.8
dynamics = pd.DataFrame(dynamic_rows, columns=[START, LABEL])
dynamics[PITCH] = pitch_min - 0.6

# Climax: the loudest note
peak = notes.loc[notes[VELOCITY].idxmax()]

title = "piano-roll-midi · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Background rows: black/white key distinction
    + geom_rect(bg, aes(xmin=START, xmax=END, ymin=YMIN, ymax=YMAX), fill=bg_fill, color=None, show_legend=False)
    # Beat grid (subtle dotted), measure boundaries (solid), octave boundaries (dashed)
    + geom_segment(
        beat_lines, aes(x=START, xend=START, y=YMIN, yend=YMAX), color=BEAT_LINE, size=0.55, linetype="solid"
    )
    + geom_vline(xintercept=measure_starts, color=MEASURE_LINE, size=1.1, linetype="solid")
    + geom_segment(
        octaves, aes(x=START, xend=END, y=PITCH, yend=PITCH), color=OCTAVE_LINE, size=0.35, linetype="dashed"
    )
    # Notes: Imprint sequential ramp, velocity soft -> loud
    + geom_rect(notes, aes(xmin=START, xmax=END, ymin=YMIN, ymax=YMAX, fill=VELOCITY), color=INK, size=0.3)
    + annotate(
        "text",
        x=peak[END] + 0.1,
        y=peak[PITCH] + 1.0,
        label="← climax",
        size=8,
        color=CLIMAX,
        fontstyle="italic",
        ha="left",
    )
    # Chord labels above, dynamic markings below
    + geom_text(chords, aes(x=START, y=PITCH, label=LABEL), size=8, color=INK_SOFT, fontstyle="italic")
    + geom_text(dynamics, aes(x=START, y=PITCH, label=LABEL), size=8, color=INK_MUTED, fontstyle="italic")
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        limits=(df[VELOCITY].min(), df[VELOCITY].max()),
        name=f"{VELOCITY}\n(soft → loud)",
        guide=guide_colorbar(nbin=200),
    )
    + scale_y_continuous(breaks=label_pitches, labels=label_names, expand=(0.02, 0.02))
    + scale_x_continuous(breaks=measure_starts, labels=[str(m) for m in measure_starts], expand=(0.01, 0.01))
    + coord_cartesian(xlim=(-x_pad, total_beats + x_pad), ylim=(pitch_min - 1.5, pitch_max + 2.5))
    + labs(x="Time (beats)", y=PITCH, title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 8}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 6}),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 6}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        axis_ticks_major=element_line(color=INK_SOFT, size=0.4),
        axis_ticks_length=3,
        legend_position="right",
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key_height=110,
        legend_key_width=14,
        panel_background=element_rect(fill=PAGE_BG, color=None),
        plot_background=element_rect(fill=PAGE_BG, color=None),
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
