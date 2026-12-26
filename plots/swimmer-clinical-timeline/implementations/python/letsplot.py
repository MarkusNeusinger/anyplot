""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens — see prompts/default-style-guide.md
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants — event types of the plot type; every mark is drawn in the main text colour, the shape tells them apart
PARTIAL = "Partial response"
COMPLETE = "Complete response"
PROGRESSION = "Progressive disease"
ONGOING = "Ongoing on treatment"
EVENT_SHAPES = {PARTIAL: 24, COMPLETE: 21, PROGRESSION: 23, ONGOING: 24}  # triangle, circle, diamond, arrowhead
EVENT_ANGLES = {PARTIAL: 0, COMPLETE: 0, PROGRESSION: 0, ONGOING: 90}  # the arrowhead is a triangle turned to the right
SCAN_INTERVAL = 8  # weeks between two scans

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on treatment (weeks)"  # role: duration
TUMOR = "Tumor type"  # role: group
EVENT_TYPE = "Clinical event"  # role: event_type
EVENT_TIME = "Event week"  # role: event_time

# Data: replace this block with your own table, one row per patient event (a patient without events has one row, event empty)
# Invented basket trial of one targeted drug: tumor type, weeks on treatment, events at scan weeks, still on treatment at cutoff
TRIAL = [
    ("Lung", 92, [(PARTIAL, 8), (COMPLETE, 32)], True),
    ("Thyroid", 76, [(PARTIAL, 16), (COMPLETE, 40)], True),
    ("Colorectal", 64, [(PARTIAL, 8)], True),
    ("Salivary gland", 58, [(PARTIAL, 8), (COMPLETE, 24)], True),
    ("Sarcoma", 40, [(PARTIAL, 16)], True),
    ("Lung", 52, [(PARTIAL, 8)], True),
    ("Thyroid", 34, [(PARTIAL, 24)], True),
    ("Colorectal", 28, [], True),
    ("Lung", 22, [(PARTIAL, 16)], True),
    ("Salivary gland", 18, [(PARTIAL, 8)], True),
    ("Sarcoma", 11, [], True),
    ("Lung", 48, [(PARTIAL, 8), (PROGRESSION, 40)], False),
    ("Lung", 30, [(PARTIAL, 16), (PROGRESSION, 24)], False),
    ("Lung", 19, [(PROGRESSION, 16)], False),
    ("Lung", 5, [], False),
    ("Thyroid", 70, [(PARTIAL, 8), (COMPLETE, 24), (PROGRESSION, 64)], False),
    ("Thyroid", 45, [(PARTIAL, 16), (PROGRESSION, 40)], False),
    ("Thyroid", 10, [(PROGRESSION, 8)], False),
    ("Colorectal", 36, [(PROGRESSION, 32)], False),
    ("Colorectal", 26, [(PARTIAL, 8), (PROGRESSION, 24)], False),
    ("Colorectal", 12, [(PROGRESSION, 8)], False),
    ("Salivary gland", 84, [(PARTIAL, 8), (COMPLETE, 32), (PROGRESSION, 72)], False),
    ("Salivary gland", 38, [(PARTIAL, 16), (PROGRESSION, 32)], False),
    ("Sarcoma", 24, [(PROGRESSION, 16)], False),
    ("Sarcoma", 16, [(PARTIAL, 8), (PROGRESSION, 16)], False),
]
rows = []
for i, (tumor, weeks, events, on_treatment) in enumerate(TRIAL, start=1):
    events = events + [(ONGOING, weeks)] if on_treatment else events
    for event_type, week in events or [(None, None)]:
        rows.append({PATIENT: f"PT-{i:03d}", DURATION: weeks, TUMOR: tumor, EVENT_TYPE: event_type, EVENT_TIME: week})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
Y_POS, Y_MIN, Y_MAX, X_MIN, SHAPE, ANGLE = "y_pos", "y_min", "y_max", "x_min", "shape", "angle"
X, Y, LABEL, LABEL_X = "x", "y", "label", "label_x"
HALF = 0.38  # half the bar height
MARK_SIZE = 4  # one size for every mark, the arrowhead included
MARK_STROKE = 0.6  # thin outline in the page colour

# One row per patient, longest at the top
patients = (
    df.drop_duplicates(PATIENT)[[PATIENT, DURATION, TUMOR]].sort_values(DURATION, ascending=True).reset_index(drop=True)
)
patients[Y_POS] = range(len(patients))
patients[Y_MIN] = patients[Y_POS] - HALF
patients[Y_MAX] = patients[Y_POS] + HALF
patients[X_MIN] = 0.0

