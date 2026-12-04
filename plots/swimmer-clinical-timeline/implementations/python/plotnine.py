""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_vline,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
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
# Semantic event styles (shape, color): response in blue/ochre, progression in matte red, ongoing in the muted anchor
EVENT_STYLE = {
    "Partial Response": ("^", IMPRINT_PALETTE[2]),
    "Complete Response": ("D", IMPRINT_PALETTE[3]),
    "Progressive Disease": ("s", IMPRINT_PALETTE[4]),
    "Ongoing": (">", INK_MUTED),
}
RESPONSE_EVENTS = ["Partial Response", "Complete Response"]  # events that count towards the response rate

# Columns: set these to your table's column names
PATIENT_ID = "Patient ID"  # role: patient_id
DURATION = "Time on Study (weeks)"  # role: duration
ARM = "Treatment Arm"  # role: group
EVENT_TIME = "Event time (weeks)"  # role: event_time
EVENT_TYPE = "Clinical Event"  # role: event_type

# Data: replace this block with your own table, one row per patient event
# (a patient without events keeps one row with empty event columns), for example df = pd.read_csv("trial.csv")
np.random.seed(42)

n_patients = 25
arms = np.random.choice(["Arm A (Combo)", "Arm B (Mono)"], size=n_patients, p=[0.52, 0.48])
durations = np.sort(np.round(np.random.uniform(4, 48, size=n_patients), 1))[::-1]
ongoing = np.random.choice([True, False], size=n_patients, p=[0.24, 0.76])

patients = pd.DataFrame(
    {PATIENT_ID: [f"PT-{i + 1:03d}" for i in range(n_patients)], DURATION: durations, ARM: arms, "ongoing": ongoing}
).sort_values(DURATION)

rows = []
for _, patient in patients.iterrows():
    dur = patient[DURATION]
    base = {PATIENT_ID: patient[PATIENT_ID], DURATION: dur, ARM: patient[ARM]}
    events = []
    if np.random.random() < 0.60:
        events.append((np.round(np.random.uniform(4, min(dur * 0.5, 16)), 1), "Partial Response"))
    if np.random.random() < 0.25:
        events.append((np.round(np.random.uniform(min(dur * 0.3, 12), min(dur * 0.7, 30)), 1), "Complete Response"))
    if np.random.random() < 0.35:
        events.append((np.round(np.random.uniform(dur * 0.5, dur * 0.95), 1), "Progressive Disease"))
    if patient["ongoing"]:
        events.append((dur, "Ongoing"))
    if not events:
        events.append((np.nan, None))
    rows.extend({**base, EVENT_TIME: time, EVENT_TYPE: kind} for time, kind in events)

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
bar_df = df.drop_duplicates(PATIENT_ID).sort_values(DURATION)
patient_order = bar_df[PATIENT_ID].tolist()
events_df = df.dropna(subset=[EVENT_TYPE])
medians = df.drop_duplicates(PATIENT_ID).groupby(ARM)[DURATION].median()
arm_levels = sorted(medians.index)
arm_colors = {arm: IMPRINT_PALETTE[i] for i, arm in enumerate(arm_levels)}
event_levels = [e for e in EVENT_STYLE if e in set(events_df[EVENT_TYPE])] + sorted(
    set(events_df[EVENT_TYPE]) - set(EVENT_STYLE)
)
event_shapes = {e: EVENT_STYLE.get(e, ("o", IMPRINT_PALETTE[i % 8]))[0] for i, e in enumerate(event_levels)}
event_colors = {e: EVENT_STYLE.get(e, ("o", IMPRINT_PALETTE[i % 8]))[1] for i, e in enumerate(event_levels)}

# Summary statistics for the annotations, derived from df
n_patients = len(bar_df)
n_responders = events_df.loc[events_df[EVENT_TYPE].isin(RESPONSE_EVENTS), PATIENT_ID].nunique()
response_rate = n_responders / n_patients * 100
x_max = bar_df[DURATION].max()

title = "swimmer-clinical-timeline · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Patient bars colored by treatment arm
    + geom_segment(
        data=bar_df, mapping=aes(x=0, xend=DURATION, y=PATIENT_ID, yend=PATIENT_ID, color=ARM), size=4, lineend="butt"
    )
    # Clinical event markers — white stroke for contrast against bars
    + geom_point(
        data=events_df,
        mapping=aes(x=EVENT_TIME, y=PATIENT_ID, shape=EVENT_TYPE, fill=EVENT_TYPE),
        size=3,
        color="white",
        stroke=0.5,
    )
    + scale_color_manual(values=arm_colors, limits=arm_levels, name=ARM)
    + scale_shape_manual(values=event_shapes, limits=event_levels, name=EVENT_TYPE)
    + scale_fill_manual(values=event_colors, limits=event_levels, name=EVENT_TYPE)
    + scale_y_discrete(limits=patient_order)
    + coord_cartesian(xlim=(0, x_max * 1.04))
    + guides(
        color=guide_legend(order=1, override_aes={"size": 4}),
        shape=guide_legend(order=2, override_aes={"size": 3, "stroke": 0.3}),
        fill=guide_legend(order=2),
    )
    # ORR annotation
    + annotate(
        "label",
        x=x_max - 1,
        y=1.5,
        label=f"ORR: {response_rate:.0f}% ({n_responders}/{n_patients})",
        size=8,
        color=arm_colors[arm_levels[0]],
        fill=ELEVATED_BG,
        ha="right",
        va="center",
        alpha=0.95,
        label_padding=0.5,
    )
    + labs(title=title, x=DURATION, y=PATIENT_ID)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 8}),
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

# Median reference lines and labels per arm, drawn under the bars' labels
for i, arm in enumerate(arm_levels):
    plot = (
        plot
        + geom_vline(
            xintercept=medians[arm], linetype=["dashed", "dotted"][i % 2], color=arm_colors[arm], alpha=0.45, size=0.5
        )
        + annotate(
            "label",
            x=medians[arm] + 0.5,
            y=2 + 2 * i,
            label=f"Median {arm.split(' (')[0].removeprefix('Arm ')}: {medians[arm]:.0f}w",
            size=8,
            color=arm_colors[arm],
            fill=ELEVATED_BG,
            fontweight="bold",
            ha="left",
            va="center",
            label_padding=0.3,
        )
    )

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
