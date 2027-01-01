"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import sys
import time
from pathlib import Path


# Prevent this file (bokeh.py) from shadowing the bokeh package on sys.path
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p and os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d, Title
from bokeh.plotting import figure
from scipy.spatial import ConvexHull
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette style guide
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Performance indices E/ρ (GPa per kg/m³) drawn as guide lines of slope 1 on the log-log axes
PERFORMANCE_INDICES = [0.1, 0.01, 0.001]
# Visual hierarchy — structural families carry more emphasis; unknown families get the fallback
EMPHASIS = {
    "Metals": {"fill_alpha": 0.20, "line_width": 3.0, "marker_size": 22},
    "Ceramics": {"fill_alpha": 0.18, "line_width": 2.5, "marker_size": 20},
    "Composites": {"fill_alpha": 0.16, "line_width": 2.5, "marker_size": 18},
    "Polymers": {"fill_alpha": 0.14, "line_width": 2.0, "marker_size": 18},
    "Natural Materials": {"fill_alpha": 0.12, "line_width": 2.0, "marker_size": 16},
}
LABEL_LEFT = {"Natural Materials"}  # families labelled at the left end of their envelope
LABEL_SHIFT = {"Composites": -90}  # pixels a top-apex label moves sideways, clear of the neighbouring outline
EMPHASIS_FALLBACK = {"fill_alpha": 0.12, "line_width": 1.5, "marker_size": 13}
# Well-known materials named at their points: name -> (x_offset, y_offset, text_align) in pixels from the point
POINT_LABELS = {
    "Tungsten": (-22, -36, "right"),
    "CFRP unidirectional": (-22, 0, "right"),
    "Nylon 66": (110, -34, "left"),
    "Natural rubber": (-22, 0, "right"),
    "Flexible PU foam": (22, 0, "left"),
    "Oak": (22, 0, "left"),
    "Balsa": (0, 34, "center"),
}

