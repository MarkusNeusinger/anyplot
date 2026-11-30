"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
PP_COLOR = "#4467A3" if THEME == "light" else "#8AAAD6"
FF_COLOR = "#AE3030"
BLACK_KEY_BG = "#E8E3DB" if THEME == "light" else "#252522"
BLACK_KEY_EDGE = "#D8D2C8" if THEME == "light" else "#2E2E2A"

# Imprint sequential ramp for MIDI velocity: colored cells fill the plot, so the fields stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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
RESOLUTION = 0.25  # sixteenth-note grid of the heatmap, in beats

# Columns: set these to your table's column names
START = "Start (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "Pitch (MIDI note)"  # role: pitch
VELOCITY = "Velocity (MIDI 0–127)"  # role: velocity
CHORD = "Chord"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# Jazz ii-V-I-turnaround: Dm7 - G7 - Cmaj7 - A7, played twice, with a melody on top
np.random.seed(42)
chords = {
    "Dm⁷": [50, 53, 57, 60, 65],  # D3, F3, A3, C4, F4
    "G⁷": [47, 50, 55, 59, 65],  # B2, D3, G3, B3, F4 (tritone)
    "Cmaj⁷": [48, 52, 55, 59, 64],  # C3, E3, G3, B3, E4
    "A⁷": [45, 52, 57, 61, 64],  # A2, E3, A3, C#4, E4
}
progression = ["Dm⁷", "G⁷", "Cmaj⁷", "A⁷"]
# Dynamic arc: tension → resolution → relaxation → turnaround
chord_velocity_contour = [58, 62, 55, 50, 45, 55, 62, 48]
# Melody with jazz phrasing: swung feel, chromatic approach notes, wider intervals
melody = [
    # M1 (Dm7): rising, jazz phrasing
    (0, 0.5, 69, 95),  # A4
    (0.5, 0.5, 65, 85),  # F4
    (1.0, 1.0, 69, 108),  # A4 accent
    (2.0, 0.5, 72, 90),  # C5
    (2.5, 0.5, 71, 80),  # B4 (chromatic approach)
    (3.0, 1.0, 69, 88),  # A4
    # M2 (G7): tension — tritone leap
    (4, 0.5, 67, 100),  # G4
    (4.5, 0.25, 66, 90),  # F#4 (chromatic)
    (5.0, 1.0, 65, 118),  # F4 (tritone of G7) — peak
    (6.0, 0.5, 62, 80),  # D4
    (6.5, 0.5, 64, 78),  # E4
    (7.0, 1.0, 67, 92),  # G4
    # M3 (Cmaj7): resolution, flowing
    (8, 1.5, 72, 115),  # C5 — landed
    (9.5, 0.5, 71, 90),  # B4 (maj7)
    (10.0, 1.0, 69, 100),  # A4
    (11.0, 1.0, 67, 85),  # G4
    # M4 (A7): darker, blues-tinged
    (12, 0.5, 64, 90),  # E4
    (12.5, 0.5, 61, 78),  # C#4 (3rd of A7)
    (13.0, 1.5, 64, 85),  # E4
    (14.5, 0.5, 67, 70),  # G4 (7th of A7)
    (15.0, 1.0, 69, 75),  # A4
    # M5 (Dm7 repeat): fortissimo climax — blue note peak
    (16, 0.5, 72, 105),  # C5
    (16.5, 0.5, 74, 112),  # D5
    (17.0, 2.0, 75, 127),  # Eb5 — blue note fortissimo
    (19.0, 1.0, 72, 95),  # C5
    # M6 (G7): softer, reflective
    (20, 1.5, 71, 72),  # B4
    (21.5, 0.5, 67, 60),  # G4
    (22.0, 1.5, 65, 65),  # F4
    (23.5, 0.5, 64, 58),  # E4
    # M7 (Cmaj7): crescendo to second climax
    (24, 0.5, 67, 88),  # G4
    (24.5, 0.5, 69, 98),  # A4
    (25.0, 1.0, 72, 115),  # C5
    (26.0, 0.5, 75, 125),  # Eb5 (blue note)
    (26.5, 0.5, 77, 112),  # F5
    (27.0, 1.0, 72, 100),  # C5
    # M8 (A7 turnaround): ritardando diminuendo
    (28, 2.0, 71, 90),  # B4
    (30.0, 1.0, 67, 65),  # G4
    (31.0, 1.0, 57, 45),  # A3 — resolves to low A, very soft
]
rows = []
for measure in range(8):
    chord_name = progression[measure % 4]
    for pitch in chords[chord_name]:
        velocity = np.clip(chord_velocity_contour[measure] + np.random.randint(-4, 7), 35, 72)
        rows.append((measure * BEATS_PER_MEASURE, 4.0, pitch, int(velocity), chord_name))
