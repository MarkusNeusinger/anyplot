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


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Landmark type colors — Imprint palette with semantic cues
TYPE_COLORS = {
    "summit": "#AE3030",  # matte red — elevation peak, highest difficulty
    "pass": "#BD8233",  # ochre — earthy mountain col
    "hut": "#C475FD",  # lavender — alpine shelter, distinctive
    "valley": "#99B314",  # lime — green valley floor
    "town": "#4467A3",  # blue — settlement / trailhead
}

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK_NAME = "Landmark"  # role: landmark_name
LANDMARK_TYPE = "Landmark type"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Alpine hiking trail elevation profile (120 km transect), landmarks on their nearest sample
np.random.seed(42)
km = np.linspace(0, 120, 200)
terrain = (
    800
    + 600 * np.sin(km * np.pi / 40) ** 2
    + 400 * np.sin(km * np.pi / 25 + 1.2) ** 2
    + 300 * np.exp(-((km - 55) ** 2) / 80)
    + 500 * np.exp(-((km - 85) ** 2) / 120)
    - 200 * np.exp(-((km - 30) ** 2) / 50)
)
elev = np.maximum(terrain + np.random.normal(0, 25, len(km)), 650)
landmark_names = [None] * len(km)
landmark_types = [None] * len(km)
for name, at_km, kind in [
    ("Grindelwald", 0, "town"),
    ("Kleine Scheidegg", 22, "pass"),
    ("Lauterbrunnen", 38, "valley"),
    ("Mürren", 55, "summit"),
    ("Blüemlisalp Hut", 72, "hut"),
    ("Hohtürli Pass", 85, "pass"),
    ("Kandersteg", 120, "town"),
]:
    i = int(np.argmin(np.abs(km - at_km)))
    landmark_names[i], landmark_types[i] = name, kind
df = pd.DataFrame(
    {
        DISTANCE: km,
        ELEVATION: elev,
        START_NAME: "Grindelwald",
        END_NAME: "Kandersteg",
        LANDMARK_NAME: landmark_names,
        LANDMARK_TYPE: landmark_types,
    }
)

# Plot
marked = df[df[LANDMARK_NAME].notna()].sort_values(DISTANCE)
landmarks = [
    {"name": r[LANDMARK_NAME], "km": float(r[DISTANCE]), "elev": float(r[ELEVATION]), "type": r[LANDMARK_TYPE]}
    for _, r in marked.iterrows()
]
y_lo = float(np.floor((df[ELEVATION].min() - 100) / 50) * 50)
y_hi = float(np.ceil((df[ELEVATION].max() + 50) / 50) * 50)
x_hi = float(df[DISTANCE].max() * 1.2)

# Title length: 80 chars → fontsize = round(66 × 67 / 80) = 55
TITLE = "Bernese Oberland Traverse · area-elevation-profile · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], *[TYPE_COLORS.get(lm["type"], IMPRINT_PALETTE[3]) for lm in landmarks], INK_MUTED),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=55,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=34,
    value_colors=(INK,) * (len(landmarks) + 2),
    value_label_font_size=36,
    value_label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    legend_font_size=44,
    legend_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    major_label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    value_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    opacity=0.70,
    opacity_hover=0.85,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    tooltip_font_size=32,
    tooltip_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    tooltip_border_radius=8,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title=TITLE,
    x_title=DISTANCE,
    y_title=f"{ELEVATION} · vertical exaggeration ~10×",
    style=custom_style,
    fill=True,
    show_dots=False,
    stroke_style={"width": 4},
    show_y_guides=True,
    show_x_guides=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=30,
    value_formatter=lambda x: f"{x:,.0f} m",
    x_value_formatter=lambda x: f"{x:.0f} km",
    min_scale=5,
    max_scale=10,
    margin_bottom=90,
    margin_left=90,
    margin_right=120,
    margin_top=50,
    spacing=12,
    tooltip_fancy_mode=True,
    range=(y_lo, y_hi),
    xrange=(0, x_hi),
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    truncate_legend=-1,
    print_labels=True,
    show_x_labels=True,
    x_labels_major_count=8,
    show_y_labels=True,
    y_labels_major_count=6,
)

# Elevation profile — first series uses Imprint position 1 (#009E73)
chart.add("Elevation profile", list(zip(df[DISTANCE], df[ELEVATION], strict=True)), show_dots=False)

# Landmark drop lines: one dashed segment per landmark, from the baseline up to its elevation
for lm in landmarks:
    chart.add(
        lm["name"],
        [(lm["km"], y_lo), (lm["km"], lm["elev"])],
        fill=False,
        show_dots=False,
        stroke_style={"width": 6, "dasharray": "14,10"},
    )

# Landmark dots, colored by type, each labelled with its name and elevation
chart.add(
    "Landmarks",
    [
        {
            "value": (lm["km"], lm["elev"]),
            "color": TYPE_COLORS.get(lm["type"], IMPRINT_PALETTE[3]),
            "label": f"{lm['name']} · {lm['elev']:,.0f} m",
        }
        for lm in landmarks
    ],
    fill=False,
    stroke=False,
    show_dots=True,
    dots_size=20,
)

# Save interactive HTML and the static PNG
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
