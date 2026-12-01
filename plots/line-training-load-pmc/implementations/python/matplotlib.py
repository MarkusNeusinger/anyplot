"""anyplot.ai
line-training-load-pmc: Training Load Performance Management Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Prevent this file from shadowing the installed matplotlib package
_here = os.path.dirname(os.path.abspath(__file__))
if sys.path and sys.path[0] == _here:
    sys.path.pop(0)

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic assignments for endurance-training domain convention
COLOR_CTL = "#4467A3"  # blue     → Fitness / Chronic Training Load
COLOR_ATL = "#C475FD"  # lavender → Fatigue / Acute Training Load
COLOR_TSB_POS = "#009E73"  # green    → positive form (fresh, rested)
COLOR_TSB_NEG = "#AE3030"  # matte red → negative form (fatigued, overloaded)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TSS = "Daily TSS"  # role: tss
CTL = "Fitness (CTL)"  # role: ctl
ATL = "Fatigue (ATL)"  # role: atl
TSB = "Form (TSB)"  # role: tsb
EVENT = "Event"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("training.csv")
# 180-day cycling training block (1 Jan – 29 Jun 2026)
np.random.seed(42)
n_days = 180
dates = pd.date_range("2026-01-01", periods=n_days, freq="D")

# Periodized TSS: 3 build weeks + 1 recovery, progressive loading per mesocycle
tss = np.zeros(n_days)
for i in range(n_days):
    week = i // 7
    cycle_week = week % 4  # 0,1,2 = build; 3 = recovery
    dow = i % 7  # 6 = Sunday rest day
    mesocycle = week // 4  # progressive overload tier (0–5)

    if dow == 6:
        daily = 0.0
    elif cycle_week == 3:
        daily = np.random.uniform(25, 55)
    else:
        overload = min(1.0 + mesocycle * 0.10, 1.5)
        daily = np.random.uniform(60, 130) * overload
    tss[i] = max(0.0, daily + np.random.normal(0, 6))

# Two 3-day stage races with high-TSS peaks
tss[40:43] = [145.0, 165.0, 95.0]
tss[118:121] = [135.0, 155.0, 85.0]

# Taper: last 21 days — progressive TSS reduction for race-day freshness
for i in range(n_days - 21, n_days):
    factor = (i - (n_days - 21)) / 21.0
    tss[i] = max(0.0, tss[i] * (1.0 - 0.65 * factor))

# EWMA: CTL (42-day), ATL (7-day); TSB = previous-day CTL − ATL
tss_from_zero = pd.Series(np.concatenate([[0.0], tss]))  # leading zero = zero baseline
ctl = tss_from_zero.ewm(alpha=1 / 42, adjust=False).mean().to_numpy()[1:]
atl = tss_from_zero.ewm(alpha=1 / 7, adjust=False).mean().to_numpy()[1:]
tsb = pd.Series(ctl - atl).shift(1, fill_value=0.0).to_numpy()

events = [None] * n_days
events[41], events[119], events[n_days - 21] = "Race 1", "Race 2", "Taper"

df = pd.DataFrame({DATE: dates, TSS: tss, CTL: ctl, ATL: atl, TSB: tsb, EVENT: events})

# Plot: reads only df and the constants above
fig, ax1 = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax1.set_facecolor(PAGE_BG)

# Secondary axis for TSB — rendered behind primary via z-order trick
ax2 = ax1.twinx()
ax2.set_facecolor(PAGE_BG)
ax2.set_zorder(ax1.get_zorder() - 1)
ax1.patch.set_visible(False)

# TSB filled areas on secondary axis
ax2.axhline(0, color=INK_SOFT, linewidth=0.8, alpha=0.5)
ax2.fill_between(df[DATE], df[TSB], 0, where=(df[TSB] >= 0), color=COLOR_TSB_POS, alpha=0.28, interpolate=True)
ax2.fill_between(df[DATE], df[TSB], 0, where=(df[TSB] < 0), color=COLOR_TSB_NEG, alpha=0.28, interpolate=True)

# Daily TSS bars on primary axis (subordinate layer — raw input); slightly stronger on the dark page
bar_alpha = 0.18 if THEME == "light" else 0.32
ax1.bar(df[DATE], df[TSS], width=0.85, color=INK_MUTED, alpha=bar_alpha, label=TSS, zorder=2)

# CTL and ATL smooth lines on primary axis
ax1.plot(df[DATE], df[CTL], color=COLOR_CTL, linewidth=2.5, label=CTL, zorder=4)
ax1.plot(df[DATE], df[ATL], color=COLOR_ATL, linewidth=2.0, linestyle="--", label=ATL, zorder=4)

# Event annotations — races and taper onset from the Event column (the last event is the taper)
marked = df.dropna(subset=[EVENT]).reset_index(drop=True)
if len(marked) > 0:
    taper_start_date = marked[DATE].iloc[-1]
    ax1.axvspan(taper_start_date, df[DATE].iloc[-1], alpha=0.07, color=COLOR_TSB_POS, zorder=1)

for k, (event_date, label) in enumerate(zip(marked[DATE], marked[EVENT], strict=True)):
    ax1.axvline(
        event_date, color=INK_MUTED, linewidth=0.7, linestyle="--" if k == len(marked) - 1 else ":", alpha=0.7, zorder=5
    )
    ax1.text(
        event_date,
        1.01,
        label,
        fontsize=8,
        color=INK_MUTED,
        ha="center",
        va="bottom",
        transform=ax1.get_xaxis_transform(),
    )

# Style — primary axis
title = "line-training-load-pmc · python · matplotlib · anyplot.ai"
n = len(title)
title_fs = max(8, round(12 * 67 / n)) if n > 67 else 12

ax1.set_title(title, fontsize=title_fs, fontweight="medium", color=INK, pad=20)
ax1.set_xlabel(DATE, fontsize=10, color=INK)
ax1.set_ylabel("Training Load (TSS / CTL / ATL)", fontsize=10, color=INK)
ax1.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax1.xaxis.set_major_locator(mdates.MonthLocator())
ax1.set_ylim(bottom=0)

ax1.spines["top"].set_visible(False)
for sp in ("left", "bottom"):
    ax1.spines[sp].set_color(INK_SOFT)
ax1.yaxis.grid(True, alpha=0.12, linewidth=0.7, color=INK, zorder=0)

# Style — secondary axis
ax2.set_ylabel("Form / TSB", fontsize=10, color=INK)
ax2.tick_params(axis="y", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
for sp in ("top", "left", "bottom"):
    ax2.spines[sp].set_visible(False)
ax2.spines["right"].set_color(INK_SOFT)

# Combined legend with patches for TSB fills
tsb_pos_patch = Patch(color=COLOR_TSB_POS, alpha=0.5, label="Form > 0 (fresh)")
tsb_neg_patch = Patch(color=COLOR_TSB_NEG, alpha=0.5, label="Form < 0 (fatigued)")
handles, labels = ax1.get_legend_handles_labels()
leg = ax1.legend(
    handles + [tsb_pos_patch, tsb_neg_patch],
    labels + ["Form > 0 (fresh)", "Form < 0 (fatigued)"],
    fontsize=8,
    loc="upper left",
    ncol=2,
    framealpha=0.9,
    borderpad=0.7,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Layout — space for twin y-axis labels on both sides
fig.subplots_adjust(left=0.09, right=0.91, top=0.87, bottom=0.13)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
