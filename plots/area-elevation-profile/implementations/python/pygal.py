"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Landmark type colors: Imprint colors with semantic cues, in legend order
TYPE_COLORS = {
    "Town": "#4467A3",  # blue: settlement
    "Pass": "#BD8233",  # ochre: earthy col
    "Hut": "#C475FD",  # lavender: alpine shelter
    "Valley": "#99B314",  # lime: green valley floor
    "Summit": "#AE3030",  # matte red: highest point
}

# Constants
TITLE = "Alpine Traverse · area-elevation-profile · python · pygal · anyplot.ai"
N_SAMPLES = 200
SEED = 42

# Columns
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
LANDMARK = "Landmark"  # role: landmark_name
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name

# Landmark types by name (legend groups)
LANDMARK_KINDS = {
    "Alder Bridge": "Town",
    "Falcon Pass": "Pass",
    "Mill Creek": "Valley",
    "Mount Kestrel": "Summit",
    "Birch Hut": "Hut",
    "Raven Col": "Pass",
    "Pinewood": "Town",
}
LANDMARK_KM = [0, 25, 40, 55, 70, 85, 120]

# Data: 120 km hiking transect, synthetic terrain, seven landmarks sitting on sample rows
rng = np.random.default_rng(SEED)
distance = np.linspace(0, 120, N_SAMPLES)
terrain = (
    800
    + 600 * np.sin(distance * np.pi / 40) ** 2
    + 400 * np.sin(distance * np.pi / 25 + 1.2) ** 2
    + 300 * np.exp(-((distance - 55) ** 2) / 80)
    + 500 * np.exp(-((distance - 85) ** 2) / 120)
    - 200 * np.exp(-((distance - 30) ** 2) / 50)
)
elevation = np.maximum(terrain + rng.normal(0, 25, N_SAMPLES), 650)
names = np.full(N_SAMPLES, None, dtype=object)
names[[np.abs(distance - km).argmin() for km in LANDMARK_KM]] = list(LANDMARK_KINDS)
df = pd.DataFrame(
    {
        DISTANCE: distance,
        ELEVATION: elevation,
        LANDMARK: names,
        START_NAME: list(LANDMARK_KINDS)[0],
        END_NAME: list(LANDMARK_KINDS)[-1],
    }
)

# Plot
x_min, x_max = float(df[DISTANCE].min()), float(df[DISTANCE].max())
y_min, y_max = 550, 2100
y_ticks = list(range(600, y_max + 1, 300))
x_ticks = list(range(0, int(x_max) + 1, 20))

# Vertical exaggeration: horizontal metres per pixel over vertical metres per pixel
# on the plot area (about 2,900 x 1,200 px of the 3,200 x 1,800 canvas)
PLOT_W_PX, PLOT_H_PX = 2900, 1200
exaggeration = (PLOT_H_PX / (y_max - y_min)) / (PLOT_W_PX / ((x_max - x_min) * 1000))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], *TYPE_COLORS.values()),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=58,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=38,
    value_colors=(INK,) * 6,
    value_label_font_size=36,
    value_label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    opacity=0.55,
    opacity_hover=0.75,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    tooltip_font_size=32,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title=TITLE,
    x_title=f"{DISTANCE} · vertical exaggeration ~{exaggeration:.0f}×",
    y_title=ELEVATION,
    style=custom_style,
    fill=True,
    show_dots=False,
    stroke_style={"width": 4},
    show_y_guides=True,
    show_x_guides=False,
    legend_at_bottom=True,
    legend_box_size=34,
    truncate_legend=-1,
    value_formatter=lambda v: f"{v:,.0f} m",
    x_value_formatter=lambda v: f"{v:.0f} km",
    range=(y_min, y_max),
    xrange=(x_min - 7, x_max + 15),
    y_labels=y_ticks,
    x_labels=x_ticks,
    margin_left=80,
    margin_right=80,
    margin_top=50,
    margin_bottom=60,
    spacing=14,
    tooltip_fancy_mode=True,
    print_values=True,
    print_labels=True,
)

# Terrain silhouette: the filled profile through all samples, straight segments
chart.add(
    "Elevation profile",
    [
        {"value": (float(d), float(e)), "formatter": lambda _: ""}
        for d, e in zip(df[DISTANCE], df[ELEVATION], strict=True)
    ],
)

# Landmarks: one series per type; each landmark is a dot with its name and elevation,
# followed by a dashed drop line to the bottom of the plot; the path then runs along the
# bottom edge to the next landmark's drop line, hidden under the axis
for kind in TYPE_COLORS:
    points = []
    for _, row in df[df[LANDMARK].map(LANDMARK_KINDS) == kind].iterrows():
        x, y = float(row[DISTANCE]), float(row[ELEVATION])
        points.append({"value": (x, y), "label": f"{row[LANDMARK]} · {y:,.0f} m", "formatter": lambda _: ""})
        points.append({"value": (x, y_min), "label": "", "formatter": lambda _: "", "node": {"r": 0}})
        points.insert(-2, points[-1])
    chart.add(kind, points, fill=False, show_dots=True, dots_size=18, stroke_style={"width": 3, "dasharray": "12, 8"})

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
