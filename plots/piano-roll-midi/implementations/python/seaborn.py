"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
PP_COLOR = "#4467A3" if THEME == "light" else "#8AAAD6"
FF_COLOR = "#AE3030" if THEME == "light" else "#E07A7A"
BLACK_KEY_BG = "#E8E3DB" if THEME == "light" else "#252522"
BLACK_KEY_EDGE = "#D8D2C8" if THEME == "light" else "#2E2E2A"

# Imprint sequential ramp (marks stops: the notes are colored bars on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = mcolors.LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BLACK_KEY_INDICES = {1, 3, 6, 8, 10}
BEATS_PER_MEASURE = 4  # 4/4 time
RESOLUTION = 0.25  # sixteenth-note grid of the time-pitch matrix, in beats

# Columns: set these to your table's column names
START = "start"  # role: start
DURATION = "duration"  # role: duration
PITCH = "pitch"  # role: pitch
VELOCITY = "Velocity (MIDI 0–127)"  # role: velocity
CHORD = "chord"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# Jazz ii-V-I-turnaround: Dm7 - G7 - Cmaj7 - A7
np.random.seed(42)
chords = {
    "Dm7": [50, 53, 57, 60, 65],  # D3, F3, A3, C4, F4
    "G7": [47, 50, 55, 59, 65],  # B2, D3, G3, B3, F4 (tritone)
    "Cmaj7": [48, 52, 55, 59, 64],  # C3, E3, G3, B3, E4
    "A7": [45, 52, 57, 61, 64],  # A2, E3, A3, C#4, E4
}
progression = ["Dm7", "G7", "Cmaj7", "A7"]
chord_velocity_contour = [58, 62, 55, 50, 45, 55, 62, 48]  # tension → resolution → relaxation → turnaround

notes_data = []
for measure in range(8):
    chord_name = progression[measure % 4]
    for pitch in chords[chord_name]:
        velocity = np.clip(chord_velocity_contour[measure] + np.random.randint(-4, 7), 35, 72)
        notes_data.append({START: measure * 4, DURATION: 4.0, PITCH: pitch, VELOCITY: int(velocity), CHORD: chord_name})

# Melody with jazz phrasing: (start, duration, pitch, velocity)
melody = [
    (0, 0.5, 69, 95),  # M1 (Dm7): A4
    (0.5, 0.5, 65, 85),  # F4
    (1.0, 1.0, 69, 108),  # A4 accent
    (2.0, 0.5, 72, 90),  # C5
    (2.5, 0.5, 71, 80),  # B4 (chromatic approach)
    (3.0, 1.0, 69, 88),  # A4
    (4, 0.5, 67, 100),  # M2 (G7): G4
    (4.5, 0.25, 66, 90),  # F#4 (chromatic)
    (5.0, 1.0, 65, 118),  # F4 (tritone of G7)
    (6.0, 0.5, 62, 80),  # D4
    (6.5, 0.5, 64, 78),  # E4
    (7.0, 1.0, 67, 92),  # G4
    (8, 1.5, 72, 115),  # M3 (Cmaj7): C5, landed
    (9.5, 0.5, 71, 90),  # B4 (maj7)
    (10.0, 1.0, 69, 100),  # A4
    (11.0, 1.0, 67, 85),  # G4
    (12, 0.5, 64, 90),  # M4 (A7): E4
    (12.5, 0.5, 61, 78),  # C#4 (3rd of A7)
    (13.0, 1.5, 64, 85),  # E4
    (14.5, 0.5, 67, 70),  # G4 (7th of A7)
    (15.0, 1.0, 69, 75),  # A4
    (16, 0.5, 72, 105),  # M5 (Dm7 repeat): C5
    (16.5, 0.5, 74, 112),  # D5
    (17.0, 2.0, 75, 127),  # Eb5, blue note fortissimo
    (19.0, 1.0, 72, 95),  # C5
    (20, 1.5, 71, 72),  # M6 (G7): B4, softer and reflective
    (21.5, 0.5, 67, 60),  # G4
    (22.0, 1.5, 65, 65),  # F4
    (23.5, 0.5, 64, 58),  # E4
    (24, 0.5, 67, 88),  # M7 (Cmaj7): G4
    (24.5, 0.5, 69, 98),  # A4
    (25.0, 1.0, 72, 115),  # C5
    (26.0, 0.5, 75, 125),  # Eb5 (blue note)
    (26.5, 0.5, 77, 112),  # F5
    (27.0, 1.0, 72, 100),  # C5
    (28, 2.0, 71, 90),  # M8 (A7 turnaround): B4
    (30.0, 1.0, 67, 65),  # G4
    (31.0, 1.0, 57, 45),  # A3, resolves to low A, very soft
]
for start, dur, pitch, vel in melody:
    notes_data.append({START: start, DURATION: dur, PITCH: pitch, VELOCITY: vel, CHORD: None})

