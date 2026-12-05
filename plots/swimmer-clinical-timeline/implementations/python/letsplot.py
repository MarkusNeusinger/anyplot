"""anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens — see prompts/default-style-guide.md
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants — event types of the plot type; colour is semantic (red progression, cyan ongoing)
PARTIAL = "Partial Response"
COMPLETE = "Complete Response"
PROGRESSION = "Progressive Disease"
ONGOING = "Ongoing"
EVENT_COLORS = {
    PARTIAL: IMPRINT_PALETTE[3],
    COMPLETE: IMPRINT_PALETTE[2],
    PROGRESSION: IMPRINT_PALETTE[4],
    ONGOING: IMPRINT_PALETTE[5],
}
EVENT_SHAPES = {PARTIAL: 17, COMPLETE: 8, PROGRESSION: 18, ONGOING: 32}  # triangle, asterisk, diamond

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on Study (Weeks)"  # role: duration
ARM = "Treatment Arm"  # role: group
EVENT_TYPE = "Clinical Event"  # role: event_type
EVENT_TIME = "Event time (weeks)"  # role: event_time

# Data: replace this block with your own table, one row per patient event (a patient without events has one row, event empty)
np.random.seed(42)
n_patients = 25
patient_ids = [f"PT-{i + 1:03d}" for i in range(n_patients)]
arm_draw = np.random.choice(["Arm A (Combo)", "Arm B (Mono)"], n_patients, p=[0.52, 0.48])
dur_draw = np.clip(np.round(np.random.gamma(shape=4, scale=5, size=n_patients), 1), 3, 48)

rows = []
for pid, arm, dur in zip(patient_ids, arm_draw, dur_draw):
    events = []
    if np.random.rand() < 0.65:
        t = np.round(np.random.uniform(2, min(dur * 0.5, 12)), 1)
        events.append((PARTIAL, t))
        cr_upper = min(dur * 0.8, dur - 1)
        if np.random.rand() < 0.35 and cr_upper > t + 2:
            events.append((COMPLETE, np.round(np.random.uniform(t + 2, cr_upper), 1)))
    if np.random.rand() < 0.4:
        # progression comes at least 3 weeks after any response, never in the same week
        pd_start = max([dur * 0.5] + [time + 3 for _, time in events])
        if pd_start < dur:
            events.append((PROGRESSION, np.round(np.random.uniform(pd_start, dur), 1)))
    if np.random.rand() < 0.3:
        events.append((ONGOING, dur))
    for event_type, time in events or [(None, np.nan)]:
        rows.append({PATIENT: pid, DURATION: dur, ARM: arm, EVENT_TYPE: event_type, EVENT_TIME: time})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
Y_POS, Y_MIN, Y_MAX, X_MIN, X_END, LABEL, X, Y = "y_pos", "y_min", "y_max", "x_min", "x_end", "label", "x", "y"
HALF = 0.35  # half the bar height

# One row per patient, longest at the top
patients = (
    df.drop_duplicates(PATIENT)[[PATIENT, DURATION, ARM]].sort_values(DURATION, ascending=True).reset_index(drop=True)
)
patients[Y_POS] = range(len(patients))
patients[Y_MIN] = patients[Y_POS] - HALF
patients[Y_MAX] = patients[Y_POS] + HALF
patients[X_MIN] = 0.0

events = df.dropna(subset=[EVENT_TYPE]).copy()
events[Y_POS] = events[PATIENT].map(dict(zip(patients[PATIENT], patients[Y_POS])))
point_events = events[events[EVENT_TYPE] != ONGOING]

# Ongoing patients get an arrow past the end of the bar (spec: still on treatment at cutoff)
ongoing = events[events[EVENT_TYPE] == ONGOING].copy()
ongoing[X_END] = ongoing[EVENT_TIME] + 2.5

median_duration = float(patients[DURATION].median())
median_label = pd.DataFrame(
    {X: [median_duration + 0.5], Y: [-(HALF + 0.3)], LABEL: [f"Median: {median_duration:.0f}w"]}
)

# Complete responders: the callout for the longest-lasting one
cr_patients = patients[patients[PATIENT].isin(events.loc[events[EVENT_TYPE] == COMPLETE, PATIENT])]
best = cr_patients.sort_values(DURATION, ascending=False).iloc[0] if len(cr_patients) else None

arms = sorted(patients[ARM].dropna().unique())
event_types = [e for e in EVENT_COLORS if e != ONGOING and e in set(events[EVENT_TYPE])]

title = "swimmer-clinical-timeline · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    # Treatment duration bars, filled by arm, with native tooltips
    + geom_rect(
        aes(xmin=X_MIN, xmax=DURATION, ymin=Y_MIN, ymax=Y_MAX, fill=ARM),
        data=patients,
        alpha=0.8,
        color="rgba(0,0,0,0)",
        tooltips=layer_tooltips()
        .line(f"@{{{PATIENT}}}")
        .line(f"{ARM}: @{{{ARM}}}")
        .line(f"Duration: @{{{DURATION}}} wks"),
    )
    + geom_vline(xintercept=median_duration, color=INK_MUTED, linetype="dashed", size=0.6)
    # Clinical event markers at their event times
    + geom_point(
        aes(x=EVENT_TIME, y=Y_POS, color=EVENT_TYPE, shape=EVENT_TYPE),
        data=point_events,
        size=4,
        stroke=1.0,
        tooltips=layer_tooltips().line(f"@{{{PATIENT}}}").line(f"@{{{EVENT_TYPE}}}").line(f"Week @{{{EVENT_TIME}}}"),
    )
    + geom_text(aes(x=X, y=Y, label=LABEL), data=median_label, size=3.5, hjust=0, color=INK_MUTED)
    + scale_fill_manual(name=ARM, values=dict(zip(arms, IMPRINT_PALETTE)))
    + scale_color_manual(name=EVENT_TYPE, values={e: EVENT_COLORS[e] for e in event_types})
    + scale_shape_manual(name=EVENT_TYPE, values={e: EVENT_SHAPES[e] for e in event_types})
    + scale_y_continuous(breaks=list(patients[Y_POS]), labels=list(patients[PATIENT]), expand=[0.03, 0.05])
    + scale_x_continuous(name=DURATION, expand=[0.01, 0.04])
    + labs(title=title, y=PATIENT)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=9, color=INK_SOFT),
        legend_title=element_text(size=11, face="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=GRID),
        legend_position="right",
        panel_grid_major_x=element_line(color=GRID, size=0.3),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line_x=element_line(color=INK_SOFT),
        axis_line_y=element_line(color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Ongoing arrows get their own legend entry (a segment key with the arrow's colour), apart from the point events
if len(ongoing) > 0:
    plot = (
        plot
        + geom_segment(
            aes(x=EVENT_TIME, xend=X_END, y=Y_POS, yend=Y_POS, linetype=EVENT_TYPE),
            data=ongoing,
            color=EVENT_COLORS[ONGOING],
            size=1.5,
            arrow=arrow(type="closed", angle=20, length=6),
        )
        + scale_linetype_manual(name="Status", values={ONGOING: "solid"}, labels={ONGOING: "Ongoing (on treatment)"})
    )

# Callout on the longest-lasting complete responder
if best is not None:
    plot = plot + geom_label(
        aes(x=X, y=Y, label=LABEL),
        data=pd.DataFrame({X: [best[DURATION] * 0.5], Y: [best[Y_POS] + HALF + 0.25], LABEL: ["Best CR"]}),
        size=4,
        hjust=0.5,
        color=INK,
        fill=ELEVATED_BG,
        fontface="bold",
        label_size=0.5,
    )

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")

if os.path.exists("lets-plot-images"):
    import shutil

    shutil.rmtree("lets-plot-images")
