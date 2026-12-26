"""anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_size_manual,
    scale_x_continuous,
    scale_y_discrete,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Event styles (marker shape, color, marker size): rejection in ochre, infection in blue, graft loss in matte red,
# the two-year endpoint in the page ink, and the muted anchor for the arrowhead of patients still in follow-up
EVENT_STYLE = {
    "Rejection episode": ("D", IMPRINT_PALETTE[3], 3),
    "Infection": ("s", IMPRINT_PALETTE[2], 3),
    "Graft loss": ("o", IMPRINT_PALETTE[4], 3.6),
    "Two years completed": ("*", INK, 4.6),
    "Still in follow-up": (">", INK_MUTED, 3.4),
}

# Columns: set these to your table's column names
PATIENT_ID = "Patient ID"  # role: patient_id
DURATION = "Time after transplant (months)"  # role: duration
ARM = "Immunosuppression"  # role: group
EVENT_TIME = "Event time (months)"  # role: event_time
EVENT_TYPE = "Event"  # role: event_type

# Data: replace this block with your own table, one row per patient event
# (a patient without events keeps one row with empty event columns), for example df = pd.read_csv("trial.csv")
rng = np.random.default_rng(11)

n_patients = 24
n_completed, n_graft_loss = 5, 3
status = np.array(
    ["Two years completed"] * n_completed
    + ["Graft loss"] * n_graft_loss
    + ["Still in follow-up"] * (n_patients - n_completed - n_graft_loss)
)
status = rng.permutation(status)
# The full 24 months for completed patients, a graft loss ends the bar, the rest are cut at data cutoff
durations = np.where(
    status == "Two years completed",
    24.0,
    np.where(status == "Graft loss", rng.uniform(6, 19, n_patients), rng.uniform(5, 22, n_patients)),
).round(1)
arms = np.where(np.arange(n_patients) % 2 == 0, "Standard dose", "Reduced dose")
min_gap = 1.5  # events of one patient stay more than a month apart, and clear of the bar-end mark

rows = []
for i in range(n_patients):
    dur = float(durations[i])
    base = {PATIENT_ID: f"KT-{i + 1:03d}", DURATION: dur, ARM: arms[i]}
    candidates = []
    if rng.random() < 0.5:  # rejection episodes come mostly in months 1 to 3
        early = rng.random() < 0.85
        candidates.append((rng.uniform(1.0, 3.0) if early else rng.uniform(3.5, 6.0), "Rejection episode"))
    if rng.random() < 0.5:  # infections in months 3 to 8
        candidates.append((rng.uniform(3.0, 8.0), "Infection"))
    events, taken = [], [dur]
    for time, kind in sorted(candidates):
        time = round(float(time), 1)
        if all(abs(time - other) >= min_gap for other in taken):
            events.append((time, kind))
            taken.append(time)
    events.append((dur, status[i]))
    rows.extend({**base, EVENT_TIME: time, EVENT_TYPE: kind} for time, kind in events)

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
bar_df = df.drop_duplicates(PATIENT_ID).sort_values(DURATION)
patient_order = bar_df[PATIENT_ID].tolist()
events_df = df.dropna(subset=[EVENT_TYPE])
arm_levels = list(dict.fromkeys(df[ARM]))
arm_colors = {arm: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, arm in enumerate(arm_levels)}
present = set(events_df[EVENT_TYPE])
event_levels = [e for e in EVENT_STYLE if e in present] + sorted(present - set(EVENT_STYLE))
fallback = ("o", INK_SOFT, 3)
event_shapes = {e: EVENT_STYLE.get(e, fallback)[0] for e in event_levels}
event_colors = {e: EVENT_STYLE.get(e, fallback)[1] for e in event_levels}
event_sizes = {e: EVENT_STYLE.get(e, fallback)[2] for e in event_levels}

# Month ticks widen with the axis: every 3 months up to 24, then 6, then 12
x_max = bar_df[DURATION].max()
tick_step = 3 if x_max <= 24 else 6 if x_max <= 48 else 12
x_breaks = np.arange(0, x_max + 1e-9, tick_step)

title = "Kidney Transplants · swimmer-clinical-timeline · python · plotnine · anyplot.ai"
title_size = round(12 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    # Patient bars colored by immunosuppression regimen
    + geom_segment(
        data=bar_df, mapping=aes(x=0, xend=DURATION, y=PATIENT_ID, yend=PATIENT_ID, color=ARM), size=4, lineend="butt"
    )
    # Event markers, outlined in the page color so no mark blurs into its neighbor or the bar
    + geom_point(
        data=events_df,
        mapping=aes(x=EVENT_TIME, y=PATIENT_ID, shape=EVENT_TYPE, fill=EVENT_TYPE, size=EVENT_TYPE),
        color=PAGE_BG,
        stroke=0.5,
    )
    + scale_color_manual(values=arm_colors, limits=arm_levels, name=ARM)
    + scale_shape_manual(values=event_shapes, limits=event_levels, name=EVENT_TYPE)
    + scale_fill_manual(values=event_colors, limits=event_levels, name=EVENT_TYPE)
    + scale_size_manual(values=event_sizes, limits=event_levels, name=EVENT_TYPE)
    + scale_y_discrete(limits=patient_order)
    + scale_x_continuous(breaks=x_breaks)
    + coord_cartesian(xlim=(0, x_max * 1.03))
    + guides(
        color=guide_legend(order=1, override_aes={"size": 4}),
        shape=guide_legend(order=2, override_aes={"stroke": 0.3}),
        fill=guide_legend(order=2),
        size=guide_legend(order=2),
    )
    + labs(title=title, x=DURATION, y=PATIENT_ID)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=title_size, weight="bold", color=INK, margin={"b": 8}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 6}),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 6}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=9, color=INK_SOFT, family="monospace"),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key_size=12,
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.2, alpha=0.12),
        panel_border=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
