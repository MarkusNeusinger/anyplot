"""anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os
import sys


# Prevent implementations/python/matplotlib.py from shadowing the installed
# matplotlib package when the script is run from its own directory.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p not in ("", _here)]

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.legend_handler import HandlerPatch
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch


# Theme tokens — Imprint palette + adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

# Apply seaborn theme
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
POSITIVE, NEGATIVE, DRUG_CHANGE, RELAPSE = "Last positive culture", "First negative culture", "Drug change", "Relapse"
EVENT_STYLES = {
    POSITIVE: {"marker": "D", "color": IMPRINT_PALETTE[4], "size": 42},
    NEGATIVE: {"marker": "*", "color": IMPRINT_PALETTE[2], "size": 85},
    DRUG_CHANGE: {"marker": "^", "color": IMPRINT_PALETTE[3], "size": 55},
    RELAPSE: {"marker": "X", "color": IMPRINT_PALETTE[6], "size": 60},
}

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on antibiotics (days from the first dose)"  # role: duration
ARM = "Treatment arm"  # role: group
ONGOING = "Still on treatment"  # role: extra
EVENT = "Event"  # role: event_type
EVENT_TIME = "Event time (days)"  # role: event_time

# Data: invented bloodstream infection study, 24 patients in two arms of 12.
# One row per patient event, in clinical order: last positive culture, first negative culture (2 or 3 days later),
# a drug change at least 2 days from both cultures (11 patients), a relapse 14 to 21 days after the bar end (3 patients).
rng = np.random.default_rng(7)
arm_names = ["One antibiotic", "Two antibiotics"]
n_total = 24
durations = rng.integers(5, 45, size=n_total)
durations[[3, 17]] = [5, 44]
ongoing = np.zeros(n_total, dtype=bool)
ongoing[rng.choice(n_total, 6, replace=False)] = True

pos_day = np.array([rng.integers(1, min(9, d - 3) + 1) for d in durations])
neg_day = pos_day + rng.choice([2, 3], size=n_total)
change_days = {
    i: [d for d in range(1, durations[i]) if abs(d - pos_day[i]) >= 2 and abs(d - neg_day[i]) >= 2]
    for i in range(n_total)
}
change_ids = rng.choice([i for i, days in change_days.items() if days], 11, replace=False)
relapse_ids = rng.choice([i for i in range(n_total) if not ongoing[i] and durations[i] >= 20], 3, replace=False)

records = []
for i in range(n_total):
    patient = {
        PATIENT: f"PT-{i + 1:03d}",
        DURATION: int(durations[i]),
        ARM: arm_names[i * len(arm_names) // n_total],
        ONGOING: bool(ongoing[i]),
    }
    events = [(POSITIVE, pos_day[i]), (NEGATIVE, neg_day[i])]
    if i in change_ids:
        events.append((DRUG_CHANGE, rng.choice(change_days[i])))
    if i in relapse_ids:
        events.append((RELAPSE, durations[i] + rng.integers(14, 22)))
    records.extend({**patient, EVENT: name, EVENT_TIME: int(day)} for name, day in events)
df = pd.DataFrame(records)

# Plot: reads only df and the constants above
patients = df.drop_duplicates(PATIENT).sort_values(DURATION, ascending=False, kind="stable", ignore_index=True)
n_patients = len(patients)
row_of = {pid: row for row, pid in enumerate(patients[PATIENT])}
# Longest bar at the top: the highest row index
y_rows = n_patients - 1 - np.arange(n_patients)
arms = list(df[ARM].unique())
arm_colors = dict(zip(arms, IMPRINT_PALETTE, strict=False))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Horizontal bars, one per patient, coloured by treatment arm; ongoing bars end in an arrow with a visible shaft
bar_height = 0.55
arrow_start = 0.5
arrow_end = 0.07 * patients[DURATION].max() + arrow_start
for y, dur, arm, still_on in zip(y_rows, patients[DURATION], patients[ARM], patients[ONGOING], strict=True):
    color = arm_colors[arm]
    ax.barh(y, dur, height=bar_height, color=color, alpha=0.82, left=0, edgecolor="none", zorder=2)
    if pd.notna(still_on) and still_on:
        ax.annotate(
            "",
            xy=(dur + arrow_end, y),
            xytext=(dur + arrow_start, y),
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "lw": 1.8,
                "mutation_scale": 11,
                "shrinkA": 0,
                "shrinkB": 0,
            },
            zorder=3,
        )

# Event markers: one scatterplot call, event type encoded by hue, style and size
events = df.dropna(subset=[EVENT])
# Known event types keep their style; any other event type in the table gets a fallback
event_styles = {}
for k, name in enumerate(events[EVENT].unique()):
    fallback = {"marker": "o", "color": IMPRINT_PALETTE[(k + 3) % len(IMPRINT_PALETTE)], "size": 75}
    event_styles[name] = EVENT_STYLES.get(name, fallback)
sns.scatterplot(
    x=events[EVENT_TIME],
    y=events[PATIENT].map(lambda pid: y_rows[row_of[pid]]),
    hue=events[EVENT],
    style=events[EVENT],
    size=events[EVENT],
    palette={name: st["color"] for name, st in event_styles.items()},
    markers={name: st["marker"] for name, st in event_styles.items()},
    sizes={name: st["size"] for name, st in event_styles.items()},
    ax=ax,
    zorder=5,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    legend=False,
)

# Axes styling
ax.set_yticks(y_rows)
ax.set_yticklabels(patients[PATIENT])
ax.set_xlabel(DURATION, fontsize=10, color=INK)
ax.set_ylabel("")
x_max = max(events[EVENT_TIME].max(), (patients[DURATION] + arrow_end).max())
ax.set_xlim(0, x_max * 1.04)
ax.set_ylim(-0.65, n_patients - 0.35)

ax.tick_params(axis="x", which="both", length=0, labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="y", which="both", length=0, labelsize=8, colors=INK_SOFT)

# Title
title = "swimmer-clinical-timeline · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=8)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Vertical grid only (x-axis), behind bars
ax.xaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK, zorder=0)
ax.set_axisbelow(True)

# Legend — treatment arms + event types + ongoing indicator
arm_handles = [mpatches.Patch(color=arm_colors[arm], alpha=0.82, label=arm) for arm in arms]
event_handles = [
    Line2D(
        [0],
        [0],
        marker=style["marker"],
        color="none",
        markerfacecolor=style["color"],
        markersize=7,
        markeredgewidth=0.5,
        markeredgecolor=PAGE_BG,
        label=name,
    )
    for name, style in event_styles.items()
]
ongoing_handle = FancyArrowPatch(
    (0, 0), (1, 0), arrowstyle="-|>", color=INK_SOFT, lw=1.8, mutation_scale=7, shrinkA=0, shrinkB=0, label=ONGOING
)


def arrow_key(legend, orig_handle, xdescent, ydescent, width, height, fontsize):
    return FancyArrowPatch(
        (-xdescent, -ydescent + height / 2),
        (-xdescent + width, -ydescent + height / 2),
        arrowstyle="-|>",
        color=INK_SOFT,
        lw=1.8,
        mutation_scale=7,
        shrinkA=0,
        shrinkB=0,
    )


legend = ax.legend(
    handles=arm_handles + event_handles + [ongoing_handle],
    fontsize=8,
    loc="lower right",
    ncol=2,
    handler_map={FancyArrowPatch: HandlerPatch(patch_func=arrow_key)},
    framealpha=0.92,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
legend.get_frame().set_linewidth(0.5)

# Layout — control padding without bbox_inches="tight"
fig.subplots_adjust(left=0.11, right=0.97, top=0.93, bottom=0.10)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close(fig)
