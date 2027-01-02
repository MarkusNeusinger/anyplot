"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
import re

import cairosvg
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

# Constants
# Landmark type colors with semantic cues; any other type takes the next free palette color
TYPE_COLORS = {
    "town": "#4467A3",  # blue — settlement / trailhead
    "pass": "#BD8233",  # ochre — earthy mountain col
    "summit": "#AE3030",  # matte red — the high point
    "hut": "#C475FD",  # lavender — alpine shelter
    "valley": "#99B314",  # lime — green valley floor
}
SMOOTHING_POINTS = 300  # cubic points drawn between two neighbouring samples
CURVE_POINT_BUDGET = 60_000  # cairosvg parses a path in quadratic time, so a longer profile gets fewer points per gap
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"
DOT_RADIUS = 20  # landmark dot radius in px
LABEL_GAP = 16  # px between a label and the dot or the terrain beneath it
NAME_SIZE = 42  # landmark name font size in px
VALUE_SIZE = 40  # landmark elevation font size in px
CHAR_WIDTH = 0.64  # average glyph width of the bold label font, in em
Y_STEP = 200  # metres between elevation labels and gridlines


def xml_escape(text):
    """Text as pygal writes it into the SVG."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START = "Start"  # role: start_name
END = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name
LANDMARK_KM = "Landmark distance (km)"  # role: landmark_distance
LANDMARK_TYPE = "Landmark type"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Fictional alpine hiking trail (120 km transect); a landmark sits on the sample nearest to it
np.random.seed(42)
distances_km = np.linspace(0, 120, 200)

base_terrain = (
    800
    + 600 * np.sin(distances_km * np.pi / 40) ** 2
    + 400 * np.sin(distances_km * np.pi / 25 + 1.2) ** 2
    + 300 * np.exp(-((distances_km - 55) ** 2) / 80)
    + 500 * np.exp(-((distances_km - 85) ** 2) / 120)
    - 200 * np.exp(-((distances_km - 30) ** 2) / 50)
)
noise = np.random.normal(0, 25, len(distances_km))
elevation_m = base_terrain + noise
elevation_m = np.maximum(elevation_m, 650)

sites = [
    ("Raven Pass", 22, "pass"),
    ("Mill Valley", 38, "valley"),
    ("Eagle Summit", 55, "summit"),
    ("Ridge Hut", 72, "hut"),
    ("Cold Col", 85, "pass"),
]

landmark = [None] * len(distances_km)
landmark_km = [np.nan] * len(distances_km)
landmark_type = [None] * len(distances_km)
landmark_type[0] = landmark_type[-1] = "town"  # both trailheads are towns
for name, km, kind in sites:
    idx = int(np.argmin(np.abs(distances_km - km)))
    landmark[idx], landmark_km[idx], landmark_type[idx] = name, km, kind

df = pd.DataFrame(
    {
        DISTANCE: distances_km,
        ELEVATION: elevation_m,
        START: "Pinewood",
        END: "Lakeside",
        LANDMARK: landmark,
        LANDMARK_KM: landmark_km,
        LANDMARK_TYPE: landmark_type,
    }
)

# Plot: reads only df and the constants above
profile = df.dropna(subset=[DISTANCE, ELEVATION]).sort_values(DISTANCE).reset_index(drop=True)
dist = profile[DISTANCE].to_numpy(dtype=float)
elev = profile[ELEVATION].to_numpy(dtype=float)

# Landmarks: the named rows, with the start and end names on the transect's first and last sample
names = profile[LANDMARK].astype(object)
names.iloc[0] = profile[START].iloc[0]
names.iloc[-1] = profile[END].iloc[-1]
marked = profile.copy()
marked[LANDMARK] = names
marked = marked.dropna(subset=[LANDMARK])
landmarks = [
    {
        "name": str(row[LANDMARK]),
        "km": float(row[DISTANCE] if pd.isna(row[LANDMARK_KM]) else row[LANDMARK_KM]),
        "type": "landmark" if pd.isna(row[LANDMARK_TYPE]) else str(row[LANDMARK_TYPE]),
        "elev": float(row[ELEVATION]),
    }
    for _, row in marked.iterrows()
]
landmarks.sort(key=lambda lm: lm["km"])
types = list(dict.fromkeys(lm["type"] for lm in landmarks))
spare_colors = [c for c in IMPRINT_PALETTE[1:] if c not in TYPE_COLORS.values()]
type_colors = {t: TYPE_COLORS.get(t, spare_colors[i % len(spare_colors)]) for i, t in enumerate(types)}

# Axis ranges from the data, with headroom above the highest point for the landmark labels
span_km = dist.max() - dist.min()
lo, hi = np.nanmin(elev), np.nanmax(elev)
span_m = max(hi - lo, 1.0)
y_range = (lo - 0.08 * span_m, hi + 0.28 * span_m)
y_ticks = list(range(int(np.ceil(y_range[0] / Y_STEP)) * Y_STEP, int(y_range[1] // Y_STEP) * Y_STEP + 1, Y_STEP))

# Title length: 76 chars → fontsize = round(66 × 67 / 76) ≈ 58, kept at 55 to match the tick labels' weight
TITLE = "Alpine Ridge Traverse · area-elevation-profile · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], *(type_colors[t] for t in types)),
    font_family=FONT,
    title_font_family=FONT,
    title_font_size=55,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=36,
    legend_font_size=44,
    legend_font_family=FONT,
    label_font_family=FONT,
    major_label_font_family=FONT,
    value_font_family=FONT,
    opacity=0.70,
    opacity_hover=0.85,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    tooltip_font_size=32,
    tooltip_font_family=FONT,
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
    show_y_guides=True,
    show_x_guides=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=1 + len(types),
    legend_box_size=30,
    value_formatter=lambda x: f"{x:,.0f} m",
    x_value_formatter=lambda x: f"{x:.0f} km",
    interpolate="cubic",
    interpolation_precision=max(1, min(SMOOTHING_POINTS, CURVE_POINT_BUDGET // len(profile))),
    y_labels=y_ticks,
    margin_bottom=60,
    margin_left=90,
    margin_right=120,
    margin_top=50,
    spacing=12,
    tooltip_fancy_mode=True,
    range=y_range,
    xrange=(dist.min(), dist.max() + 0.04 * span_km),
    show_minor_x_labels=False,
    show_minor_y_labels=True,
    truncate_legend=-1,
    print_values=False,
    x_labels_major_count=7,
)

# Elevation profile — first series uses Imprint position 1 (#009E73)
chart.add(
    "Elevation profile",
    [{"value": (d, e), "label": f"{d:.1f} km — {e:.0f} m"} for d, e in zip(dist, elev, strict=True)],
)

# Landmarks — one dot series per landmark type, so the legend keys each type color
for t in types:
    chart.add(
        t.title(),
        [{"value": (lm["km"], lm["elev"]), "label": lm["name"]} for lm in landmarks if lm["type"] == t],
        fill=False,
        show_dots=True,
        dots_size=DOT_RADIUS,
        stroke=False,
    )

# Annotations pygal has no element for: labels, marker lines and the exaggeration note
svg = chart.render(is_unicode=True)

# Legend swatches of the landmark series in the full color of their dots (the style's opacity keys the profile fill)
svg = re.sub(r'(<rect [^>]*class="color-[1-9]\d* reactive") />', r'\1 style="fill-opacity:1;stroke-opacity:1" />', svg)

# Each landmark dot, found by its tooltip label, in the plot area's coordinates
by_name = {xml_escape(lm["name"]): lm for lm in landmarks}
DOT_RE = r'<desc class="label">([^<]*)</desc><circle cx="([\d.]+)" cy="([\d.]+)"'
dots = [(by_name[name], float(cx), float(cy)) for name, cx, cy in re.findall(DOT_RE, svg) if name in by_name]

# Data → px mapping of the plot area, read from the dots pygal placed
km_px = np.polyfit([d[0]["km"] for d in dots], [d[1] for d in dots], 1)
dot_elevs = [d[0]["elev"] for d in dots]
m_px = (
    np.polyfit(dot_elevs, [d[2] for d in dots], 1)
    if np.ptp(dot_elevs) > 0
    else np.array([-1.0, dots[0][2] + dot_elevs[0]])
)

# Plot area: its offset on the canvas and its background rect's height
tx, ty, plot_bottom_y = (
    float(v)
    for v in re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"><rect [^>]*height="([\d.]+)"', svg).groups()
)
plot_right_x = np.polyval(km_px, dist.max() + 0.04 * span_km)

lines_under, labels_over = {}, []
for i, (lm, cx, cy) in enumerate(sorted(dots, key=lambda d: d[1])):
    label_w = CHAR_WIDTH * NAME_SIZE * max(len(lm["name"]), 7 * VALUE_SIZE / NAME_SIZE)
    if i == 0:
        anchor, x0, x1 = "start", cx - DOT_RADIUS, cx + label_w
    elif i == len(dots) - 1:
        anchor, x0, x1 = "end", cx - label_w, cx + DOT_RADIUS
    else:
        anchor, x0, x1 = "middle", cx - label_w / 2, cx + label_w / 2

    # Labels sit above both the dot and the terrain under the label's width
    km0, km1 = sorted(np.polyval([1 / km_px[0], -km_px[1] / km_px[0]], [x0, x1]))
    under = elev[(dist >= km0) & (dist <= km1)]
    terrain_top = np.polyval(m_px, np.nanmax(under)) if under.size else cy
    value_y = min(cy - DOT_RADIUS, terrain_top) - LABEL_GAP
    name_y = value_y - VALUE_SIZE - 8

    # Marker line from just under the label down through the dot to the plot bottom
    lines_under[(cx, cy)] = (
        f'<line x1="{cx:.1f}" y1="{value_y + 10:.1f}" x2="{cx:.1f}" y2="{plot_bottom_y:.1f}" '
        f'stroke="{INK_SOFT}" stroke-width="4" stroke-dasharray="10,7" />'
    )
    for text, y, size, fill, weight in [
        (lm["name"], name_y, NAME_SIZE, INK, "bold"),
        (f"{lm['elev']:,.0f} m", value_y, VALUE_SIZE, INK_MUTED, "normal"),
    ]:
        # A page-colored outline copy goes under the text, so no gridline or profile runs through the letters;
        # style= because pygal's stylesheet outranks a fill attribute
        for paint in (f"fill:{PAGE_BG};stroke:{PAGE_BG};stroke-width:10;stroke-linejoin:round", f"fill:{fill}"):
            labels_over.append(
                f'<text x="{tx + cx:.1f}" y="{ty + y:.1f}" text-anchor="{anchor}" font-size="{size}" '
                f'font-family="{FONT}" font-weight="{weight}" style="{paint}">{xml_escape(text)}</text>'
            )

# Each marker line goes in right before its dot, so the dot draws on top; the dot gets a page-colored rim
svg = re.sub(
    r'<circle cx="([\d.]+)" cy="([\d.]+)" r="',
    lambda m: (
        lines_under.get((float(m.group(1)), float(m.group(2))), "")
        + m.group(0).replace(" r=", f' stroke="{PAGE_BG}" stroke-width="3" r=')
    ),
    svg,
)

# Vertical exaggeration as drawn: metres per px along x over metres per px along y
exaggeration = 1000 * abs(m_px[0]) / km_px[0]
x_title_y = re.search(r'y="([\d.]+)" class="title">' + re.escape(xml_escape(DISTANCE)), svg).group(1)
labels_over.append(
    f'<text x="{tx + plot_right_x:.0f}" y="{x_title_y}" text-anchor="end" font-size="44" font-family="{FONT}" '
    f'font-style="italic" style="fill:{INK_SOFT}">Vertical exaggeration ≈{exaggeration:.0f}× for terrain visibility</text>'
)
svg = svg.replace("</svg>", "".join(labels_over) + "</svg>")

# Save: the annotated SVG goes into both the interactive HTML and the PNG
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