MATERIAL = "Material"  # role: material
FAMILY = "Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Typical rounded handbook values per material: (name, density in kg/m³, Young's modulus in GPa)
families = {
    "Metals": [
        ("Aluminium 6061", 2700, 69),
        ("Titanium Ti-6Al-4V", 4430, 114),
        ("Mild steel", 7850, 210),
        ("Stainless steel 304", 8000, 193),
        ("Copper", 8960, 120),
        ("Brass", 8500, 100),
        ("Cast iron", 7200, 110),
        ("Tungsten", 19300, 411),
        ("Magnesium AZ31", 1770, 45),
        ("Nickel", 8900, 200),
        ("Zinc", 7140, 105),
        ("Tin", 7300, 50),
        ("Inconel 718", 8190, 205),
        ("Gold", 19300, 79),
        ("Silver", 10500, 83),
        ("Molybdenum", 10200, 329),
        ("Bronze", 8800, 110),
        ("Chromium", 7190, 279),
        ("Zirconium", 6520, 88),
        ("Cobalt", 8900, 209),
    ],
    "Polymers": [
        ("LDPE", 920, 0.3),
        ("HDPE", 950, 0.9),
        ("Polypropylene", 905, 1.5),
        ("Polystyrene", 1050, 3.2),
        ("PVC (rigid)", 1400, 3.0),
        ("PMMA", 1180, 3.0),
        ("Polycarbonate", 1200, 2.4),
        ("Nylon 66", 1140, 3.0),
        ("PET", 1380, 2.8),
        ("ABS", 1050, 2.3),
        ("PEEK", 1300, 3.8),
        ("Acetal (POM)", 1410, 3.0),
        ("PLA", 1250, 3.5),
        ("Polyimide", 1420, 3.1),
        ("Epoxy", 1200, 3.0),
    ],
    "Ceramics": [
        ("Alumina", 3900, 380),
        ("Silicon carbide", 3200, 410),
        ("Silicon nitride", 3200, 300),
        ("Zirconia", 6000, 205),
        ("Soda-lime glass", 2500, 70),
        ("Borosilicate glass", 2230, 63),
        ("Fused silica", 2200, 72),
        ("Boron carbide", 2520, 450),
        ("Magnesia", 3580, 300),
        ("Porcelain", 2400, 70),
        ("Concrete", 2400, 45),
        ("Beryllia", 3010, 345),
        ("Aluminium nitride", 3260, 330),
        ("Mullite", 2800, 150),
        ("Titanium carbide", 4900, 450),
    ],
    "Composites": [
        ("CFRP unidirectional", 1600, 135),
        ("CFRP quasi-isotropic", 1550, 55),
        ("CFRP woven", 1500, 70),
        ("GFRP unidirectional", 2000, 45),
        ("GFRP woven", 1900, 30),
        ("S-glass/epoxy", 2000, 55),
        ("Aramid/epoxy", 1380, 76),
        ("Aramid fabric/epoxy", 1330, 30),
        ("Boron/epoxy", 2000, 210),
        ("Al-SiC MMC", 2800, 100),
        ("Carbon/PEEK", 1560, 130),
        ("GLARE", 2450, 58),
        ("Carbon/carbon", 1800, 100),
        ("Flax/epoxy", 1300, 28),
        ("Glass/polyester", 1800, 16),
    ],
    "Elastomers": [
        ("Natural rubber", 920, 0.002),
        ("Butyl rubber", 920, 0.001),
        ("EPDM", 860, 0.005),
        ("Nitrile rubber", 1000, 0.004),
        ("Neoprene", 1230, 0.002),
        ("Silicone rubber", 1150, 0.001),
        ("Fluoroelastomer", 1800, 0.010),
        ("Polyurethane elastomer", 1200, 0.025),
        ("EVA", 940, 0.010),
    ],
    "Foams": [
        ("Flexible PU foam", 45, 0.001),
        ("EPS foam", 25, 0.004),
        ("XPS foam", 35, 0.020),
        ("Rigid PU foam", 50, 0.050),
        ("PVC foam", 100, 0.100),
        ("PET foam", 110, 0.060),
        ("PMI foam", 75, 0.095),
        ("PE foam", 33, 0.003),
        ("PP foam", 45, 0.010),
        ("Phenolic foam", 40, 0.030),
        ("Aluminium foam", 250, 0.500),
        ("Silicone foam", 200, 0.002),
        ("Glass foam", 130, 0.150),
        ("Polyimide foam", 30, 0.015),
        ("Cellular neoprene", 150, 0.001),
    ],
    "Natural Materials": [
        ("Balsa", 160, 3.5),
        ("Spruce", 450, 10),
        ("Pine", 520, 9),
        ("Mahogany", 550, 10),
        ("Plywood", 600, 9),
        ("Birch", 650, 14),
        ("Oak", 700, 12),
        ("Beech", 720, 14),
        ("Bamboo", 700, 18),
        ("Teak", 650, 12),
        ("Hickory", 800, 15),
        ("Lignum vitae", 1250, 13),
        ("Cortical bone", 1900, 18),
        ("Silk", 1300, 10),
        ("Cardboard", 800, 3),
    ],
}
df = pd.DataFrame(
    [
        {MATERIAL: name, FAMILY: family_name, DENSITY: density, MODULUS: modulus}
        for family_name, materials in families.items()
        for name, density, modulus in materials
    ]
)

# Plot
family_names = list(df[FAMILY].unique())
family_colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(family_names)}
title_str = "scatter-ashby-material · python · bokeh · anyplot.ai"

# Axis limits from the data, a little outside the smallest and largest value
x_lo, x_hi = df[DENSITY].min() / 2, df[DENSITY].max() * 2.5
y_lo, y_hi = df[MODULUS].min() / 2, df[MODULUS].max() * 2.5

