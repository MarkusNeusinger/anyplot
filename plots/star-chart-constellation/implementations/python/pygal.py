""" anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: pygal 3.1.3 | Python 3.14.11
Quality: 89/100 | Updated: 2026-12-31
"""

import math
import os
import sys
from itertools import pairwise


# Remove this file's directory from sys.path so `import pygal` resolves to the
# installed package, not this script (which shares the same name).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#CFCDC4" if THEME == "light" else "#3A3934"  # subtle solid graticule

# Imprint sequential cmap, marks stops of the theme (style guide, "Continuous Data").
# Brightness is the continuous quantity: the brightest tier takes the high end (pale on
# the dark sky, dark on the light ground), the faintest the low end.
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


OCHRE = "#BD8233"  # Imprint position 4 — ecliptic = the Sun's warm path

# Azimuthal-equidistant projection from the North Celestial Pole. This gives the
# natural circular sky boundary the spec asks for: Polaris sits at the centre,
# declination parallels become concentric circles, RA meridians become radial
# spokes. Radius = angular distance from the pole (90 - dec) in degrees.
BOUNDARY_DEC = -30.0  # outer rim of the chart (declination floor)
R_MAX = 90.0 - BOUNDARY_DEC  # 120


def project(ra_h, dec_deg):
    """RA (hours) + Dec (degrees) -> planar (x, y) on the equidistant disk."""
    r = 90.0 - dec_deg
    az = math.radians(ra_h * 15.0)
    return r * math.sin(az), r * math.cos(az)


# Magnitude tiers: (legend label, mag_lo, mag_hi, dot radius). Brighter = larger.
# Light theme (printed atlas): dark stars on the light ground, steps of the Imprint
# sequential marks ramp, brightest tier = darkest end. Dark theme: a night sky wants
# white to pale-yellow stars, so the tiers stay within pale tones, from the amber
# anchor (faintest) to the neutral ink (brightest); size carries the magnitude.
bright_size = 28
tiers = [
    ("★ Mag < 1 (brightest)", -2.0, 1.0, bright_size),
    ("★ Mag 1–2", 1.0, 2.0, 20),
    ("★ Mag 2–3", 2.0, 3.0, 13),
    ("★ Mag 3–5 (faintest)", 3.0, 6.5, 7),
]
STAR_RAMP = SEQ_MARKS if THEME == "light" else [(0.0, "#DDCC77"), (1.0, INK)]
tier_colors = [ramp_color(STAR_RAMP, 1 - j / (len(tiers) - 1)) for j in range(len(tiers))]

# Columns: set these to your table's column names
STAR = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAG = "Apparent magnitude"  # role: magnitude
CONST = "Constellation"  # role: constellation
LINKS = "Linked stars"  # role: links

