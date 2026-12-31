"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome").
# A star chart is intrinsically a night-sky view, so the two themes are read as:
#   dark  -> literal night sky: pale stars on near-black #1A1A17
#   light -> printed star atlas: ink stars on warm cream #FAF8F1
# Star MAGNITUDE is encoded by point SIZE (the real data dimension); the star tone
# only flips with the theme so the chart stays legible on both surfaces.
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Sky-specific theme tones (structural chrome, not categorical data)
STAR_BRIGHT = "#1A1A17" if THEME == "light" else "#FFFDE7"
STAR_MID = "#3D4D6B" if THEME == "light" else "#DDE3F0"
STAR_DIM = "#8089A0" if THEME == "light" else "#9FB0C4"
LINE_COLOR = "#4467A3" if THEME == "light" else "#5E7BB5"  # Imprint blue (lightened on dark)
GRID_COLOR = "#B4BBCB" if THEME == "light" else "#3D4A66"
GRID_LABEL = "#6A7388" if THEME == "light" else "#8290B0"
CNAME_COLOR = "#5A6478" if THEME == "light" else "#9BA6BD"  # constellation names
SNAME_COLOR = "#2A2A26" if THEME == "light" else "#D6DCE6"  # bright star names

# Constants
BRIGHT_STAR_MAG = 1.0  # stars brighter than this (first magnitude) get a name label
MAGNITUDE_STEPS = [0, 1, 2, 3, 4]  # magnitudes shown in the size legend
DEC_STEP = 30  # declination grid spacing (degrees)
LINE_SAMPLES = 8  # points per stick-figure line that names avoid when they are placed
SOUTHMOST_DEC = -80  # the stereographic disc grows without bound toward the south pole
# the sky boundary is never drawn north of the celestial equator
# IAU abbreviation -> full constellation name; an abbreviation not listed is shown as it is
IAU_NAMES = {
    "And": "Andromeda",
    "Aql": "Aquila",
    "Aur": "Auriga",
    "Boo": "Boötes",
    "CMa": "Canis Major",
    "CMi": "Canis Minor",
    "Cas": "Cassiopeia",
    "Cep": "Cepheus",
    "CrB": "Corona Bor.",
    "Cyg": "Cygnus",
    "Dra": "Draco",
    "Gem": "Gemini",
    "Her": "Hercules",
    "Leo": "Leo",
    "Lyr": "Lyra",
    "Oph": "Ophiuchus",
    "Ori": "Orion",
    "Peg": "Pegasus",
    "Per": "Perseus",
    "Sco": "Scorpius",
    "Tau": "Taurus",
    "UMa": "Ursa Major",
    "UMi": "Ursa Minor",
    "Vir": "Virgo",
}

# Columns: set these to your table's column names
STAR = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAGNITUDE = "Magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Links"  # role: links

