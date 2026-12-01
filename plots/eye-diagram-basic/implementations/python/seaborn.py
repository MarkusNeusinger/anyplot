"""anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-18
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

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled density cells (fields stops per theme)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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

# Columns: set these to your table's column names
TRACE = "Trace"  # role: trace_id
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage

# Data: replace this block with your own table, for example df = pd.read_csv("eye.csv")
# Simulated NRZ signal: bandwidth-limited transitions, jitter and noise, folded onto 2 UI
np.random.seed(42)
n_traces = 400
samples_per_ui = 200
ui_span = 2
n_bits = 8
start_bit = 3
noise_sigma = 0.05
jitter_sigma = 0.03
bw_filter_sigma = 12

t_ui = np.linspace(0, ui_span, samples_per_ui * ui_span, endpoint=False)
segments = []
for _ in range(n_traces):
    bits = np.random.randint(0, 2, size=n_bits)
    signal = gaussian_filter1d(np.repeat(bits.astype(float), samples_per_ui), sigma=bw_filter_sigma)
    signal = np.roll(signal, int(np.random.normal(0, jitter_sigma * samples_per_ui)))
    signal += np.random.normal(0, noise_sigma, signal.size)
    start = start_bit * samples_per_ui
    segments.append(signal[start : start + t_ui.size])

df = pd.DataFrame(
    {TRACE: np.repeat(np.arange(n_traces), t_ui.size), TIME: np.tile(t_ui, n_traces), VOLTAGE: np.concatenate(segments)}
)

# Plot
t_min, t_max = df[TIME].min(), df[TIME].max()
t_span = t_max - t_min
v_low, v_high = df[VOLTAGE].quantile([0.02, 0.98])
v_mid = (v_low + v_high) / 2

# Eye measurements — first eye centered a quarter of the window in, between two transitions
eye_center_t = t_min + t_span / 4
center_v = df.loc[(df[TIME] - eye_center_t).abs() <= 0.075 * t_span, VOLTAGE]
lower_levels = center_v[center_v < v_mid]
upper_levels = center_v[center_v >= v_mid]
eye_floor = float(np.percentile(lower_levels, 99)) if len(lower_levels) else float(v_low)
eye_ceiling = float(np.percentile(upper_levels, 1)) if len(upper_levels) else float(v_high)
eye_height_v = max(eye_ceiling - eye_floor, 0.01)

# Eye width: the transition-free stretch around the eye center, read off the crossing density near mid-voltage
bins_time = np.linspace(t_min, t_max, 201)
bin_centers = (bins_time[:-1] + bins_time[1:]) / 2
near_mid = (df[VOLTAGE] - v_mid).abs() < 0.2 * (v_high - v_low)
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

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Seaborn 2D histogram — density heatmap; thresh=1 makes empty bins transparent
sns.histplot(
    data=df,
    x=TIME,
    y=VOLTAGE,
    bins=[300, 180],
    stat="count",
    thresh=1,
    cbar=True,
    cbar_kws={"label": "Trace density (count per bin)", "shrink": 0.8},
    cmap=imprint_seq,
    ax=ax,
)

# Eye height and width annotations (double arrows with measured values)
arrow_style = {"arrowstyle": "<->", "color": INK, "lw": 1.8, "shrinkA": 0, "shrinkB": 0}
ax.annotate("", xy=(eye_mid_t, eye_floor), xytext=(eye_mid_t, eye_ceiling), arrowprops=arrow_style)
ax.annotate(
    f"Eye height: {eye_height_v:.2f} V",
    xy=(eye_mid_t, (eye_floor + eye_ceiling) / 2),
    xytext=(8, 0),
    textcoords="offset points",
    fontsize=9,
    fontweight="medium",
    color=INK,
    va="center",
    ha="left",
)
v_arrow = eye_floor + eye_height_v * 0.28
ax.annotate("", xy=(eye_t_left, v_arrow), xytext=(eye_t_right, v_arrow), arrowprops=arrow_style)
ax.annotate(
    f"Eye width: {eye_width_ui:.2f} UI",
    xy=(eye_mid_t, v_arrow),
    xytext=(-8, -6),
    textcoords="offset points",
    fontsize=9,
    fontweight="medium",
    color=INK,
    va="top",
    ha="right",
)

v_pad = 0.2 * (v_high - v_low)
ax.set_xlim(t_min, t_max)
ax.set_ylim(df[VOLTAGE].min() - v_pad / 4, df[VOLTAGE].max() + v_pad / 4)
ax.set_xticks(np.round(np.linspace(t_min, t_max, 5) * 2) / 2)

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
cbar_ax.yaxis.label.set_size(10)
for spine in cbar_ax.spines.values():
    spine.set_color(INK_SOFT)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