# Data: replace this block with your own table, one row per star. A star's linked
# stars are the ends of the stick-figure lines listed at it (`;`-separated); stars
# outside any constellation have no constellation and no links.
# Real catalog coordinates/magnitudes; each figure is written as a path below. The sky
# holds only real stars, never random field points.
constellations = {
    "Orion": [
        ("Betelgeuse", 5.92, 7.41, 0.42),
        ("Bellatrix", 5.42, 6.35, 1.64),
        ("Mintaka", 5.53, -0.30, 2.23),
        ("Alnilam", 5.60, -1.20, 1.69),
        ("Alnitak", 5.68, -1.94, 1.77),
        ("Saiph", 5.80, -9.67, 2.09),
        ("Rigel", 5.24, -8.20, 0.13),
    ],
    "Ursa Major": [
        ("Alkaid", 13.79, 49.31, 1.86),
        ("Mizar", 13.40, 54.93, 2.27),
        ("Alioth", 12.90, 55.96, 1.77),
        ("Megrez", 12.26, 57.03, 3.31),
        ("Dubhe", 11.06, 61.75, 1.79),
        ("Merak", 11.03, 56.38, 2.37),
        ("Phecda", 11.90, 53.69, 2.44),
        ("Megrez", 12.26, 57.03, 3.31),
    ],
    "Ursa Minor": [
        ("Polaris", 2.53, 89.26, 1.98),
        ("Yildun", 17.54, 86.59, 4.36),
        ("Epsilon UMi", 16.77, 82.04, 4.23),
        ("Zeta UMi", 15.73, 77.79, 4.32),
        ("Kochab", 14.85, 74.16, 2.08),
        ("Pherkad", 15.35, 71.83, 3.05),
    ],
    "Cassiopeia": [
        ("Segin", 1.91, 63.67, 3.35),
        ("Ruchbah", 1.43, 60.24, 2.68),
        ("Gamma Cas", 0.95, 60.72, 2.47),
        ("Schedar", 0.68, 56.54, 2.24),
        ("Caph", 0.15, 59.15, 2.28),
    ],
    "Cepheus": [
        ("Alderamin", 21.31, 62.59, 2.45),
        ("Alfirk", 21.48, 70.56, 3.23),
        ("Errai", 23.66, 77.63, 3.21),
        ("Iota Cep", 22.83, 66.20, 3.50),
        ("Zeta Cep", 22.18, 58.20, 3.35),
        ("Alderamin", 21.31, 62.59, 2.45),
    ],
    "Draco": [
        ("Eltanin", 17.94, 51.49, 2.23),
        ("Rastaban", 17.51, 52.30, 2.79),
        ("Altais", 19.21, 67.66, 3.07),
        ("Aldhibah", 17.15, 65.71, 3.17),
        ("Edasich", 15.42, 58.97, 3.29),
        ("Thuban", 14.07, 64.38, 3.65),
    ],
    "Cygnus": [
        ("Deneb", 20.69, 45.28, 1.25),
        ("Sadr", 20.37, 40.26, 2.23),
        ("Gienah", 20.77, 33.97, 2.46),
        ("Sadr", 20.37, 40.26, 2.23),
        ("Delta Cyg", 19.75, 45.13, 2.87),
        ("Sadr", 20.37, 40.26, 2.23),
        ("Albireo", 19.51, 27.96, 3.18),
    ],
    "Lyra": [
        ("Vega", 18.62, 38.78, 0.03),
        ("Zeta Lyr", 18.75, 37.60, 4.36),
        ("Sheliak", 18.83, 33.36, 3.52),
        ("Sulafat", 18.98, 32.69, 3.25),
        ("Zeta Lyr", 18.75, 37.60, 4.36),
    ],
    "Aquila": [
        ("Tarazed", 19.77, 10.61, 2.72),
        ("Altair", 19.85, 8.87, 0.76),
        ("Alshain", 19.92, 6.41, 3.71),
        ("Altair", 19.85, 8.87, 0.76),
        ("Zeta Aql", 19.09, 13.86, 2.99),
    ],
    "Hercules": [
        ("Kornephoros", 16.50, 21.49, 2.78),
        ("Zeta Her", 16.69, 31.60, 2.81),
        ("Eta Her", 16.71, 38.92, 3.48),
        ("Pi Her", 17.25, 36.81, 3.16),
        ("Zeta Her", 16.69, 31.60, 2.81),
    ],
    "Bootes": [
        ("Muphrid", 13.91, 18.40, 2.68),
        ("Arcturus", 14.26, 19.18, -0.05),
        ("Izar", 14.75, 27.07, 2.35),
        ("Seginus", 14.53, 38.31, 3.04),
        ("Nekkar", 15.03, 40.39, 3.49),
    ],
    "Corona Borealis": [
        ("Theta CrB", 15.55, 31.36, 4.14),
        ("Nusakan", 15.46, 29.11, 3.66),
        ("Alphecca", 15.58, 26.71, 2.22),
        ("Gamma CrB", 15.71, 26.30, 3.80),
        ("Delta CrB", 15.82, 26.07, 4.59),
    ],
    "Leo": [
        ("Ras Elased", 9.764, 23.77, 2.98),
        ("Algieba", 10.33, 19.84, 2.28),
        ("Regulus", 10.14, 11.97, 1.40),
        ("Denebola", 11.82, 14.57, 2.14),
        ("Zosma", 11.24, 20.52, 2.56),
        ("Algieba", 10.33, 19.84, 2.28),
    ],
    "Cancer": [
        ("Beta Cnc", 8.28, 9.19, 3.52),
        ("Acubens", 8.97, 11.86, 4.25),
        ("Asellus Aus", 8.74, 18.15, 3.94),
        ("Asellus Bor", 8.72, 21.47, 4.66),
    ],
    "Gemini": [
        ("Alhena", 6.63, 16.40, 1.93),
        ("Tejat", 6.38, 22.51, 2.88),
        ("Mebsuta", 6.73, 25.13, 3.06),
        ("Castor", 7.58, 31.89, 1.58),
        ("Pollux", 7.76, 28.03, 1.14),
    ],
    "Auriga": [
        ("Capella", 5.28, 46.00, 0.08),
        ("Menkalinan", 5.99, 44.95, 1.90),
        ("Mahasim", 5.99, 37.21, 2.69),
        ("Hassaleh", 4.95, 33.17, 2.69),
        ("Capella", 5.28, 46.00, 0.08),
    ],
    "Perseus": [
        ("Gamma Per", 3.08, 53.51, 2.91),
        ("Mirfak", 3.41, 49.86, 1.79),
        ("Delta Per", 3.72, 47.79, 3.01),
        ("Epsilon Per", 3.96, 40.01, 2.89),
        ("Delta Per", 3.72, 47.79, 3.01),
        ("Mirfak", 3.41, 49.86, 1.79),
        ("Algol", 3.14, 40.96, 2.12),
    ],
    "Taurus": [
        ("Alcyone", 3.79, 24.11, 2.87),
        ("Aldebaran", 4.60, 16.51, 0.85),
        ("Prima Hyadum", 4.33, 15.63, 3.65),
        ("Aldebaran", 4.60, 16.51, 0.85),
        ("Elnath", 5.44, 28.61, 1.65),
        ("Tianguan", 5.63, 21.14, 3.00),
    ],
    "Aries": [("Hamal", 2.12, 23.46, 2.00), ("Sheratan", 1.91, 20.81, 2.64), ("Mesarthim", 1.89, 19.29, 3.86)],
    "Triangulum": [
        ("Mothallah", 1.88, 29.58, 3.41),
        ("Beta Tri", 2.16, 34.99, 3.00),
        ("Gamma Tri", 2.29, 33.85, 4.01),
        ("Mothallah", 1.88, 29.58, 3.41),
    ],
    "Andromeda": [
        ("Almach", 2.06, 42.33, 2.10),
        ("Mirach", 1.16, 35.62, 2.05),
        ("Delta And", 0.66, 30.86, 3.27),
        ("Alpheratz", 0.14, 29.09, 2.06),
    ],
    "Pegasus": [
        ("Algenib", 0.22, 15.18, 2.83),
        ("Alpheratz", 0.14, 29.09, 2.06),
        ("Scheat", 23.06, 28.08, 2.42),
        ("Markab", 23.08, 15.21, 2.48),
        ("Algenib", 0.22, 15.18, 2.83),
        ("Markab", 23.08, 15.21, 2.48),
        ("Enif", 21.74, 9.88, 2.39),
    ],
    "Canis Major": [
        ("Mirzam", 6.38, -17.96, 1.98),
        ("Sirius", 6.75, -16.72, -1.46),
        ("Wezen", 7.14, -26.39, 1.83),
        ("Adhara", 6.98, -28.97, 1.50),
        ("Wezen", 7.14, -26.39, 1.83),
        ("Aludra", 7.40, -29.30, 2.45),
    ],
    "Canis Minor": [("Procyon", 7.66, 5.22, 0.34), ("Gomeisa", 7.45, 8.29, 2.89)],
}