# Data: real bright stars of 24 constellations plus five that belong to none; replace this block with your own
# star table, for example df = pd.read_csv("stars.csv")
# Star catalog: (name, RA in hours, Dec in degrees, magnitude, constellation, stick-figure links)
stars_data = [
    # Orion
    ("Betelgeuse", 5.92, 7.41, 0.42, "Ori", "Bellatrix;Alnilam"),
    ("Rigel", 5.24, -8.20, 0.13, "Ori", "Saiph"),
    ("Bellatrix", 5.42, 6.35, 1.64, "Ori", "Mintaka"),
    ("Mintaka", 5.53, -0.30, 2.23, "Ori", "Alnilam;Rigel"),
    ("Alnilam", 5.60, -1.20, 1.69, "Ori", "Alnitak"),
    ("Alnitak", 5.68, -1.94, 1.77, "Ori", "Saiph"),
    ("Saiph", 5.80, -9.67, 2.09, "Ori", ""),
    # Ursa Major
    ("Dubhe", 11.06, 61.75, 1.79, "UMa", "Merak"),
    ("Merak", 11.03, 56.38, 2.37, "UMa", "Phecda"),
    ("Phecda", 11.90, 53.69, 2.44, "UMa", "Megrez"),
    ("Megrez", 12.26, 57.03, 3.31, "UMa", "Dubhe;Alioth"),
    ("Alioth", 12.90, 55.96, 1.77, "UMa", "Mizar"),
    ("Mizar", 13.40, 54.93, 2.27, "UMa", "Alkaid"),
    ("Alkaid", 13.79, 49.31, 1.86, "UMa", ""),
    # Ursa Minor
    ("Polaris", 2.53, 89.26, 1.98, "UMi", "Yildun"),
    ("Yildun", 17.54, 86.59, 4.36, "UMi", "Epsilon UMi"),
    ("Epsilon UMi", 16.77, 82.04, 4.21, "UMi", "Zeta UMi"),
    ("Zeta UMi", 15.73, 77.79, 4.32, "UMi", "Kochab;Eta UMi"),
    ("Kochab", 14.85, 74.16, 2.08, "UMi", "Pherkad"),
    ("Pherkad", 15.35, 71.83, 3.05, "UMi", "Eta UMi"),
    ("Eta UMi", 16.29, 75.76, 4.95, "UMi", ""),
    # Cassiopeia
    ("Caph", 0.15, 59.15, 2.27, "Cas", "Schedar"),
    ("Schedar", 0.68, 56.54, 2.23, "Cas", "Gamma Cas"),
    ("Gamma Cas", 0.95, 60.72, 2.47, "Cas", "Ruchbah"),
    ("Ruchbah", 1.43, 60.24, 2.68, "Cas", "Segin"),
    ("Segin", 1.91, 63.67, 3.37, "Cas", ""),
    # Cepheus
    ("Alderamin", 21.31, 62.59, 2.45, "Cep", "Alfirk;Zeta Cep"),
    ("Alfirk", 21.48, 70.56, 3.23, "Cep", "Errai;Iota Cep"),
    ("Errai", 23.66, 77.63, 3.21, "Cep", "Iota Cep"),
    ("Iota Cep", 22.83, 66.20, 3.52, "Cep", "Zeta Cep"),
    ("Zeta Cep", 22.18, 58.20, 3.35, "Cep", ""),
    # Draco
    ("Eltanin", 17.94, 51.49, 2.23, "Dra", "Rastaban;Grumium"),
    ("Rastaban", 17.51, 52.30, 2.79, "Dra", "Grumium"),
    ("Grumium", 17.89, 56.87, 3.75, "Dra", "Altais"),
    ("Altais", 19.21, 67.66, 3.07, "Dra", "Epsilon Dra;Chi Dra"),
    ("Epsilon Dra", 19.80, 70.27, 3.83, "Dra", ""),
    ("Chi Dra", 18.35, 72.73, 3.57, "Dra", "Aldhibah"),
    ("Aldhibah", 17.15, 65.71, 3.17, "Dra", "Eta Dra"),
    ("Eta Dra", 16.40, 61.51, 2.74, "Dra", "Theta Dra"),
    ("Theta Dra", 16.03, 58.57, 4.01, "Dra", "Edasich"),
    ("Edasich", 15.42, 58.97, 3.29, "Dra", "Thuban"),
    ("Thuban", 14.07, 64.38, 3.65, "Dra", "Kappa Dra"),
    ("Kappa Dra", 12.56, 69.79, 3.87, "Dra", "Giausar"),
    ("Giausar", 11.52, 69.33, 3.82, "Dra", ""),
    # Leo
    ("Regulus", 10.14, 11.97, 1.35, "Leo", "Chertan;Algieba"),
    ("Denebola", 11.82, 14.57, 2.13, "Leo", ""),
    ("Algieba", 10.33, 19.84, 2.28, "Leo", "Zosma"),
    ("Zosma", 11.24, 20.52, 2.56, "Leo", "Denebola"),
    ("Chertan", 11.24, 15.43, 3.33, "Leo", "Zosma;Denebola"),
    # Virgo
    ("Spica", 13.42, -11.16, 0.97, "Vir", "Heze;Porrima"),
    ("Porrima", 12.69, -1.45, 2.74, "Vir", "Auva;Zavijava"),
    ("Vindemiatrix", 13.04, 10.96, 2.85, "Vir", ""),
    ("Auva", 12.93, 3.40, 3.38, "Vir", "Vindemiatrix;Heze"),
    ("Heze", 13.58, -0.60, 3.37, "Vir", ""),
    ("Zavijava", 11.84, 1.76, 3.61, "Vir", ""),
    # Cygnus
    ("Deneb", 20.69, 45.28, 1.25, "Cyg", "Sadr"),
    ("Sadr", 20.37, 40.26, 2.20, "Cyg", "Albireo;Gienah Cyg"),
    ("Gienah Cyg", 20.77, 33.97, 2.46, "Cyg", ""),
    ("Delta Cyg", 19.75, 45.13, 2.87, "Cyg", "Sadr"),
    ("Albireo", 19.51, 27.96, 3.08, "Cyg", ""),
    # Lyra
    ("Vega", 18.62, 38.78, 0.03, "Lyr", "Sheliak;Sulafat"),
    ("Sheliak", 18.83, 33.36, 3.45, "Lyr", "Sulafat"),
    ("Sulafat", 18.98, 32.69, 3.24, "Lyr", ""),
    # Hercules
    ("Kornephoros", 16.50, 21.49, 2.78, "Her", "Zeta Her"),
    ("Zeta Her", 16.69, 31.60, 2.81, "Her", "Eta Her;Epsilon Her"),
    ("Eta Her", 16.71, 38.92, 3.48, "Her", "Pi Her"),
    ("Pi Her", 17.25, 36.81, 3.16, "Her", "Epsilon Her"),
    ("Epsilon Her", 17.00, 30.93, 3.92, "Her", "Sarin"),
    ("Sarin", 17.25, 24.84, 3.14, "Her", "Rasalgethi"),
    ("Rasalgethi", 17.24, 14.39, 3.48, "Her", ""),
    # Ophiuchus
    ("Rasalhague", 17.58, 12.56, 2.08, "Oph", "Cebalrai;Kappa Oph"),
    ("Cebalrai", 17.72, 4.57, 2.77, "Oph", "Sabik"),
    ("Sabik", 17.17, -15.72, 2.43, "Oph", "Zeta Oph"),
    ("Zeta Oph", 16.62, -10.57, 2.56, "Oph", "Yed Prior"),
    ("Yed Prior", 16.24, -3.69, 3.03, "Oph", "Kappa Oph"),
    ("Kappa Oph", 16.96, 9.38, 3.20, "Oph", ""),
    # Scorpius
    ("Antares", 16.49, -26.43, 0.96, "Sco", "Pi Sco"),
    ("Dschubba", 16.01, -22.62, 2.32, "Sco", "Antares"),
    ("Graffias", 16.09, -19.81, 2.62, "Sco", "Dschubba"),
    ("Pi Sco", 15.98, -26.11, 2.89, "Sco", "Dschubba"),
    # Aquila
    ("Altair", 19.85, 8.87, 0.77, "Aql", "Tarazed;Alshain"),
    ("Tarazed", 19.77, 10.61, 2.72, "Aql", ""),
    ("Alshain", 19.92, 6.41, 3.71, "Aql", ""),
    # Gemini
    ("Pollux", 7.76, 28.03, 1.14, "Gem", "Alhena"),
    ("Castor", 7.58, 31.89, 1.58, "Gem", "Pollux;Mebsuta"),
    ("Alhena", 6.63, 16.40, 1.93, "Gem", ""),
    ("Tejat", 6.38, 22.51, 2.88, "Gem", ""),
    ("Mebsuta", 6.73, 25.13, 2.98, "Gem", "Tejat"),
    # Canis Minor
    ("Procyon", 7.66, 5.22, 0.34, "CMi", "Gomeisa"),
    ("Gomeisa", 7.45, 8.29, 2.89, "CMi", ""),
    # Canis Major
    ("Sirius", 6.75, -16.72, -1.46, "CMa", "Mirzam;Muliphein;Wezen"),
    ("Mirzam", 6.38, -17.96, 1.98, "CMa", ""),
    ("Muliphein", 7.06, -15.63, 4.11, "CMa", ""),
    ("Wezen", 7.14, -26.39, 1.83, "CMa", "Adhara;Aludra"),
    ("Adhara", 6.98, -28.97, 1.50, "CMa", ""),
    ("Aludra", 7.40, -29.30, 2.45, "CMa", ""),
    # Taurus
    ("Aldebaran", 4.60, 16.51, 0.85, "Tau", "Tianguan;Alcyone"),
    ("Elnath", 5.44, 28.61, 1.65, "Tau", ""),
    ("Alcyone", 3.79, 24.11, 2.87, "Tau", ""),
    ("Tianguan", 5.63, 21.14, 3.00, "Tau", "Elnath"),
    # Perseus
    ("Mirfak", 3.41, 49.86, 1.80, "Per", "Algol;Epsilon Per"),
    ("Algol", 3.14, 40.96, 2.12, "Per", ""),
    ("Zeta Per", 3.90, 31.88, 2.85, "Per", ""),
    ("Epsilon Per", 3.96, 40.01, 2.89, "Per", "Zeta Per"),
    # Auriga
    ("Capella", 5.28, 46.00, 0.08, "Aur", "Menkalinan;Hassaleh"),
    ("Menkalinan", 5.99, 44.95, 1.90, "Aur", "Theta Aur"),
    ("Theta Aur", 5.99, 37.21, 2.62, "Aur", "Elnath"),
    ("Hassaleh", 4.95, 33.17, 2.69, "Aur", "Elnath"),
    # Bootes
    ("Arcturus", 14.26, 19.18, -0.05, "Boo", "Izar;Muphrid;Seginus"),
    ("Izar", 14.75, 27.07, 2.37, "Boo", "Delta Boo"),
    ("Muphrid", 13.91, 18.40, 2.68, "Boo", ""),
    ("Seginus", 14.53, 38.31, 3.03, "Boo", "Nekkar"),
    ("Nekkar", 15.03, 40.39, 3.49, "Boo", "Delta Boo"),
    ("Delta Boo", 15.26, 33.31, 3.47, "Boo", ""),
    # Corona Borealis
    ("Alphecca", 15.58, 26.71, 2.23, "CrB", "Nusakan;Gamma CrB"),
    ("Nusakan", 15.46, 29.11, 3.68, "CrB", "Theta CrB"),
    ("Theta CrB", 15.55, 31.36, 4.14, "CrB", ""),
    ("Gamma CrB", 15.71, 26.30, 3.84, "CrB", "Delta CrB"),
    ("Delta CrB", 15.83, 26.07, 4.63, "CrB", ""),
    # Andromeda
    ("Alpheratz", 0.14, 29.09, 2.06, "And", "Mirach;Scheat;Algenib"),
    ("Mirach", 1.16, 35.62, 2.05, "And", "Almach"),
    ("Almach", 2.07, 42.33, 2.17, "And", ""),
    # Pegasus
    ("Markab", 23.08, 15.21, 2.49, "Peg", "Algenib"),
    ("Scheat", 23.06, 28.08, 2.42, "Peg", "Markab"),
    ("Algenib", 0.22, 15.18, 2.84, "Peg", ""),
]

