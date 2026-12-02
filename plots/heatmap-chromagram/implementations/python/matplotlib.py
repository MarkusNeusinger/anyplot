"""anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (single-polarity energy uses the sequential ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp, fields stops: colored cells fill the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = mcolors.LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
CHORD_SIZE = 3  # a chord is its three strongest pitch classes in a frame
MIN_CHORD_FRAMES = 5  # shorter stretches are harmonic bleed at a chord change, not a chord

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
PITCH = "Pitch Class"  # role: pitch_class
ENERGY = "Energy"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("chroma.csv")
# Simulated chromagram of an I-V-vi-IV pop progression (C, G, Am, F) over 8 seconds
rng = np.random.default_rng(42)
pitch_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_frames = 120
frame_times = np.linspace(0, 8, n_frames)

# Low background energy across all pitches
chroma = rng.uniform(0.02, 0.12, (len(pitch_names), n_frames))

# Chord regions with realistic harmonic energy
chord_regions = [
    (0, 30, {"C": 0.9, "E": 0.75, "G": 0.8}),
    (30, 60, {"G": 0.92, "B": 0.78, "D": 0.72}),
    (60, 90, {"A": 0.88, "C": 0.76, "E": 0.82}),
    (90, 120, {"F": 0.85, "A": 0.74, "C": 0.80}),
]
for start, end, notes in chord_regions:
    for note, energy in notes.items():
        idx = pitch_names.index(note)
        chroma[idx, start:end] = energy + rng.normal(0, 0.05, end - start)
        # Harmonic bleeding at chord boundaries
        if start > 0:
            chroma[idx, start - 3 : start] = np.linspace(0.1, energy * 0.7, 3)
        if end < n_frames:
            tail = min(3, n_frames - end)
            chroma[idx, end : end + tail] = np.linspace(energy * 0.7, 0.1, tail)

df = pd.DataFrame(
    {
        TIME: np.tile(frame_times, len(pitch_names)),
        PITCH: np.repeat(pitch_names, n_frames),
        ENERGY: np.clip(chroma, 0, 1).ravel(),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=PITCH, columns=TIME, values=ENERGY, sort=False)
times = table.columns.to_numpy()
n_pitches = len(table.index)
step = np.median(np.diff(times))
time_edges = np.append(times - step / 2, times[-1] + step / 2)
pitch_edges = np.arange(n_pitches + 1) - 0.5
energy = table.to_numpy()

# Chords from the data: runs of frames sharing the same strongest pitch classes
top_sets = [tuple(sorted(np.argsort(col)[-CHORD_SIZE:])) for col in energy.T]
runs, run_start = [], 0
for i in range(1, len(top_sets) + 1):
    if i == len(top_sets) or top_sets[i] != top_sets[run_start]:
        if i - run_start >= MIN_CHORD_FRAMES:
            runs.append((run_start, i, top_sets[run_start]))
        run_start = i

# PowerNorm enhances perceptual contrast between quiet and active pitch regions
norm = mcolors.PowerNorm(gamma=0.6, vmin=0, vmax=np.nanmax(energy))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
im = ax.pcolormesh(time_edges, pitch_edges, energy, cmap=imprint_seq, norm=norm, shading="flat", rasterized=True)

# Chord labels and dividers
for k, (first, last, pitch_set) in enumerate(runs):
    ax.text(
        (time_edges[first] + time_edges[last]) / 2,
        1.01,
        " ".join(table.index[j] for j in pitch_set),
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="bottom",
        fontsize=9,
        fontstyle="italic",
        color=INK_SOFT,
        fontweight="medium",
    )
    if k > 0:
        ax.axvline(time_edges[first], color=INK_MUTED, linewidth=0.6, linestyle="--", alpha=0.5)

# Style
ax.set_yticks(np.arange(n_pitches), table.index, fontsize=8, fontfamily="monospace", color=INK_SOFT)
ax.set_xlabel(TIME, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(PITCH, fontsize=10, color=INK, labelpad=8)

title = "heatmap-chromagram · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=30)

ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.xaxis.set_major_locator(mticker.MultipleLocator(1))
ax.xaxis.set_minor_locator(mticker.MultipleLocator(0.25))
ax.tick_params(axis="x", which="minor", length=2, color=INK_MUTED)
for spine in ax.spines.values():
    spine.set_visible(False)

cbar = fig.colorbar(im, ax=ax, fraction=0.02, pad=0.02, aspect=30)
cbar.set_label(ENERGY, fontsize=10, labelpad=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_visible(False)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