# One row per star, in first-seen order. Each step of a path is a figure line, listed
# once (a path may trace a line twice) at the star of the path's own constellation.
stars = {}
for cname, star_list in constellations.items():
    for name, ra, dec, mag in star_list:
        stars.setdefault(name, [ra, dec, mag, cname, []])
for cname, star_list in constellations.items():
    for (a, *_), (b, *_) in pairwise(star_list):
        if b in stars[a][4] or a in stars[b][4]:
            continue
        start, end = (a, b) if stars[a][3] == cname else (b, a)
        stars[start][4].append(end)
rows = [(name, ra, dec, mag, cname, ";".join(links) or None) for name, (ra, dec, mag, cname, links) in stars.items()]

# Seven named stars that belong to no figure: no constellation, no links.
rows += [
    ("Spica", 13.42, -11.16, 0.98, None, None),
    ("Antares", 16.49, -26.43, 1.06, None, None),
    ("Fomalhaut", 22.96, -29.62, 1.17, None, None),
    ("Alphard", 9.46, -8.66, 1.99, None, None),
    ("Diphda", 0.73, -17.99, 2.04, None, None),
    ("Nunki", 18.92, -26.30, 2.05, None, None),
    ("Rasalhague", 17.58, 12.56, 2.08, None, None),
]
df = pd.DataFrame(rows, columns=[STAR, RA, DEC, MAG, CONST, LINKS])

