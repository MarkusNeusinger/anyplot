"""anyplot.ai
heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm, to_rgb, to_rgba
from matplotlib.ticker import LogFormatterSciNotation


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
LABEL_DARK, LABEL_LIGHT = "#1A1A17", "#F0EFE8"  # contour numbers take whichever contrasts with the cells beneath

# Imprint sequential colormap (fields stops) for continuous cycle-count data
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
imprint_seq.set_bad(PAGE_BG)  # masked zero-count bins blend with page background

# Constants
CONTOUR_LEVELS = [10, 50, 200, 1000]  # cycle counts outlined as reference lines

AMPLITUDE = "Stress Amplitude (MPa)"  # role: amplitude
MEAN = "Mean Stress (MPa)"  # role: mean
COUNT = "Cycle Count"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("rainflow.csv")
# Simulated rainflow counting of a variable-amplitude fatigue signal: one row per matrix bin.
np.random.seed(42)

n_bins = 20
amp_centers = (np.linspace(0, 200, n_bins + 1)[:-1] + np.linspace(0, 200, n_bins + 1)[1:]) / 2
mean_centers = (np.linspace(-50, 250, n_bins + 1)[:-1] + np.linspace(-50, 250, n_bins + 1)[1:]) / 2
mean_grid, amp_grid = np.meshgrid(mean_centers, amp_centers)

# Dominant low-amplitude cycles near mean load (~100 MPa)
raw_counts = 3000 * np.exp(-amp_grid / 30) * np.exp(-((mean_grid - 100) ** 2) / (2 * 50**2))
# Secondary overload cluster at higher amplitude
raw_counts += 800 * np.exp(-((amp_grid - 75) ** 2) / (2 * 15**2)) * np.exp(-((mean_grid - 170) ** 2) / (2 * 25**2))

df = pd.DataFrame(
    {
        AMPLITUDE: amp_grid.ravel(),
        MEAN: mean_grid.ravel(),
        COUNT: np.clip(np.round(raw_counts).astype(int), 0, None).ravel(),
    }
)

# Plot
title = "heatmap-rainflow · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

# Matrix of counts (rows = amplitude, columns = mean) and bin edges derived from the bin centers
table = df.pivot_table(index=AMPLITUDE, columns=MEAN, values=COUNT, aggfunc="sum").fillna(0)
amp_centers = table.index.to_numpy(dtype=float)
mean_centers = table.columns.to_numpy(dtype=float)
cycle_counts = table.to_numpy(dtype=float)
masked_counts = np.ma.masked_where(cycle_counts == 0, cycle_counts)
amp_step = np.diff(amp_centers).mean()
mean_step = np.diff(mean_centers).mean()
amp_edges = np.append(amp_centers - amp_step / 2, amp_centers[-1] + amp_step / 2)
mean_edges = np.append(mean_centers - mean_step / 2, mean_centers[-1] + mean_step / 2)

# Contour overlay on the counts as drawn: each cell is repeated so a line runs along cell edges,
# and a cell holds at least LEVEL cycles exactly when it lies inside the line of that level
UPSAMPLE = 12
fine_counts = np.kron(cycle_counts, np.ones((UPSAMPLE, UPSAMPLE)))
fine_mean = np.linspace(mean_edges[0], mean_edges[-1], len(mean_centers) * UPSAMPLE + 1)[:-1] + mean_step / UPSAMPLE / 2
fine_amp = np.linspace(amp_edges[0], amp_edges[-1], len(amp_centers) * UPSAMPLE + 1)[:-1] + amp_step / UPSAMPLE / 2

# Annotation targets: the overall peak, and the strongest bin in the upper amplitude range
peak_amp, peak_mean = np.unravel_index(cycle_counts.argmax(), cycle_counts.shape)
upper = amp_centers >= amp_edges[0] + 0.3 * (amp_edges[-1] - amp_edges[0])
over_amp, over_mean = np.unravel_index(np.where(upper[:, None], cycle_counts, 0).argmax(), cycle_counts.shape)
mean_span = mean_edges[-1] - mean_edges[0]
amp_span = amp_edges[-1] - amp_edges[0]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

im = ax.pcolormesh(
    mean_edges,
    amp_edges,
    masked_counts,
    cmap=imprint_seq,
    norm=LogNorm(vmin=1, vmax=max(cycle_counts.max(), 10)),
    shading="flat",
)

# Contour threshold overlay — quantitative reference lines


def luminance(color):
    rgb = np.array(to_rgb(color))
    rgb = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contrast(color_a, color_b):
    hi, lo = sorted((luminance(color_a), luminance(color_b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# Each number sits where the cells beneath it allow the strongest contrast with dark or light ink,
# and its line takes the same color
label_half_w, label_half_h = 0.045 * mean_span, 0.04 * amp_span
keep_clear = [
    (mean_edges[0] + 0.12 * mean_span, amp_edges[0] + 0.8 * amp_span),
    (mean_edges[0] + 0.9 * mean_span, amp_edges[0] + 0.7 * amp_span),
]
cell_colors = np.where(cycle_counts[..., None] > 0, imprint_seq(im.norm(np.maximum(cycle_counts, 1))), to_rgba(PAGE_BG))
for level, line_width in zip(CONTOUR_LEVELS, [0.8, 0.9, 1.0, 1.2], strict=True):
    best = (0.0, None, LABEL_DARK)
    inside = cycle_counts >= level
    step_right = np.argwhere(inside[:, :-1] != inside[:, 1:])  # line runs vertically between two columns
    step_up = np.argwhere(inside[:-1] != inside[1:])  # line runs horizontally between two rows
    line_points = [(mean_edges[c + 1], amp_centers[r]) for r, c in step_right]
    line_points += [(mean_centers[c], amp_edges[r + 1]) for r, c in step_up]
    for x, y in line_points:
        inside_axes = (
            mean_edges[0] + label_half_w < x < mean_edges[-1] - label_half_w
            and amp_edges[0] + label_half_h < y < amp_edges[-1] - label_half_h
        )
        if not inside_axes or any(
            abs(x - cx) < 3 * label_half_w and abs(y - cy) < 3.5 * label_half_h for cx, cy in keep_clear
        ):
            continue
        cols = (mean_edges[1:] > x - label_half_w) & (mean_edges[:-1] < x + label_half_w)
        rows = (amp_edges[1:] > y - label_half_h) & (amp_edges[:-1] < y + label_half_h)
        beneath = cell_colors[np.ix_(rows, cols)].reshape(-1, 4)
        for ink in (LABEL_DARK, LABEL_LIGHT):
            score = min(contrast(ink, c) for c in beneath)
            if score > best[0]:
                best = (score, (x, y), ink)
    _, position, ink = best
    cs = ax.contour(fine_mean, fine_amp, fine_counts, levels=[level - 0.5], colors=ink, linewidths=line_width)
    if position is not None:
        for number in ax.clabel(
            cs, inline=True, fontsize=9, fmt={level - 0.5: str(level)}, colors=ink, manual=[position]
        ):
            number.set_rotation(0)

# Colorbar
cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03, aspect=30)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.ax.yaxis.set_major_formatter(LogFormatterSciNotation(minor_thresholds=(10, 0.5)))
cbar.set_label(COUNT, fontsize=10, labelpad=12, color=INK)
cbar.outline.set_visible(False)

# Annotations — highlight dominant zone and overload cluster
ax.annotate(
    "Dominant\ncycle zone",
    xy=(mean_centers[peak_mean], amp_centers[peak_amp]),
    xytext=(mean_edges[0] + 0.12 * mean_span, amp_edges[0] + 0.8 * amp_span),
    fontsize=10,
    fontweight="bold",
    color=INK,
    ha="center",
    arrowprops={"arrowstyle": "->", "color": INK, "lw": 1.2},
)
ax.annotate(
    "Overload\ncluster",
    xy=(mean_centers[over_mean], amp_centers[over_amp]),
    xytext=(mean_edges[0] + 0.9 * mean_span, amp_edges[0] + 0.7 * amp_span),
    fontsize=10,
    fontweight="bold",
    color=INK_SOFT,
    ha="center",
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.2},
)

# Style — theme-adaptive chrome
ax.set_xlabel(MEAN, fontsize=10, color=INK)
ax.set_ylabel(AMPLITUDE, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=3)
for s in ax.spines.values():
    s.set_visible(False)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
