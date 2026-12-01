"""anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import io
import os
import re
import xml.etree.ElementTree as ET

import cairosvg
import numpy as np
import pandas as pd
import pygal
from PIL import Image
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — brand green for patient data (primary foreground series)
BRAND = "#009E73"  # Imprint position 1 — always first categorical series
BOY_BLUE = "#4467A3"  # Imprint position 3 — boys chart convention for the percentile bands
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


def mix(base, accent, share):
    """Hex colour `share` of the way from base to accent, blended linearly in sRGB."""
    return "#" + "".join(
        f"{round(int(base[i : i + 2], 16) * (1 - share) + int(accent[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Boys chart convention — bands are tones of Imprint blue lerped from the page:
# darker near the extremes, lighter near the median
SHARES = (0.55, 0.35, 0.18) if THEME == "light" else (0.90, 0.66, 0.42)
BAND_OUTER, BAND_MID, BAND_INNER = (mix(PAGE_BG, BOY_BLUE, share) for share in SHARES)
BAND_TONES = (BAND_OUTER, BAND_MID, BAND_INNER)

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
MEASUREMENT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_VALUE = "Patient weight (kg)"  # role: patient_value

# Data: replace this block with your own table, for example df = pd.read_csv("growth.csv")
# WHO weight-for-age reference for boys, 0-36 months, one row per age; the patient's
# visits sit on the ages they were measured at, and the other rows stay empty
np.random.seed(42)
ages = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 18, 21, 24, 27, 30, 33, 36])
median = np.array(
    [3.3, 4.5, 5.6, 6.4, 7.0, 7.5, 7.9, 8.3, 8.6, 8.9, 9.2, 9.4, 9.6, 10.3, 10.9, 11.5, 12.2, 12.7, 13.3, 13.8, 14.3]
)
spread = {
    3: np.linspace(1.1, 3.2, len(ages)),
    10: np.linspace(0.85, 2.5, len(ages)),
    25: np.linspace(0.55, 1.5, len(ages)),
}
patient = dict(
    zip(
        [0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36],
        [3.2, 4.3, 5.3, 6.7, 7.5, 8.5, 9.3, 10.0, 10.5, 11.8, 12.8, 13.7],
        strict=True,
    )
)
df = pd.DataFrame(
    {
        AGE: ages,
        PERCENTILES[0]: median - spread[3],
        PERCENTILES[1]: median - spread[10],
        PERCENTILES[2]: median - spread[25],
        PERCENTILES[3]: median,
        PERCENTILES[4]: median + spread[25],
        PERCENTILES[5]: median + spread[10],
        PERCENTILES[6]: median + spread[3],
        PATIENT_AGE: [a if a in patient else np.nan for a in ages],
        PATIENT_VALUE: [patient.get(a, np.nan) for a in ages],
    }
)

# Plot
age_values = df[AGE].astype(float).tolist()
mid = len(PERCENTILES) // 2  # the median column
y_top = int(np.ceil(np.nanmax(df[PERCENTILES].to_numpy()) / 2) * 2)  # axis top: next even kilogram above the P97 curve

# Title length-scaled font size (baseline 66 for ~67 chars)
TITLE = "WHO Weight-for-Age · line-growth-percentile · python · pygal · anyplot.ai"
_n = len(TITLE)
_ratio = 67 / _n if _n > 67 else 1.0
title_fs = max(44, round(66 * _ratio))

# One colour per band, graduated by distance from the median column
n_bands = len(PERCENTILES) - 1
band_colors = [BAND_TONES[min(int(abs(i + 0.5 - n_bands / 2)), len(BAND_TONES) - 1)] for i in range(n_bands)]

# Pygal style — 3200×1800 canvas, theme-adaptive chrome
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*band_colors, INK, BRAND),  # bands, P50 median (page ink, distinct from the blue bands), patient
    opacity=".65",
    opacity_hover=".80",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    title_font_size=title_fs,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_colors=("transparent",),
    font_family='Helvetica, Arial, "DejaVu Sans", sans-serif',
)

# pygal's `.reactive` rule gives every path 1px, so the per-series widths need a rule of their own
LINE_CSS = f"inline:.series.serie-{n_bands} .reactive{{stroke-width:14 !important}} .series.serie-{n_bands + 1} .reactive{{stroke-width:8 !important}}"

# Chart — landscape 3200×1800
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    explicit_size=True,
    title=TITLE,
    x_title=AGE,
    y_title=MEASUREMENT,
    show_dots=True,
    show_x_guides=False,
    show_y_guides=True,
    fill=True,
    stroke=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=26,
    truncate_legend=-1,
    range=(0, y_top),
    x_labels=list(range(0, int(max(age_values)) + 1, 3)),
    x_labels_major=list(range(0, int(max(age_values)) + 1, 6)),
    show_minor_x_labels=True,
    y_labels_major=list(range(2, y_top + 1, 2)),
    show_minor_y_labels=False,
    y_labels=list(range(2, int(y_top) + 1, 2)),
    print_values=False,
    x_value_formatter=lambda x: f"{x:.0f}",
    value_formatter=lambda x: f"{x:.1f}",
    margin_top=30,
    margin_bottom=60,
    margin_left=30,
    margin_right=140,
    css=["file://style.css", "file://graph.css", LINE_CSS],
    js=[],
)

# Percentile bands as filled polygons (upper edge forward, lower edge reversed)
for lower, upper in zip(PERCENTILES[:-1], PERCENTILES[1:], strict=True):
    polygon = list(zip(age_values, df[upper].tolist(), strict=True))
    polygon += list(zip(reversed(age_values), reversed(df[lower].tolist()), strict=True))
    chart.add(f"{lower}–{upper}", polygon, stroke_style={"width": 0.3, "opacity": 0.1}, dots_size=0)

# P50 median — thick solid line in page ink, so it reads first among the reference curves
chart.add(
    f"{PERCENTILES[mid]} (Median)",
    list(zip(age_values, df[PERCENTILES[mid]].tolist(), strict=True)),
    fill=False,
    stroke=True,
    dots_size=0,
    stroke_style={"width": 14, "linecap": "round", "linejoin": "round"},
)

# Patient data — brand green, prominent connected markers
visits = df.dropna(subset=[PATIENT_AGE, PATIENT_VALUE])
chart.add(
    "Patient (Boy)",
    list(zip(visits[PATIENT_AGE].astype(float).tolist(), visits[PATIENT_VALUE].tolist(), strict=True)),
    fill=False,
    stroke=True,
    dots_size=22,
    stroke_style={"width": 8, "linecap": "round", "linejoin": "round"},
)

# Render SVG → inject right-margin percentile labels → convert to PNG
svg_data = chart.render()

ET.register_namespace("", "http://www.w3.org/2000/svg")
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
root = ET.fromstring(svg_data)

ns_svg = "http://www.w3.org/2000/svg"
plot_group = root.find(f".//{{{ns_svg}}}g[@class='plot']")
guide_paths = [
    re.fullmatch(r"M\S+ (\S+) h(\S+)", g.get("d", ""))
    for g in root.findall(f".//{{{ns_svg}}}g[@class='guides']//{{{ns_svg}}}path")
]  # horizontal guides "M0.0 <y> h<width>", in the plot group's own coordinates
guide_paths = [m for m in guide_paths if m]
y_positions = [float(m.group(1)) for m in guide_paths]
plot_top_svg = min(y_positions)
plot_bottom_svg = max(y_positions)
x_right_svg = max(float(m.group(2)) for m in guide_paths)

y_min_val, y_max_val = 2.0, float(y_top)  # the lowest and highest guide lines
lbl_group = ET.SubElement(root, f"{{{ns_svg}}}g")
lbl_group.set("class", "percentile-labels")
lbl_group.set("transform", plot_group.get("transform"))

for lbl in PERCENTILES:
    val = float(df[lbl].iloc[-1])
    frac = (val - y_min_val) / (y_max_val - y_min_val)
    y_svg = plot_bottom_svg - frac * (plot_bottom_svg - plot_top_svg)
    el = ET.SubElement(lbl_group, f"{{{ns_svg}}}text")
    el.set("x", str(x_right_svg + 10))
    el.set("y", str(y_svg + 7))
    el.set("font-size", "38")
    el.set("font-family", 'Helvetica, Arial, "DejaVu Sans", sans-serif')
    el.set("font-weight", "bold" if lbl == PERCENTILES[mid] else "normal")
    el.set("fill", BOY_BLUE if lbl == PERCENTILES[mid] else INK_MUTED)
    el.text = lbl

# Convert to PNG at exactly 3200×1800 (landscape canvas — hard contract)
modified_svg = ET.tostring(root, encoding="unicode")
png_bytes = cairosvg.svg2png(bytestring=modified_svg.encode("utf-8"), output_width=3200, output_height=1800)
img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
img.save(f"plot-{THEME}.png")

# Save interactive HTML
with open(f"plot-{THEME}.html", "wb") as fh:
    fh.write(chart.render())
