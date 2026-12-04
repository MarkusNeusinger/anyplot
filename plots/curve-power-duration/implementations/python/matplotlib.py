"""anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd


# Theme tokens — Imprint palette chrome mapping
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: empirical curve takes position 1, the CP model position 3 (blue = theoretical fit)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MODEL_FROM = 60  # s — the hyperbolic CP model only holds from about one minute
REFERENCE_DURATIONS = {"5 s\nsprint": 5, "1 min": 60, "5 min": 300, "20 min\n(FTP)": 1200}
DURATION_TICKS = {
    1: "1s",
    5: "5s",
    30: "30s",
    60: "1min",
    300: "5min",
    1200: "20min",
    3600: "1h",
    10800: "3h",
    18000: "5h",
}

# Columns: set these to your table's column names
DURATION = "Effort Duration"  # role: duration_s
POWER = "Power Output (W)"  # role: power_w
MODEL = "CP model power (W)"  # role: model_power_w

# Data: replace this block with your own table, for example df = pd.read_csv("power_duration.csv")
# Synthetic well-trained cyclist: CP = 280 W, W' = 20 kJ, 1-s peak near 1100 W
rng = np.random.default_rng(42)
durations = np.logspace(0, np.log10(18000), 60)
cp_true, w_prime, p_peak = 280, 20000, 1100
model_power = cp_true + w_prime / durations
neuromuscular_ceiling = p_peak * durations**-0.12  # sprint power fades over the first seconds
soft_min = (model_power**-10 + neuromuscular_ceiling**-10) ** -0.1
df = pd.DataFrame(
    {DURATION: durations, POWER: np.minimum.accumulate(soft_min + rng.normal(3, 9, len(durations))), MODEL: model_power}
)

# Plot: reads only df and the constants above
# Fit P = CP + W'/t to the model column; its intercept is the CP asymptote
valid = df[[DURATION, MODEL]].dropna()
cp = np.polyfit(1 / valid[DURATION], valid[MODEL], 1)[1]
fitted = df[df[DURATION] >= MODEL_FROM]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Primary series — empirical MMP (solid)
ax.plot(df[DURATION], df[POWER], color=IMPRINT_PALETTE[0], linewidth=2.8, label="Mean-Maximal Power", zorder=3)

# CP model (dashed, thinner and above the empirical curve so its dashes show where the two coincide)
ax.plot(
    fitted[DURATION],
    fitted[MODEL],
    color=IMPRINT_PALETTE[2],
    linewidth=1.6,
    linestyle="--",
    label="CP Model (P = CP + W′/t)",
    zorder=4,
)

# CP horizontal asymptote — annotated directly, not in legend
ax.axhline(y=cp, color=INK_MUTED, linewidth=1.3, linestyle=":", alpha=0.8, zorder=1)
ax.annotate(
    f"CP = {cp:.0f} W",
    xy=(df[DURATION].max() * 0.9, cp),
    xytext=(0, 4),
    textcoords="offset points",
    color=INK_MUTED,
    fontsize=8,
    ha="right",
    va="bottom",
)

# Reference duration vertical markers, labels in a band at the top (x in data, y in axes fraction)
for label, dur in REFERENCE_DURATIONS.items():
    ax.axvline(x=dur, color=INK_SOFT, linewidth=0.8, linestyle=":", alpha=0.35, zorder=1)
    ax.text(
        dur,
        0.985,
        label,
        transform=ax.get_xaxis_transform(),
        color=INK_SOFT,
        fontsize=8,
        ha="center",
        va="top",
        linespacing=1.25,
    )

# X-axis — log scale with human-readable tick labels
ax.set_xscale("log")
ax.set_xticks(list(DURATION_TICKS), list(DURATION_TICKS.values()))
ax.xaxis.set_minor_locator(ticker.NullLocator())
ax.set_xlim(df[DURATION].min() * 0.9, df[DURATION].max() * 1.12)
ax.set_ylim(min(df[POWER].min(), cp) * 0.55, df[POWER].max() * 1.17)

# Style
title = "curve-power-duration · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(DURATION, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(POWER, fontsize=10, color=INK, labelpad=6)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)

# Legend — lower left has ample space
leg = ax.legend(fontsize=8, loc="lower left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.13)

# Save (no bbox_inches — figsize × dpi gives exactly 3200×1800)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
