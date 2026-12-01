"""anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import sys


sys.path = sys.path[1:]  # prevent this file from shadowing the seaborn library

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens — see prompts/default-style-guide.md "Theme-adaptive Chrome"
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # actual burndown line — always first series
DANGER = IMPRINT_PALETTE[4]  # scope-change marker — semantic: risk / alert
BEHIND = IMPRINT_PALETTE[3]  # shading where actual work is above the ideal line (behind schedule)

# Seaborn theme — Imprint chrome tokens applied globally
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

# Constants
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  # the sprint starts on a Monday
WEEKEND = ("Sat", "Sun")  # non-working days, shaded

# Columns: set these to your table's column names
DAY = "Sprint Day"  # role: day
REMAINING = "Remaining Story Points"  # role: remaining
IDEAL = "Ideal burndown"  # role: ideal
SCOPE_CHANGE = "Scope change"  # role: scope_change

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv")
# 10-working-day sprint over 14 calendar days (Mon-Mon), 40 SP committed, remaining recorded at end of day
remaining = [40, 37, 34, 32, 36, 36, 36, 31, 25, 18, 10, 3, 3, 3, 0]
scope_added = [0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]  # day 4: +8 SP added (burned 4, net +4)
day = np.arange(len(remaining))
df = pd.DataFrame(
    {
        DAY: day,
        REMAINING: remaining,
        # Ideal: straight line from the original scope on day 0 to zero on the last day
        IDEAL: remaining[0] * (1.0 - day / day.max()),
        SCOPE_CHANGE: scope_added,
    }
)

# Plot: reads only df and the constants above
weekday = [WEEKDAYS[i % len(WEEKDAYS)] for i in range(len(df))]
top = max(df[REMAINING].max(), df[IDEAL].max())

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Weekend shading bands (a band starts on each Saturday and covers the weekend)
for d, name in zip(df[DAY], weekday, strict=True):
    if name == WEEKEND[0]:
        ax.axvspan(d - 0.5, d + len(WEEKEND) - 0.5, color=INK_SOFT, alpha=0.07, zorder=0, linewidth=0)

# Ideal burndown — dashed muted reference line via seaborn lineplot
sns.lineplot(
    data=df, x=DAY, y=IDEAL, ax=ax, color=INK_MUTED, linewidth=2.0, linestyle="--", label=IDEAL, alpha=0.9, zorder=2
)

# Actual remaining — step series via seaborn lineplot with drawstyle (brand green, always first series)
sns.lineplot(
    data=df,
    x=DAY,
    y=REMAINING,
    ax=ax,
    color=BRAND,
    linewidth=2.8,
    drawstyle="steps-post",
    label="Actual remaining",
    zorder=4,
)

# Ahead / behind shading between the step line and the ideal line, on a fine grid so the sign changes land exactly
x_fine = np.linspace(df[DAY].min(), df[DAY].max(), 1500)
actual_fine = df[REMAINING].to_numpy()[np.searchsorted(df[DAY].to_numpy(), x_fine, side="right") - 1]
ideal_fine = np.interp(x_fine, df[DAY], df[IDEAL])
ax.fill_between(
    x_fine,
    actual_fine,
    ideal_fine,
    where=actual_fine <= ideal_fine,
    interpolate=True,
    color=BRAND,
    alpha=0.3,
    linewidth=0,
    zorder=1,
    label="Ahead of schedule",
)
ax.fill_between(
    x_fine,
    actual_fine,
    ideal_fine,
    where=actual_fine >= ideal_fine,
    interpolate=True,
    color=BEHIND,
    alpha=0.35,
    linewidth=0,
    zorder=1,
    label="Behind schedule",
)

# Scope-change markers — vertical dotted line on each day the total scope shifts (semantic danger red)
for d, added in zip(df[DAY], df[SCOPE_CHANGE], strict=True):
    if added != 0:
        ax.axvline(x=d, color=DANGER, linewidth=1.5, linestyle=":", alpha=0.9, zorder=3)
        ax.text(
            d + 0.22,
            top * 1.04,
            f"{added:+g} SP\nscope change",
            fontsize=9,
            color=DANGER,
            va="top",
            ha="left",
            fontweight="medium",
            linespacing=1.4,
        )

# Style
title = "burndown-sprint · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(DAY, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(REMAINING, fontsize=10, color=INK, labelpad=6)
ax.tick_params(axis="both", colors=INK_SOFT, labelsize=9)

# X-axis ticks — one per calendar day with abbreviated day name
ax.set_xticks(df[DAY])
ax.set_xticklabels(weekday)
ax.set_xlim(df[DAY].min() - 0.5, df[DAY].max() + 0.5)
ax.set_ylim(-0.05 * top, 1.3 * top)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Subtle y-axis grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)
ax.set_axisbelow(True)

# Legend
legend = ax.legend(fontsize=9, loc="upper right", framealpha=0.9, edgecolor=INK_SOFT, borderpad=0.8)
legend.get_frame().set_facecolor(ELEVATED_BG)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.91, bottom=0.12)

# Save — no bbox_inches='tight' (seaborn canvas rule: figsize × dpi must be exact)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
