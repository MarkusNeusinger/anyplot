""" anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-01
"""

import sys


# Prevent this file from shadowing the installed matplotlib package when run
# from its own directory (sys.path[0] would otherwise resolve to this file).
sys.path.pop(0)

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ACTUAL_COLOR = IMPRINT_PALETTE[0]  # position 1: the actual remaining work
IDEAL_COLOR = IMPRINT_PALETTE[1]  # position 2: the ideal guideline
RED = IMPRINT_PALETTE[4]  # matte red: scope change and behind-schedule reading

# Columns: set these to your table's column names
DAY = "Sprint day"  # role: day
REMAINING = "Actual remaining"  # role: remaining
IDEAL = "Ideal burndown"  # role: ideal
SCOPE_CHANGE = "Scope change (story points)"  # role: scope_change

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv", parse_dates=[DAY])
# 10-working-day sprint, Mon Jan 6 to Fri Jan 17 2025; 40 points committed, +10 added on Thu Jan 9
days = pd.bdate_range("2025-01-06", "2025-01-17")
df = pd.DataFrame(
    {
        DAY: days,
        REMAINING: [40, 38, 34, 44, 40, 36, 28, 20, 12, 4],
        IDEAL: 40 * (days[-1] - days) / (days[-1] - days[0]),
        SCOPE_CHANGE: [0, 0, 0, 10, 0, 0, 0, 0, 0, 0],
    }
)

# Plot: reads only df and the constants above
first, last = df[DAY].iloc[0], df[DAY].iloc[-1]
day_one = pd.Timedelta(days=1)
half_day = pd.Timedelta(hours=12)
gap = df[REMAINING] - df[IDEAL]
worst = gap.idxmax()
slope = (df[IDEAL].iloc[-1] - df[IDEAL].iloc[0]) / (df[DAY].iloc[-1] - df[DAY].iloc[0]).days
top = max(df[REMAINING].max(), df[IDEAL].max())
low = min(df[REMAINING].min(), df[IDEAL].min())
span = top - low
fill_alpha = 0.10 if THEME == "light" else 0.24

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Weekend bands: every stretch of calendar days that has no row between two sprint days
for before, after in zip(df[DAY][:-1], df[DAY][1:], strict=True):
    if after - before > day_one:
        ax.axvspan(before + day_one, after, color=INK, alpha=0.06, zorder=0)
        ax.text(
            before + (after - before) / 2,
            0.03,
            "wknd",
            transform=ax.get_xaxis_transform(),
            fontsize=8,
            ha="center",
            va="bottom",
            color=INK_MUTED,
            rotation=90,
        )

# Behind-schedule fill: region where actual remaining exceeds the ideal target
# Drawn on a fine time grid so the step series and the straight ideal line bound the region exactly
grid = pd.date_range(first, last, periods=1200)
actual_grid = df[REMAINING].to_numpy()[np.searchsorted(df[DAY], grid, side="right") - 1]
ideal_grid = np.interp(grid.astype("int64"), df[DAY].astype("int64"), df[IDEAL])
ax.fill_between(grid, actual_grid, ideal_grid, where=actual_grid > ideal_grid, color=RED, alpha=fill_alpha, zorder=1)

# Ideal burndown: straight reference from committed scope to zero
ax.plot(df[DAY], df[IDEAL], color=IDEAL_COLOR, linewidth=2.0, linestyle="--", label=IDEAL, zorder=2)

# Actual remaining: step series (work completes in discrete daily chunks)
ax.step(df[DAY], df[REMAINING], where="post", color=ACTUAL_COLOR, linewidth=2.8, label=REMAINING, zorder=3)
ax.scatter(
    df[DAY].iloc[-1], df[REMAINING].iloc[-1], color=ACTUAL_COLOR, s=80, zorder=4, edgecolors=PAGE_BG, linewidth=1.0
)

# Scope changes: vertical dotted line and a label at the jump, one per day the scope shifts
for _, row in df[df[SCOPE_CHANGE] != 0].iterrows():
    ax.axvline(row[DAY], color=RED, linewidth=1.2, linestyle=":", alpha=0.85, zorder=4)
    ax.annotate(
        f"{row[SCOPE_CHANGE]:+g} pts scope",
        xy=(row[DAY], row[REMAINING]),
        xytext=(6, 8),
        textcoords="offset points",
        fontsize=8,
        color=INK,
        ha="left",
        va="bottom",
        bbox={"facecolor": ELEVATED_BG, "edgecolor": RED, "alpha": 0.9, "linewidth": 0.7, "boxstyle": "round,pad=0.3"},
        zorder=5,
    )

# Behind-schedule label at the day of the widest gap, midway between step and ideal
ax.text(
    df[DAY][worst] + half_day,
    (df[REMAINING][worst] + df[IDEAL][worst] - slope * 0.5) / 2,
    "behind schedule",
    fontsize=8,
    color=INK,
    ha="center",
    va="center",
    rotation=90,
    zorder=5,
)

# Style
title = "burndown-sprint · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(f"{DAY}  ·  {first:%b} {first.day} – {last.day} {last:%Y}", fontsize=10, color=INK)
ax.set_ylabel("Remaining story points", fontsize=10, color=INK)
ax.set_xlim(first - half_day, last + half_day)
ax.set_ylim(low - 0.03 * span, top + 0.3 * span)

ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=[0, 2, 4]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.yaxis.grid(True, alpha=0.12, linewidth=0.7, color=INK)
ax.set_axisbelow(True)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)

leg = ax.legend(fontsize=8, loc="upper right")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.10, right=0.97, top=0.92, bottom=0.12)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
