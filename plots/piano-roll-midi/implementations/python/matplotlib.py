"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp (marks stops) for velocity, soft -> loud
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Key row shading: black keys get a slightly offset background
BLACK_KEY_BG = "#EBE9E2" if THEME == "light" else "#242420"

# Constants
BLACK_KEYS = {1, 3, 6, 8, 10}  # semitone positions of C#, D#, F#, G#, A#
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BEATS_PER_MEASURE = 4
VELOCITY_FLOOR = 40  # soft end of the colour scale (MIDI velocity runs to 127)
VELOCITY_CEILING = 127

# Columns: set these to your table's column names
START = "Start (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "Pitch"  # role: pitch
VELOCITY = "Velocity (MIDI)"  # role: velocity

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# A musical phrase with melody, bass and chords across 8 measures: (start, duration, pitch, velocity)
notes = [
    # Measure 1 - Opening melody
    (0.0, 1.0, 72, 100),
    (1.0, 0.5, 74, 90),
    (1.5, 0.5, 76, 85),
    (2.0, 1.5, 79, 110),
    (3.5, 0.5, 76, 70),
    # Bass measure 1
    (0.0, 2.0, 60, 80),
    (2.0, 2.0, 64, 75),
    # Measure 2 - Continuation
    (4.0, 1.0, 74, 95),
    (5.0, 1.0, 72, 88),
    (6.0, 2.0, 76, 105),
    # Bass measure 2
    (4.0, 2.0, 65, 78),
    (6.0, 2.0, 67, 82),
    # Measure 3 - Chords + melody
    (8.0, 2.0, 79, 115),
    (8.0, 2.0, 76, 90),
    (8.0, 2.0, 72, 85),
    (10.0, 1.0, 81, 120),
    (11.0, 1.0, 79, 100),
    # Bass measure 3
    (8.0, 4.0, 60, 85),
    # Measure 4 - Descending
    (12.0, 1.0, 79, 95),
    (13.0, 1.0, 76, 88),
    (14.0, 1.0, 74, 80),
    (15.0, 1.0, 72, 75),
    # Bass measure 4
    (12.0, 2.0, 64, 78),
    (14.0, 2.0, 62, 72),
    # Measure 5 - New phrase, louder
    (16.0, 0.5, 72, 105),
    (16.5, 0.5, 74, 100),
    (17.0, 0.5, 76, 110),
    (17.5, 0.5, 79, 115),
    (18.0, 2.0, 81, 125),
    # Bass measure 5
    (16.0, 2.0, 60, 90),
    (18.0, 2.0, 67, 88),
    # Measure 6 - Sustained
    (20.0, 3.0, 79, 108),
    (23.0, 1.0, 76, 85),
    # Chord measure 6
    (20.0, 2.0, 72, 80),
    (20.0, 2.0, 67, 75),
    # Bass measure 6
    (20.0, 4.0, 60, 82),
    # Measure 7 - Climax
    (24.0, 1.0, 76, 100),
    (25.0, 1.0, 79, 110),
    (26.0, 2.0, 81, 127),
    (26.0, 2.0, 76, 100),
    (26.0, 2.0, 72, 95),
    # Bass measure 7
    (24.0, 2.0, 65, 90),
    (26.0, 2.0, 64, 85),
    # Measure 8 - Resolution
    (28.0, 2.0, 79, 90),
    (30.0, 2.0, 72, 70),
    (28.0, 2.0, 76, 80),
    (30.0, 2.0, 67, 65),
    # Bass measure 8
    (28.0, 4.0, 60, 75),
]
df = pd.DataFrame(notes, columns=[START, DURATION, PITCH, VELOCITY])

# Plot: reads only df and the constants above
pitch_min = int(df[PITCH].min()) - 1
pitch_max = int(df[PITCH].max()) + 1
visible_pitches = list(range(pitch_min, pitch_max + 1))
measure_beats = np.arange(0, np.ceil((df[START] + df[DURATION]).max() / BEATS_PER_MEASURE) * BEATS_PER_MEASURE + 1)
total_beats = measure_beats[-1]
norm = mcolors.Normalize(vmin=VELOCITY_FLOOR, vmax=VELOCITY_CEILING)

# Canvas: landscape 3200x1800 px (figsize x dpi = 8x400, 4.5x400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Alternating row shading to distinguish black vs white piano keys
black_rows = [p for p in visible_pitches if (p % 12) in BLACK_KEYS]
ax.barh(black_rows, total_beats + 0.4, height=1.0, left=-0.2, color=BLACK_KEY_BG, zorder=0)

# Vertical grid: subtle beats with stronger measure boundaries
is_measure = measure_beats % BEATS_PER_MEASURE == 0
ax.vlines(
    measure_beats[~is_measure], pitch_min - 0.5, pitch_max + 0.5, color=INK_MUTED, linewidth=0.35, alpha=0.35, zorder=1
)
ax.vlines(
    measure_beats[is_measure], pitch_min - 0.5, pitch_max + 0.5, color=INK_SOFT, linewidth=0.7, alpha=0.5, zorder=1
)

# Note rectangles: rounded corners with subtle depth shadow
for start, dur, pitch, vel in zip(df[START], df[DURATION], df[PITCH], df[VELOCITY], strict=True):
    rect = mpatches.FancyBboxPatch(
        (start, pitch - 0.4),
        dur,
        0.8,
        boxstyle="round,pad=0.05",
        facecolor=imprint_seq(norm(vel)),
        edgecolor=PAGE_BG,
        linewidth=0.8,
        zorder=2,
        path_effects=[pe.withStroke(linewidth=2.5, foreground="#00000018"), pe.Normal()],
    )
    ax.add_patch(rect)

# Y-axis: MIDI note names (C4, D#4, etc.) in monospace for alignment
pitch_labels = [f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" for p in visible_pitches]
pitch_step = max(1, len(visible_pitches) // 40)
ax.set_yticks(visible_pitches[::pitch_step])
ax.set_yticklabels(pitch_labels[::pitch_step], fontsize=8, fontfamily="monospace")

# X-axis: measure numbers (1-indexed)
measure_step = max(1, int(total_beats // BEATS_PER_MEASURE // 40))
beat_ticks = np.arange(0, total_beats + 1, BEATS_PER_MEASURE * measure_step)
ax.set_xticks(beat_ticks)
ax.set_xticklabels([str(int(b // BEATS_PER_MEASURE) + 1) for b in beat_ticks], fontsize=8)

# Axes limits and labels
ax.set_xlim(-0.2, total_beats + 0.2)
ax.set_ylim(pitch_min - 0.5, pitch_max + 0.5)
ax.set_xlabel("Measure", fontsize=10, labelpad=8, color=INK)
ax.set_ylabel(PITCH, fontsize=10, labelpad=8, color=INK)

title = "piano-roll-midi · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", pad=12, color=INK)

# Chrome: remove all spines, hide tick marks, apply theme colors
for spine in ax.spines.values():
    spine.set_visible(False)
ax.tick_params(axis="both", length=0, labelcolor=INK_SOFT)

# Velocity colorbar using the Imprint sequential ramp
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, pad=0.02, aspect=25, shrink=0.85)
cbar.set_label(VELOCITY, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_visible(False)

fig.tight_layout()
fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
