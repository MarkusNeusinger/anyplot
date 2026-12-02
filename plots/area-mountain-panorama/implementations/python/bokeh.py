""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


# Remove script's own directory from sys.path to prevent self-shadowing
# (this file is named bokeh.py; without this, `import bokeh` would find itself)
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, SingleIntervalTicker
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Atmospheric sky gradient endpoints per theme
SKY_TOP = "#4A8EC4" if THEME == "light" else "#081424"
SKY_HORIZON = "#D4EBF7" if THEME == "light" else "#1C2E45"

# Constants
SKY_STEPS = 60  # stacked quads that build the sky gradient

# Columns: set these to your table's column names
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAKS = "Summit"  # role: peaks
NAME = "Peak"  # role: name
FOCAL = "Focal peak"  # role: extra

# Data: replace this block with your own skyline table, for example df = pd.read_csv("skyline.csv");
# summit rows carry PEAKS=True and a NAME, the anchor summit also FOCAL=True
# Wallis (Valais, Switzerland) summit panorama, ordered W -> E
summits = [
    ("Weisshorn", 8, 4506),
    ("Zinalrothorn", 20, 4221),
    ("Ober Gabelhorn", 31, 4063),
    ("Dent Blanche", 42, 4358),
    ("Matterhorn", 58, 4478),
    ("Breithorn", 72, 4164),
    ("Pollux", 81, 4092),
    ("Castor", 89, 4223),
    ("Liskamm", 97, 4527),
    ("Dufourspitze", 109, 4634),
    ("Strahlhorn", 121, 4190),
    ("Rimpfischhorn", 132, 4199),
    ("Allalinhorn", 142, 4027),
    ("Alphubel", 152, 4206),
    ("Täschhorn", 162, 4491),
    ("Dom", 174, 4545),
]
anchor = "Matterhorn"

# Control points: summits alternating with saddles (cols)
np.random.seed(42)
ctrl_x = [-3.0]
ctrl_y = [3250.0]
ctrl_name = [None]
for i, (summit, ang, el) in enumerate(summits):
    ctrl_x.append(float(ang))
    ctrl_y.append(float(el))
    ctrl_name.append(summit)
    if i < len(summits) - 1:
        next_ang = summits[i + 1][1]
        next_el = summits[i + 1][2]
        col_ang = (ang + next_ang) / 2 + np.random.uniform(-1.2, 1.2)
        col_drop = np.random.uniform(420, 820)
        ctrl_x.append(float(col_ang))
        ctrl_y.append(min(el, next_el) - col_drop)
        ctrl_name.append(None)
ctrl_x.append(184.0)
ctrl_y.append(3350.0)
ctrl_name.append(None)

# Piecewise-linear ridgeline with fractal jitter: sharp triangular peaks.
# Linear interpolation (not smoothstep) keeps pointed apexes; tapered Gaussian
# noise adds rocky texture and leaves the exact summit and col samples clean.
ridge_x, ridge_y, ridge_name = [], [], []
for i in range(len(ctrl_x) - 1):
    n = 80
    last = i == len(ctrl_x) - 2
    t = np.linspace(0.0, 1.0, n, endpoint=last)
    y_linear = ctrl_y[i] + (ctrl_y[i + 1] - ctrl_y[i]) * t
    jitter_scale = 28 * np.sqrt(abs(ctrl_x[i + 1] - ctrl_x[i]) / 8.0)
    jitter = np.random.normal(0, jitter_scale, n) * np.sin(np.pi * t)
    ridge_x.append(ctrl_x[i] + (ctrl_x[i + 1] - ctrl_x[i]) * t)
    ridge_y.append(y_linear + jitter)
    names = [None] * len(t)
    names[0] = ctrl_name[i]
    ridge_name.append(names)

df = pd.DataFrame(
    {
        ANGLE: np.concatenate(ridge_x),
        ELEVATION: np.concatenate(ridge_y),
        NAME: [name for names in ridge_name for name in names],
    }
)
df[PEAKS] = df[NAME].notna()
df[FOCAL] = df[NAME] == anchor

# Plot: reads only df and the constants above
summit_rows = df[df[PEAKS]].reset_index(drop=True)
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
y_floor = np.floor((df[ELEVATION].min() - 700) / 500) * 500
y_top = np.ceil(summit_rows[ELEVATION].max() * 1.21 / 100) * 100

# Anchor silhouette polygon at the y-floor
poly_x = np.concatenate([[x_min], df[ANGLE], [x_max]])
poly_y = np.concatenate([[y_floor], df[ELEVATION], [y_floor]])

# 4 label tiers above the highest summit; the 3-previous penalty cycles them evenly
LEVEL_TIERS = [summit_rows[ELEVATION].max() + 250 + 160 * k for k in range(4)]
tier_assignments = []
for i in range(len(summit_rows)):
    prev_tier = tier_assignments[i - 1] if i > 0 else -1
    prev2_tier = tier_assignments[i - 2] if i > 1 else -1
    prev3_tier = tier_assignments[i - 3] if i > 2 else -1
    scores = []
    for t_idx in range(4):
        penalty = 0
        if t_idx == prev_tier:
            penalty += 4
        if t_idx == prev2_tier:
            penalty += 2
        if t_idx == prev3_tier:
            penalty += 1
        scores.append(penalty)
    tier_assignments.append(int(np.argmin(scores)))

