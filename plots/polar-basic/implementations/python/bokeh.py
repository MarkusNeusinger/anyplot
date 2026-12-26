"""anyplot.ai
polar-basic: Basic Polar Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Prevent this file (bokeh.py) from shadowing the installed bokeh package
_here = os.path.normpath(os.path.abspath(os.path.dirname(__file__)))
sys.path = [p for p in sys.path if os.path.normpath(os.path.abspath(p or ".")) != _here]

import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bokeh.io import output_file, save  # noqa: E402
from bokeh.models import ColumnDataSource, HoverTool, TapTool  # noqa: E402
from bokeh.plotting import figure  # noqa: E402
from selenium import webdriver  # noqa: E402
from selenium.webdriver.chrome.options import Options  # noqa: E402


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # Imprint palette position 1 — ALWAYS first series

IMPL_DIR = os.path.dirname(os.path.abspath(__file__))

# Constants
RING_COUNT = 4  # about this many rings; the step is rounded to 1, 2 or 5 times a power of ten
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]  # every 45 degrees, clockwise from the top

# Columns: set these to your table's column names
BEARING = "Bearing (°)"  # role: theta
DISTANCE = "Distance from parent (m)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("seedlings.csv")
# 60 invented seedlings around a parent maple: most land close, a thinning tail drifts northeast
rng = np.random.default_rng(7)
n_seedlings = 60
distance = 2 + 83 * rng.random(n_seedlings) ** 2.6
bearing = np.where(
    (distance > 20) & (rng.random(n_seedlings) < 0.85),
    rng.normal(45, 28, n_seedlings),
    rng.uniform(0, 360, n_seedlings),
)
df = pd.DataFrame({BEARING: bearing % 360, DISTANCE: distance.round(1)})

# Plot: reads only df and the constants above
# Bokeh has no native polar projection — convert to Cartesian manually.
# North sits at the top and bearings advance clockwise, like a compass; the center is zero metres.
angle = np.pi / 2 - np.deg2rad(df[BEARING])
plot_df = pd.DataFrame(
    {
        "x": df[DISTANCE] * np.cos(angle),
        "y": df[DISTANCE] * np.sin(angle),
        "bearing_text": df[BEARING].map(lambda b: f"Bearing {b:.0f}°"),
        "distance_text": df[DISTANCE].map(lambda d: f"{d:.1f} m"),
    }
)
source = ColumnDataSource(plot_df)

# Square canvas suits the chart's radial symmetry
raw_step = df[DISTANCE].max() / RING_COUNT
magnitude = 10 ** np.floor(np.log10(raw_step))
ring_step = magnitude * max(m for m in (1, 2, 5, 10) if m * magnitude <= raw_step)
max_radius = np.ceil(df[DISTANCE].max() / ring_step) * ring_step
label_r = max_radius * 1.08
canvas_limit = max_radius * 1.2

p = figure(
    width=2400,
    height=2400,
    title="Seedling Distance from Parent Maple (m) · polar-basic · python · bokeh · anyplot.ai",
    x_range=(-canvas_limit, canvas_limit),
    y_range=(-canvas_limit, canvas_limit),
    match_aspect=True,
    toolbar_location=None,
    min_border=60,
)

# Ring labels sit on the ring in the direction whose labels stay farthest from every
# point; candidates keep clear of the compass spokes.
grid_radii = np.arange(ring_step, max_radius + ring_step / 2, ring_step)
candidates = np.array([b for b in range(0, 360, 5) if min(b % 45, 45 - b % 45) > 7])
cand_angle = np.pi / 2 - np.deg2rad(candidates)
label_x = grid_radii[None, :] * np.cos(cand_angle)[:, None]
label_y = grid_radii[None, :] * np.sin(cand_angle)[:, None]
gap = np.hypot(label_x[:, :, None] - plot_df["x"].to_numpy(), label_y[:, :, None] - plot_df["y"].to_numpy())
label_angle = cand_angle[np.argmax(gap.min(axis=(1, 2)))]

circle_theta = np.linspace(0, 2 * np.pi, 240)
for r in grid_radii:
    p.line(r * np.cos(circle_theta), r * np.sin(circle_theta), line_color=INK, line_width=3, line_alpha=0.22)
p.text(
    x=grid_radii * np.cos(label_angle),
    y=grid_radii * np.sin(label_angle),
    text=[f"{r:.0f} m" for r in grid_radii],
    text_align="center",
    text_baseline="middle",
    text_font_size="34pt",
    text_color=INK_MUTED,
    background_fill_color=PAGE_BG,
    background_fill_alpha=0.9,
)

# Compass spokes + direction labels
for i, name in enumerate(COMPASS):
    a = np.pi / 2 - i * np.pi / 4
    p.line([0, max_radius * np.cos(a)], [0, max_radius * np.sin(a)], line_color=INK, line_width=3, line_alpha=0.22)
    p.text(
        x=[label_r * np.cos(a)],
        y=[label_r * np.sin(a)],
        text=[name],
        text_align="center",
        text_baseline="middle",
        text_font_size="34pt",
        text_color=INK_SOFT,
    )

# Loose points, no line: each seedling at its own bearing and distance
points = p.scatter(
    x="x",
    y="y",
    source=source,
    size=26,
    color=BRAND,
    fill_alpha=0.85,
    line_color=PAGE_BG,
    line_width=2,
    # TapTool selection styling — clicking a seedling makes it pop, dims the rest
    selection_fill_color=IMPRINT_PALETTE[3],
    selection_line_color=INK,
    nonselection_fill_alpha=0.55,
    nonselection_line_alpha=0.55,
)

hover_text = "<div style='font-size:34pt'>@bearing_text</div><div style='font-size:34pt'>@distance_text</div>"
p.add_tools(HoverTool(renderers=[points], tooltips=hover_text))
p.add_tools(TapTool(renderers=[points]))

# Style
p.title.text_font_size = "36pt"
p.title.align = "center"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# Save — HTML (interactive, with hover) + PNG (headless Chrome screenshot)
output_file(
    os.path.join(IMPL_DIR, f"plot-{THEME}.html"),
    title="Seedling Distance from Parent Maple (m) · polar-basic · python · bokeh · anyplot.ai",
)
save(p)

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
driver.get(f"file://{Path(os.path.join(IMPL_DIR, f'plot-{THEME}.html')).resolve()}")
# headless Chrome's --window-size sets the OUTER window; pin the viewport via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# paint the page in the theme colour so the anti-aliased canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(os.path.join(IMPL_DIR, f"plot-{THEME}.png"))
driver.quit()