# Plot: reads only df and the constants above
xy = [project(ra, dec) for ra, dec in zip(df[RA], df[DEC], strict=True)]
in_constellation = df[CONST].notna()
# A row with no position has nothing to place; every other row draws.
positioned = np.isfinite(df[RA].astype(float)) & np.isfinite(df[DEC].astype(float))
unique_rows = df.index[~df.duplicated(subset=[STAR, RA, DEC]) & positioned]

# Figure lines as (star row, linked star row, constellation of the star the line is listed at);
# a link to an ID that names no star is skipped.
row_of_star = {}
for i, star in zip(df.index, df[STAR], strict=True):
    row_of_star.setdefault(star, i)
figure_lines = []
for i, links, cname in zip(df.index, df[LINKS], df[CONST], strict=True):
    if pd.isna(links):
        continue
    for target in str(links).split(";"):
        j = row_of_star.get(target.strip())
        if j is not None and positioned[i] and positioned[j]:
            figure_lines.append((i, j, cname))

tier_data = {t[0]: [] for t in tiers}
star_size = {}
for i in unique_rows:
    star, ra, dec, mag, cname = df.loc[i, [STAR, RA, DEC, MAG, CONST]]
    # A star with no magnitude still draws, in the faintest tier.
    mag_text = f"{mag:.1f}" if math.isfinite(mag) else "n/a"
    tooltip = f"{star} (mag {mag_text}, RA {ra:.1f}h, Dec {dec:+.0f}°)"
    if pd.notna(cname):
        tooltip += f" — {cname}"
    for tname, lo_m, hi_m, tsize in tiers:
        if lo_m <= mag < hi_m or (not math.isfinite(mag) and tname == tiers[-1][0]):
            tier_data[tname].append({"value": xy[i], "label": tooltip})
            star_size[i] = tsize
            break

# Each constellation name starts at the mean projected position of its figure's
# distinct stars (its own stars and the stars its lines run to); the placement below
# only moves it into clear sky beside the figure.
centroids = {}
figures = {}
for cname, members in df[in_constellation].groupby(CONST, sort=False):
    figure = dict.fromkeys(members[positioned[members.index]].drop_duplicates(subset=[STAR]).index)
    figure.update(dict.fromkeys(j for _, j, c in figure_lines if pd.notna(c) and c == cname))
    figures[cname] = list(figure)
    if figure:
        centroids[cname] = tuple(np.array([xy[i] for i in figure]).mean(axis=0))

# Coordinate graticule (solid, subtle): Dec parallels as concentric circles and
# RA meridians as radial spokes — drawn ourselves so the native dashed guides
# can be turned off in favour of the clean solid sky grid the style guide wants.
grid_points = []
for dec in (60, 30, 0, -30):
    for az_deg in range(0, 361, 4):
        grid_points.append({"value": project(az_deg / 15.0, dec)})
    grid_points.append(None)
for ra_h in range(0, 24, 2):
    grid_points.append({"value": project(ra_h, 85.0)})
    grid_points.append({"value": project(ra_h, BOUNDARY_DEC)})
    grid_points.append(None)

# Constellation stick-figure lines as ONE series: a None break after each line
# collapses the per-constellation legend entries into a single subtle layer.
const_line_points = []
for i, j, cname in figure_lines:
    const_line_points.append({"value": xy[i], "label": f"{df.at[i, STAR]} — {cname}"})
    const_line_points.append({"value": xy[j], "label": f"{df.at[j, STAR]} — {cname}"})
    const_line_points.append(None)

# Ecliptic (the Sun's path) as a proper great circle in equatorial coordinates,
# then projected — a dashed warm reference curve.
obliquity = math.radians(23.44)
ecliptic_points = []
for lon_deg in np.linspace(0, 360, 145):
    lon = math.radians(lon_deg)
    dec_ecl = math.degrees(math.asin(math.sin(obliquity) * math.sin(lon)))
    ra_ecl = (math.degrees(math.atan2(math.cos(obliquity) * math.sin(lon), math.cos(lon))) / 15.0) % 24.0
    if dec_ecl >= BOUNDARY_DEC:
        ecliptic_points.append(
            {"value": project(ra_ecl, dec_ecl), "label": f"Ecliptic ({ra_ecl:.1f}h, {dec_ecl:+.0f}°)"}
        )
    else:
        ecliptic_points.append(None)

