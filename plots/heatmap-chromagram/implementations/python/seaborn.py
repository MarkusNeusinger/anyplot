""" anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for single-polarity energy (colored cells fill the plot: fields stops)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
PITCH_CLASS = "Pitch Class"  # role: pitch_class
ENERGY = "Energy (normalized)"  # role: energy
CHORD = "Chord"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("chroma.csv")
np.random.seed(42)
pitch_classes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_frames = 160
duration = 8.0
time_seconds = np.linspace(0, duration, n_frames)

chromagram = np.random.uniform(0.03, 0.15, size=(12, n_frames))
chords = []

# Chord progression: C major (0-2s, 6-7s), G major (2-4s), Am (4-6s), F major (7-8s)
for t_idx in range(n_frames):
    t = time_seconds[t_idx]
    if (0 <= t < 2) or (6 <= t < 7):
        chromagram[0, t_idx] += 0.75  # C
        chromagram[4, t_idx] += 0.55  # E
        chromagram[7, t_idx] += 0.50  # G
        chords.append("C")
    elif 2 <= t < 4:
        chromagram[7, t_idx] += 0.75  # G
        chromagram[11, t_idx] += 0.55  # B
        chromagram[2, t_idx] += 0.50  # D
        chords.append("G")
    elif 4 <= t < 6:
        chromagram[9, t_idx] += 0.70  # A
        chromagram[0, t_idx] += 0.50  # C
        chromagram[4, t_idx] += 0.55  # E
        chords.append("Am")
    else:
        chromagram[5, t_idx] += 0.70  # F
        chromagram[9, t_idx] += 0.50  # A
        chromagram[0, t_idx] += 0.45  # C
        chords.append("F")

# Passing tones near chord transitions
for t_idx in range(n_frames):
    t = time_seconds[t_idx]
    if 1.8 <= t < 2.2:
        chromagram[1, t_idx] += 0.2  # C# passing tone
    if 3.8 <= t < 4.2:
        chromagram[6, t_idx] += 0.2  # F# passing tone
    if 5.8 <= t < 6.2:
        chromagram[10, t_idx] += 0.15  # A# passing tone

# Smooth transitions with convolution
for row in range(12):
    kernel = np.array([0.05, 0.15, 0.3, 0.3, 0.15, 0.05])
    chromagram[row] = np.convolve(chromagram[row], kernel, mode="same")

chromagram = chromagram / chromagram.max()

df = pd.DataFrame(
    {
        TIME: np.repeat(time_seconds, len(pitch_classes)),
        PITCH_CLASS: np.tile(pitch_classes, n_frames),
        ENERGY: chromagram.T.ravel(),
        CHORD: np.repeat(chords, len(pitch_classes)),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=PITCH_CLASS, columns=TIME, values=ENERGY, sort=False)
times = table.columns.to_numpy()
n_cols = len(times)

# Whole-second ticks placed at the cell centre of the nearest frame time
tick_times = np.arange(np.ceil(times.min()), np.floor(times.max()) + 1)
tick_positions = np.interp(tick_times, times, np.arange(n_cols) + 0.5)

# Chord runs: consecutive frames that share a chord label
chord_by_frame = df.drop_duplicates(TIME).set_index(TIME)[CHORD].reindex(times)
run_id = (chord_by_frame != chord_by_frame.shift()).cumsum().to_numpy()
runs = pd.DataFrame({"run": run_id, "chord": chord_by_frame.to_numpy(), "frame": np.arange(n_cols)})
runs = runs.groupby("run", sort=False).agg(chord=("chord", "first"), start=("frame", "min"), end=("frame", "max"))
runs["end"] += 1

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.heatmap(
    table,
    ax=ax,
    cmap=imprint_seq,
    vmin=0,
    vmax=1,
    cbar_kws={"label": ENERGY, "shrink": 0.82, "aspect": 22, "pad": 0.02},
    linewidths=0,
    rasterized=True,
    xticklabels=False,
    yticklabels=True,
)

# Spine styling
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)
ax.spines["left"].set_color(INK_SOFT)

# Axis labels and title
ax.set_xlabel(TIME, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(PITCH_CLASS, fontsize=10, color=INK, labelpad=8)
ax.set_title("heatmap-chromagram · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=22)

ax.set_xticks(tick_positions)
ax.set_xticklabels([f"{t:g}" for t in tick_times], rotation=0, ha="center")
ax.tick_params(axis="both", labelsize=8, length=0, colors=INK_SOFT)
ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=8)

# Colorbar styling
cbar = ax.collections[0].colorbar
cbar.ax.set_facecolor(PAGE_BG)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(ENERGY, fontsize=10, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)

# Chord transitions: dashed lines at each change, chord names centred above each run
for bound in runs["start"].iloc[1:]:
    ax.axvline(x=bound, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.65, zorder=5)
for run in runs.itertuples():
    center_frac = ((run.start + run.end) / 2) / n_cols
    ax.text(center_frac, 1.012, run.chord, ha="center", va="bottom", fontsize=9, color=INK_SOFT, transform=ax.transAxes)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