# Bright stars that belong to no stick figure, in the same look as the rest
stars_data += [
    ("Fomalhaut", 22.96, -29.62, 1.16, "", ""),
    ("Alphard", 9.46, -8.66, 1.98, "", ""),
    ("Hamal", 2.12, 23.46, 2.01, "", ""),
    ("Diphda", 0.73, -17.99, 2.04, "", ""),
    ("Nunki", 18.92, -26.30, 2.05, "", ""),
]

df = pd.DataFrame(stars_data, columns=[STAR, RA, DEC, MAGNITUDE, CONSTELLATION, LINKS])

# Plot: reads only df and the constants above
stars = df.dropna(subset=[RA, DEC, MAGNITUDE]).reset_index(drop=True)
star_names = stars[STAR].astype(str).tolist()
ra_hours = stars[RA].to_numpy(dtype=float)
dec_deg = stars[DEC].to_numpy(dtype=float)
magnitudes = stars[MAGNITUDE].to_numpy(dtype=float)
constellations = stars[CONSTELLATION].fillna("").astype(str).tolist()
name_to_idx = {name: i for i, name in enumerate(star_names)}

# Stereographic projection centred on the north celestial pole, seen from the ground:
# 0h at the top and right ascension growing clockwise (6h on the right)
ra_rad = ra_hours * (2 * np.pi / 24)
proj_r = np.cos(np.deg2rad(dec_deg)) / (1 + np.sin(np.deg2rad(dec_deg)))
proj_x = proj_r * np.sin(ra_rad)
proj_y = proj_r * np.cos(ra_rad)

