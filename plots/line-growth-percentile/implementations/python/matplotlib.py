"""anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Remove the script's own directory from sys.path so "import matplotlib" finds
# the installed package rather than this file (which shares its name).
if sys.path and sys.path[0] != "":
    sys.path.pop(0)

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd


# Theme-adaptive chrome — Imprint palette design system
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BLUE = IMPRINT_PALETTE[2]  # #4467A3 — Imprint blue, position 3; boys-blue semantic exception

# Constants
INFANCY_END = 12  # months; the first year of life is shaded as the infancy phase
# Band opacity: the dark page needs a stronger ramp so the steps between bands stay apart
BAND_ALPHA, BAND_STEP = (0.12, 0.09) if THEME == "light" else (0.22, 0.12)

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
WEIGHT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_WEIGHT = "Patient weight (kg)"  # role: patient_value

# Data: replace this block with your own table, for example df = pd.read_csv("growth.csv")
# Synthetic WHO-style weight-for-age reference for boys 0-36 months (not WHO data), plus one patient's visits.
# Median, P3 and P97 follow a + b * (1 - exp(-age / c)) + d * age, fitted to the published boys' weights;
# the other percentiles sit between the median and P3 or P97 in proportion to their z-score.
months = np.arange(0, 37)


def growth_curve(a, b, c, d):
    return a + b * (1 - np.exp(-months / c)) + d * months


median_weight = growth_curve(3.3011, 4.083, 3.1788, 0.1948)
p3_weight = growth_curve(2.5007, 3.6721, 3.42, 0.1471)
p97_weight = growth_curve(4.3008, 4.5339, 3.0924, 0.2567)
z_scores = [-1.881, -1.282, -0.674, 0.0, 0.674, 1.282, 1.881]
spread = np.where(np.array(z_scores)[:, None] < 0, median_weight - p3_weight, p97_weight - median_weight)
percentile_weights = median_weight + np.array(z_scores)[:, None] / 1.881 * spread

# Patient: large-for-gestational-age (LGA) boy, 4.2 kg at birth (P95, above P90) falling steadily
# to P50 at 36 months; weighed at 12 well-child visits
visit_months = [0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36]
visit_z = 1.645 * (1 - np.array(visit_months) / 36)
visit_weights = np.round(median_weight[visit_months] + visit_z / 1.881 * (p97_weight - median_weight)[visit_months], 1)

df = pd.DataFrame({AGE: months})
for label, weights in zip(PERCENTILES, percentile_weights, strict=True):
    df[label] = np.round(weights, 2)
df[PATIENT_AGE] = np.where(np.isin(months, visit_months), months, np.nan)
df[PATIENT_WEIGHT] = np.nan
df.loc[visit_months, PATIENT_WEIGHT] = visit_weights

# Plot: reads only df and the constants above
age = df[AGE].to_numpy()
visits = df.dropna(subset=[PATIENT_AGE, PATIENT_WEIGHT])
mid = len(PERCENTILES) // 2
age_end = np.nanmax(age)
TICK_STEP = 3 * int(np.ceil((age_end - np.nanmin(age)) / 36))  # months between labelled ticks, wider on longer axes
top = float(np.nanmax(df[PERCENTILES].to_numpy()))

# --- Canvas: landscape 3200×1800 px — prompts/library/matplotlib.md "Canvas" ---
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_xlim(np.nanmin(age) - 0.5, age_end)
ax.set_ylim(0, top + 2.5)

# --- Developmental phase shading (axvspan — distinctive matplotlib feature) ---
ax.axvspan(np.nanmin(age), INFANCY_END, color=INK, alpha=0.04, linewidth=0, zorder=0)
ax.text(
    (np.nanmin(age) + INFANCY_END) / 2,
    0.025,
    "Infancy",
    transform=ax.get_xaxis_transform(),
    fontsize=7,
    color=INK_MUTED,
    ha="center",
    va="bottom",
    style="italic",
)

# --- Percentile bands: Imprint #4467A3, graduated alpha by distance from the median (boys-blue semantic exception) ---
for i in range(len(PERCENTILES) - 1):
    alpha = BAND_ALPHA + BAND_STEP * (abs(i + 0.5 - mid) - 0.5)
    ax.fill_between(age, df[PERCENTILES[i]], df[PERCENTILES[i + 1]], color=BLUE, alpha=alpha, linewidth=0)

# --- Percentile curves: the median is thickest, the outer curves thin and dashed ---
for i, label in enumerate(PERCENTILES):
    dist = abs(i - mid)
    ax.plot(
        age,
        df[label],
        linewidth=[2.5, 1.0, 0.7, 0.7][min(dist, 3)],
        linestyle="-" if dist < 2 else "--",
        color=BLUE,
        alpha=[1.0, 0.80, 0.65, 0.55][min(dist, 3)],
    )

# --- Percentile labels on right margin with collision avoidance ---
# Prevents compression when adjacent percentile curves are close at the chart edge.
min_sep = 0.045 * ax.get_ylim()[1]  # kg between adjacent labels (≈ label height at fontsize=8)
label_y = {}
prev = None
for label in sorted(PERCENTILES, key=lambda lbl: df[lbl].iloc[-1]):
    y = float(df[label].iloc[-1])
    if prev is not None and label_y[prev] + min_sep > y:
        y = label_y[prev] + min_sep
    label_y[label] = y
    prev = label

for i, label in enumerate(PERCENTILES):
    ax.annotate(
        label,
        xy=(age_end, label_y[label]),
        xytext=(6, 0),
        textcoords="offset points",
        fontsize=9 if i == mid else 8,
        fontweight="bold" if i == mid else "normal",
        color=INK_SOFT,
        va="center",
        ha="left",
        annotation_clip=False,
    )

# --- Patient trajectory: LGA normalization ---
ax.plot(
    visits[PATIENT_AGE],
    visits[PATIENT_WEIGHT],
    marker="o",
    markersize=5.5,
    linewidth=2.0,
    color=IMPRINT_PALETTE[0],  # Imprint green — first categorical series
    markerfacecolor=IMPRINT_PALETTE[0],
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.0,
    zorder=5,
    label="Patient (Boy, LGA)",
)

# --- Clinical annotations — both in INK_SOFT, avoiding red-green CVD pairing ---
first, last = visits.iloc[0], visits.iloc[-1]
ax.annotate(
    "High birth weight (LGA)",
    xy=(first[PATIENT_AGE], first[PATIENT_WEIGHT]),
    xytext=(14, 110),
    textcoords="offset points",
    fontsize=8,
    color=INK_SOFT,
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    arrowprops={"arrowstyle": "-|>", "color": INK_SOFT, "lw": 1.0, "connectionstyle": "arc3,rad=0.25"},
    va="bottom",
    ha="left",
    zorder=6,
)

ax.annotate(
    "Normalized to P50",
    xy=(last[PATIENT_AGE], last[PATIENT_WEIGHT]),
    xytext=(-85, -36),
    textcoords="offset points",
    fontsize=8,
    color=INK_SOFT,
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    arrowprops={"arrowstyle": "-|>", "color": INK_SOFT, "lw": 1.0, "connectionstyle": "arc3,rad=-0.25"},
    va="top",
    ha="left",
    zorder=6,
)

# --- Chrome ---
title = "line-growth-percentile · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.955)

ax.set_title("Weight-for-Age, Boys, 0–36 months • WHO-style reference (synthetic)", fontsize=8, color=INK_MUTED, pad=4)

ax.set_xlabel(AGE, fontsize=10, color=INK)
ax.set_ylabel(WEIGHT, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.set_xticks(np.arange(np.nanmin(age), age_end + 1, TICK_STEP))
ax.xaxis.set_minor_locator(ticker.MultipleLocator(TICK_STEP / 3))
ax.tick_params(axis="x", which="minor", length=2, width=0.4, colors=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["left"].set_linewidth(0.6)
ax.spines["bottom"].set_color(INK_SOFT)
ax.spines["bottom"].set_linewidth(0.6)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.set_axisbelow(True)

leg = ax.legend(fontsize=8, loc="upper left", framealpha=0.9)
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)

# Right margin reserves space for percentile labels; top for two title lines
fig.subplots_adjust(left=0.09, right=0.89, top=0.86, bottom=0.13)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