df = pd.DataFrame(notes_data)

# Plot
df = df.dropna(subset=[START, DURATION, PITCH, VELOCITY])  # a note without all four values cannot be drawn
df[PITCH] = df[PITCH].clip(0, 127)  # MIDI note numbers run 0-127
pitch_max = int(df[PITCH].max()) + 1
pitch_min = int(df[PITCH].min()) - 1
total_beats = int(np.ceil((df[START] + df[DURATION]).max()))
resolution = max(RESOLUTION, total_beats / 512)  # coarser grid for very long inputs
n_steps = int(total_beats / resolution)
n_rows = pitch_max - pitch_min + 1

# Time-pitch matrix, highest pitch in row 0; the loudest note wins a shared cell
matrix = np.full((n_rows, n_steps), np.nan)
for _, note in df.iterrows():
    row = int(pitch_max - note[PITCH])
    start_step = int(round(note[START] / resolution))
    end_step = min(int(round((note[START] + note[DURATION]) / resolution)), n_steps)
    for t in range(start_step, end_step):
        if np.isnan(matrix[row, t]) or note[VELOCITY] > matrix[row, t]:
            matrix[row, t] = note[VELOCITY]

# Pitch labels: white keys named, black keys empty
pitches_top_down = list(range(pitch_max, pitch_min - 1, -1))
pitch_labels = [
    f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" if p % 12 not in BLACK_KEY_INDICES else "" for p in pitches_top_down
]
heatmap_df = pd.DataFrame(matrix, index=pitch_labels)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Black-key rows, with a slightly darker edge for depth
for i, p in enumerate(pitches_top_down):
    if p % 12 in BLACK_KEY_INDICES:
        ax.axhspan(i, i + 1, color=BLACK_KEY_BG, zorder=0)
        ax.axhspan(i, i + 0.08, color=BLACK_KEY_EDGE, zorder=0, alpha=0.6)
        ax.axhspan(i + 0.92, i + 1, color=BLACK_KEY_EDGE, zorder=0, alpha=0.6)

