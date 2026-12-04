""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os

import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens — Imprint palette chrome mapping
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — 8 hues, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # semantic anchor: warning / caution

# Constants
# event type -> (marker, color, legend label, marker area)
EVENT_STYLES = {
    "partial_response": ("^", IMPRINT_PALETTE[3], "Partial Response", 120),
    "complete_response": ("*", IMPRINT_PALETTE[2], "Complete Response", 220),
    "progressive_disease": ("D", IMPRINT_PALETTE[4], "Progressive Disease", 110),
    "adverse_event": ("X", ANYPLOT_AMBER, "Adverse Event", 100),
}

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on Study (weeks)"  # role: duration
EVENT_TYPE = "Event type"  # role: event_type
EVENT_TIME = "Event time (weeks)"  # role: event_time
ARM = "Treatment arm"  # role: group
ONGOING = "Ongoing at cutoff"  # role: extra

# Data: replace this block with your own table, one row per event, a patient without events has one row with empty event columns
np.random.seed(42)
n_patients = 25
durations = np.round(np.concatenate([np.random.uniform(4, 48, 13), np.random.uniform(6, 44, 12)]), 1)
ongoing = np.zeros(n_patients, dtype=bool)
ongoing[[0, 3, 7, 14, 18, 22]] = True

events = []
for i in range(n_patients):
    patient_events = []
    dur = durations[i]
    if dur > 8:
        pr_time = np.random.uniform(4, min(dur * 0.5, 12))
        patient_events.append(("partial_response", round(pr_time, 1)))
        if dur > 20 and np.random.random() > 0.5:
            cr_time = np.random.uniform(pr_time + 4, min(dur * 0.8, dur - 2))
            patient_events.append(("complete_response", round(cr_time, 1)))
    if not ongoing[i] and dur > 12 and np.random.random() > 0.4:
        pd_time = np.random.uniform(dur * 0.6, dur - 1)
        patient_events.append(("progressive_disease", round(pd_time, 1)))
    if dur > 10 and np.random.random() > 0.75:
        ae_time = np.random.uniform(2, min(dur * 0.7, dur - 1))
        patient_events.append(("adverse_event", round(ae_time, 1)))
    events.append(patient_events)

ids = [f"PT-{i + 1:03d}" for i in range(n_patients)]
arms = ["Arm A"] * 13 + ["Arm B"] * 12
df = pd.DataFrame(
    [
        {
            PATIENT: ids[i],
            ARM: arms[i],
            DURATION: durations[i],
            ONGOING: bool(ongoing[i]),
            EVENT_TYPE: event[0] if event else None,
            EVENT_TIME: event[1] if event else np.nan,
        }
        for i in range(n_patients)
        for event in (events[i] or [None])
    ]
)

# Plot: reads only df and the constants above
patients = df.drop_duplicates(PATIENT).sort_values(DURATION, kind="quicksort").reset_index(drop=True)
n_rows = len(patients)
# Known event types keep their style; any other type falls back to a plain marker in the next palette color
event_types = sorted(
    df[EVENT_TYPE].dropna().unique(), key=lambda t: list(EVENT_STYLES).index(t) if t in EVENT_STYLES else 99
)
event_styles = {t: EVENT_STYLES.get(t, ("o", IMPRINT_PALETTE[(5 + i) % 8], t, 110)) for i, t in enumerate(event_types)}
arm_colors = {arm: IMPRINT_PALETTE[i] for i, arm in enumerate(patients[ARM].unique())}

# Plot — landscape 3200×1800 px (figsize=(8,4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for i, row in patients.iterrows():
    color = arm_colors[row[ARM]]
    duration = row[DURATION]
    rect = mpatches.FancyBboxPatch(
        (0, i - 0.3),
        duration,
        0.6,
        boxstyle=mpatches.BoxStyle.Round(pad=0, rounding_size=0.1),
        facecolor=color,
        alpha=0.82,
        edgecolor=PAGE_BG,
        linewidth=0.4,
    )
    ax.add_patch(rect)

    if pd.notna(row[ONGOING]) and bool(row[ONGOING]):
        ax.annotate(
            "",
            xy=(duration + 1.2, i),
            xytext=(duration, i),
            arrowprops={"arrowstyle": "-|>", "color": color, "lw": 2.0, "mutation_scale": 12},
        )

    rows = df[df[PATIENT] == row[PATIENT]].dropna(subset=[EVENT_TYPE])
    for event_type, event_time in zip(rows[EVENT_TYPE], rows[EVENT_TIME], strict=True):
        marker, mcolor, _, msize = event_styles[event_type]
        ax.scatter(
            event_time,
            i,
            marker=marker,
            color=mcolor,
            s=msize,
            zorder=5,
            edgecolors=PAGE_BG,
            linewidth=0.7,
            path_effects=[pe.withStroke(linewidth=1.8, foreground=PAGE_BG)],
        )

# Data cutoff line
max_dur = patients[DURATION].max()
ax.axvline(x=max_dur + 0.5, color=INK_MUTED, linestyle="--", linewidth=0.8, alpha=0.5)
ax.text(
    max_dur + 0.3,
    n_rows - 3.2,
    "Data cutoff",
    fontsize=8,
    color=INK_MUTED,
    ha="right",
    va="top",
    fontstyle="italic",
    rotation=90,
)

# Style
title = "swimmer-clinical-timeline · python · matplotlib · anyplot.ai"
n_chars = len(title)
title_fontsize = max(8, round(12 * 67 / n_chars)) if n_chars > 67 else 12

ax.set_yticks(range(n_rows))
ax.set_yticklabels(patients[PATIENT], fontsize=8, fontfamily="monospace")
ax.set_xlabel(DURATION, fontsize=10, color=INK)
ax.set_ylabel(PATIENT, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=8)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
    ax.spines[s].set_linewidth(0.5)
ax.xaxis.grid(True, alpha=0.12, linewidth=0.6, color=INK)
ax.set_xlim(0, None)
ax.set_ylim(-0.8, n_rows - 0.2)

# Legend
legend_handles = [mpatches.Patch(color=color, alpha=0.85, label=arm) for arm, color in arm_colors.items()]
for marker, mcolor, label, msize in event_styles.values():
    legend_handles.append(
        plt.Line2D(
            [0],
            [0],
            marker=marker,
            color="w",
            markerfacecolor=mcolor,
            markersize=msize**0.5 * 0.8,  # legend glyph sized like the plotted mark
            label=label,
            markeredgecolor=PAGE_BG,
            markeredgewidth=0.5,
            linestyle="None",
        )
    )
legend_handles.append(
    plt.Line2D(
        [0], [0], marker=">", color="w", markerfacecolor=INK_MUTED, markersize=6, label="Ongoing", linestyle="None"
    )
)

leg = ax.legend(handles=legend_handles, fontsize=8, loc="lower right", framealpha=0.9, borderpad=0.8)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.6)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.13, right=0.97, top=0.93, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
