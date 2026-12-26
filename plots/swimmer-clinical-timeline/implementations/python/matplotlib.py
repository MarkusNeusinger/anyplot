"""anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-26
"""

import os

import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.legend_handler import HandlerPatch


# Theme tokens — Imprint palette chrome mapping
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — 8 hues, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# event type -> (marker, color, legend label, marker area); none shares a color with a subtype bar (palette 1-3)
EVENT_STYLES = {
    "partial_response": ("^", IMPRINT_PALETTE[3], "Partial response", 120),
    "complete_response": ("*", IMPRINT_PALETTE[5], "Complete response", 220),
    "relapse": ("D", IMPRINT_PALETTE[4], "Relapse", 110),
    "death": ("X", INK, "Death", 110),
}
ARROW_STYLE = {"arrowstyle": "-|>", "lw": 2.0, "mutation_scale": 12, "shrinkA": 0, "shrinkB": 0}

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on study after the cell infusion (months)"  # role: duration
EVENT_TYPE = "Event type"  # role: event_type
EVENT_TIME = "Event time (months)"  # role: event_time
SUBTYPE = "Lymphoma subtype"  # role: group
ONGOING = "Ongoing at cutoff"  # role: extra

# Data: replace this block with your own table, one row per event, a patient without events has one row with empty event columns
# Invented cell therapy study: (subtype, months on study, ongoing at own cutoff, [(event type, month)])
LBC, MCL, FL = "Large B-cell", "Mantle cell", "Follicular"
cohort = [
    (LBC, 22.0, True, [("complete_response", 1)]),
    (MCL, 30.0, False, [("partial_response", 1), ("complete_response", 3), ("relapse", 21), ("death", 30)]),
    (FL, 28.0, True, [("partial_response", 1), ("complete_response", 6)]),
    (LBC, 17.0, False, [("complete_response", 1), ("relapse", 9), ("death", 17)]),
    (MCL, 24.0, True, [("partial_response", 1), ("complete_response", 3)]),
    (FL, 26.0, True, [("complete_response", 3)]),
    (MCL, 4.0, False, [("death", 4)]),
    (LBC, 31.0, True, [("partial_response", 1), ("complete_response", 3)]),
    (FL, 9.5, False, [("complete_response", 1), ("relapse", 5), ("death", 9.5)]),
    (MCL, 16.0, True, [("partial_response", 1)]),
    (LBC, 23.5, False, [("partial_response", 1), ("complete_response", 3), ("relapse", 23.5)]),
    (FL, 14.0, True, [("complete_response", 1)]),
    (LBC, 6.0, False, [("partial_response", 1), ("death", 6)]),
    (MCL, 15.0, False, [("complete_response", 6), ("relapse", 15)]),
    (LBC, 12.0, True, [("partial_response", 1), ("complete_response", 3)]),
    (MCL, 1.5, False, [("death", 1.5)]),
    (FL, 20.0, True, [("partial_response", 1), ("complete_response", 6)]),
    (LBC, 13.5, False, [("partial_response", 1), ("relapse", 7), ("death", 13.5)]),
    (MCL, 11.0, False, [("partial_response", 1), ("relapse", 11)]),
    (FL, 10.0, True, [("complete_response", 6)]),
    (LBC, 29.0, True, [("complete_response", 1)]),
    (MCL, 8.5, True, [("partial_response", 1), ("complete_response", 6)]),
    (LBC, 3.0, False, [("partial_response", 1), ("death", 3)]),
    (MCL, 7.5, True, [("complete_response", 3)]),
    (LBC, 18.0, True, [("complete_response", 3)]),
]
df = pd.DataFrame(
    [
        {
            PATIENT: f"PT-{i + 1:03d}",
            SUBTYPE: subtype,
            DURATION: duration,
            ONGOING: ongoing,
            EVENT_TYPE: event[0] if event else None,
            EVENT_TIME: event[1] if event else np.nan,
        }
        for i, (subtype, duration, ongoing, events) in enumerate(cohort)
        for event in (events or [None])
    ]
)

# Plot: reads only df and the constants above
patients = df.drop_duplicates(PATIENT).sort_values(DURATION, kind="quicksort").reset_index(drop=True)
n_rows = len(patients)
arrow_length = patients[DURATION].max() * 0.04
# Known event types keep their style; any other type falls back to a plain marker in the next palette color
event_types = sorted(
    df[EVENT_TYPE].dropna().unique(), key=lambda t: list(EVENT_STYLES).index(t) if t in EVENT_STYLES else 99
)
event_styles = {t: EVENT_STYLES.get(t, ("o", IMPRINT_PALETTE[(3 + i) % 8], t, 110)) for i, t in enumerate(event_types)}
subtype_colors = {s: IMPRINT_PALETTE[i % 8] for i, s in enumerate(patients[SUBTYPE].unique())}


def arrow_key(legend, orig_handle, xdescent, ydescent, width, height, fontsize):
    """Legend key drawn as the same shaft-and-head arrow that ends the ongoing bars."""
    y = height / 2 - ydescent
    return mpatches.FancyArrowPatch((-xdescent, y), (-xdescent + width, y), color=INK_SOFT, **ARROW_STYLE)


# Plot — landscape 3200×1800 px (figsize=(8,4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for i, row in patients.iterrows():
    color = subtype_colors[row[SUBTYPE]]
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
            "", xy=(duration + arrow_length, i), xytext=(duration, i), arrowprops={"color": color, **ARROW_STYLE}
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
ax.set_xlim(0, patients[DURATION].max() * 1.1)
ax.set_ylim(-0.8, n_rows - 0.2)

# Legend
legend_handles = [mpatches.Patch(color=color, alpha=0.85, label=arm) for arm, color in subtype_colors.items()]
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
    mpatches.FancyArrowPatch((0, 0), (1, 0), label="Ongoing at own cutoff", color=INK_SOFT, **ARROW_STYLE)
)

leg = ax.legend(
    handles=legend_handles,
    handler_map={mpatches.FancyArrowPatch: HandlerPatch(patch_func=arrow_key)},
    fontsize=8,
    loc="lower right",
    framealpha=0.9,
    borderpad=0.8,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.6)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.13, right=0.97, top=0.93, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