# Sky boundary: the next grid-step circle south of the southernmost star
dec_limit = int(np.clip(np.floor(np.nanmin(dec_deg) / 10) * 10, SOUTHMOST_DEC, 0))
r_limit = np.cos(np.deg2rad(dec_limit)) / (1 + np.sin(np.deg2rad(dec_limit)))
view_range = r_limit * 1.09

# Invert magnitude to point size: brighter (lower mag) = bigger
mag_min, mag_max = np.nanmin(magnitudes), np.nanmax(magnitudes)
mag_span = max(mag_max - mag_min, 1e-9)
size_min, size_max = 5, 44
sizes = size_min + (size_max - size_min) * (mag_max - magnitudes) / mag_span

# Star tone by magnitude (brightest -> brightest tone for the theme)
frac = (magnitudes - mag_min) / mag_span
star_colors = np.where(frac < 0.3, STAR_BRIGHT, np.where(frac < 0.6, STAR_MID, STAR_DIM)).tolist()

# Figure — square plot frame so the sky disc stays circular; borders sum to a 2400 x 2400 canvas
FRAME = 2240
p = figure(
    frame_width=FRAME,
    frame_height=FRAME,
    title="star-chart-constellation · python · bokeh · anyplot.ai",
    tools="pan,wheel_zoom,box_zoom,reset",
    toolbar_location=None,  # bokeh's default toolbar shrinks the saved PNG below the canvas size
    x_range=Range1d(-view_range, view_range),
    y_range=Range1d(-view_range, view_range),
    min_border_left=80,
    min_border_right=80,
    min_border_top=120,
    min_border_bottom=40,
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
px_per_unit = FRAME / (2 * view_range)

# RA/Dec coordinate grid, drawn in the same projection as the stars
theta = np.linspace(0, 2 * np.pi, 361)
dec_circles = list(range(int(np.ceil((dec_limit + 1) / DEC_STEP)) * DEC_STEP, 90, DEC_STEP))
circle_r = [np.cos(np.deg2rad(d)) / (1 + np.sin(np.deg2rad(d))) for d in dec_circles]
p.multi_line(
    xs=[r * np.sin(theta) for r in circle_r],
    ys=[r * np.cos(theta) for r in circle_r],
    line_color=GRID_COLOR,
    line_alpha=0.8,
    line_width=1.6,
    line_dash="dotted",
)
meridian_dec = np.linspace(dec_limit, 88, 120)
meridian_r = np.cos(np.deg2rad(meridian_dec)) / (1 + np.sin(np.deg2rad(meridian_dec)))
ra_grid = np.arange(0, 24, 3)
p.multi_line(
    xs=[meridian_r * np.sin(h * np.pi / 12) for h in ra_grid],
    ys=[meridian_r * np.cos(h * np.pi / 12) for h in ra_grid],
    line_color=GRID_COLOR,
    line_alpha=0.8,
    line_width=1.6,
    line_dash="dotted",
)

# Circular sky boundary with hour ticks, like the rim of a planisphere
p.ellipse(
    x=0, y=0, width=2 * r_limit, height=2 * r_limit, fill_color=None, line_color=INK_SOFT, line_width=3, line_alpha=0.7
)
hours = np.arange(24)
tick_len = np.where(hours % 3 == 0, 0.045, 0.022)
p.segment(
    x0=r_limit * np.sin(hours * np.pi / 12),
    y0=r_limit * np.cos(hours * np.pi / 12),
    x1=(r_limit + tick_len) * np.sin(hours * np.pi / 12),
    y1=(r_limit + tick_len) * np.cos(hours * np.pi / 12),
    line_color=INK_SOFT,
    line_width=2.5,
    line_alpha=0.7,
)

# Hour labels outside the rim
ra_label_r = r_limit + 0.11
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource(
            data={
                "x": ra_label_r * np.sin(ra_grid * np.pi / 12),
                "y": ra_label_r * np.cos(ra_grid * np.pi / 12),
                "text": [f"{h}h" for h in ra_grid],
            }
        ),
        text_align="center",
        text_baseline="middle",
        text_font_size="30pt",
        text_color=GRID_LABEL,
    )
)

