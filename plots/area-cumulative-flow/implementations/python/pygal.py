""" anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: pygal 3.1.3 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
"""

import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# pygal drops its layout state (chart.view, chart.margin_box) after render()
# unless this is set; the callout below needs both to place itself.
os.environ["PYGAL_KEEP_STATE"] = "1"

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per stage in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_STEP = 15  # one date label per this many days
LEADER_RISE = 434  # px from the anchor up to the callout box
LEADER_SHIFT = 150  # px from the anchor left to the callout box

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative Item Count"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# 90-day Kanban board for a software delivery team, stages in workflow order
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-02", periods=n_days, freq="D")
stage_names = ["Backlog", "Analysis", "Development", "Testing", "Done"]

# Daily new items entering the backlog (1-3 per day)
backlog_entered = np.cumsum(np.random.randint(1, 4, n_days)).astype(float)

# Each stage has a lag from the previous stage boundary. Testing capacity
# tightens during a mid-period bottleneck (QA understaffed vs. dev throughput),
# so items linger longer in Development before Testing can absorb them. The
# lag ramps by at most 1 day/day so the cumulative counts stay non-decreasing.
analysis_lag = 4  # days after entering backlog before analysis starts
dev_lag = 8  # days in analysis before development starts
testing_lag_normal = 10  # days in development before testing starts (baseline)
testing_lag_bottleneck = 22  # days during the QA capacity crunch (peak)
done_lag = 6  # days in testing before done

ramp = np.arange(testing_lag_normal, testing_lag_bottleneck + 1)
testing_lag_schedule = np.concatenate(
    [
        np.full(30, testing_lag_normal),  # normal flow
        ramp,  # QA backlog builds up
        np.full(14, testing_lag_bottleneck),  # crunch plateau
        ramp[::-1],  # extra QA capacity drains the backlog
    ]
)
testing_lag_schedule = np.concatenate(
    [testing_lag_schedule, np.full(n_days - len(testing_lag_schedule), testing_lag_normal)]
)

analysis_entered = np.zeros(n_days)
dev_entered = np.zeros(n_days)
testing_entered = np.zeros(n_days)
done = np.zeros(n_days)
for d in range(n_days):
    if d - analysis_lag >= 0:
        analysis_entered[d] = backlog_entered[d - analysis_lag]
    if d - dev_lag >= 0:
        dev_entered[d] = analysis_entered[d - dev_lag]
    lag = testing_lag_schedule[d]
    if d - lag >= 0:
        testing_entered[d] = dev_entered[d - lag]
    if d - done_lag >= 0:
        done[d] = testing_entered[d - done_lag]

df = pd.concat(
    [
        pd.DataFrame({DATE: dates, STAGE: name, COUNT: counts})
        for name, counts in zip(
            stage_names, [backlog_entered, analysis_entered, dev_entered, testing_entered, done], strict=True
        )
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, sort=False)
stages = list(table.columns)  # workflow order: earliest stage first

# Band width (WIP) per stage = its cumulative count minus the next stage's
bands = table - table.shift(-1, axis=1)
bands[stages[-1]] = table[stages[-1]]

# The bottleneck is the stage whose band swells most against its usual width
inner = bands[stages[:-1]]  # the last stage only accumulates, it holds no WIP
bottleneck = str((inner.max() / inner.median()).idxmax())  # peak far above its usual width
peak_day = int(np.argmax(bands[bottleneck].to_numpy()))
next_stage = stages[stages.index(bottleneck) + 1]

all_labels = [d.strftime("%b %d") for d in table.index]
major_labels = all_labels[::LABEL_STEP]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=3,
)

chart = pygal.StackedLine(
    style=custom_style,
    fill=True,
    width=3200,
    height=1800,
    title="area-cumulative-flow · python · pygal · anyplot.ai",
    x_title=DATE,
    y_title=COUNT,
    show_minor_x_labels=False,
    x_label_rotation=30,
    margin=80,
    show_dots=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(stages),
    legend_box_size=32,
    spacing=24,
)

chart.x_labels = all_labels
chart.x_labels_major = major_labels

# Series go in from the bottom (latest stage) to the top (earliest stage).
# The bottleneck stage gets a bolder boundary stroke, so the eye goes straight
# to the widening band.
for stage in reversed(stages):
    if stage == bottleneck:
        chart.add(stage, bands[stage].tolist(), stroke_style={"width": 6})
    else:
        chart.add(stage, bands[stage].tolist())

# Render once; pygal keeps its layout state (chart.view, chart.margin_box) so
# the callout below can sit at the pixel position of the widest point.
svg = chart.render()
svg_text = svg.decode("utf-8") if isinstance(svg, bytes) else svg

# Callout: the bottleneck band at its widest day
anchor_value = (table[bottleneck].iloc[peak_day] + table[next_stage].iloc[peak_day]) / 2
anchor_xf = peak_day / (len(table) - 1)
anchor_x = chart.margin_box.left + chart.view.x(anchor_xf)
anchor_y = chart.margin_box.top + chart.view.y(anchor_value)

# The box sits in the empty canvas above the ramp-up, clear of the bands
box_w, box_h = 520, 118
box_right = anchor_x - LEADER_SHIFT
box_left = box_right - box_w
box_bottom = anchor_y - LEADER_RISE
box_top = box_bottom - box_h
text_x = (box_left + box_right) / 2
text_y = box_top + box_h / 2 + 13

annotation = f"""
<g class="bottleneck-annotation">
  <line x1="{box_right - 20:.1f}" y1="{box_bottom:.1f}" x2="{anchor_x:.1f}" y2="{anchor_y:.1f}"
        stroke="{INK_MUTED}" stroke-width="3" stroke-dasharray="10,8" />
  <circle cx="{anchor_x:.1f}" cy="{anchor_y:.1f}" r="9" fill="{INK}" stroke="{PAGE_BG}" stroke-width="3" />
  <rect x="{box_left:.1f}" y="{box_top:.1f}" width="{box_w}" height="{box_h}" rx="14"
        fill="{PAGE_BG}" fill-opacity="0.94" stroke="{INK_MUTED}" stroke-width="2" />
  <text x="{text_x:.1f}" y="{text_y:.1f}" text-anchor="middle" font-weight="bold" font-size="38"
        font-family='Consolas, "Liberation Mono", Menlo, Courier, monospace' fill="{INK}">{bottleneck} bottleneck</text>
</g>
"""
svg_text = svg_text.replace("</svg>", annotation + "</svg>", 1)

# Save
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_text.encode("utf-8"))
cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), write_to=f"plot-{THEME}.png", dpi=72)
