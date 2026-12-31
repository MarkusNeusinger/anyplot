"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import math
import os
import shutil
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *
from lets_plot.export import ggsave as export_ggsave


LetsPlot.setup_html()

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Black key row background — slightly offset from PAGE_BG for subtle contrast
BLACK_KEY_BG = "#E4E3DC" if THEME == "light" else "#252522"
BEAT_LINE = "rgba(26,26,23,0.18)" if THEME == "light" else "rgba(240,239,232,0.18)"
MEASURE_LINE = "rgba(26,26,23,0.50)" if THEME == "light" else "rgba(240,239,232,0.50)"

# Imprint sequential ramp for marks (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
BEATS_PER_MEASURE = 4  # 4/4 time
BLACK_SEMITONES = {1, 3, 6, 8, 10}  # C#, D#, F#, G#, A#
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
START = "Time (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "Pitch"  # role: pitch
VELOCITY = "Velocity"  # role: velocity
ROLE = "Role"  # role: extra
SECTION = "Section"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# Cmaj–Am–F–G chord progression with melody, 8 measures
np.random.seed(42)

chords = [
    # (start beat, duration, pitches, velocities)
    (0, 2, [48, 52, 55], [55, 50, 45]),
    (2, 2, [48, 52, 55], [60, 55, 50]),
    (4, 4, [45, 52, 57, 60], [42, 40, 38, 48]),
    (8, 2, [53, 57, 60], [65, 60, 55]),
    (10, 2, [53, 57, 60], [72, 68, 62]),
    (12, 4, [47, 50, 55, 59], [82, 78, 72, 88]),
    (16, 2, [48, 52, 55], [48, 42, 38]),
    (18, 2, [48, 52, 55], [52, 48, 42]),
    (20, 4, [45, 52, 57, 60], [40, 38, 35, 45]),
    (24, 2, [53, 57, 60], [75, 70, 65]),
    (26, 2, [53, 57, 60], [85, 80, 75]),
    (28, 4, [47, 50, 55, 59], [98, 92, 88, 105]),
]

# (start beat, duration, pitch, velocity)
melody_notes = [
    (0, 1, 72, 85),
    (1, 0.5, 74, 75),
    (1.5, 0.5, 76, 70),
    (2, 1, 79, 100),
    (3, 0.5, 76, 80),
    (3.5, 0.5, 72, 70),
    (4, 1, 69, 90),
    (5, 0.5, 67, 70),
    (5.5, 0.5, 65, 65),
    (6, 1, 64, 75),
    (7, 0.5, 62, 55),
    (7.5, 0.5, 64, 60),
    (8, 0.5, 62, 70),
    (8.5, 0.5, 64, 75),
    (9, 0.5, 65, 80),
    (9.5, 0.5, 67, 85),
    (10, 1, 72, 95),
    (11, 1, 77, 105),
    (12, 1, 76, 90),
    (13, 0.5, 74, 75),
    (13.5, 0.5, 72, 68),
    (14, 2, 76, 100),
    (16, 0.5, 79, 95),
    (16.5, 0.5, 76, 70),
    (17, 1, 72, 80),
    (18, 0.5, 69, 60),
    (18.5, 0.5, 67, 55),
    (19, 0.5, 65, 50),
    (19.5, 0.5, 64, 48),
    (20, 1, 62, 55),
    (21, 0.5, 64, 50),
    (21.5, 0.5, 65, 55),
    (22, 1, 67, 60),
    (23, 1, 69, 58),
    (24, 0.5, 72, 100),
    (24.5, 0.5, 74, 95),
    (25, 0.5, 76, 110),
    (25.5, 0.5, 77, 115),
    (26, 2, 79, 127),
    (28, 1, 76, 105),
    (29, 1, 74, 88),
    (30, 2, 72, 110),
]

# Dynamic arc, one label per two measures
sections = ["mf — Opening", "mf — Response", "mp — Restart", "ff — Climax"]

rows = [
    (beat, dur, pitch, vel, "Accomp.")
    for beat, dur, chord_pitches, chord_vels in chords
    for pitch, vel in zip(chord_pitches, chord_vels, strict=True)
]
rows += [(beat, dur, pitch, vel, "Melody") for beat, dur, pitch, vel in melody_notes]