# Constellation stick figures: one segment per link, from a star to every star it names
seg_from, seg_to = [], []
for i1, link_text in enumerate(stars[LINKS]):
    if isinstance(link_text, str) and link_text:
        for target in link_text.split(";"):
            if target.strip() in name_to_idx:
                seg_from.append(i1)
                seg_to.append(name_to_idx[target.strip()])
segments = ColumnDataSource(
    data={"x0": proj_x[seg_from], "y0": proj_y[seg_from], "x1": proj_x[seg_to], "y1": proj_y[seg_to]}
)
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", source=segments, line_color=LINE_COLOR, line_alpha=0.5, line_width=2.5)

# Stars
star_source = ColumnDataSource(
    data={
        "x": proj_x,
        "y": proj_y,
        "size": sizes,
        "color": star_colors,
        "name": star_names,
        "mag": [f"{m:.2f}" for m in magnitudes],
        "constellation": constellations,
    }
)
star_renderer = p.scatter(x="x", y="y", size="size", color="color", alpha=0.92, line_color=None, source=star_source)
p.add_tools(
    HoverTool(
        renderers=[star_renderer], tooltips=[(STAR, "@name"), (MAGNITUDE, "@mag"), (CONSTELLATION, "@constellation")]
    )
)

# Label placement: each name takes the nearby spot that covers the fewest stars, lines and earlier labels.
# Obstacles in screen pixels: every star (its radius) and points sampled along every stick-figure line.
t_samples = np.linspace(0.15, 0.85, LINE_SAMPLES)
line_px = (np.outer(1 - t_samples, proj_x[seg_from]) + np.outer(t_samples, proj_x[seg_to])).ravel()
line_py = (np.outer(1 - t_samples, proj_y[seg_from]) + np.outer(t_samples, proj_y[seg_to])).ravel()
obstacle_x = np.concatenate([proj_x, line_px]) * px_per_unit
obstacle_y = np.concatenate([proj_y, line_py]) * px_per_unit
obstacle_r = np.concatenate([sizes / 2 + 12, np.full(line_px.size, 6.0)])
obstacle_w = np.concatenate([8 + sizes / 4, np.full(line_px.size, 1.0)])
star_owner = np.array(constellations, dtype=object)
obstacle_owner = np.concatenate([star_owner, np.repeat(star_owner[seg_from], LINE_SAMPLES)])
placed_boxes = []


