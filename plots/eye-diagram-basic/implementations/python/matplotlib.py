""" anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored fields (theme-specific stops)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
imprint_seq.set_bad(color=PAGE_BG)

# Column constants
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage
TRACE_ID = "Trace ID"  # role: trace_id

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv")
# Simulated NRZ signal: sigmoid transitions, Gaussian noise (5 %) and jitter (3 % of a UI)
np.random.seed(42)
n_traces = 400
n_bits = 3
samples_per_ui = 150
noise_sigma = 0.05
jitter_sigma = 0.03

t_full = np.linspace(-1, n_bits + 1, (n_bits + 2) * samples_per_ui)
frames = []
for trace in range(n_traces):
    bits = np.random.randint(0, 2, n_bits + 2)
    signal = np.zeros_like(t_full)
    for b in range(n_bits + 2):
        step = 1 / (1 + np.exp(-20 * (t_full - b + 0.5)))
        signal += bits[b] * step
        if b > 0:
            signal -= bits[b - 1] * step
    t_jittered = t_full + np.random.normal(0, jitter_sigma, len(t_full))
    voltage = signal + np.random.normal(0, noise_sigma, len(t_full))
    keep = (t_jittered >= 0) & (t_jittered <= 2)
    frames.append(pd.DataFrame({TRACE_ID: trace, TIME: t_jittered[keep], VOLTAGE: voltage[keep]}))
df = pd.concat(frames, ignore_index=True)

# Plot
# 2D density histogram with log scaling and Gaussian smoothing
df = df.dropna(subset=[TIME, VOLTAGE])
h, xedges, yedges = np.histogram2d(df[TIME], df[VOLTAGE], bins=[500, 340])
h_smooth = gaussian_filter(np.log1p(h.T), sigma=1.2)
h_masked = np.ma.masked_where(h_smooth < 0.01, h_smooth)
extent = [xedges[0], xedges[-1], yedges[0], yedges[-1]]

# Signal levels and eye measurements, both read from the samples
mid_v = df[VOLTAGE].mean()
low_level = df.loc[df[VOLTAGE] < mid_v, VOLTAGE].median()
high_level = df.loc[df[VOLTAGE] >= mid_v, VOLTAGE].median()
t_span = df[TIME].max() - df[TIME].min()
t_mid = (df[TIME].min() + df[TIME].max()) / 2  # centre of the middle eye
centre = df[(df[TIME] - t_mid).abs() < 0.025 * t_span]
low_c = centre.loc[centre[VOLTAGE] < mid_v, VOLTAGE]
high_c = centre.loc[centre[VOLTAGE] >= mid_v, VOLTAGE]
eye_low = low_c.mean() + 2 * low_c.std()
eye_high = high_c.mean() - 2 * high_c.std()
eye_height = eye_high - eye_low
crossing = df[(df[VOLTAGE] - mid_v).abs() < 0.05 * (high_level - low_level)]
crossing = crossing[(crossing[TIME] - t_mid).abs() > 0.15 * t_span]  # crossings at the eye's two sides
right = crossing[crossing[TIME] > t_mid][TIME]
left = crossing[crossing[TIME] < t_mid][TIME]
eye_left = left.mean() + 2 * left.std()
eye_right = right.mean() - 2 * right.std()
eye_width = eye_right - eye_left
v_mid = (low_level + high_level) / 2

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

im = ax.imshow(h_masked, origin="lower", aspect="auto", extent=extent, cmap=imprint_seq, interpolation="bilinear")

# Faint y-axis grid to aid voltage estimation (drawn above heatmap)
ax.yaxis.grid(True, alpha=0.2, linewidth=0.6, color=INK)

# Eye height: vertical arrow through the centre of the middle eye
arrow = {"arrowstyle": "<->", "color": INK, "lw": 1.4}
ax.annotate("", xy=(t_mid, eye_low), xytext=(t_mid, eye_high), arrowprops=arrow)
box = {"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.25"}
ax.text(
    t_mid + 0.04,
    v_mid + 0.22 * (high_level - low_level),
    f"Eye H = {eye_height:.2f} V",
    fontsize=9,
    color=INK,
    va="center",
    bbox=box,
)

# Eye width: horizontal arrow between the two crossing regions at mid-voltage
ax.annotate("", xy=(eye_left, v_mid), xytext=(eye_right, v_mid), arrowprops=arrow)
ax.text(
    t_mid - 0.19,
    v_mid - 0.18 * (high_level - low_level),
    f"Eye W = {eye_width:.2f} UI",
    fontsize=9,
    color=INK,
    ha="center",
    va="center",
    bbox=box,
)

# Colorbar for trace density
cbar = fig.colorbar(im, ax=ax, shrink=0.75, pad=0.02, aspect=25)
cbar.set_label("Trace density (log)", fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.ax.set_facecolor(PAGE_BG)

# Style
title = "eye-diagram-basic · python · matplotlib · anyplot.ai"
ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel(VOLTAGE, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.set_xticks(np.linspace(np.floor(df[TIME].min()), np.ceil(df[TIME].max()), 5))
ax.set_yticks(np.linspace(round(low_level, 1), round(high_level, 1), 5))

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

plt.tight_layout()

# Save — no bbox_inches to preserve exact 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
