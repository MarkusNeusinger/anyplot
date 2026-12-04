""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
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
from matplotlib.lines import Line2D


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
EVENT_STYLES = {
    "Partial Response": {"marker": "^", "color": IMPRINT_PALETTE[3], "size": 90},
    "Complete Response": {"marker": "*", "color": IMPRINT_PALETTE[2], "size": 150},
    "Progression": {"marker": "D", "color": IMPRINT_PALETTE[4], "size": 75},
    "Adverse Event": {"marker": "X", "color": ANYPLOT_AMBER, "size": 75},
}

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on Study (months)"  # role: duration
ARM = "Treatment arm"  # role: group
ONGOING = "Still on treatment"  # role: extra
EVENT = "Event"  # role: event_type
EVENT_TIME = "Event time (months)"  # role: event_time

# Data: Phase II oncology trial, 25 patients across two treatment arms.
# One row per patient event; a patient without events keeps one row with empty event columns.
np.random.seed(42)
n_patients = 25
arms = ["Arm A (Standard)"] * 13 + ["Arm B (Experimental)"] * 12
durations = np.concatenate([np.random.uniform(4, 22, 13), np.random.uniform(3, 18, 12)])
ongoing_mask = np.random.random(n_patients) < 0.28
event_probs = {"Partial Response": 0.50, "Complete Response": 0.30, "Progression": 0.35, "Adverse Event": 0.25}

records = []
for i in np.argsort(durations)[::-1]:
    patient = {PATIENT: f"PT-{i + 1:03d}", DURATION: durations[i], ARM: arms[i], ONGOING: bool(ongoing_mask[i])}
    rows = []
    for etype, prob in event_probs.items():
        if np.random.random() < prob:
            rows.append({**patient, EVENT: etype, EVENT_TIME: np.random.uniform(1.0, durations[i] * 0.85)})
    records.extend(rows or [{**patient, EVENT: np.nan, EVENT_TIME: np.nan}])
df = pd.DataFrame(records).sort_values(PATIENT, kind="stable", ignore_index=True)

# Plot: reads only df and the constants above
patients = df.drop_duplicates(PATIENT).sort_values(DURATION, ascending=False, ignore_index=True)
n_patients = len(patients)
row_of = {pid: row for row, pid in enumerate(patients[PATIENT])}
# Longest bar at the top: the highest row index
y_rows = n_patients - 1 - np.arange(n_patients)
arms = list(df[ARM].unique())
arm_colors = dict(zip(arms, IMPRINT_PALETTE, strict=False))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Horizontal bars, one per patient, coloured by treatment arm
bar_height = 0.55
for y, dur, arm, ongoing in zip(y_rows, patients[DURATION], patients[ARM], patients[ONGOING], strict=True):
    color = arm_colors[arm]
    ax.barh(y, dur, height=bar_height, color=color, alpha=0.82, left=0, edgecolor="none", zorder=2)
    if pd.notna(ongoing) and ongoing:
        ax.annotate(
            "",
            xy=(dur + 0.95, y),
            xytext=(dur + 0.08, y),
            arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.6, "mutation_scale": 11},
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
    linewidth=0.5,
    legend=False,
)

# Axes styling
ax.set_yticks(y_rows)
ax.set_yticklabels(patients[PATIENT])
ax.set_xlabel(DURATION, fontsize=10, color=INK)
ax.set_ylabel("")
ax.set_xlim(0, patients[DURATION].max() + 2.8)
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

# Storytelling annotation — median duration comparison between arms
medians = patients.groupby(ARM, sort=False)[DURATION].median()
median_text = "  |  ".join(f"{arm.split(' (')[0]}: {med:.1f} mo" for arm, med in medians.items())
ax.text(
    0.98,
    0.60,
    f"Median duration — {median_text}",
    transform=ax.transAxes,
    fontsize=8,
    color=INK_MUTED,
    ha="right",
    va="top",
    style="italic",
)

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
ongoing_handle = Line2D(
    [0],
    [0],
    color=INK_SOFT,
    marker=">",
    markerfacecolor=INK_SOFT,
    markersize=5,
    linewidth=1.3,
    label="Still on Treatment",
)

legend = ax.legend(
    handles=arm_handles + event_handles + [ongoing_handle],
    fontsize=8,
    loc="lower right",
    ncol=2,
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