def label_cost(cx, cy, w, h):
    # cx and cy are one position or an array of candidate positions; the result has their shape
    cx, cy = np.asarray(cx, dtype=float), np.asarray(cy, dtype=float)
    gap_x = np.maximum(np.abs(obstacle_x - cx[..., None]) - w / 2, 0)
    gap_y = np.maximum(np.abs(obstacle_y - cy[..., None]) - h / 2, 0)
    cost = np.sum(obstacle_w * (gap_x**2 + gap_y**2 < obstacle_r**2), axis=-1)
    for bx, by, bw, bh in placed_boxes:
        cost = cost + 100 * ((np.abs(cx - bx) < (w + bw) / 2 + 6) & (np.abs(cy - by) < (h + bh) / 2 + 4))
    return cost + 100 * (np.hypot(cx, cy) + w / 2 > r_limit * px_per_unit)


def own_figure_cost(cx, cy, w, h, owner, ratio):
    # a name must stand nearer to its own figure than to any other (box edge to the nearest star or line sample)
    dist = np.hypot(
        np.maximum(np.abs(obstacle_x - cx[:, None]) - w / 2, 0), np.maximum(np.abs(obstacle_y - cy[:, None]) - h / 2, 0)
    )
    is_own = obstacle_owner == owner
    is_other = ~is_own & (obstacle_owner != "")
    own = np.min(dist, axis=1, where=is_own, initial=np.inf)
    other = np.min(dist, axis=1, where=is_other, initial=np.inf)
    return 300 * (own * ratio >= other) + 0.3 * own