# 3200×1800 landscape, log-log axes
p = figure(
    width=3200,
    height=1800,
    x_axis_type="log",
    y_axis_type="log",
    x_axis_label=DENSITY,
    y_axis_label=MODULUS,
    title=title_str,
    x_range=Range1d(x_lo, x_hi),
    y_range=Range1d(y_lo, y_hi),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

p.add_layout(
    Title(
        text=f"{MODULUS.split(' (')[0]} vs Density — Material Selection Map",
        text_font_size="24pt",
        text_color=INK_MUTED,
        text_font_style="italic",
    ),
    "above",
)

# Performance index guide lines — E/ρ = constant (slope 1 on log-log), labeled near the right edge
for c_val, label_x in zip(PERFORMANCE_INDICES, [x_hi / 100, x_hi / 400, x_hi / 1.6], strict=True):
    p.line(
        [x_lo, x_hi],
        [c_val * x_lo, c_val * x_hi],
        line_color=INK_MUTED,
        line_width=2.0,
        line_dash="dashed",
        line_alpha=0.55,
    )
    p.add_layout(
        Label(
            x=label_x,
            y=c_val * label_x,
            text=f"E/ρ = {c_val:g} GPa·m³/kg",
            text_font_size="28pt",
            text_font_style="italic",
            text_color=INK_MUTED,
            text_align="right",
            text_baseline="bottom",
            x_offset=0,
            y_offset=14,
        )
    )

# Convex hull envelopes + centroid labels per family
for family_name in family_names:
    fam_df = df[df[FAMILY] == family_name].dropna(subset=[DENSITY, MODULUS])
    log_x = np.log10(fam_df[DENSITY].values)
    log_y = np.log10(fam_df[MODULUS].values)
    color = family_colors[family_name]
    emph = EMPHASIS.get(family_name, EMPHASIS_FALLBACK)

    if len(fam_df) >= 3:
        pts = np.column_stack([log_x, log_y])
        hull = ConvexHull(pts)
        hull_indices = list(hull.vertices) + [hull.vertices[0]]
        hull_pts = pts[hull_indices]

        center_log_x = pts[hull.vertices, 0].mean()
        center_log_y = pts[hull.vertices, 1].mean()

        # Tighter expand for the crowded structural families, more room for the sparse ones
        expand_factor = 0.10 if emph["fill_alpha"] >= 0.16 else 0.16
        expanded = hull_pts.copy()
        expanded[:, 0] += (expanded[:, 0] - center_log_x) * expand_factor
        expanded[:, 1] += (expanded[:, 1] - center_log_y) * expand_factor

        # Family label sits just above the topmost hull vertex, clear of the points; a family whose top
        # vertex touches a neighbour region is labelled at its leftmost vertex, right-aligned, instead
        label_left = family_name in LABEL_LEFT
        top = int(np.argmin(expanded[:, 0])) if label_left else int(np.argmax(expanded[:, 1]))
        p.patch(
            list(10 ** expanded[:, 0]),
            list(10 ** expanded[:, 1]),
            fill_alpha=emph["fill_alpha"],
            fill_color=color,
            line_color=color,
            line_alpha=0.65,
            line_width=emph["line_width"],
        )

        p.add_layout(
            Label(
                x=10 ** expanded[top, 0],
                y=10 ** expanded[top, 1],
                text=family_name,
                text_font_size="30pt",
                text_font_style="bold",
                text_color=color,
                text_align="right" if label_left else "center",
                text_baseline="middle" if label_left else "bottom",
                x_offset=-10 if label_left else LABEL_SHIFT.get(family_name, 0),
                y_offset=0 if label_left else 18,
            )
        )

# Scatter points per family — the family names on the envelopes are the color key, so there is no legend
point_layers = []
for family_name in family_names:
    source = ColumnDataSource(df[df[FAMILY] == family_name])
    layer = p.scatter(
        x=DENSITY,
        y=MODULUS,
        source=source,
        size=EMPHASIS.get(family_name, EMPHASIS_FALLBACK)["marker_size"],
        color=family_colors[family_name],
        alpha=0.82,
        line_color=PAGE_BG,
        line_width=1.5,
    )
    point_layers.append(layer)

# Hover only on the point layers, the only layers that carry the material columns
p.add_tools(
    HoverTool(
        renderers=point_layers,
        tooltips=[
            (MATERIAL, f"@{{{MATERIAL}}}"),
            (FAMILY, f"@{{{FAMILY}}}"),
            (DENSITY, f"@{{{DENSITY}}}{{0,0}} kg/m³"),
            (MODULUS, f"@{{{MODULUS}}}{{0.000}} GPa"),
        ],
    )
)

# A handful of well-known materials named at their points, subordinate to the family names
for _, row in df[df[MATERIAL].isin(POINT_LABELS)].iterrows():
    dx, dy, align = POINT_LABELS[row[MATERIAL]]
    p.add_layout(
        Label(
            x=row[DENSITY],
            y=row[MODULUS],
            text=row[MATERIAL],
            text_font_size="24pt",
            text_color=INK_SOFT,
            text_align=align,
            text_baseline="middle",
            x_offset=dx,
            y_offset=dy,
        )
    )

# Typography
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "normal"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Grid — both axes, subtle opacity for log-log scatter
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.08
p.ygrid.grid_line_alpha = 0.12
p.xgrid.grid_line_width = 1
p.ygrid.grid_line_width = 1

# Chrome — remove outline and axis lines for a clean Ashby aesthetic
p.outline_line_color = None
p.xaxis.axis_line_color = None
p.yaxis.axis_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML (catalog interactive artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot PNG via headless Chrome — Selenium 4 / Selenium Manager.
W, H = 3200, 1800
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
# The outer window reserves a phantom title-bar height; pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no white line shows through the anti-aliased canvas edge.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