# Style — theme-adaptive chrome; Imprint data colors stay constant across themes.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(GRID, INK_MUTED, OCHRE, *tier_colors),
    opacity=0.9,
    opacity_hover=1.0,
    title_font_size=56,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    value_font_size=34,
    tooltip_font_size=34,
    title_font_family="Trebuchet MS, Helvetica, sans-serif",
    label_font_family="Trebuchet MS, Helvetica, sans-serif",
    major_label_font_family="Trebuchet MS, Helvetica, sans-serif",
    legend_font_family="Trebuchet MS, Helvetica, sans-serif",
    value_font_family="Trebuchet MS, Helvetica, sans-serif",
    stroke_width=2.5,
)

# Chart configuration (Canvas hard rule: square 2400x2400 suits the circular sky).
# xrange is widened vs range so the bottom legend's height loss does not squash
# the projected disk into an ellipse (keeps the sky boundary round).
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="star-chart-constellation · python · pygal · anyplot.ai",
    allow_interruptions=True,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=26,
    stroke=True,
    dots_size=7,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(-(R_MAX + 34), R_MAX + 34),
    range=(-(R_MAX + 19), R_MAX + 19),
    margin_top=20,
    margin_bottom=120,
    margin_left=20,
    margin_right=20,
    tooltip_border_radius=6,
    tooltip_fancy_mode=True,
    print_values=False,
    spacing=18,
)

# Solid coordinate graticule (drawn first = furthest back), thin and subtle.
chart.add("RA / Dec grid", grid_points, dots_size=0, stroke_style={"width": 1.5})

# Constellation stick-figure lines (single subtle layer, behind the stars).
chart.add("Constellations", const_line_points, dots_size=0)

# Ecliptic line (dashed warm reference curve).
chart.add("Ecliptic", ecliptic_points, dots_size=0, stroke_style={"dasharray": "16, 12"})

# Star scatter by magnitude tier (stroke=False for dots only).
for tname, _, _, size in tiers:
    chart.add(tname, tier_data[tname], dots_size=size, stroke=False)

# Render SVG; the constellation + coordinate labels are added to it as text below.
svg_str = chart.render(is_unicode=True)

# Use two brightest-star circles (r == bright_size) to build a linear data->pixel
# map; pygal renders dots in add order, so circle order matches all_stars order.
bright_stars_data = [xy[i] for i in unique_rows if df.at[i, MAG] < 1.0]
circles = [dict(re.findall(r'(\w+)="([^"]*)"', tag)) for tag in re.findall(r"<circle\b[^>]*>", svg_str)]
ref_circles = [(float(c["cx"]), float(c["cy"])) for c in circles if c.get("r") == str(bright_size)]
labels_svg = []


def add_text(x, y, text, size, fill, italic=False):
    """Text centred on (x, y), with a page-colored halo so grid lines never cut through it."""
    style = ' font-style="italic"' if italic else ""
    labels_svg.append(
        f'<text x="{x:.1f}" y="{y + 0.35 * size:.1f}" font-family="Trebuchet MS, Helvetica, sans-serif" '
        f'font-size="{size}" fill="{fill}" text-anchor="middle" stroke="{PAGE_BG}" '
        f'stroke-width="{size * 0.18:.2f}" stroke-linejoin="round" paint-order="stroke"{style}>{text}</text>'
    )