STAR_LABEL_PT, CONST_LABEL_PT, GRID_LABEL_PT = 24, 22, 30
star_font_px, const_font_px, grid_font_px = STAR_LABEL_PT * 4 / 3, CONST_LABEL_PT * 4 / 3, GRID_LABEL_PT * 4 / 3

# Declination labels: one column along the half-hour direction between meridians that crosses the fewest stars
dec_label_r = np.array(circle_r + [r_limit - 0.09])
dec_text = [f"{d:+d}°" for d in dec_circles + [dec_limit]]
dec_w = 0.55 * grid_font_px * max(len(t) for t in dec_text)
dec_h = grid_font_px * 1.1
dec_angle = min(
    np.arange(0.5, 24, 1.0) * np.pi / 12,
    key=lambda a: sum(
        label_cost(r * px_per_unit * np.sin(a), r * px_per_unit * np.cos(a), dec_w, dec_h) for r in dec_label_r
    ),
)
dec_x, dec_y = dec_label_r * np.sin(dec_angle), dec_label_r * np.cos(dec_angle)
placed_boxes.extend((x * px_per_unit, y * px_per_unit, dec_w, dec_h) for x, y in zip(dec_x, dec_y, strict=True))
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource(data={"x": dec_x, "y": dec_y, "text": dec_text}),
        text_align="center",
        text_baseline="middle",
        text_font_size=f"{GRID_LABEL_PT}pt",
        text_color=GRID_LABEL,
        background_fill_color=PAGE_BG,
        background_fill_alpha=0.85,
    )
)

# Constellation names near the centroid of their stars
cx_list, cy_list, ctext, cxo, cyo = [], [], [], [], []
spots = np.array(
    [
        (d * np.cos(a), d * np.sin(a))
        for d in list(range(0, 120, 10)) + list(range(120, 325, 25))
        for a in np.linspace(0, 2 * np.pi, 72, endpoint=False)
    ]
)
name_order = pd.Series([c for c in constellations if c]).value_counts().index.tolist()
centroids = {
    c: (np.mean(proj_x[[i for i, cn in enumerate(constellations) if cn == c]]) * px_per_unit,
        np.mean(proj_y[[i for i, cn in enumerate(constellations) if cn == c]]) * px_per_unit)
    for c in name_order
}  # fmt: skip
# crowding: stars and line samples of other figures within 170 px of a figure's centroid
crowding = {
    c: np.sum((np.hypot(obstacle_x - gx, obstacle_y - gy) < 170) & (obstacle_owner != c) & (obstacle_owner != ""))
    for c, (gx, gy) in centroids.items()
}
crowded = sorted(name_order, key=lambda c: -crowding[c])[:2]
for c in sorted(name_order, key=lambda c: c not in crowded):  # the two most crowded choose first, then the largest
    name = IAU_NAMES.get(c, c)
    w, h = 0.55 * const_font_px * len(name), const_font_px * 1.1
    gx, gy = centroids[c]
    ratio = 2 if c in crowded else 1.25
    cand_x, cand_y = gx + spots[:, 0], gy + spots[:, 1]
    total = (
        label_cost(cand_x, cand_y, w, h)
        + own_figure_cost(cand_x, cand_y, w, h, c, ratio)
        + 0.02 * np.hypot(spots[:, 0], spots[:, 1])
    )
    ox, oy = spots[np.argmin(total)]
    placed_boxes.append((gx + ox, gy + oy, w, h))
    cx_list.append(gx / px_per_unit)
    cy_list.append(gy / px_per_unit)
    ctext.append(name)
    cxo.append(ox)
    cyo.append(oy)

