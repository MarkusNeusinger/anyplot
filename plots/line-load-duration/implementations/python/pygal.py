""" anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: pygal 3.1.3 | Python 3.14.10
Quality: 86/100 | Updated: 2026-11-30
"""

import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
PEAK_SHARE = 0.15  # the top 15% of hours form the peak region
BASE_SHARE = 0.40  # the bottom 40% of hours form the base region

# Columns: set these to your table's column names
HOUR = "Hours of Year (ranked by demand)"  # role: hour
LOAD = "Power Demand (MW)"  # role: load_mw

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
# Synthetic annual hourly load profile for a mid-sized utility (peak ~1200 MW, base ~400 MW)
np.random.seed(42)
n_hours = 8760
hour_of_year = np.arange(n_hours)
day_of_year = hour_of_year / 24.0
hour_of_day = hour_of_year % 24
seasonal = 150 * np.sin(2 * np.pi * (day_of_year - 45) / 365) + 80 * np.sin(4 * np.pi * day_of_year / 365)
daily = 120 * np.sin(np.pi * (hour_of_day - 6) / 16)
daily[hour_of_day < 6] = -80
daily[hour_of_day > 22] = -60
raw_load = 800 + seasonal + daily + np.random.normal(0, 40, n_hours)
raw_load = np.clip(raw_load, 360, 1260)
df = pd.DataFrame({HOUR: hour_of_year, LOAD: np.sort(raw_load)[::-1]})

# Plot: reads only df and the constants above
load_mw = df[LOAD].dropna().to_numpy()  # a missing hour is skipped, never zero-filled
hours = len(load_mw)
peak_end = int(PEAK_SHARE * hours)
base_start = int((1 - BASE_SHARE) * hours)

# Capacity tiers rounded to the nearest 50 MW for clean engineering labels
intermediate_capacity = int(round(float(load_mw[peak_end]) / 50) * 50)
base_capacity = int(round(float(load_mw[base_start]) / 50) * 50)
peak_capacity = int(np.ceil(load_mw.max() / 50) * 50)
y_top = peak_capacity * 1.1

# Total energy: area under the curve, MW-hours to TWh
total_energy_twh = np.trapezoid(load_mw) / 1e6

# Downsample for SVG performance (8760 points are too heavy)
step = 15
indices = list(range(0, hours, step))
if indices[-1] != hours - 1:
    indices.append(hours - 1)
load_sampled = [float(load_mw[i]) for i in indices]

# Three regions as (hour, load) points; the boundary point is shared for continuity
points = list(zip(indices, load_sampled, strict=True))
peak_pts = [(h, v) for h, v in points if h <= peak_end]
inter_pts = [(h, v) for h, v in points if peak_end <= h <= base_start]
base_pts = [(h, v) for h, v in points if h >= base_start]

# Title
title_str = "Load Duration Curve · line-load-duration · python · pygal · anyplot.ai"
n_chars = len(title_str)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_font_size = max(44, round(66 * ratio))

# Style
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    legend_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    major_label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    value_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    stroke_width=3,
    opacity=0.55,
    opacity_hover=0.75,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="4,4",
)

# Chart
chart = pygal.XY(
    width=3200,
    height=1800,
    title=title_str,
    x_title=HOUR,
    y_title=LOAD,
    style=custom_style,
    fill=True,
    show_dots=False,
    stroke_style={"width": 3},
    show_y_guides=True,
    show_x_guides=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=24,
    value_formatter=lambda x: f"{x:,.0f} MW" if x else "",
    min_scale=4,
    max_scale=8,
    margin_bottom=140,
    margin_left=160,
    margin_right=140,
    margin_top=60,
    range=(0, y_top),
    xrange=(0, hours - 1),
    truncate_label=10,
)

# Load regions (filled)
chart.add(f"Peak Load (0–{peak_end} hrs)", peak_pts, fill=True, stroke_style={"width": 3})
chart.add(f"Intermediate ({peak_end}–{base_start} hrs)", inter_pts, fill=True, stroke_style={"width": 3})
chart.add(f"Base Load ({base_start}–{hours} hrs)", base_pts, fill=True, stroke_style={"width": 3})

# Capacity tiers as dashed reference lines
tiers = [
    (f"Base Capacity ({base_capacity} MW)", base_capacity),
    (f"Intermediate Capacity ({intermediate_capacity} MW)", intermediate_capacity),
    (f"Peak Capacity ({peak_capacity} MW)", peak_capacity),
]
for label, level in tiers:
    chart.add(
        label,
        [(0, level), (hours - 1, level)],
        fill=False,
        show_dots=False,
        stroke_style={"width": 6, "dasharray": "16, 8"},
    )

# X-axis ticks at thousands of hours, plus the final hour
chart.x_labels = [*range(0, hours, 1000), hours - 1]
chart.x_value_formatter = lambda x: str(hours) if x == hours - 1 else f"{x:.0f}"

# Region labels and the energy annotation are SVG <text> nodes added after pygal renders.
# Approximate data area on the 3200x1800 canvas, from the margins and axis text:
_XL, _XR = 450, 3055
_YT, _YB = 190, 1360
_XW, _YH = _XR - _XL, _YB - _YT


def _sx(hour_frac):
    """Hour fraction [0,1] to SVG x coordinate."""
    return _XL + hour_frac * _XW


def _sy(mw):
    """MW value to SVG y coordinate (y grows downward)."""
    return _YT + (1.0 - mw / y_top) * _YH


def _ann(x, y, text, anchor="middle"):
    """SVG <text> with a page-colored halo so it reads on the fills in both themes."""
    return (
        f'<text x="{x:.0f}" y="{y:.0f}" '
        f'font-family="DejaVu Sans,Helvetica,Arial,sans-serif" '
        f'font-size="52" font-weight="bold" '
        f'fill="{INK}" stroke="{PAGE_BG}" stroke-width="8" paint-order="stroke fill" '
        f'text-anchor="{anchor}">{text}</text>'
    )


svg_bytes = chart.render()
svg_str = svg_bytes.decode("utf-8")

# Each label sits at the midpoint of its region, at a height inside the fill
inter_mid = ((peak_end + base_start) / 2) / hours
base_mid = ((base_start + hours) / 2) / hours
peak_y = base_capacity * 0.6
inter_y = base_capacity + (intermediate_capacity - base_capacity) * 0.4
base_y = load_mw[base_start:].min() * 0.5

annotations = "\n".join(
    [
        _ann(_XL + 75, _sy(peak_y), "Peak Load", "start"),
        _ann(_sx(inter_mid), _sy(inter_y), "Intermediate"),
        _ann(_sx(base_mid), _sy(base_y), "Base Load"),
        _ann(_XR - 20, _sy(peak_capacity) + 85, f"Annual Energy: {total_energy_twh:.1f} TWh", "end"),
    ]
)

cut = svg_str.rfind("</svg>")
svg_modified = svg_str[:cut] + annotations + "\n</svg>"

# Save: PNG from the annotated SVG, HTML from pygal's interactive SVG
cairosvg.svg2png(bytestring=svg_modified.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_bytes)
