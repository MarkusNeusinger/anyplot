""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-24
"""

import math
import os
import re
import sys


# Remove the script's own directory from sys.path so 'import pygal' finds the
# installed package, not this file (which is also named pygal.py).
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _script_dir and p != ""]

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.spatial import ConvexHull


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per material family in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GUIDE_INDICES = (0.01, 0.0001)  # constant-E/rho guide lines (GPa per kg/m³)
RIGHT_LABELS = ("Polymers",)  # families whose name sits to the right of their region
UPPER_LEFT_LABELS = ("Natural Materials",)  # families whose name sits just above their upper left edge
NAMED_MATERIALS = ("Cork", "Balsa", "CFRP", "PTFE", "Tungsten")  # landmark points named beside them

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
catalogue = [
    ("Metals", "Steel", 7850, 200),
    ("Metals", "Aluminium", 2700, 69),
    ("Metals", "Titanium", 4500, 116),
    ("Metals", "Copper", 8900, 117),
    ("Metals", "Nickel", 8900, 200),
    ("Metals", "Cast iron", 7130, 108),
    ("Metals", "Magnesium", 1740, 45),
    ("Metals", "Tungsten", 19300, 411),
    ("Metals", "Brass", 8500, 100),
    ("Metals", "Bronze", 8800, 110),
    ("Metals", "Ductile iron", 7200, 170),
    ("Metals", "Stainless steel", 7900, 193),
    ("Metals", "Inconel", 8440, 205),
    ("Metals", "Zinc", 7300, 50),
    ("Ceramics", "Alumina", 3950, 370),
    ("Ceramics", "Silicon carbide", 3210, 450),
    ("Ceramics", "Zirconia", 5680, 200),
    ("Ceramics", "Silicon nitride", 3180, 310),
    ("Ceramics", "Boron carbide", 2520, 460),
    ("Ceramics", "Glass", 2500, 70),
    ("Ceramics", "Concrete", 2400, 30),
    ("Ceramics", "Mullite", 3580, 300),
    ("Ceramics", "Tungsten carbide", 15600, 680),
    ("Ceramics", "Titanium carbide", 4930, 450),
    ("Polymers", "HDPE", 960, 1.1),
    ("Polymers", "Polypropylene", 910, 1.5),
    ("Polymers", "Nylon 6", 1140, 2.8),
    ("Polymers", "PET", 1190, 3.1),
    ("Polymers", "Polycarbonate", 1200, 2.4),
    ("Polymers", "PVC", 1370, 2.8),
    ("Polymers", "ABS", 1050, 2.3),
    ("Polymers", "PMMA", 1300, 3.6),
    ("Polymers", "Polystyrene", 1050, 3.2),
    ("Polymers", "Epoxy", 1400, 3.3),
    ("Polymers", "PTFE", 2170, 0.5),
    ("Polymers", "Phenolic", 1250, 3.5),
    ("Composites", "CFRP", 1550, 140),
    ("Composites", "GFRP", 2000, 40),
    ("Composites", "Aramid/epoxy", 1380, 76),
    ("Composites", "Carbon/PEEK", 1600, 70),
    ("Composites", "Glass mat", 1900, 25),
    ("Composites", "Boron/epoxy", 2100, 210),
    ("Composites", "Al-SiC", 2900, 120),
    ("Composites", "Paper laminate", 1100, 8),
    ("Elastomers", "Natural rubber", 930, 0.003),
    ("Elastomers", "Neoprene", 1100, 0.007),
    ("Elastomers", "Polyurethane", 1240, 0.005),
    ("Elastomers", "Butyl rubber", 920, 0.001),
    ("Elastomers", "Silicone", 1200, 0.025),
    ("Elastomers", "EPDM", 860, 0.004),
    ("Elastomers", "Fluoroelastomer", 1850, 0.008),
    ("Elastomers", "Nitrile rubber", 940, 0.004),
    ("Foams", "Polystyrene foam", 30, 0.025),
    ("Foams", "Flexible PU foam", 25, 0.012),
    ("Foams", "Rigid PU foam", 80, 0.07),
    ("Foams", "PVC foam", 300, 1.0),
    ("Foams", "Aluminium foam", 500, 3.5),
    ("Foams", "PE foam", 120, 0.03),
    ("Foams", "Syntactic foam", 600, 2.5),
    ("Natural Materials", "Oak", 700, 12),
    ("Natural Materials", "Pine", 500, 9),
    ("Natural Materials", "Bamboo", 700, 18),
    ("Natural Materials", "Cortical bone", 1900, 20),
    ("Natural Materials", "Balsa", 160, 3.5),
    ("Natural Materials", "Cork", 180, 0.03),
    ("Natural Materials", "Leather", 860, 0.3),
    ("Natural Materials", "Horn", 1200, 3.5),
    ("Natural Materials", "Ivory", 1850, 15),
]
df = pd.DataFrame(catalogue, columns=[FAMILY, MATERIAL, DENSITY, MODULUS])

# Plot: reads only df and the constants above
# Rows without both properties cannot sit on a log-log chart; keep each family's rows together
df = df.dropna(subset=[DENSITY, MODULUS]).astype({DENSITY: float, MODULUS: float})
families = list(df[FAMILY].unique())
df = pd.concat([df[df[FAMILY] == name] for name in families], ignore_index=True)
family_colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(families)}
family_sizes = df.groupby(FAMILY, sort=False).size().tolist()

# Decade ticks (1, 2, ..., 9 per decade) with 1 and 3 labeled, spanning the data
dec_lo = math.floor(math.log10(df[DENSITY].min()))
dec_hi = math.ceil(math.log10(df[DENSITY].max()))
x_ticks = [m * 10**k for k in range(dec_lo, dec_hi + 1) for m in range(1, 10)]
x_range = (df[DENSITY].min() / 1.5, df[DENSITY].max() * 1.5)  # room between the frame and the outermost points
x_ticks = [t for t in x_ticks if x_range[0] <= t <= x_range[1]]
x_major = [m * 10**k for k in range(dec_lo, dec_hi + 1) for m in (1, 3) if m * 10**k in x_ticks]

# Same ticks on the modulus axis, so minor y tick labels no longer print on top of each other
ylo = math.floor(math.log10(df[MODULUS].min()))
yhi = math.ceil(math.log10(df[MODULUS].max()))
y_ticks = [m * 10.0**k for k in range(ylo, yhi + 1) for m in range(1, 10)]
y_range = (df[MODULUS].min() / 1.8, df[MODULUS].max() * 1.8)
y_ticks = [round(t, 6) for t in y_ticks if y_range[0] <= t <= y_range[1]]
y_major = [round(m * 10.0**k, 6) for k in range(ylo, yhi + 1) for m in (1, 3) if round(m * 10.0**k, 6) in y_ticks]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    opacity=0.80,
    opacity_hover=0.95,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
)

# Chart: 3200×1800 landscape canvas
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="scatter-ashby-material · python · pygal · anyplot.ai",
    x_title=DENSITY,
    y_title=MODULUS,
    show_legend=False,
    stroke=False,
    dots_size=10,
    show_x_guides=True,
    show_y_guides=True,
    logarithmic=True,
    xrange=x_range,
    range=y_range,
    x_value_formatter=lambda x: f"{x:,.0f}",
    value_formatter=lambda x: f"{x:,.6g}",
    margin_top=40,
    margin_bottom=80,
    margin_left=40,
    margin_right=40,
    print_values=False,
    truncate_legend=20,
    truncate_label=16,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
)
chart.x_labels = x_ticks
chart.x_labels_major = x_major
chart.y_labels = y_ticks
chart.y_labels_major = y_major

for name in families:
    members = df[df[FAMILY] == name]
    chart.add(
        name,
        [
            {"value": (d, m), "label": f"{mat} — ρ={d:,.0f} kg/m³, E={m:.3g} GPa"}
            for mat, d, m in zip(members[MATERIAL], members[DENSITY], members[MODULUS], strict=True)
        ],
    )

# Save interactive HTML before post-processing — preserves pygal's JS tooltips
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())

# Post-process the SVG for the PNG: family hulls, family labels, guide lines
svg = chart.render().decode("utf-8")

# Rendered circle centres, in series order, split into one array per family
dots = list(re.finditer(r'<circle cx="([-\d.e]+)" cy="([-\d.e]+)"', svg))
all_px = np.array([(float(m.group(1)), float(m.group(2))) for m in dots])
family_px = np.split(all_px, np.cumsum(family_sizes)[:-1])

# Data → pixel mapping, fitted on every rendered point in log space
log_x = np.log10(df[DENSITY].to_numpy())
log_y = np.log10(df[MODULUS].to_numpy())
x_fit = np.polyfit(log_x, all_px[:, 0], 1)
y_fit = np.polyfit(log_y, all_px[:, 1], 1)

# Convex hull regions, inserted behind the dots in the same coordinate frame
hulls = ""
hull_planes = {}
hull_outlines = {}
x_lo, x_hi = np.polyval(x_fit, np.log10(x_range))
y_hi, y_lo = np.polyval(y_fit, np.log10(y_range))  # pixel y grows downward
# A ring of 26 px around every dot: the hull of all rings is the point hull buffered by a fixed margin,
# so every point sits the same distance inside the outline, and one or two points still make an area
angles = np.linspace(0, 2 * np.pi, 24, endpoint=False)
ring = 26 * np.column_stack([np.cos(angles), np.sin(angles)])
for name, pts in zip(families, family_px, strict=True):
    color = family_colors[name]
    buffered = (pts[:, None, :] + ring[None, :, :]).reshape(-1, 2)
    buffered = np.clip(buffered, [x_lo, y_lo], [x_hi, y_hi])  # keep the region inside the plot area
    hull = ConvexHull(buffered)
    outline = buffered[hull.vertices]
    hull_planes[name] = hull.equations
    hull_outlines[name] = outline
    corners = " ".join(f"{x:.1f},{y:.1f}" for x, y in outline)
    hulls += (
        f'<polygon points="{corners}" fill="{color}" fill-opacity="0.14" stroke="{color}" '
        f'stroke-opacity="0.55" stroke-width="3" stroke-linejoin="round"/>'
    )
first_series = svg.rfind('<g class="series serie-0', 0, dots[0].start())
svg = svg[:first_series] + f'<g class="hull-regions">{hulls}</g>' + svg[first_series:]

# Family labels: below the hull, else left of it, else above it; the first spot clear of other families' regions
overlay = ""
for name, pts in zip(families, family_px, strict=True):
    cx, cy = np.median(pts[:, 0]), np.median(pts[:, 1])
    outline = hull_outlines[name]
    spots = [
        ("middle", cx, outline[:, 1].max() + 50),
        ("end", outline[:, 0].min() - 15, cy),
        ("middle", cx, outline[:, 1].min() - 20),
    ]
    if name in UPPER_LEFT_LABELS:  # above the outline edge running from its leftmost to its topmost vertex
        left, top = outline[outline[:, 0].argmin()], outline[outline[:, 1].argmin()]
        mid_x, mid_y = (left[0] + top[0]) / 2 - 10, (left[1] + top[1]) / 2
        spots[:0] = [("end", mid_x, mid_y - lift) for lift in (50, 80, 110, 140)]
    if name in RIGHT_LABELS:  # beside the region, away from a neighbour's apex and label
        spots.insert(0, ("start", outline[:, 0].max() + 15, cy))
    spots = [spot for spot in spots if y_lo + 30 < spot[2] < y_hi]
    # A spot is free when its text box, grown by 10 px, stays outside every region, its own included
    width = 0.6 * 44 * len(name)
    text_left = {"start": 0, "middle": -width / 2, "end": -width}
    free = [
        (anchor, lx, ly)
        for anchor, lx, ly in spots
        if not any(
            np.all(planes @ [x, y, 1] <= 10)
            for planes in hull_planes.values()
            for x in lx + text_left[anchor] + np.linspace(0, width, 6)
            for y in (ly - 34, ly - 14, ly + 6)
        )
    ]
    anchor, lx, y = (free or spots)[0]
    overlay += (
        f'<text x="{lx:.1f}" y="{y:.1f}" font-family="Helvetica, Arial, sans-serif" '
        f'font-size="44" font-weight="bold" fill="{family_colors[name]}" text-anchor="{anchor}" '
        f'stroke="{PAGE_BG}" stroke-width="8" paint-order="stroke">{name.replace("&", "&amp;").replace("<", "&lt;")}</text>'
    )

# Landmark materials: small names right beside their points
for mat in NAMED_MATERIALS:
    rows = df.index[df[MATERIAL] == mat]
    if rows.empty:  # a table without this material simply skips its name
        continue
    px, py = all_px[rows[0]]
    overlay += (
        f'<text x="{px + 20:.1f}" y="{py + 12:.1f}" font-family="Helvetica, Arial, sans-serif" font-size="36" '
        f'fill="{INK}" text-anchor="start" stroke="{PAGE_BG}" stroke-width="6" paint-order="stroke">{mat}</text>'
    )

# Guide lines of constant E/rho: log E = log rho + log index, clipped to the data range
for index in GUIDE_INDICES:
    shift = math.log10(index)
    start = max(log_x.min(), log_y.min() - shift)
    end = min(log_x.max(), log_y.max() - shift)
    if start >= end:
        continue
    x1, x2 = np.polyval(x_fit, [start, end])
    y1, y2 = np.polyval(y_fit, [start + shift, end + shift])
    overlay += (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK_MUTED}" '
        f'stroke-width="3" stroke-dasharray="14,7" opacity="0.55"/>'
        f'<text x="{x1 + 12:.1f}" y="{y1 + 52:.1f}" font-family="Helvetica, Arial, sans-serif" font-size="36" '
        f'font-style="italic" fill="{INK_MUTED}" text-anchor="start" stroke="{PAGE_BG}" stroke-width="6" '
        f'paint-order="stroke">E/ρ = {index:g} GPa·m³/kg</text>'
    )

# Overlay shares the plot group's offset so pixel positions match the circles
shift_x, shift_y = re.search(r'<g transform="translate\(([-\d.]+),? ([-\d.]+)\)" class="plot">', svg).groups()
svg = svg.replace("</svg>", f'<g transform="translate({shift_x}, {shift_y})">{overlay}</g></svg>')

cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
