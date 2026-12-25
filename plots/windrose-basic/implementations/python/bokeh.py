"""anyplot.ai
windrose-basic: Wind Rose Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend, LegendItem, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp (marks stops), sampled at one step per ordered speed bin
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]  # 8 sectors of 45 degrees, clockwise from north
SPEED_EDGES = [0, 3, 6, 9, 12]  # m/s; the last bin is open-ended
RING_STEP = 5  # percent between frequency rings

# Columns: set these to your table's column names
DIRECTION = "Wind direction (degrees)"  # role: direction
SPEED = "Wind speed (m/s)"  # role: speed

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# One invented year of hourly winds on an open plain: S and NW blow in about a quarter of the hours
np.random.seed(42)
n_observations = 365 * 24
direction_weights = [0.12, 0.03, 0.03, 0.10, 0.24, 0.12, 0.12, 0.24]  # N, NE, E, SE, S, SW, W, NW
sector_edges = np.round(np.cumsum(direction_weights) * n_observations).astype(int)
sector = np.repeat(np.arange(len(direction_weights)), np.diff(sector_edges, prepend=0))
speed_scale = np.where(sector == 7, 8.0, 5.2)  # NW carries the strong winds
df = pd.DataFrame(
    {
        DIRECTION: (sector * 45 + np.random.uniform(-22.5, 22.5, n_observations)) % 360,
        SPEED: np.random.weibull(2.2, n_observations) * speed_scale,
    }
)

# Plot: reads only df and the constants above
n_sectors = len(COMPASS)
sector_width = 2 * np.pi / n_sectors
# Sector k is centred on k * 45 degrees, so north spans 337.5 to 22.5
obs = df[[DIRECTION, SPEED]].dropna()  # a row with a missing value cannot be placed in a bin
dir_indices = (((obs[DIRECTION] + 180 / n_sectors) % 360) // (360 / n_sectors)).astype(int).to_numpy()
speed_indices = np.digitize(obs[SPEED].to_numpy(), SPEED_EDGES) - 1
n_bins = len(SPEED_EDGES)
speed_colors = [ramp_color(SEQ_MARKS, k / (n_bins - 1)) for k in range(n_bins)]  # calm to strong
speed_labels = [f"{lo}-{hi} m/s" for lo, hi in zip(SPEED_EDGES[:-1], SPEED_EDGES[1:], strict=True)] + [
    f">{SPEED_EDGES[-1]} m/s"
]

# Percentage of all observations per direction/speed bin
frequencies = np.zeros((n_sectors, n_bins))
np.add.at(frequencies, (dir_indices, speed_indices), 1)
frequencies = frequencies / len(obs) * 100

# Stack each direction's speed bins from the center outward
center_angles = np.pi / 2 - np.arange(n_sectors) * sector_width  # North = up, clockwise
outer_radii = np.cumsum(frequencies, axis=1)
inner_radii = outer_radii - frequencies
max_ring = int(np.ceil(outer_radii[:, -1].max() / RING_STEP)) * RING_STEP
rings = list(range(RING_STEP, max_ring + 1, RING_STEP))
label_radius = max_ring + RING_STEP
extent = label_radius * 7 / 6

# Create figure - square format for polar-like display
p = figure(
    width=2400,
    height=2400,
    title="windrose-basic · python · bokeh · anyplot.ai",
    x_range=(-extent, extent),
    y_range=(-extent, extent),
    match_aspect=True,  # keep wedges/circles round even though the legend eats frame width
    tools="",
    toolbar_location=None,
    min_border_right=100,
)
p.add_layout(
    Title(text="Wind from each direction (% of hours)", text_font_size="34pt", text_color=INK_SOFT, align="center"),
    "above",
)

# Style title and overall appearance
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

# Theme-adaptive background
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Hide axes for polar plot
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# Concentric frequency rings (grid sits below the data)
theta_circle = np.linspace(0, 2 * np.pi, 100)
for radius in rings:
    p.line(
        radius * np.cos(theta_circle),
        radius * np.sin(theta_circle),
        line_color=INK_SOFT,
        line_width=1.5,
        line_alpha=0.2,
    )

# Direction spokes (grid sits below the data)
for angle in center_angles:
    p.line(
        [0, (max_ring + 3) * np.cos(angle)],
        [0, (max_ring + 3) * np.sin(angle)],
        line_color=INK_SOFT,
        line_width=1.5,
        line_alpha=0.15,
    )

# One vectorized annular_wedge glyph per speed bin, spanning all directions
legend_items = []
wedge_renderers = []
gap = 0.02  # radians of separation between neighboring direction sectors
for speed_idx in range(n_bins):
    source = ColumnDataSource(
        data={
            "inner_radius": inner_radii[:, speed_idx],
            "outer_radius": outer_radii[:, speed_idx],
            "start_angle": center_angles - sector_width / 2 + gap,
            "end_angle": center_angles + sector_width / 2 - gap,
            "tip": [
                f"{d}, {speed_labels[speed_idx]}: {f:.1f}%"
                for d, f in zip(COMPASS, frequencies[:, speed_idx], strict=True)
            ],
        }
    )
    renderer = p.annular_wedge(
        x=0,
        y=0,
        inner_radius="inner_radius",
        outer_radius="outer_radius",
        start_angle="start_angle",
        end_angle="end_angle",
        source=source,
        fill_color=speed_colors[speed_idx],
        fill_alpha=0.85,
        line_color=PAGE_BG,
        line_width=1.5,
    )
    legend_items.append(LegendItem(label=speed_labels[speed_idx], renderers=[renderer]))
    wedge_renderers.append(renderer)

p.add_tools(
    HoverTool(
        renderers=wedge_renderers,
        tooltips='<div style="font-size: 34pt; padding: 6px">@tip</div>',
        point_policy="follow_mouse",
    )
)

# Frequency and direction labels are added last so they render on top of the wedges
# (the ring labels stand upright on their rings, on the line between the NE and E sectors)
ring_label_angle = np.pi / 8  # between NE (45 degrees) and E (0 degrees)
for radius in rings:
    p.text(
        x=[radius * np.cos(ring_label_angle)],
        y=[radius * np.sin(ring_label_angle)],
        text=[f"{radius}%"],
        text_font_size="34pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
        background_fill_color=PAGE_BG,
    )

for angle, label in zip(center_angles, COMPASS, strict=True):
    p.text(
        x=[label_radius * np.cos(angle)],
        y=[label_radius * np.sin(angle)],
        text=[label],
        text_font_size="42pt",
        text_font_style="bold",
        text_color=INK,
        text_align="center",
        text_baseline="middle",
    )

# Legend with theme-adaptive styling
legend = Legend(
    items=legend_items,
    location="center",
    title=SPEED,
    title_text_font_size="34pt",
    title_text_color=INK_SOFT,
    title_text_font_style="normal",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    spacing=14,
    padding=20,
    margin=60,
    background_fill_alpha=0.95,
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
    border_line_width=2,
)
p.add_layout(legend, "right")

# Save as HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — Selenium 4 / Selenium Manager auto-resolves a working driver
W, H = 2400, 2400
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
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# headless Chrome's --window-size sets the OUTER window, which still reserves a
# phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