df = pd.DataFrame(rows, columns=[START, DURATION, PITCH, VELOCITY, ROLE])
df[SECTION] = [sections[int(beat // (2 * BEATS_PER_MEASURE))] for beat in df[START]]

# Plot: reads only df and the constants above
END, TOP, BOTTOM, NOTE, X, Y, LABEL = "end", "top", "bottom", "note", "x", "y", "label"
XMIN, XMAX = "xmin", "xmax"

# The lead voice is the role with the highest mean pitch; it is drawn taller, opaque and outlined
role_order = df.groupby(ROLE)[PITCH].mean().sort_values(ascending=False).index
lead_role = role_order[0]

notes = df.copy()
notes[END] = notes[START] + notes[DURATION]
is_lead = (notes[ROLE] == lead_role).fillna(False).to_numpy(dtype=bool)
notes[TOP] = np.where(is_lead, notes[PITCH] + 0.45, notes[PITCH] + 0.35)
notes[BOTTOM] = np.where(is_lead, notes[PITCH] - 0.45, notes[PITCH] - 0.35)
notes[NOTE] = [f"{NOTE_NAMES[int(p) % 12]}{int(p) // 12 - 1}" for p in notes[PITCH].round().fillna(0)]

pitch_min = int(df[PITCH].min()) - 1
pitch_max = int(df[PITCH].max()) + 1
time_min = float(df[START].min())
time_max = float(notes[END].max())
vel_min, vel_max = float(df[VELOCITY].min()), float(df[VELOCITY].max())

# Black key rows across the full width; Y-axis labels on white keys only
all_pitches = list(range(pitch_min, pitch_max + 1))
black_pitches = [p for p in all_pitches if p % 12 in BLACK_SEMITONES]
bg_rows = pd.DataFrame({BOTTOM: [p - 0.5 for p in black_pitches], TOP: [p + 0.5 for p in black_pitches]})
bg_rows[XMIN] = time_min
bg_rows[XMAX] = time_max

y_breaks = [p for p in all_pitches if p % 12 not in BLACK_SEMITONES]
y_labels = [f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" for p in y_breaks]

# Grid lines end at the upper edge of the top key row, so none runs through a section caption
beat_lines = pd.DataFrame({X: np.arange(math.floor(time_min), math.ceil(time_max) + 1, dtype=float)})
beat_lines[BOTTOM] = pitch_min - 0.5
beat_lines[TOP] = pitch_max + 0.5
measure_lines = beat_lines[beat_lines[X] % BEATS_PER_MEASURE == 0]
x_breaks = measure_lines[X].tolist()

# Section labels centered over their notes, above the top pitch row
section_spans = notes.groupby(SECTION, sort=False).agg(first=(START, "min"), last=(END, "max"))
section_labels = pd.DataFrame(
    {
        X: ((section_spans["first"] + section_spans["last"]) / 2).to_numpy(),
        Y: pitch_max + 1.2,
        LABEL: section_spans.index.to_numpy(),
    }
)

# Role labels at the right edge, level with each role's lowest pitch
role_labels = pd.DataFrame(
    {
        X: time_max - 0.5,
        Y: notes.groupby(ROLE)[PITCH].min().reindex(role_order).to_numpy(dtype=float),
        LABEL: list(role_order),
    }
)

tooltips = layer_tooltips().line(f"@{{{NOTE}}}").line(f"vel: @{{{VELOCITY}}}").line(f"beat: @{{{START}}} — @{{{END}}}")
grid_aes = aes(x=X, xend=X, y=BOTTOM, yend=TOP)
note_aes = aes(xmin=START, xmax=END, ymin=BOTTOM, ymax=TOP, fill=VELOCITY)

title = "piano-roll-midi · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    # Black key row shading
    + geom_rect(
        data=bg_rows,
        mapping=aes(xmin=XMIN, xmax=XMAX, ymin=BOTTOM, ymax=TOP),
        fill=BLACK_KEY_BG,
        color="rgba(0,0,0,0)",
        alpha=0.8,
        tooltips="none",
    )
    # Beat grid lines (subtle), measure lines (stronger)
    + geom_segment(data=beat_lines, mapping=grid_aes, color=BEAT_LINE, size=0.3, tooltips="none")
    + geom_segment(data=measure_lines, mapping=grid_aes, color=MEASURE_LINE, size=0.8, tooltips="none")
    # Accompaniment notes — semi-transparent
    + geom_rect(data=notes[~is_lead], mapping=note_aes, color=PAGE_BG, size=0.3, alpha=0.80, tooltips=tooltips)
    # Lead notes — fully opaque, taller, outlined for hierarchy
    + geom_rect(data=notes[is_lead], mapping=note_aes, color=INK, size=0.5, alpha=1.0, tooltips=tooltips)
    # Section labels showing the dynamic arc
    + geom_text(
        data=section_labels,
        mapping=aes(x=X, y=Y, label=LABEL),
        size=5,
        color=INK_MUTED,
        fontface="italic",
        tooltips="none",
    )
    # Role labels on the right edge
    + geom_text(
        data=role_labels, mapping=aes(x=X, y=Y, label=LABEL), size=4.5, color=INK_SOFT, fontface="bold", tooltips="none"
    )
    # Imprint sequential ramp — quiet to loud
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)],
        name=VELOCITY,
        limits=[vel_min, vel_max],
        guide=guide_colorbar(barwidth=8, barheight=140),
    )
    + scale_x_continuous(name=START, breaks=x_breaks)
    + scale_y_continuous(name=PITCH, breaks=y_breaks, labels=y_labels)
    + coord_cartesian(xlim=[time_min - 0.5, time_max + 1], ylim=[pitch_min - 0.5, pitch_max + 2.5])
    + labs(title=title)
    + theme_minimal()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title_x=element_text(size=12, color=INK),
        axis_title_y=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=9, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_tooltip=element_blank(),
        axis_ticks=element_line(color=INK_SOFT, size=0.3),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=INK_SOFT, size=0.3),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
    + ggsize(800, 450)
)

# Save
export_ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
export_ggsave(plot, filename=f"plot-{THEME}.html", path=".")

if os.path.exists("lets-plot-images"):
    shutil.rmtree("lets-plot-images")