# Canvas — hard rule: 3200×1800 landscape
W, H = 3200, 1800

p = figure(
    width=W,
    height=H,
    title="Wallis 4000ers · area-mountain-panorama · python · bokeh · anyplot.ai",
    y_axis_label=ELEVATION,
    x_range=(x_min, x_max),
    y_range=(y_floor, y_top),
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,  # disable toolbar — adds ~30-50px above canvas in PNG
    min_border_bottom=60,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
)


def _lerp_hex(c0, c1, t):
    r0, g0, b0 = [int(c0[j : j + 2], 16) for j in (1, 3, 5)]
    r1, g1, b1 = [int(c1[j : j + 2], 16) for j in (1, 3, 5)]
    return "#{:02X}{:02X}{:02X}".format(int(r0 + t * (r1 - r0)), int(g0 + t * (g1 - g0)), int(b0 + t * (b1 - b0)))


# Atmospheric sky gradient — drawn first so mountain silhouette overlaps correctly
for k in range(SKY_STEPS):
    t0, t1 = k / SKY_STEPS, (k + 1) / SKY_STEPS
    y0 = y_floor + t0 * (y_top - y_floor)
    y1 = y_floor + t1 * (y_top - y_floor)
    color = _lerp_hex(SKY_HORIZON, SKY_TOP, t0)
    p.quad(top=[y1], bottom=[y0], left=[x_min], right=[x_max], color=color, line_color=None)

# Mountain silhouette — Imprint palette position 1 (brand green, always first series)
p.patch(poly_x, poly_y, fill_color=BRAND, line_color=BRAND, line_width=2)

# Peak labels, leader lines, summit dots
labels = []

for i, row in summit_rows.iterrows():
    name, ang, el = row[NAME], row[ANGLE], row[ELEVATION]
    label_y = LEVEL_TIERS[tier_assignments[i]]
    is_focal = bool(row[FOCAL])
    leader_color = INK if is_focal else INK_SOFT
    leader_alpha = 0.9 if is_focal else 0.55
    leader_width = 3.0 if is_focal else 1.8

    p.line(
        [ang, ang], [el + 25, label_y - 90], line_color=leader_color, line_alpha=leader_alpha, line_width=leader_width
    )

    dot_size = 28 if is_focal else 20
    p.scatter([ang], [el], size=dot_size, fill_color=INK if is_focal else INK_SOFT, line_color=PAGE_BG, line_width=2)

    labels.append(
        Label(
            x=ang,
            y=label_y + 55,
            text=name,
            text_color=INK,
            text_font_size="26pt" if is_focal else "21pt",
            text_font_style="bold" if is_focal else "normal",
            text_align="center",
            text_baseline="bottom",
        )
    )
    labels.append(
        Label(
            x=ang,
            y=label_y + 30,
            text=f"{el:,.0f} m",
            text_color=INK_SOFT,
            text_font_size="18pt",
            text_align="center",
            text_baseline="top",
        )
    )

# Anchor-summit callout, placed under its apex
for _, row in summit_rows[summit_rows[FOCAL]].iterrows():
    labels.append(
        Label(
            x=row[ANGLE] + 1.5,
            y=row[ELEVATION] + 60,
            text=f"focal peak · {row[ELEVATION]:,.0f} m a.s.l.",
            text_color=INK,
            text_font_size="19pt",
            text_font_style="italic",
            text_align="left",
            text_baseline="bottom",
        )
    )

for lbl in labels:
    p.add_layout(lbl)

# HoverTool — invisible hit targets at each summit for interactive HTML artifact
peak_source = ColumnDataSource(summit_rows)
hover_targets = p.scatter(ANGLE, ELEVATION, source=peak_source, size=30, fill_alpha=0.0, line_alpha=0.0)
p.add_tools(
    HoverTool(
        renderers=[hover_targets],
        tooltips=[(NAME, f"@{{{NAME}}}"), (ELEVATION, f"@{{{ELEVATION}}}{{0,0}}"), (ANGLE, f"@{{{ANGLE}}}")],
    )
)

# Typography — per bokeh.md sizing for 3200×1800
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.title.align = "center"

p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_color = INK
p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.yaxis.minor_tick_line_color = None
p.yaxis.ticker = SingleIntervalTicker(interval=500)
p.yaxis.axis_label_standoff = 18

# Hide x-axis — bearing angles would clutter the panorama silhouette
p.xaxis.visible = False

# Grid: y-only, very subtle
p.outline_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Save interactive HTML (required catalog artifact)
html_path = Path(f"plot-{THEME}.html")
output_file(str(html_path), title="Wallis 4000ers · area-mountain-panorama · python · bokeh · anyplot.ai")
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
