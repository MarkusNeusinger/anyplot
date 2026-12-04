""" anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter1d


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Seaborn theme — warm cream/near-black surfaces with Imprint chrome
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

# Imprint sequential ramp (fields stops per theme) — low density recedes into the page
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage
TRACE = "Trace"  # role: trace_id

# Data — NRZ signal with bandwidth-limited transitions, jitter, and noise
np.random.seed(42)
n_traces = 400
samples_per_ui = 200
ui_span = 2
n_display = samples_per_ui * ui_span
noise_sigma = 0.05
jitter_sigma = 0.03
bw_filter_sigma = 12

all_time = []
all_voltage = []
all_trace = []
t_ui = np.linspace(0, ui_span, n_display, endpoint=False)

for trace in range(n_traces):
    n_bits = 8
    bits = np.random.randint(0, 2, size=n_bits)
    samples_total = samples_per_ui * n_bits

    signal_raw = np.repeat(bits.astype(float), samples_per_ui)
    signal_smooth = gaussian_filter1d(signal_raw, sigma=bw_filter_sigma)

    jitter_shift = int(np.random.normal(0, jitter_sigma * samples_per_ui))
    signal_smooth = np.roll(signal_smooth, jitter_shift)
    signal_smooth += np.random.normal(0, noise_sigma, samples_total)

    start_bit = 3
    start_idx = start_bit * samples_per_ui
    end_idx = start_idx + n_display
    segment = signal_smooth[start_idx:end_idx]

    all_time.extend(t_ui.tolist())
    all_voltage.extend(segment.tolist())
    all_trace.extend([trace] * n_display)

df = pd.DataFrame({TIME: all_time, VOLTAGE: all_voltage, TRACE: all_trace})

# Plot
# Eye measurements — derived from df: first eye centre one quarter into the window
t_min, t_max = df[TIME].min(), df[TIME].max()
ui_span = round(t_max - t_min)  # window length in unit intervals
v_lo, v_hi = df[VOLTAGE].quantile(0.01), df[VOLTAGE].quantile(0.99)
v_mid = (v_lo + v_hi) / 2
time_step = np.diff(np.sort(df[TIME].dropna().unique())).min()
ui = (t_max - t_min + time_step) / ui_span  # one unit interval on the time axis
eye_center_t = t_min + ui / 2
dist_to_center = (df[TIME] - eye_center_t).abs()
center_mask = dist_to_center <= max(0.15 * ui, dist_to_center.min())
center_v = df.loc[center_mask, VOLTAGE]
v_below, v_above = center_v[center_v < v_mid], center_v[center_v >= v_mid]
eye_floor = float(np.percentile(v_below, 99)) if len(v_below) else float(v_lo)
eye_ceiling = float(np.percentile(v_above, 1)) if len(v_above) else float(v_hi)
eye_height_v = max(eye_ceiling - eye_floor, 0.01)

# Eye width: the transition-free horizontal zone around the centre at mid-voltage
bins_time = np.linspace(t_min, t_max, df[TIME].nunique() // 2 + 1)
bin_centers = (bins_time[:-1] + bins_time[1:]) / 2
near_mid = (df[VOLTAGE] > v_mid - 0.2 * (v_hi - v_lo)) & (df[VOLTAGE] < v_mid + 0.2 * (v_hi - v_lo))
crossing_hist, _ = np.histogram(df.loc[near_mid, TIME], bins=bins_time)
in_eye = crossing_hist < crossing_hist.max() * 0.08
left = right = int(np.argmin(np.abs(bin_centers - eye_center_t)))
while left > 0 and in_eye[left - 1]:
    left -= 1
while right < len(in_eye) - 1 and in_eye[right + 1]:
    right += 1
eye_t_left = float(bin_centers[left])
eye_t_right = float(bin_centers[right])
eye_width_ui = max(eye_t_right - eye_t_left, 0.01)
eye_mid_t = (eye_t_left + eye_t_right) / 2
eye_mid_v = (eye_floor + eye_ceiling) / 2

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Seaborn 2D histogram — density heatmap; thresh=1 makes zero-count bins transparent.
# The time bins divide the sample columns evenly, so no bin aliasing stripes appear.
sns.histplot(
    data=df,
    x=TIME,
    y=VOLTAGE,
    bins=[df[TIME].nunique() // 2, 180],
    stat="count",
    thresh=1,
    cbar=True,
    cbar_kws={"label": "Trace Density", "shrink": 0.8},
    cmap=imprint_seq,
    ax=ax,
)

# Eye height annotation — vertical double arrow in the open eye, label right of it
ax.annotate(
    "",
    xy=(eye_mid_t, eye_floor),
    xytext=(eye_mid_t, eye_ceiling),
    arrowprops={"arrowstyle": "<->", "color": INK, "lw": 1.0},
)
ax.text(
    eye_mid_t + 0.02 * ui,
    eye_mid_v + 0.28 * eye_height_v,
    f"H: {eye_height_v:.2f} V",
    fontsize=8,
    color=INK,
    va="center",
    ha="left",
)

# Eye width annotation — horizontal double arrow at mid-eye, label below it
ax.annotate(
    "",
    xy=(eye_t_left, eye_mid_v),
    xytext=(eye_t_right, eye_mid_v),
    arrowprops={"arrowstyle": "<->", "color": INK, "lw": 1.0},
)
ax.text(
    eye_mid_t - 0.02 * ui,
    eye_mid_v - 0.08 * eye_height_v,
    f"W: {eye_width_ui:.2f} UI",
    fontsize=8,
    color=INK,
    va="top",
    ha="right",
)

v_pad = 0.1 * (df[VOLTAGE].max() - df[VOLTAGE].min())
ax.set_xlim(t_min, t_min + ui_span * ui)
ax.set_ylim(df[VOLTAGE].min() - v_pad, df[VOLTAGE].max() + v_pad)
ax.set_xticks(np.arange(t_min, t_min + ui_span * ui + 0.01, ui / 2))

# Style
title = "eye-diagram-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel(VOLTAGE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

sns.despine(ax=ax, top=True, right=True)

# Style colorbar text
cbar_ax = fig.axes[-1]
cbar_ax.tick_params(colors=INK_SOFT, labelsize=8)
cbar_ax.yaxis.label.set_color(INK)
cbar_ax.yaxis.label.set_fontsize(10)
for spine in cbar_ax.spines.values():
    spine.set_color(INK_SOFT)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