events = df.dropna(subset=[EVENT_TYPE]).copy()
events[Y_POS] = events[PATIENT].map(dict(zip(patients[PATIENT], patients[Y_POS])))
events[ANGLE] = events[EVENT_TYPE].map(EVENT_ANGLES)

tumors = list(dict.fromkeys(df[TUMOR].dropna()))
event_types = [e for e in EVENT_SHAPES if e in set(events[EVENT_TYPE])]
week_breaks = list(range(0, int(patients[DURATION].max()) + SCAN_INTERVAL, SCAN_INTERVAL))

# Key of the marks: a strip below the plot, because a point key cannot turn its triangle into the arrowhead
KEY_WIDTH, KEY_PAD, KEY_GLYPH, KEY_CHAR, KEY_GAP = 760, 10, 16, 5.4, 34
key_x, cursor = [], 0.0
for e in event_types:
    key_x.append(cursor)
    cursor += KEY_GLYPH + KEY_CHAR * len(e) + KEY_GAP
key_start = (KEY_WIDTH - (cursor - KEY_GAP)) / 2
key = pd.DataFrame({X: [key_start + k for k in key_x], Y: 0.0, EVENT_TYPE: event_types})
key[ANGLE] = key[EVENT_TYPE].map(EVENT_ANGLES)
key[LABEL] = key[EVENT_TYPE]
key[LABEL_X] = key[X] + KEY_GLYPH

title = "Basket Trial · swimmer-clinical-timeline · python · letsplot · anyplot.ai"

bar_tooltips = (
    layer_tooltips()
    .line(f"@{{{PATIENT}}}")
    .line(f"{TUMOR}: @{{{TUMOR}}}")
    .line(f"Time on treatment: @{{{DURATION}}} wks")
)
mark_tooltips = layer_tooltips().line(f"@{{{PATIENT}}}").line(f"@{{{EVENT_TYPE}}}").line(f"Week @{{{EVENT_TIME}}}")

main = (
    ggplot()
    + geom_rect(
        aes(xmin=X_MIN, xmax=DURATION, ymin=Y_MIN, ymax=Y_MAX, fill=TUMOR),
        data=patients,
        color="rgba(0,0,0,0)",
        tooltips=bar_tooltips,
    )
    + geom_point(
        aes(x=EVENT_TIME, y=Y_POS, shape=EVENT_TYPE, angle=ANGLE),
        data=events,
        size=MARK_SIZE,
        fill=INK,
        color=PAGE_BG,
        stroke=MARK_STROKE,
        tooltips=mark_tooltips,
    )
    + scale_fill_manual(name=TUMOR, values=dict(zip(tumors, IMPRINT_PALETTE)))
    + scale_shape_manual(values={e: EVENT_SHAPES[e] for e in event_types}, guide="none")
    + guides(angle="none")
    + scale_y_continuous(breaks=list(patients[Y_POS]), labels=list(patients[PATIENT]), expand=[0.02, 0.05])
    + scale_x_continuous(name=DURATION, breaks=week_breaks, expand=[0.01, 0.04])
    + labs(title=title, y=PATIENT)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=9, color=INK_SOFT),
        legend_title=element_text(size=11, face="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        panel_grid_major_x=element_line(color=GRID, size=0.3),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT),
        axis_line_y=element_line(color=INK_SOFT),
        axis_tooltip=element_blank(),
    )
)

key_plot = (
    ggplot()
    + geom_point(
        aes(x=X, y=Y, shape=EVENT_TYPE, angle=ANGLE),
        data=key,
        size=MARK_SIZE,
        fill=INK,
        color=PAGE_BG,
        stroke=MARK_STROKE,
        tooltips="none",
    )
    + geom_text(aes(x=LABEL_X, y=Y, label=LABEL), data=key, size=5, hjust=0, color=INK_SOFT)
    + scale_shape_manual(values={e: EVENT_SHAPES[e] for e in event_types}, guide="none")
    + guides(angle="none")
    + scale_x_continuous(limits=[-KEY_PAD, KEY_WIDTH + KEY_PAD], expand=[0, 0])
    + scale_y_continuous(limits=[-1, 1], expand=[0, 0])
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
    )
)

plot = (
    gggrid([main, key_plot], ncol=1, heights=[0.86, 0.14], vspace=0, align=False)
    + ggsize(800, 450)
    + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")

if os.path.exists("lets-plot-images"):
    import shutil

    shutil.rmtree("lets-plot-images")
