""" anyplot.ai
audiogram-clinical: Clinical Audiogram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.transforms import blended_transform_factory


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Semantic color exception: clinical convention (right ear = red, left ear = blue)
RIGHT_COLOR = "#AE3030"  # Imprint matte red
LEFT_COLOR = "#4467A3"  # Imprint blue

# Constants
# Imprint diverging marks ramp (green = normal, matte red = profound); the severity bands are its ordered steps
DIV_MARKS = [(0.0, "#009E73"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#AE3030")]
imprint_div = LinearSegmentedColormap.from_list("imprint_div", DIV_MARKS)
BANDS = [  # severity bands: dB HL lo, hi, label
    (-10, 25, "Normal"),
    (25, 40, "Mild"),
    (40, 55, "Moderate"),
    (55, 70, "Mod. Severe"),
    (70, 90, "Severe"),
    (90, 120, "Profound"),
]
BAND_COLORS = [imprint_div(i / (len(BANDS) - 1)) for i in range(len(BANDS))]
BAND_ALPHA = 0.09 if THEME == "light" else 0.16
Y_MIN, Y_MAX = BANDS[0][0], BANDS[-1][1]  # clinical dB HL range

# Columns
FREQUENCY = "Frequency (Hz)"  # role: frequency
RIGHT_EAR = "Right Ear (O)"  # role: threshold_right
LEFT_EAR = "Left Ear (X)"  # role: threshold_left
THRESHOLD = "Hearing Level (dB HL)"  # axis title of the stacked thresholds
EAR = "Ear"  # legend key of the stacked thresholds

# Data
# Pure-tone audiometry: high-frequency sensorineural notch (noise-induced pattern)
df = pd.DataFrame(
    {
        FREQUENCY: [125, 250, 500, 1000, 2000, 4000, 8000],
        RIGHT_EAR: [10, 10, 15, 15, 20, 55, 65],  # dB HL
        LEFT_EAR: [10, 15, 15, 20, 30, 65, 75],  # dB HL
    }
)

# Plot
long = df.melt(id_vars=FREQUENCY, var_name=EAR, value_name=THRESHOLD)

# Global seaborn theme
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

# Canvas — square (2400×2400 px); audiogram is a square clinical grid
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.11, right=0.80, top=0.92, bottom=0.12)

# Severity band fills (drawn first, behind everything)
for (y_lo, y_hi, _), color in zip(BANDS, BAND_COLORS, strict=True):
    ax.axhspan(y_lo, y_hi, alpha=BAND_ALPHA, color=color, zorder=0)

# Log x-scale and inverted y-axis
ax.set_xscale("log")
ax.set_xlim(df[FREQUENCY].min() * 0.8, df[FREQUENCY].max() * 1.125)
ax.set_ylim(Y_MAX, Y_MIN)

# One seaborn call: hue, marker and dash style all keyed on the ear
sns.lineplot(
    data=long,
    x=FREQUENCY,
    y=THRESHOLD,
    hue=EAR,
    style=EAR,
    palette={RIGHT_EAR: RIGHT_COLOR, LEFT_EAR: LEFT_COLOR},
    markers={RIGHT_EAR: "o", LEFT_EAR: "X"},
    dashes={RIGHT_EAR: "", LEFT_EAR: (4, 2)},
    linewidth=2.0,
    markersize=9,
    markerfacecolor=PAGE_BG,
    markeredgewidth=2.0,
    zorder=4,
    ax=ax,
)

# seaborn paints marker edges white; give each ear's markers its own line color
for line in ax.lines:
    line.set_markeredgecolor(line.get_color())
    if line.get_marker() == "X":
        line.set_markerfacecolor(line.get_color())

# x-axis: audiometric frequencies only, log scale
test_freqs = sorted(df[FREQUENCY].unique())
ax.set_xticks(test_freqs)
ax.xaxis.set_major_formatter(ticker.FixedFormatter([f"{f / 1000:g}k" if f >= 1000 else f"{f:g}" for f in test_freqs]))
ax.xaxis.set_minor_locator(ticker.NullLocator())

# y-axis: 10 dB steps from -10 to 120
ax.set_yticks(range(Y_MIN, Y_MAX + 1, 10))

# Grid on both axes (standard clinical audiogram appearance)
ax.set_axisbelow(True)
ax.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Severity band labels in right margin
trans = blended_transform_factory(ax.transAxes, ax.transData)
for y_lo, y_hi, label in BANDS:
    ax.text(
        1.04,
        (y_lo + y_hi) / 2,
        label,
        transform=trans,
        va="center",
        ha="left",
        fontsize=8,
        color=INK_MUTED,
        style="italic",
        clip_on=False,
    )

# Axis labels and tick styling
ax.set_xlabel(FREQUENCY, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(THRESHOLD, fontsize=10, color=INK, labelpad=8)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, top=False, right=False)

# Title
title = "audiogram-clinical · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=10)

# Legend
legend = ax.legend(title=None, fontsize=8, loc="lower left", facecolor=ELEVATED_BG, edgecolor=INK_SOFT, framealpha=0.9)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

# Spines — seaborn idiom removes top/right; color remaining spines
sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