def clash(x, y, w, h, obstacles, placed):
    """Penalty per candidate for a w x h label centred on each (x, y) of the arrays x, y:
    obstacles it touches plus labels it overlaps. Only obstacles near the candidates count."""
    ox, oy, orad, weight = obstacles
    near = (
        (ox > x.min() - w / 2 - orad)
        & (ox < x.max() + w / 2 + orad)
        & (oy > y.min() - h / 2 - orad)
        & (oy < y.max() + h / 2 + orad)
    )
    ox, oy, orad, weight = ox[near], oy[near], orad[near], weight[near]
    cx, cy = x[:, None], y[:, None]
    nx = np.clip(ox, cx - w / 2, cx + w / 2)
    ny = np.clip(oy, cy - h / 2, cy + h / 2)
    cost = (weight * (np.hypot(ox - nx, oy - ny) < orad)).sum(axis=1)
    if placed:
        px, py, pw, ph = np.array(placed).T
        overlap = (np.abs(cx - px) < (w + pw) / 2 + 6) & (np.abs(cy - py) < (h + ph) / 2 + 4)
        cost = cost + 10000.0 * overlap.sum(axis=1)
    return cost


def gap(x, y, w, h, pts):
    """Distance from each w x h label centred on (x, y) to the nearest of the points pts (n x 2)."""
    if len(pts) == 0:
        return np.full(len(x), np.inf)
    dx = np.maximum(np.abs(pts[:, 0] - x[:, None]) - w / 2, 0.0)
    dy = np.maximum(np.abs(pts[:, 1] - y[:, None]) - h / 2, 0.0)
    return np.sqrt((dx * dx + dy * dy).min(axis=1))


