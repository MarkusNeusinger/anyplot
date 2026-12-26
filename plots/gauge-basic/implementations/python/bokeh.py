""" anyplot.ai
gauge-basic: Basic Gauge Chart
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# Remove script's own directory from sys.path to prevent self-shadowing
# (this file is named bokeh.py; without this, `import bokeh` would find itself)
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint zone colors — semantic convention: red=bad, amber=caution, green=good
ZONE_LOW = "#AE3030"  # Imprint matte red
ZONE_MID = "#DDCC77"  # Imprint amber
ZONE_HIGH = "#009E73"  # Imprint brand green
TRACK = "#6B6A63" if THEME == "light" else "#A8A79F"  # muted anchor: the dial of a table without thresholds

# Constants
# Zone statuses as (fill, label ink): the zone that holds the recommended value is good, the zone farthest
# from it is bad, and every zone between them is caution. The fills are the same in both themes, so the ink
# that reads on each fill is too
STATUS_BAD = (ZONE_LOW, "#FFFDF6")
STATUS_CAUTION = (ZONE_MID, "#1A1A17")
STATUS_GOOD = (ZONE_HIGH, "#FFFDF6")
ZONE_LABEL_PT = 34
GLYPH_EM = 0.6  # average glyph width in font sizes: a zone label is left out of an arc shorter than the label

# Columns: set these to your table's column names
VALUE = "Boiler Pressure (bar)"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2", "Threshold 3"]  # role: threshold_
RECOMMENDED = "Recommended value"  # role: extra
ZONE_NAMES = "Zone names"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("gauge.csv")
# An invented home heating reading. The thresholds are the zone boundaries, ascending: 1 to 2 bar is the usual
# range and the safety valve opens at 3. The zone names are one comma-separated cell, in dial order
df = pd.DataFrame(
    {
        VALUE: [1.6],
        MIN_VALUE: [0],
        MAX_VALUE: [4],
        THRESHOLDS[0]: [1],
        THRESHOLDS[1]: [2],
        THRESHOLDS[2]: [3],
        RECOMMENDED: [1.5],
        ZONE_NAMES: ["Low, Normal, High, Too high"],
    }
)

# Plot
value = float(df[VALUE].iloc[0])
min_value = float(df[MIN_VALUE].iloc[0])
max_value = float(df[MAX_VALUE].iloc[0])
thresholds = df[THRESHOLDS].astype(float).iloc[0].to_numpy()
thresholds = thresholds[~np.isnan(thresholds)]  # a missing threshold cell is no zone boundary

# Gauge geometry
center_x, center_y = 0.0, 0.0
outer_radius = 0.95
inner_radius = 0.62
arc_mid_radius = (inner_radius + outer_radius) / 2  # label midpoint inside arc
needle_length = 0.73  # the tip ends in the band below the zone names
start_angle = np.pi  # leftmost position (180°)


def to_angle(v):
    """Map a value on the scale onto the semi-circle (pi at the minimum, 0 at the maximum)."""
    return start_angle - (np.asarray(v) - min_value) / (max_value - min_value) * np.pi


zone_bounds = np.array([min_value, *thresholds, max_value])
zone_angles = to_angle(zone_bounds)

# One zone per gap between the bounds. Names come from the zone-names column (a zone without one stays unnamed).
# The zone that holds the recommended value is good, the farthest from it bad, those between caution; a dial
# without limits, or without a recommended value, is one muted track
n_zones = len(zone_bounds) - 1
zone_names = [name.strip() for name in str(df[ZONE_NAMES].iloc[0]).split(",")] if ZONE_NAMES in df.columns else []
zone_names = zone_names[:n_zones] + [""] * (n_zones - len(zone_names))
recommended = float(df[RECOMMENDED].iloc[0]) if RECOMMENDED in df.columns else np.nan
if n_zones > 1 and not np.isnan(recommended):
    good_zone = int(np.searchsorted(thresholds, recommended, side="right"))
    distance = np.abs(np.arange(n_zones) - good_zone)
    zone_status = [STATUS_GOOD if d == 0 else STATUS_BAD if d == distance.max() else STATUS_CAUTION for d in distance]
else:
    zone_status = [(TRACK, INK)] * n_zones
zone_colors, zone_label_colors = (list(column) for column in zip(*zone_status, strict=True))

# Numbers only at the scale ends and the limits, where the colors change
tick_values = zone_bounds
tick_angles = to_angle(tick_values)

# A value outside the scale pins the needle at the nearer end, as on a real dial; the value label still gives it
needle_angle = float(to_angle(np.clip(value, min_value, max_value)))

# Figure — landscape canvas; toolbar_location=None prevents height bloat in screenshot
W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    title="gauge-basic · python · bokeh · anyplot.ai",
    x_range=(-1.805, 1.805),  # equal px per unit on both axes: frame 3040 x 1600 px
    y_range=(-0.58, 1.32),
    tools="",
    toolbar_location=None,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    outline_line_color=None,
    min_border_bottom=80,
    min_border_left=80,
    min_border_top=120,
    min_border_right=80,
)
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

# Zone arcs via annular_wedge — ColumnDataSource enables HoverTool
zone_hover = [
    f"{name}: {lo:g} to {hi:g}" if name else f"{lo:g} to {hi:g}"
    for name, (lo, hi) in zip(zone_names, pairwise(zone_bounds), strict=True)
]

zone_source = ColumnDataSource(
    data={
        "x": [center_x] * n_zones,
        "y": [center_y] * n_zones,
        "inner_radius": [inner_radius] * n_zones,
        "outer_radius": [outer_radius] * n_zones,
        "start_angle": zone_angles[1:].tolist(),
        "end_angle": zone_angles[:-1].tolist(),
        "fill_color": zone_colors,
        "hover": zone_hover,
    }
)

zone_renderer = p.annular_wedge(
    x="x",
    y="y",
    inner_radius="inner_radius",
    outer_radius="outer_radius",
    start_angle="start_angle",
    end_angle="end_angle",
    fill_color="fill_color",
    line_color=PAGE_BG,
    line_width=4,
    source=zone_source,
)

# One line in the size of the scale numbers
p.add_tools(
    HoverTool(renderers=[zone_renderer], tooltips='<div style="font-size: 34pt; padding: 6px 10px;">@hover</div>')
)

# Zone labels inside each arc segment, in the ink that reads on the zone's fill; a label longer than its
# zone's arc (a narrow zone) is left out, and the hover still names the zone. Arc and label in screen px
# (frame width over the x range per data unit; a CSS pt is 4/3 px)
zone_mid_values = (zone_bounds[:-1] + zone_bounds[1:]) / 2
zone_arc_px = (
    arc_mid_radius
    * (zone_angles[:-1] - zone_angles[1:])
    * (W - p.min_border_left - p.min_border_right)
    / (p.x_range.end - p.x_range.start)
)

for mid_val, label_text, label_color, arc_px in zip(
    zone_mid_values, zone_names, zone_label_colors, zone_arc_px, strict=True
):
    if not label_text or arc_px < len(label_text) * GLYPH_EM * ZONE_LABEL_PT * 4 / 3:
        continue
    a = float(to_angle(mid_val))
    lx = arc_mid_radius * np.cos(a)
    ly = arc_mid_radius * np.sin(a)
    p.add_layout(
        Label(
            x=lx,
            y=ly,
            text=label_text,
            text_font_size=f"{ZONE_LABEL_PT}pt",
            text_color=label_color,
            text_align="center",
            text_baseline="middle",
            angle=float(a - np.pi / 2),  # tangent along arc for natural text flow
        )
    )

# Tick marks and labels
for tick_val, a in zip(tick_values, tick_angles, strict=True):
    cos_a, sin_a = np.cos(a), np.sin(a)

    p.line(
        [center_x + (outer_radius + 0.02) * cos_a, center_x + (outer_radius + 0.10) * cos_a],
        [center_y + (outer_radius + 0.02) * sin_a, center_y + (outer_radius + 0.10) * sin_a],
        line_color=INK_SOFT,
        line_width=4,
    )

    p.add_layout(
        Label(
            x=center_x + (outer_radius + 0.22) * cos_a,
            y=center_y + (outer_radius + 0.22) * sin_a,
            text=f"{tick_val:g}",
            text_font_size="34pt",
            text_color=INK_SOFT,
            text_align="center",
            text_baseline="middle",
        )
    )

# Needle (triangle pointing to current value)
needle_tip_x = center_x + needle_length * np.cos(needle_angle)
needle_tip_y = center_y + needle_length * np.sin(needle_angle)
half_base = 0.02  # base corners stay inside the hub
perp = needle_angle + np.pi / 2
base1_x = center_x + half_base * np.cos(perp)
base1_y = center_y + half_base * np.sin(perp)
base2_x = center_x - half_base * np.cos(perp)
base2_y = center_y - half_base * np.sin(perp)

p.patch(
    [base1_x, needle_tip_x, base2_x], [base1_y, needle_tip_y, base2_y], fill_color=INK, line_color=PAGE_BG, line_width=4
)

# Center hub
p.scatter(x=[center_x], y=[center_y], size=55, marker="circle", fill_color=INK, line_color=PAGE_BG, line_width=4)

# Value display
p.add_layout(
    Label(
        x=center_x,
        y=-0.20,
        text=f"{value:g}",
        text_font_size="80pt",
        text_color=INK,
        text_align="center",
        text_baseline="middle",
        text_font_style="bold",
    )
)

# Metric label
p.add_layout(
    Label(
        x=center_x,
        y=-0.44,
        text=VALUE,
        text_font_size="30pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)

# Save interactive HTML
html_path = Path(f"plot-{THEME}.html")
output_file(str(html_path))
save(p)

# Inject body background CSS to prevent thin border artifact in headless-Chrome screenshot
html_content = html_path.read_text()
body_style = f"<style>body{{margin:0;padding:0;background:{PAGE_BG};}}</style>"
html_content = html_content.replace("</head>", f"{body_style}\n</head>", 1)
html_path.write_text(html_content)

# Screenshot via headless Chrome — use CDP to set exact viewport to match figure dimensions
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{html_path.resolve()}")
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
