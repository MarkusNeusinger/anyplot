""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-26
"""

import os
import sys
import time
from pathlib import Path


# Prevent this script (bokeh.py) from shadowing the installed bokeh package when
# Python adds its own directory to sys.path[0] on direct invocation.
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from bokeh.io import save
from bokeh.models import ColumnDataSource, FactorRange, HoverTool, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from bokeh.resources import CDN
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — 8 hues, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution semantic anchor

# Constants
# Event types with a distinct marker shape and an Imprint color: label, marker, color, size in px
EVENT_STYLE = {
    "treated_bleed": ("Treated bleed", "circle", IMPRINT_PALETTE[4], 34),  # matte red, bad outcome
    "extra_infusion": ("Extra factor infusion", "square", IMPRINT_PALETTE[2], 30),  # blue, treatment given
    "loss_of_effect": ("Loss of effect", "diamond", ANYPLOT_AMBER, 48),  # amber, caution
}
ONGOING_GLYPH = "\u25ba"  # right-pointing pointer: an arrowhead, drawn as text so the legend key points right too
ARROW_PX = 60  # font size of the arrowhead in px

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time after infusion without regular prophylaxis (months)"  # role: duration
EVENT_TIME = "Event time (months)"  # role: event_time
EVENT_TYPE = "Event type"  # role: event_type
GROUP = "Vector dose"  # role: group
ONGOING = "Ongoing"  # role: extra

# Data: replace this block with your own table, one row per event, for example df = pd.read_csv("trial.csv")
# Invented gene therapy study in hemophilia: 24 patients in two dose groups, in order of enrollment.
# Per patient: months without regular prophylaxis, dose group, ongoing at data cutoff,
# then the month of each treated bleed, each extra factor infusion and a loss of effect (at the end of the bar).
LOWER, HIGHER = "Lower vector dose", "Higher vector dose"
cohort = [
    (6, LOWER, True, [], [], False),
    (14, LOWER, False, [5, 10], [], True),
    (21, LOWER, True, [8], [], False),
    (27, LOWER, False, [9, 17, 23], [], True),
    (33, LOWER, True, [12, 25], [19], False),
    (38, LOWER, False, [11, 20], [29], True),
    (41, LOWER, True, [], [], False),
    (44, LOWER, False, [15, 30, 39], [], False),
    (47, LOWER, True, [22], [], False),
    (50, LOWER, False, [7, 26, 41], [33], True),
    (53, LOWER, True, [18, 36], [], False),
    (25, LOWER, True, [], [], False),
    (59, HIGHER, True, [31], [], False),
    (56, HIGHER, True, [], [], False),
    (48, HIGHER, True, [20], [34], False),
    (46, HIGHER, True, [], [], False),
    (43, HIGHER, False, [13], [], False),
    (40, HIGHER, True, [], [], False),
    (36, HIGHER, False, [10, 22], [], True),
    (31, HIGHER, True, [17], [], False),
    (29, HIGHER, True, [], [15], False),
    (24, HIGHER, True, [], [], False),
    (18, HIGHER, True, [8], [], False),
    (11, HIGHER, True, [], [], False),
]

rows = []
for i, (months, dose, ongoing, bleeds, infusions, lost) in enumerate(cohort):
    evts = [(t, "treated_bleed") for t in bleeds] + [(t, "extra_infusion") for t in infusions]
    if lost:
        evts.append((months, "loss_of_effect"))
    # One row per event; a patient without events keeps one row with a missing event
    for t, etype in sorted(evts) or [(np.nan, None)]:
        rows.append((f"P-{i + 1:02d}", months, dose, ongoing, t, etype))

df = pd.DataFrame(rows, columns=[PATIENT, DURATION, GROUP, ONGOING, EVENT_TIME, EVENT_TYPE])

# Plot: reads only df and the constants above
patients_df = df.drop_duplicates(PATIENT)
# Longest bar first, as a stable duration ranking
patients_df = patients_df.iloc[np.argsort(patients_df[DURATION].to_numpy())[::-1]].reset_index(drop=True)
patients = list(patients_df[PATIENT])
arm_names = list(df[GROUP].unique())  # order of first appearance; the first group gets brand green
arm_colors = {arm: IMPRINT_PALETTE[i] for i, arm in enumerate(arm_names)}
longest = float(patients_df[DURATION].max())
events = df.dropna(subset=[EVENT_TIME])

W, H = 3200, 1800
MARGIN_LEFT, MARGIN_RIGHT = 250, 60
X_MAX = longest * 1.1

p = figure(
    y_range=FactorRange(*patients),
    width=W,
    height=H,
    title="swimmer-clinical-timeline · python · bokeh · anyplot.ai",
    x_axis_label=DURATION,
    y_axis_label=PATIENT,
    toolbar_location=None,  # must be None — toolbar adds ~30-50px, causing canvas size drift
    min_border_bottom=170,  # room for 34pt x-tick labels + 42pt x-axis label
    min_border_left=MARGIN_LEFT,  # room for 34pt y-tick labels + 42pt y-axis label
    min_border_top=110,  # room for 50pt title
    min_border_right=MARGIN_RIGHT,
)

# Horizontal bars per dose group
bar_renderers = {}
for arm in arm_names:
    rows = patients_df[patients_df[GROUP] == arm]
    source = ColumnDataSource(
        {
            PATIENT: list(rows[PATIENT]),
            DURATION: list(rows[DURATION]),
            GROUP: list(rows[GROUP]),
            "duration_text": [f"{d:g} months" for d in rows[DURATION]],
            "status": ["Ongoing, no regular prophylaxis" if o else "Ended" for o in rows[ONGOING]],
        }
    )
    bar_renderers[arm] = p.hbar(
        y=PATIENT,
        right=DURATION,
        left=0,
        height=0.65,
        color=arm_colors[arm],
        alpha=0.80,
        line_color=PAGE_BG,
        line_width=1.5,
        source=source,
    )

p.add_tools(
    HoverTool(
        renderers=list(bar_renderers.values()),
        tooltips=[
            (PATIENT, f"@{{{PATIENT}}}"),
            ("Dose group", f"@{{{GROUP}}}"),
            ("Follow-up", "@duration_text"),
            ("Status", "@status"),
        ],
        point_policy="follow_mouse",
    )
)

# Event markers, one glyph per event type, outlined in the page color
event_renderers = {}
for etype, (label, marker, color, size) in EVENT_STYLE.items():
    rows = events[events[EVENT_TYPE] == etype]
    if rows.empty:
        continue
    event_renderers[etype] = p.scatter(
        x=EVENT_TIME,
        y=PATIENT,
        source=ColumnDataSource(
            {
                EVENT_TIME: list(rows[EVENT_TIME]),
                PATIENT: list(rows[PATIENT]),
                "event": [label] * len(rows),
                "month": [f"Month {t:g}" for t in rows[EVENT_TIME]],
            }
        ),
        marker=marker,
        size=size,
        color=color,
        line_color=PAGE_BG,
        line_width=3,
    )

p.add_tools(
    HoverTool(
        renderers=list(event_renderers.values()),
        tooltips=[(PATIENT, f"@{{{PATIENT}}}"), ("Event", "@event"), ("Time", "@month")],
        point_policy="snap_to_data",
    )
)

# Ongoing indicators: an arrowhead that starts at the end of each ongoing bar
ongoing_rows = patients_df[patients_df[ONGOING]]
ongoing_r = None
if not ongoing_rows.empty:
    ongoing_r = p.text(
        x=DURATION,
        y=PATIENT,
        text="glyph",
        source=ColumnDataSource(
            {
                DURATION: list(ongoing_rows[DURATION]),
                PATIENT: list(ongoing_rows[PATIENT]),
                "glyph": [ONGOING_GLYPH] * len(ongoing_rows),
            }
        ),
        text_font_size=f"{ARROW_PX}px",
        text_align="left",
        text_baseline="middle",
        text_color=INK_SOFT,
    )

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK

for axis in (p.xaxis, p.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.axis_line_width = 1.5
    axis.major_tick_line_color = INK_SOFT
    axis.minor_tick_line_color = None

p.x_range = Range1d(0, X_MAX)

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.ygrid.grid_line_dash = "solid"

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Legend
legend_items = [LegendItem(label=arm, renderers=[bar_renderers[arm]]) for arm in arm_names]
legend_items += [LegendItem(label=EVENT_STYLE[etype][0], renderers=[r]) for etype, r in event_renderers.items()]
if ongoing_r is not None:
    legend_items.append(LegendItem(label=f"{ONGOING_GLYPH}  {ONGOING}", renderers=[ongoing_r]))

legend = Legend(items=legend_items, location="top_right", orientation="vertical")
legend.label_text_font_size = "34pt"
legend.label_text_color = INK_SOFT
legend.glyph_height = 80
legend.glyph_width = 80
legend.label_standoff = 16
legend.spacing = 12
legend.padding = 20
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 0.92
legend.border_line_color = INK_SOFT
legend.border_line_width = 1
p.add_layout(legend)

# Save
save(p, filename=f"plot-{THEME}.html", resources=CDN, title="Swimmer Clinical Timeline")

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
# Pin the viewport exactly via CDP (headless Chrome reserves phantom title-bar height)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme's page color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