if len(ref_circles) >= 2 and len(bright_stars_data) >= 2:
    px1, py1 = bright_stars_data[0]
    px2, py2 = bright_stars_data[1]
    sx1, sy1 = ref_circles[0]
    sx2, sy2 = ref_circles[1]
    # Linear mapping: svg_x = a * px + b, svg_y = c * py + d
    a = (sx1 - sx2) / (px1 - px2)
    b = sx1 - a * px1
    c = (sy1 - sy2) / (py1 - py2)
    d = sy1 - c * py1

    def to_svg(px, py):
        return a * px + b, c * py + d

    # Labels live in a group with the transform of pygal's plot group, the frame the
    # circles above were measured in.
    plot_transform = re.search(r'<g transform="([^"]*)" class="plot"', svg_str)
    plot_transform = plot_transform.group(1) if plot_transform else ""

    # Obstacles in pixels: every star and every stick-figure line costs more than the
    # largest distance penalty below (0.6 x 300 px), so a name only lands on a mark when
    # no clear sky exists within reach; constellation stars weigh most.
    obs_x, obs_y, obs_r, obs_w, mark_r = [], [], [], [], []
    for i in unique_rows:
        sx, sy = to_svg(*xy[i])
        obs_x.append(sx)
        obs_y.append(sy)
        obs_r.append(star_size.get(i, 7) + (10 if in_constellation[i] else 5))
        obs_w.append(500.0 if in_constellation[i] else 200.0)
        mark_r.append(star_size.get(i, 7))
    for i, j, _ in figure_lines:
        (x0, y0), (x1, y1) = to_svg(*xy[i]), to_svg(*xy[j])
        for f in np.linspace(0.0, 1.0, max(2, int(math.hypot(x1 - x0, y1 - y0) / 8))):
            obs_x.append(x0 + f * (x1 - x0))
            obs_y.append(y0 + f * (y1 - y0))
            obs_r.append(8)
            obs_w.append(200.0)
            mark_r.append(2)
    obstacles = (np.array(obs_x), np.array(obs_y), np.array(obs_r), np.array(obs_w))
    # The same marks without their padding: one of these under a name is a real overlap.
    marks = (np.array(obs_x), np.array(obs_y), np.array(mark_r), np.full(len(obs_x), 1000.0))
    cx0, cy0 = to_svg(0.0, 0.0)
    disc_px = abs(a) * R_MAX
    placed = []

    # RA hours sit just outside the rim, one per spoke.
    for ra_h in range(0, 24, 2):
        sx, sy = to_svg(*project(ra_h, BOUNDARY_DEC - 9.0))
        add_text(sx, sy, f"{ra_h}h", 38, INK_MUTED)
        placed.append((sx, sy, 38 * 0.6 * len(f"{ra_h}h"), 38))

    # Dec degrees: on each parallel, at the odd RA hour with the clearest sky.
    for dec in (60, 30, 0, -30):
        text = f"{dec:+d}°" if dec else "0°"
        w, h = 38 * 0.6 * len(text), 38
        spots = np.array([to_svg(*project(ra_h, dec)) for ra_h in np.arange(1.0, 24.0, 2.0)])
        sx, sy = spots[np.argmin(clash(spots[:, 0], spots[:, 1], w, h, obstacles, placed))]
        add_text(sx, sy, text, 38, INK_MUTED)
        placed.append((sx, sy, w, h))

    # Constellation names: start at the centroid of the figure and move outward to the
    # nearest clear patch of sky, at most two lines past the rim so a figure on the rim
    # can be named from outside; the stars themselves never move. The
    # longest names, the hardest to fit, take their spots first.
    # Candidate offsets: the centroid itself, then rings of 32 spots every 10 px out to 300 px.
    ring_dist, ring_ang = np.meshgrid(np.arange(10, 301, 10), np.linspace(0, 2 * math.pi, 32, endpoint=False))
    cand_dist = np.concatenate([[0.0], ring_dist.T.ravel()])
    cand_dx = np.concatenate([[0.0], (ring_dist * np.cos(ring_ang)).T.ravel()])
    cand_dy = np.concatenate([[0.0], (ring_dist * np.sin(ring_ang)).T.ravel()])
    name_spot = {}
    for cname in sorted(centroids, key=len, reverse=True):
        w, h = 40 * 0.6 * len(cname), 40
        gx, gy = to_svg(*centroids[cname])
        x, y = gx + cand_dx, gy + cand_dy
        far = np.hypot(np.abs(x - cx0) + w / 2, np.abs(y - cy0) + h / 2) > disc_px + 2 * h
        cost = clash(x, y, w, h, obstacles, placed) + 0.6 * cand_dist + 5000.0 * far
        best = np.argmin(cost)
        name_spot[cname] = (x[best], y[best], w, h)
        placed.append(name_spot[cname])

    # A name reads as the label of the figure nearest to it. A name the search above left
    # less than 5 px nearer to its own stars than to another constellation's is placed
    # again, on a finer 5 px grid within 200 px of its centroid, among the spots where its
    # own figure is nearer by 5 px or more; if there is none, it keeps its spot. A crowded
    # figure may have no padded-clear spot there, so a mark under the name costs more than
    # a mark inside its padding.
    figure_px = {c: {tuple(np.round(to_svg(*xy[i]), 1)) for i in members} for c, members in figures.items()}

    def own_is_nearest(cname, x, y, w, h):
        others = set().union(*(pts for c, pts in figure_px.items() if c != cname)) - figure_px[cname]
        other_gap = gap(x, y, w, h, np.array(sorted(others)).reshape(-1, 2))
        return gap(x, y, w, h, np.array(sorted(figure_px[cname]))) + 5 < other_gap

    misplaced = [
        c for c, (x, y, w, h) in name_spot.items() if not own_is_nearest(c, np.array([x]), np.array([y]), w, h)[0]
    ]
    placed = [spot for spot in placed if spot not in [name_spot[c] for c in misplaced]]
    grid_dx, grid_dy = (v.ravel() for v in np.meshgrid(np.arange(-200, 201, 5.0), np.arange(-200, 201, 5.0)))
    for cname in misplaced:
        w, h = name_spot[cname][2:]
        gx, gy = to_svg(*centroids[cname])
        x, y = gx + grid_dx, gy + grid_dy
        inside = np.hypot(np.abs(x - cx0) + w / 2, np.abs(y - cy0) + h / 2) <= disc_px + 2 * h
        x, y = x[inside], y[inside]
        owned = own_is_nearest(cname, x, y, w, h)
        if owned.any():
            x, y = x[owned], y[owned]
            cost = clash(x, y, w, h, obstacles, placed) + clash(x, y, w, h, marks, []) + 0.6 * np.hypot(x - gx, y - gy)
            best = np.argmin(cost)
            name_spot[cname] = (x[best], y[best], w, h)
        placed.append(name_spot[cname])
    for cname, (x, y, _, _) in name_spot.items():
        add_text(x, y, cname, 40, INK_SOFT, italic=True)

    # Labels live in a group with the transform of pygal's plot group, the frame the
    # circles above were measured in.
    label_group = f'<g class="sky-labels" transform="{plot_transform}">{"".join(labels_svg)}</g>'
    svg_str = svg_str.replace("</svg>", label_group + "</svg>")

# Save interactive HTML (SVG) version.
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg_str)

# Convert modified SVG to PNG at the exact canvas contract size.
cairosvg.svg2png(
    bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=2400, output_height=2400
)