for start, dur, pitch, vel in melody:
    chord_name = progression[int(start // BEATS_PER_MEASURE) % 4]
    rows.append((start, dur, pitch, vel, chord_name))
df = pd.DataFrame(rows, columns=[START, DURATION, PITCH, VELOCITY, CHORD])

# Plot: reads only df and the constants above
df = df.dropna(subset=[START, DURATION, PITCH, VELOCITY]).astype({PITCH: int})
pitch_min = int(df[PITCH].min()) - 1
pitch_max = int(df[PITCH].max()) + 1
pitches_flipped = list(range(pitch_max, pitch_min - 1, -1))  # highest pitch on top
n_measures = int(np.ceil((df[START] + df[DURATION]).max() / BEATS_PER_MEASURE))
total_beats = n_measures * BEATS_PER_MEASURE
n_steps = int(total_beats / RESOLUTION)

# Time-pitch matrix: every note fills its cells from onset to end, loudest note wins
matrix = np.full((len(pitches_flipped), n_steps), np.nan)
for start, dur, pitch, vel in zip(df[START], df[DURATION], df[PITCH], df[VELOCITY], strict=True):
    row = pitch_max - int(pitch)
    first = int(start / RESOLUTION)
    last = min(int((start + dur) / RESOLUTION), n_steps)
    matrix[row, first:last] = np.fmax(matrix[row, first:last], vel)

# Pitch labels: white keys labeled, black keys empty
pitch_labels = [
    f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" if p % 12 not in BLACK_KEY_INDICES else "" for p in pitches_flipped
]
heatmap_df = pd.DataFrame(matrix, index=pitch_labels)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.patch.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Background shading for black-key rows, with a slightly darker edge for depth
for i, p in enumerate(pitches_flipped):
    if p % 12 in BLACK_KEY_INDICES:
        ax.axhspan(i, i + 1, color=BLACK_KEY_BG, zorder=0)
        ax.axhspan(i, i + 0.08, color=BLACK_KEY_EDGE, zorder=0, alpha=0.6)
        ax.axhspan(i + 0.92, i + 1, color=BLACK_KEY_EDGE, zorder=0, alpha=0.6)

sns.heatmap(
    heatmap_df,
    ax=ax,
    cmap=imprint_seq,
    vmin=df[VELOCITY].min(),
    vmax=df[VELOCITY].max(),
    cbar_kws={"label": VELOCITY, "shrink": 0.72, "aspect": 22, "pad": 0.02},
    xticklabels=False,
    yticklabels=1,
    linewidths=0,
    mask=np.isnan(matrix),
)

# Hierarchical beat grid: measure lines strongest, half-measure lighter, other beats faintest
for beat in range(total_beats + 1):
    if beat % BEATS_PER_MEASURE == 0:
        ax.axvline(beat / RESOLUTION, color=INK_SOFT, linewidth=1.0, alpha=0.5, zorder=3)
    elif beat % (BEATS_PER_MEASURE // 2) == 0:
        ax.axvline(beat / RESOLUTION, color=INK_SOFT, linewidth=0.5, alpha=0.2, zorder=3)
    else:
        ax.axvline(beat / RESOLUTION, color=INK_SOFT, linewidth=0.25, alpha=0.12, zorder=3)

# Octave boundary lines at C notes
for i, p in enumerate(pitches_flipped):
    if p % 12 == 0:
        ax.axhline(i, color=INK_SOFT, linewidth=0.7, alpha=0.3, zorder=3)

# Measure labels centered in each measure, chord names just above the plot in axes-relative offset
measure_centers = [(m + 0.5) * BEATS_PER_MEASURE / RESOLUTION for m in range(n_measures)]
ax.set_xticks(measure_centers)
ax.set_xticklabels([f"M{m + 1}" for m in range(n_measures)], fontsize=8, color=INK_SOFT)
measure_chords = df.groupby((df[START] // BEATS_PER_MEASURE).astype(int), sort=False)[CHORD].first()
for measure, chord_label in measure_chords.items():
    ax.annotate(
        chord_label,
        xy=(measure_centers[measure], 1),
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

cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(VELOCITY, fontsize=9, labelpad=8, color=INK)
cbar.outline.set_visible(False)

# Dynamic markings: ff on the loudest note, pp on the quietest visible note shorter than a measure (the melody)
loudest = df.loc[df[VELOCITY].idxmax()]
shown = [
    matrix[pitch_max - int(p), int(t / RESOLUTION)] == v
    for t, p, v in zip(df[START], df[PITCH], df[VELOCITY], strict=True)
]
melody_notes = df[(df[DURATION] < BEATS_PER_MEASURE) & np.array(shown)]
marks = [(loudest, "ff", FF_COLOR, "normal", "bold")]
if len(melody_notes):
    marks.append((melody_notes.loc[melody_notes[VELOCITY].idxmin()], "pp", PP_COLOR, "italic", "normal"))
for note, text, color, style, weight in marks:
    ax.annotate(
        text,
        xy=((note[START] + note[DURATION] / 2) / RESOLUTION, pitch_max - note[PITCH]),
        xytext=(0, 3),
        textcoords="offset points",
        fontsize=8,
        fontweight=weight,
        fontstyle=style,
        color=color,
        ha="center",
        va="bottom",
        alpha=0.9,
    )

ax.set_xlabel("Measure (4/4 time, jazz ii–V–I)", fontsize=10, labelpad=8, color=INK)
ax.set_ylabel("Pitch", fontsize=10, labelpad=8, color=INK)
ax.set_title("piano-roll-midi · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=20, color=INK)

sns.despine(ax=ax, left=True, bottom=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
