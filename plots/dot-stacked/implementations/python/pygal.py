""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
DOT_NOTE = "One dot is one rim sherd"
REPEAT_SHARE = 0.6  # at most this many distinct values per row: values repeat, one stack per recorded value
TARGET_BINS = 20  # binned data: aim for about this many bins over the range
DOT_EDGE = 5  # px, page-colored edge that keeps touching dots countable
GROUP_GAP = 1.8  # free rows (in dot diameters) above each group's tallest stack
TARGET_TICKS = 8  # aim for about this many labeled ticks on the number line

# Columns: set these to your table's column names
RIM_DIAMETER = "Rim diameter (cm)"  # role: value
TRENCH = "Trench"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("rim_sherds.csv")
np.random.seed(42)
domestic = np.round(np.random.normal(14, 3.2, 32))
storage = np.append(np.round(np.random.normal(26, 4.5, 26)), 46)  # one large storage jar
df = pd.DataFrame(
    {
        RIM_DIAMETER: np.concatenate([domestic, storage]),
        TRENCH: ["Trench A"] * len(domestic) + ["Trench B"] * len(storage),
    }
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[RIM_DIAMETER])
values = data[RIM_DIAMETER].to_numpy(dtype=float)
groups = data[TRENCH].astype(str).unique().tolist()
unit = RIM_DIAMETER.rsplit("(", 1)[1].rstrip(")") if "(" in RIM_DIAMETER else ""

# Bins: coarse recordings stack exactly above their value, fine ones go into equal bins
distinct = np.unique(values)
if len(distinct) <= REPEAT_SHARE * len(values):
    bin_width = float(np.diff(distinct).min()) if len(distinct) > 1 else 1.0
    bin_start = distinct[0] - bin_width / 2
    note = DOT_NOTE
else:
    raw_width = np.ptp(values) / TARGET_BINS
    magnitude = 10 ** np.floor(np.log10(raw_width))
    bin_width = float(min(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_width))
    bin_start = np.floor(values.min() / bin_width) * bin_width
    note = f"{DOT_NOTE}  ·  Bin width: {bin_width:g} {unit}".rstrip()
data = data.assign(
    bin_center=bin_start + (np.floor((values - bin_start) / bin_width + 1e-9) + 0.5) * bin_width, level=0
)
data["level"] = data.groupby([TRENCH, "bin_center"], sort=False).cumcount()
stack_height = data.groupby(TRENCH, sort=False)["level"].max().reindex(groups) + 1

rows_needed = stack_height.sum() + GROUP_GAP * len(groups)
group_labels = [f"{g} (n = {(data[TRENCH] == g).sum()})" for g in groups]
x_low = data["bin_center"].min() - 1.5 * bin_width
x_high = data["bin_center"].max() + 1.5 * bin_width
raw_step = (x_high - x_low) / TARGET_TICKS
step_magnitude = 10 ** np.floor(np.log10(raw_step))
tick_step = float(max(m * step_magnitude for m in (1, 2, 5, 10) if m * step_magnitude <= raw_step))
x_ticks = np.arange(np.ceil(x_low / tick_step) * tick_step, x_high, tick_step).round(10).tolist()

title = "Pottery Rim Diameters by Trench · dot-stacked · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_MUTED, *[IMPRINT_PALETTE[i] for i in range(len(groups))]),
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=2.5,
    dot_opacity="1",
)
layout = {
    "width": 3200,
    "height": 1800,
    "style": custom_style,
    "title": title,
    "x_title": f"{RIM_DIAMETER}\n{note}",
    "show_legend": False,
    "show_y_guides": False,
    "show_x_guides": False,
    "xrange": (x_low, x_high),
    "x_labels": x_ticks,
    "x_value_formatter": lambda v: f"{v:g}",
    "allow_interruptions": True,
    "css": [
        "file://style.css",
        "file://graph.css",
        # no vertical axis line at the left; a page-colored edge around each dot, kept inside its diameter
        f"inline:.axis.x > .line {{ stroke: none !important; }} "
        f".dot {{ stroke: {PAGE_BG} !important; stroke-width: {DOT_EDGE}px !important; stroke-opacity: 1 !important; }}",
    ],
    "margin": 40,
    "spacing": 24,
}

# One dot diameter per row: pygal pads each range by 2 %, so the plot area of a first layout pass
# (same titles, tick labels and group labels) gives the pixels per data unit
probe = pygal.XY(**layout, range=(0, rows_needed), y_labels=[{"value": 0, "label": label} for label in group_labels])
probe.add("Baseline", [(x_low, 0), (x_high, 0)])
plot_area = probe.render(is_unicode=True).split('class="plot"', 1)[1].split("/>", 1)[0]
px_per_x = float(plot_area.split('width="', 1)[1].split('"', 1)[0]) / (1.04 * (x_high - x_low))
plot_height = float(plot_area.split('height="', 1)[1].split('"', 1)[0])
diameter = min(bin_width * px_per_x, plot_height / (1.04 * rows_needed))
rows_available = plot_height / (1.04 * diameter)

# Baselines from the bottom up: the first group sits on top, the spare height is shared out above each group
baselines = {}
level_floor = 0.0
for group in reversed(groups):
    baselines[group] = level_floor
    level_floor += stack_height[group] + GROUP_GAP + (rows_available - rows_needed) / len(groups)

chart = pygal.XY(
    **layout,
    range=(0, rows_available),
    dots_size=diameter / 2 - DOT_EDGE / 2,
    y_labels=[{"value": baselines[g] + 0.5, "label": label} for g, label in zip(groups, group_labels, strict=True)],
)
baseline_points = []
for group in groups:
    baseline_points += [(x_low, baselines[group]), (x_high, baselines[group]), (None, None)]
chart.add("Baselines", baseline_points, show_dots=False, stroke=True, stroke_style={"width": 4})

for group in groups:
    members = data[data[TRENCH] == group]
    dots = list(zip(members["bin_center"], baselines[group] + members["level"] + 0.5, strict=True))
    chart.add(group, dots, stroke=False, formatter=lambda p, g=group: f"{g}: {p[0]:g} {unit}".rstrip())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