# Hierarchical beat grid and octave lines, drawn behind the notes
n_measures = total_beats // BEATS_PER_MEASURE
measure_step = max(1, int(np.ceil(n_measures / 16)))  # long pieces: lines and names in wider steps
for beat in range(total_beats + 1):
    x_pos = beat / resolution
    if beat % BEATS_PER_MEASURE == 0:
        if (beat // BEATS_PER_MEASURE) % measure_step == 0:
            ax.axvline(x_pos, color=INK_SOFT, linewidth=1.0, alpha=0.5, zorder=0.5)
    elif measure_step > 1:
        continue
    elif beat % 2 == 0:
        ax.axvline(x_pos, color=INK_SOFT, linewidth=0.5, alpha=0.2, zorder=0.5)  # beat 3
    else:
        ax.axvline(x_pos, color=INK_SOFT, linewidth=0.5, alpha=0.15, zorder=0.5)  # beats 2 and 4
for i, p in enumerate(pitches_top_down):
    if p % 12 == 0:
        ax.axhline(i, color=INK_SOFT, linewidth=0.7, alpha=0.3, zorder=0.5)

sns.heatmap(
    heatmap_df,
    ax=ax,
    cmap=imprint_seq,
    vmin=0,
    vmax=127,
    cbar_kws={"shrink": 0.72, "aspect": 22, "pad": 0.02},
    xticklabels=False,
    yticklabels=1,
    linewidths=0,
    mask=np.isnan(matrix),
)

# Page-colored cuts at every note's onset and end keep each note's own extent readable
for _, note in df.iterrows():
    row = pitch_max - note[PITCH]
    for edge in (note[START], note[START] + note[DURATION]):
        ax.vlines(edge / resolution, row + 0.04, row + 0.96, color=PAGE_BG, linewidth=0.6, zorder=2)

# Measure labels on the x-axis and chord names above the grid
measure_width = BEATS_PER_MEASURE / resolution
labeled = range(0, n_measures, measure_step)
ax.set_xticks([(m + 0.5) * measure_width for m in labeled])
ax.set_xticklabels([f"M{m + 1}" for m in labeled], fontsize=8, color=INK_SOFT)
chord_by_measure = df.dropna(subset=[CHORD]).groupby(df[START] // BEATS_PER_MEASURE)[CHORD].first()
for measure, chord_name in chord_by_measure.items():
    if measure % measure_step:
        continue
    ax.annotate(
        chord_name.replace("7", "⁷"),
        xy=((measure + 0.5) * measure_width, 1),
        xycoords=("data", "axes fraction"),
        xytext=(0, 3),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8,
        color=INK_MUTED,
    )

ax.tick_params(axis="y", labelsize=8, length=0, pad=3, colors=INK_SOFT)
ax.tick_params(axis="x", length=0, pad=5, colors=INK_SOFT)

# Colorbar styling
cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(VELOCITY, fontsize=9, labelpad=8, color=INK)
cbar.outline.set_visible(False)

# Dynamic markings, both set in empty rows above the notes they describe:
# each mark is the dynamic name nearest to the velocity it describes
DYNAMICS = {"pp": 33, "p": 49, "mp": 64, "mf": 80, "f": 96, "ff": 112}


def nearest_dynamic(velocity):
    return min(DYNAMICS, key=lambda name: abs(DYNAMICS[name] - velocity))


loudest = df.loc[df[VELOCITY].idxmax()]
ax.text(
    (loudest[START] + loudest[DURATION] / 2) / resolution,
    pitch_max - loudest[PITCH] - 0.5,
    nearest_dynamic(loudest[VELOCITY]),
    fontsize=8,
    fontweight="bold",
    color=FF_COLOR,
    ha="center",
    va="center",
)
melody_df = df[df[CHORD].isna()]
if not melody_df.empty:
    measure_means = melody_df.groupby(melody_df[START] // BEATS_PER_MEASURE)[VELOCITY].mean()
    softest_measure = int(measure_means.idxmin())
    in_measure = df[df[START] // BEATS_PER_MEASURE == softest_measure]
    ax.text(
        (softest_measure + 0.5) * measure_width,
        pitch_max - (in_measure[PITCH].max() + 2) + 0.5,
        nearest_dynamic(measure_means.min()),
        fontsize=8,
        fontstyle="italic",
        color=PP_COLOR,
        ha="center",
        va="center",
    )

ax.set_xlabel("Measure (4/4 time, jazz ii–V–I)", fontsize=10, labelpad=6, color=INK)
ax.set_ylabel("Pitch", fontsize=10, labelpad=8, color=INK)
ax.set_title("piano-roll-midi · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=20, color=INK)

sns.despine(ax=ax, left=True, bottom=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
