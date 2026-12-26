""" anyplot.ai
circos-basic: Circos Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per district in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SEGMENT_GAP = 0.05  # gap between outer segments, in radians
TRACK_FULL = 2.0  # value of a full inner bar

# Columns: set these to your table's column names
SOURCE = "Origin district"  # role: source
TARGET = "Destination district"  # role: target
VALUE = "Trips on one day"  # role: value
TRACK = "Docking stations per 1,000 residents"  # role: track_data

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
# One row per direction of a district pair; the track value of the origin repeats on its rows.
trips = {
    ("Old Town", "Market"): (310, 290),
    ("Old Town", "University"): (150, 180),
    ("Old Town", "Harbor"): (120, 95),
    ("Old Town", "Riverside"): (85, 110),
    ("Old Town", "Northgate"): (60, 45),
    ("Market", "University"): (240, 205),
    ("Market", "Harbor"): (130, 160),
    ("Market", "Riverside"): (95, 70),
    ("Market", "Hillside"): (40, 55),
    ("University", "Northgate"): (175, 140),
    ("University", "Hillside"): (90, 65),
    ("University", "Parkside"): (110, 125),
    ("Harbor", "Riverside"): (200, 170),
    ("Harbor", "Parkside"): (35, 50),
    ("Riverside", "Northgate"): (75, 100),
    ("Riverside", "Parkside"): (145, 120),
    ("Northgate", "Hillside"): (55, 30),
    ("Northgate", "Parkside"): (25, 40),
    ("Hillside", "Parkside"): (65, 85),
    ("Hillside", "Harbor"): (20, 35),
}
stations = {
    "Old Town": 1.9,
    "Market": 1.6,
    "University": 1.2,
    "Harbor": 0.9,
    "Riverside": 1.4,
    "Northgate": 0.7,
    "Hillside": 0.4,
    "Parkside": 1.0,
}
df = pd.DataFrame(
    [
        {SOURCE: a, TARGET: b, VALUE: n, TRACK: stations[a]}
        for (first, second), (forth, back) in trips.items()
        for a, b, n in ((first, second, forth), (second, first, back))
    ]
)

# Plot: reads only df and the constants above
regions = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]], ignore_index=True)))
n_regions = len(regions)
flows = df.pivot_table(index=SOURCE, columns=TARGET, values=VALUE, aggfunc="sum", sort=False)
flows = flows.reindex(index=regions, columns=regions).to_numpy(dtype=float)
flows = np.nan_to_num(flows, nan=0.0)  # a pair with no row is a pair with no trips
track_values = df.groupby(SOURCE, sort=False)[TRACK].first().reindex(regions).to_numpy(dtype=float)
track_full = max(TRACK_FULL, np.nanmax(track_values))

# Each arc is as long as the ribbon ends on it: the trips leaving that district
segment_sizes = flows.sum(axis=1)
total_size = segment_sizes.sum()
available_angle = 2 * np.pi - SEGMENT_GAP * n_regions

segment_angles = []
current_angle = 0.0
for size in segment_sizes:
    end = current_angle + (size / total_size) * available_angle
    segment_angles.append((current_angle, end))
    current_angle = end + SEGMENT_GAP

# Ribbon ends side by side along each arc; partners ordered so that ribbons do not twist
end_angles = {}
for i, (start, _) in enumerate(segment_angles):
    cursor = start
    partners = [j for j in range(n_regions) if j != i and flows[i, j] + flows[j, i] > 0]
    for j in sorted(partners, key=lambda j: (j - i) % n_regions, reverse=True):
        width = flows[i, j] / total_size * available_angle
        end_angles[(i, j)] = (cursor, cursor + width)
        cursor += width

SIZE = 2400
LIMIT = 1.36
p = figure(
    width=SIZE,
    height=SIZE,
    title="circos-basic · python · bokeh · anyplot.ai",
    x_range=(-LIMIT, LIMIT),
    y_range=(-1.43, 1.17),
    tools="",
    toolbar_location=None,
    min_border=0,
)

p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK

p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

outer_radius = 1.0
inner_radius = 0.9
track_inner = 0.78
track_outer = 0.88
ribbon_radius = 0.74

# Ribbons first, so ring and track sit on top of their ends
n_curve = 40
t = np.linspace(0, 1, n_curve)
ribbon_xs, ribbon_ys, ribbon_colors, ribbon_from, ribbon_to, ribbon_out, ribbon_back = [], [], [], [], [], [], []
for i in range(n_regions):
    for j in range(i + 1, n_regions):
        if (i, j) not in end_angles:
            continue
        i_lo, i_hi = end_angles[(i, j)]
        j_lo, j_hi = end_angles[(j, i)]
        # Untwisted: the outer edge joins the far corners, the inner edge the near ones
        edges = []
        for a0, a1 in ((i_lo, j_hi), (j_lo, i_hi)):
            x0, y0 = ribbon_radius * np.cos(a0), ribbon_radius * np.sin(a0)
            x1, y1 = ribbon_radius * np.cos(a1), ribbon_radius * np.sin(a1)
            edges.append(((1 - t) ** 2 * x0 + t**2 * x1, (1 - t) ** 2 * y0 + t**2 * y1))
        arc_j = np.linspace(j_hi, j_lo, 8)
        arc_i = np.linspace(i_hi, i_lo, 8)
        ribbon_xs.append(
            np.concatenate([edges[0][0], ribbon_radius * np.cos(arc_j), edges[1][0], ribbon_radius * np.cos(arc_i)])
        )
        ribbon_ys.append(
            np.concatenate([edges[0][1], ribbon_radius * np.sin(arc_j), edges[1][1], ribbon_radius * np.sin(arc_i)])
        )
        # The ribbon takes the color of the district that sends more trips along it
        ribbon_colors.append(IMPRINT_PALETTE[(i if flows[i, j] >= flows[j, i] else j) % len(IMPRINT_PALETTE)])
        ribbon_from.append(regions[i])
        ribbon_to.append(regions[j])
        ribbon_out.append(f"{flows[i, j]:,.0f}")
        ribbon_back.append(f"{flows[j, i]:,.0f}")

ribbons = ColumnDataSource(
    {
        "xs": ribbon_xs,
        "ys": ribbon_ys,
        "color": ribbon_colors,
        "a": ribbon_from,
        "b": ribbon_to,
        "a_to_b": ribbon_out,
        "b_to_a": ribbon_back,
    }
)
ribbon_glyph = p.patches(
    xs="xs",
    ys="ys",
    source=ribbons,
    fill_color="color",
    line_color="color",
    line_width=1,
    fill_alpha=0.5,
    line_alpha=0.7,
)
p.add_tools(
    HoverTool(
        renderers=[ribbon_glyph],
        tooltips=(
            '<div style="font-size:30pt;padding:6px">'
            "<b>@a ⇄ @b</b><br>@a → @b: @a_to_b trips<br>@b → @a: @b_to_a trips</div>"
        ),
    )
)

# Outer ring with the district names, upright at every position
for i, (start, end) in enumerate(segment_angles):
    theta = np.linspace(start, end, 60)
    xs = np.concatenate([outer_radius * np.cos(theta), inner_radius * np.cos(theta[::-1])])
    ys = np.concatenate([outer_radius * np.sin(theta), inner_radius * np.sin(theta[::-1])])
    p.patches(
        xs=[xs],
        ys=[ys],
        fill_color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        line_color=INK_SOFT,
        line_width=2,
        alpha=0.9,
    )

    mid_angle = (start + end) / 2
    cos_a, sin_a = np.cos(mid_angle), np.sin(mid_angle)
    p.text(
        x=[(outer_radius + 0.03) * cos_a],
        y=[(outer_radius + 0.03) * sin_a],
        text=[regions[i]],
        text_font_size="30pt",
        text_align="left" if cos_a > 0.25 else "right" if cos_a < -0.25 else "center",
        text_baseline="bottom" if sin_a > 0.9 else "top" if sin_a < -0.9 else "middle",
        text_color=INK,
    )

# Inner track: bars grow from zero at the track's base; the full bar is track_full
ring = np.linspace(0, 2 * np.pi, 200)
for radius in (track_inner, track_outer):
    p.line(radius * np.cos(ring), radius * np.sin(ring), line_color=INK_SOFT, line_width=2, line_alpha=0.35)
for i, (start, end) in enumerate(segment_angles):
    if not np.isfinite(track_values[i]):
        continue
    bar_radius = track_inner + min(track_values[i] / track_full, 1.0) * (track_outer - track_inner)
    theta = np.linspace(start, end, 40)
    xs = np.concatenate([bar_radius * np.cos(theta), track_inner * np.cos(theta[::-1])])
    ys = np.concatenate([bar_radius * np.sin(theta), track_inner * np.sin(theta[::-1])])
    p.patches(
        xs=[xs],
        ys=[ys],
        fill_color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        line_color=INK_SOFT,
        line_width=1.5,
        alpha=0.9,
    )

# Captions below the circle: what the ribbon width and the inner bar mean
p.text(
    x=[0],
    y=[-1.20],
    text=["Ribbon width at each end: bicycle trips leaving that district on one day"],
    text_font_size="26pt",
    text_color=INK_SOFT,
    text_align="center",
    text_baseline="middle",
)
p.text(
    x=[0],
    y=[-1.31],
    text=[f"Inner bar: {TRACK.lower()}, full bar = {track_full:g}"],
    text_font_size="26pt",
    text_color=INK_SOFT,
    text_align="center",
    text_baseline="middle",
)

# Output
output_file(f"plot-{THEME}.html")
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={SIZE},{SIZE}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(SIZE, SIZE)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": SIZE, "height": SIZE, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
