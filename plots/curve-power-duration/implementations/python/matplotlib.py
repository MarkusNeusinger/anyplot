"""anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Created: 2026-06-13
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

# Imprint palette: position 1 is the empirical curve, position 3 the CP model (semantic: blue = theoretical fit)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MODEL_START_S = 60  # the CP model holds from one minute on
REFERENCE_DURATIONS = {"5 s\nsprint": 5, "1 min": 60, "5 min": 300, "20 min\n(FTP)": 1200}
TICKS = {1: "1s", 5: "5s", 30: "30s", 60: "1min", 300: "5min", 1200: "20min", 3600: "1h", 10800: "3h", 18000: "5h"}

# Columns: set these to your table's column names
DURATION = "Effort Duration"  # role: duration_s
POWER = "Power Output (W)"  # role: power_w
MODEL_POWER = "CP Model  (P = CP + W′/t)"  # role: model_power_w

# Data: replace this block with your own table, for example df = pd.read_csv("power_duration.csv")
# Synthetic well-trained cyclist: CP = 280 W, W' = 20 kJ, 1-s peak 1100 W
np.random.seed(42)
cp_true, w_prime_true, p_max = 280, 20000, 1100
durations = np.logspace(0, np.log10(18000), 60)  # 1 s → 5 h, log-spaced
# Empirical mean-maximal power: bounded by the neuromuscular ceiling, monotonically non-increasing
raw = np.minimum(p_max, cp_true + w_prime_true / durations) + np.random.normal(3, 9, 60)
df = pd.DataFrame(
    {DURATION: durations, POWER: np.minimum.accumulate(raw), MODEL_POWER: cp_true + w_prime_true / durations}
)

# Plot: reads only df and the constants above
# Recover CP and W' from the model column (P = CP + W'/t is linear in 1/t), then draw it as a smooth line
valid = df[[DURATION, MODEL_POWER]].dropna()
w_prime, cp = np.polyfit(1 / valid[DURATION], valid[MODEL_POWER], 1)
t_max = df[DURATION].max()
dur_model = np.logspace(np.log10(MODEL_START_S), np.log10(t_max), 400)
model_line = cp + w_prime / dur_model

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Primary series — empirical MMP (solid)
ax.plot(df[DURATION], df[POWER], color=IMPRINT_PALETTE[0], linewidth=2.8, label="Mean-Maximal Power", zorder=3)

# CP model fit (dashed)
ax.plot(dur_model, model_line, color=IMPRINT_PALETTE[2], linewidth=2.5, linestyle="--", label=MODEL_POWER, zorder=2)

# CP horizontal asymptote — annotated directly, not in legend
ax.axhline(y=cp, color=INK_MUTED, linewidth=1.3, linestyle=":", alpha=0.8, zorder=1)
ax.text(t_max * 0.94, cp + 12, f"CP = {cp:.0f} W", color=INK_MUTED, fontsize=8, ha="right", va="bottom")

# Reference duration vertical markers; labels sit in axes fractions along the top
ax.set_xscale("log")
for label, dur in REFERENCE_DURATIONS.items():
    ax.axvline(x=dur, color=INK_SOFT, linewidth=0.8, linestyle=":", alpha=0.35, zorder=1)
    ax.text(
        dur,
        0.9375,
        label,
        color=INK_SOFT,
        fontsize=9,
        ha="center",
        va="top",
        linespacing=1.25,
        transform=ax.get_xaxis_transform(),
    )

# X-axis — human-readable tick labels
ax.set_xticks(list(TICKS), list(TICKS.values()))
ax.xaxis.set_minor_locator(ticker.NullLocator())
ax.set_xlim(df[DURATION].min() * 0.9, t_max * 1.11)
ax.set_ylim(df[POWER].min() * 0.55, df[POWER].max() * 1.14)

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

# Legend — lower left has ample space (curve is high there)
leg = ax.legend(fontsize=8, loc="lower left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.13)

# Save (no bbox_inches — figsize 8×4.5 at dpi 400 gives exactly 3200×1800)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
