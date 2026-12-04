"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os
import re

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
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Landmark types carry semantic Imprint colors, with a palette fallback for other types
SEMANTIC = {"summit": "#AE3030", "pass": "#BD8233", "hut": "#C475FD", "valley": "#99B314", "town": "#4467A3"}

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name
LANDMARK_TYPE = "Landmark type"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# One row per sample along the transect; the landmark columns are empty except where a landmark sits.
np.random.seed(42)
distance_km = np.linspace(0, 120, 200)
terrain = (
    800
    + 600 * np.sin(distance_km * np.pi / 40) ** 2
    + 400 * np.sin(distance_km * np.pi / 25 + 1.2) ** 2
    + 300 * np.exp(-((distance_km - 55) ** 2) / 80)
    + 500 * np.exp(-((distance_km - 85) ** 2) / 120)
    - 200 * np.exp(-((distance_km - 30) ** 2) / 50)
)
elevation_m = np.maximum(terrain + np.random.normal(0, 25, len(distance_km)), 650)

landmark_name = np.full(len(distance_km), None, dtype=object)
landmark_type = np.full(len(distance_km), None, dtype=object)
for name, kind, km in [
    ("Talstation", "town", 0),
    ("Rotsattel", "pass", 22),
    ("Seetal", "valley", 38),
    ("Falkenhorn", "summit", 55),
    ("Birkenalp Hut", "hut", 72),
    ("Schwarzjoch", "pass", 85),
    ("Weiler Ost", "town", 120),
]:
    row = np.abs(distance_km - km).argmin()
    landmark_name[row], landmark_type[row] = name, kind

named = [n for n in landmark_name if n is not None]
df = pd.DataFrame(
    {
        DISTANCE: distance_km,
        ELEVATION: elevation_m,
        START_NAME: named[0],
        END_NAME: named[-1],
        LANDMARK: landmark_name,
        LANDMARK_TYPE: landmark_type,
    }
)

# Plot: reads only df and the constants above
marks = df.dropna(subset=[LANDMARK])
types = list(dict.fromkeys(marks[LANDMARK_TYPE]))
type_color = {kind: SEMANTIC.get(kind, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, kind in enumerate(types)}
landmark_colors = [type_color[kind] for kind in marks[LANDMARK_TYPE]]

x_max = df[DISTANCE].max()
x_pad = 0.15 * (x_max - df[DISTANCE].min())
y_step = 200
y_low = int(np.floor((df[ELEVATION].min() - 100) / y_step)) * y_step
y_high = int(np.ceil((df[ELEVATION].max() + 380) / y_step)) * y_step

TITLE = "Alpine Traverse · area-elevation-profile · python · pygal · anyplot.ai"
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=[IMPRINT_PALETTE[0], *landmark_colors],
    font_family=font,
    title_font_family=font,
    label_font_family=font,
    major_label_font_family=font,
    value_font_family=font,
    legend_font_family=font,
    tooltip_font_family=font,
    title_font_size=min(66, round(66 * 67 / len(TITLE))),
    label_font_size=44,
    major_label_font_size=44,
    value_colors=[INK] * (len(landmark_colors) + 1),
    value_font_size=38,
    value_label_font_size=38,
    value_label_font_family=font,
    legend_font_size=44,
    tooltip_font_size=32,
    opacity=0.70,
    opacity_hover=0.85,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    tooltip_border_radius=8,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title=TITLE,
    x_title=DISTANCE,
    y_title=ELEVATION,
    style=custom_style,
    fill=True,
    show_dots=False,
    stroke_style={"width": 4},
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_box_size=30,
    truncate_legend=-1,
    value_formatter=lambda v: f"{v:,.0f} m",
    x_value_formatter=lambda v: f"{v:.0f}",
    range=(y_low, y_high),
    xrange=(df[DISTANCE].min() - x_pad, x_max + x_pad),
    x_labels=list(range(0, int(x_max) + 1, 20)),
    y_labels=list(range(y_low, y_high + 1, y_step)),
    show_minor_x_labels=True,
    show_minor_y_labels=True,
    print_labels=True,
    margin_left=90,
    margin_right=90,
    margin_top=50,
    margin_bottom=90,
    tooltip_fancy_mode=True,
)

# Profile: straight segments through every sample, filled down to the floor of the plot
chart.add(
    "Elevation profile",
    [{"value": (d, e), "label": f"{d:.1f} km, {e:,.0f} m"} for d, e in zip(df[DISTANCE], df[ELEVATION], strict=True)],
)

# Landmarks: one series each, a dashed drop line from the floor to the profile ending in a labelled dot
for d, e, name in zip(marks[DISTANCE], marks[ELEVATION], marks[LANDMARK], strict=True):
    chart.add(
        name,
        [{"value": (d, y_low), "node": {"r": 0}}, {"value": (d, e), "label": f"{name}, {e:,.0f} m"}],
        fill=False,
        show_dots=True,
        dots_size=16,
        stroke_style={"width": 5, "dasharray": "14,8"},
    )

# Vertical exaggeration: measured from the drawn plot area, then stated on the x axis title
y_guides = re.findall(r'd="M[\d.]+ ([\d.]+) h([\d.]+)" class="[^"]*guide', chart.render().decode())
plot_height_px = max(float(y) for y, _ in y_guides) - min(float(y) for y, _ in y_guides)
plot_width_px = max(float(w) for _, w in y_guides)
span_x_m = (x_max - df[DISTANCE].min() + 2 * x_pad) * 1000
exaggeration = (span_x_m / plot_width_px) / ((y_high - y_low) / plot_height_px)
chart.x_title = f"{DISTANCE} · vertical exaggeration ≈ {round(exaggeration)}×"

chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