# Bright named stars (first magnitude), placed after the constellation names: above, below, beside or diagonal
bright = [i for i in np.argsort(magnitudes) if magnitudes[i] < BRIGHT_STAR_MAG]
bx, by, btext, bxo, byo = [], [], [], [], []
for i in bright:
    w, h = 0.62 * star_font_px * len(star_names[i]), star_font_px * 1.1
    sx, sy, gap = proj_x[i] * px_per_unit, proj_y[i] * px_per_unit, sizes[i] / 2 + 6
    spots = [(0, gap + h / 2), (0, -gap - h / 2), (gap + w / 2, 0), (-gap - w / 2, 0)]
    spots += [(sgx * (gap + w / 2 - 10), sgy * (gap + h / 2 - 4)) for sgx in (1, -1) for sgy in (1, -1)]
    ox, oy = min(spots, key=lambda o: label_cost(sx + o[0], sy + o[1], w, h) + 0.002 * np.hypot(*o))
    placed_boxes.append((sx + ox, sy + oy, w, h))
    bx.append(proj_x[i])
    by.append(proj_y[i])
    btext.append(star_names[i])
    bxo.append(ox)
    byo.append(oy)

p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        x_offset="x_offset",
        y_offset="y_offset",
        source=ColumnDataSource(data={"x": cx_list, "y": cy_list, "text": ctext, "x_offset": cxo, "y_offset": cyo}),
        text_font_size=f"{CONST_LABEL_PT}pt",
        text_color=CNAME_COLOR,
        text_font_style="italic",
        text_align="center",
        text_baseline="middle",
    )
)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        x_offset="x_offset",
        y_offset="y_offset",
        source=ColumnDataSource(data={"x": bx, "y": by, "text": btext, "x_offset": bxo, "y_offset": byo}),
        text_font_size=f"{STAR_LABEL_PT}pt",
        text_color=SNAME_COLOR,
        text_font_style="bold",
        text_align="center",
        text_baseline="middle",
    )
)

# Magnitude size legend in the free lower-left corner outside the sky disc
legend_mags = np.array(MAGNITUDE_STEPS, dtype=float)
legend_x = -view_range + (0.10 + 0.115 * np.arange(len(legend_mags))) * view_range
legend_y = np.full(len(legend_mags), -view_range * 0.90)
legend_sizes = np.clip(size_min + (size_max - size_min) * (mag_max - legend_mags) / mag_span, size_min, size_max)
legend_frac = (legend_mags - mag_min) / mag_span
legend_colors = np.where(legend_frac < 0.3, STAR_BRIGHT, np.where(legend_frac < 0.6, STAR_MID, STAR_DIM)).tolist()
p.scatter(x=legend_x, y=legend_y, size=legend_sizes, color=legend_colors, alpha=0.92, line_color=None)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        y_offset="y_offset",
        source=ColumnDataSource(
            data={
                "x": np.append(legend_x, legend_x[0]),
                "y": np.append(legend_y, legend_y[0]),
                "text": [f"{m:g}" for m in legend_mags] + [MAGNITUDE],
                "y_offset": [-48] * len(legend_mags) + [52],
            }
        ),
        text_font_size="30pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.axis.visible = False
p.grid.grid_line_color = None
p.outline_line_color = None

# Save — interactive HTML + headless-Chrome screenshot (export_png is unavailable here)
output_file(f"plot-{THEME}.html", title="Star Chart with Constellations")
save(p)

W, H = 2400, 2400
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme colour so no white line shows along the anti-aliased canvas edge
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
