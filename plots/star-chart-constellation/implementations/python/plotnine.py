""" anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_continuous,
    scale_size_continuous,
    theme,
    theme_void,
)


# Theme-adaptive chrome (Imprint palette + tokens)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: brand green (position 1) draws the constellation stick-figures,
# the leading data layer. Stars take the theme ink: magnitude is encoded by size
# and opacity, never by colour.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
STAR_COLOR = INK
GRID_COLOR = INK

# Constants
CENTER_RA_H = 12.0  # stereographic projection centre: right ascension in hours
CENTER_DEC_DEG = 30.0  # ... and declination in degrees (northern sky)
RADIUS_LIMIT = 3.5  # circular sky boundary in projection units
RA_LABEL_GAP = 0.2  # distance of the RA labels outside the boundary
DEC_LABEL_RA_H = 12.0  # meridian that carries the declination tick labels
DEC_RINGS = [-40, -20, 0, 20, 40, 60]  # declination grid circles, degrees
RA_POLAR_DEC = -50  # declination where meridians that run into the south pole carry their label
RA_STEP_H = 3  # right ascension grid meridians every 3 hours

# Display names of the constellations
CONSTELLATION_NAMES = {
    "Ori": "ORION",
    "UMa": "URSA MAJOR",
    "Cas": "CASSIOPEIA",
    "Leo": "LEO",
    "Cyg": "CYGNUS",
    "Sco": "SCORPIUS",
    "Gem": "GEMINI",
    "Lyr": "LYRA",
    "Aql": "AQUILA",
    "Tau": "TAURUS",
    "CMa": "CANIS MAJOR",
    "Per": "PERSEUS",
    "And": "ANDROMEDA",
    "Boo": "BOÖTES",
    "Sgr": "SAGITTARIUS",
    "Aur": "AURIGA",
    "CrB": "COR. BOREALIS",
    "CMi": "CANIS MINOR",
    "Peg": "PEGASUS",
    "Vir": "VIRGO",
    "UMi": "URSA MINOR",
    "Dra": "DRACO",
}
LABEL_CHAR_W = 0.115  # approximate label width per character, projection units
LABEL_H = 0.21  # approximate label height, projection units
LABEL_REACH = 0.9  # farthest a label may sit from its centroid


def project(ra_hours, dec_deg):
    """Stereographic projection centred on the constants above; x flipped so RA increases right-to-left."""
    ra_r = np.radians(np.asarray(ra_hours, dtype=float) * 15.0)
    dec_r = np.radians(np.asarray(dec_deg, dtype=float))
    ra0 = np.radians(CENTER_RA_H * 15.0)
    dec0 = np.radians(CENTER_DEC_DEG)
    cos_c = np.sin(dec0) * np.sin(dec_r) + np.cos(dec0) * np.cos(dec_r) * np.cos(ra_r - ra0)
    k = 2.0 / (1.0 + cos_c)
    x = -k * np.cos(dec_r) * np.sin(ra_r - ra0)
    y = k * (np.cos(dec0) * np.sin(dec_r) - np.sin(dec0) * np.cos(dec_r) * np.cos(ra_r - ra0))
    return x, y


# Columns: set these to your table's column names
STAR_ID = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAGNITUDE = "Apparent magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Linked stars"  # role: links

# Data: replace this block with your own stars table, for example df = pd.read_csv("stars.csv");
# LINKS holds the stars a row is joined to by a stick-figure line, and a star in no figure has no constellation
catalog = [
    # Orion
    ("Betelgeuse", 5.92, 7.41, 0.42, "Ori"),
    ("Rigel", 5.24, -8.20, 0.13, "Ori"),
    ("Bellatrix", 5.42, 6.35, 1.64, "Ori"),
    ("Mintaka", 5.53, -0.30, 2.23, "Ori"),
    ("Alnilam", 5.60, -1.20, 1.69, "Ori"),
    ("Alnitak", 5.68, -1.94, 1.77, "Ori"),
    ("Saiph", 5.80, -9.67, 2.09, "Ori"),
    # Ursa Major (Big Dipper)
    ("Dubhe", 11.06, 61.75, 1.79, "UMa"),
    ("Merak", 11.02, 56.38, 2.37, "UMa"),
    ("Phecda", 11.90, 53.69, 2.44, "UMa"),
    ("Megrez", 12.26, 57.03, 3.31, "UMa"),
    ("Alioth", 12.90, 55.96, 1.77, "UMa"),
    ("Mizar", 13.40, 54.93, 2.27, "UMa"),
    ("Alkaid", 13.79, 49.31, 1.86, "UMa"),
    # Cassiopeia
    ("Schedar", 0.68, 56.54, 2.23, "Cas"),
    ("Caph", 0.15, 59.15, 2.27, "Cas"),
    ("Gamma Cas", 0.95, 60.72, 2.47, "Cas"),
    ("Ruchbah", 1.36, 60.24, 2.68, "Cas"),
    ("Segin", 1.91, 63.67, 3.37, "Cas"),
    # Leo
    ("Regulus", 10.14, 11.97, 1.35, "Leo"),
    ("Denebola", 11.82, 14.57, 2.14, "Leo"),
    ("Algieba", 10.33, 19.84, 2.08, "Leo"),
    ("Zosma", 11.24, 20.52, 2.56, "Leo"),
    ("Chertan", 11.24, 15.43, 3.34, "Leo"),
    # Cygnus
    ("Deneb", 20.69, 45.28, 1.25, "Cyg"),
    ("Sadr", 20.37, 40.26, 2.20, "Cyg"),
    ("Gienah Cyg", 20.77, 33.97, 2.46, "Cyg"),
    ("Albireo", 19.51, 27.96, 3.08, "Cyg"),
    ("Delta Cyg", 19.75, 45.13, 2.87, "Cyg"),
    # Scorpius
    ("Antares", 16.49, -26.43, 0.96, "Sco"),
    ("Shaula", 17.56, -37.10, 1.63, "Sco"),
    ("Sargas", 17.62, -42.99, 1.87, "Sco"),
    ("Dschubba", 16.01, -22.62, 2.32, "Sco"),
    ("Graffias", 16.09, -19.81, 2.62, "Sco"),
    ("Wei", 16.84, -34.29, 2.29, "Sco"),
    ("Lesath", 17.53, -37.29, 2.69, "Sco"),
    # Gemini
    ("Pollux", 7.76, 28.03, 1.14, "Gem"),
    ("Castor", 7.58, 31.89, 1.58, "Gem"),
    ("Alhena", 6.63, 16.40, 1.93, "Gem"),
    ("Tejat", 6.38, 22.51, 2.88, "Gem"),
    ("Mebsuta", 6.73, 25.13, 3.06, "Gem"),
    # Lyra
    ("Vega", 18.62, 38.78, 0.03, "Lyr"),
    ("Sheliak", 18.83, 33.36, 3.45, "Lyr"),
    ("Sulafat", 18.98, 32.69, 3.24, "Lyr"),
    # Aquila
    ("Altair", 19.85, 8.87, 0.77, "Aql"),
    ("Tarazed", 19.77, 10.61, 2.72, "Aql"),
    ("Alshain", 19.92, 6.41, 3.71, "Aql"),
    # Taurus
    ("Aldebaran", 4.60, 16.51, 0.85, "Tau"),
    ("Elnath", 5.44, 28.61, 1.65, "Tau"),
    ("Alcyone", 3.79, 24.11, 2.87, "Tau"),
    ("Tianguan", 5.63, 21.14, 3.00, "Tau"),
    # Canis Major
    ("Sirius", 6.75, -16.72, -1.46, "CMa"),
    ("Adhara", 6.98, -28.97, 1.50, "CMa"),
    ("Wezen", 7.14, -26.39, 1.84, "CMa"),
    ("Mirzam", 6.38, -17.96, 1.98, "CMa"),
    ("Aludra", 7.40, -29.30, 2.45, "CMa"),
    # Perseus
    ("Mirfak", 3.41, 49.86, 1.79, "Per"),
    ("Algol", 3.14, 40.96, 2.12, "Per"),
    ("Zeta Per", 3.90, 31.88, 2.85, "Per"),
    ("Epsilon Per", 3.96, 40.01, 2.89, "Per"),
    ("Delta Per", 3.72, 47.79, 3.01, "Per"),
    # Andromeda
    ("Alpheratz", 0.14, 29.09, 2.06, "And"),
    ("Mirach", 1.16, 35.62, 2.05, "And"),
    ("Almach", 2.06, 42.33, 2.17, "And"),
    # Bootes
    ("Arcturus", 14.26, 19.18, -0.05, "Boo"),
    ("Izar", 14.75, 27.07, 2.70, "Boo"),
    ("Muphrid", 13.91, 18.40, 2.68, "Boo"),
    ("Nekkar", 15.03, 40.39, 3.58, "Boo"),
    # Sagittarius (teapot asterism)
    ("Kaus Australis", 18.40, -34.38, 1.85, "Sgr"),
    ("Nunki", 18.92, -26.30, 2.02, "Sgr"),
    ("Ascella", 19.04, -29.88, 2.59, "Sgr"),
    ("Kaus Media", 18.35, -29.83, 2.70, "Sgr"),
    ("Kaus Borealis", 18.47, -25.42, 2.81, "Sgr"),
    # Auriga
    ("Capella", 5.27, 46.00, 0.08, "Aur"),
    ("Menkalinan", 5.99, 44.95, 1.90, "Aur"),
    ("Theta Aur", 5.99, 37.21, 2.62, "Aur"),
    ("Iota Aur", 4.95, 33.17, 2.69, "Aur"),
    # Corona Borealis
    ("Alphecca", 15.58, 26.71, 2.23, "CrB"),
    ("Nusakan", 15.46, 29.11, 3.68, "CrB"),
    ("Gamma CrB", 15.71, 26.30, 3.84, "CrB"),
    # Canis Minor
    ("Procyon", 7.66, 5.22, 0.34, "CMi"),
    ("Gomeisa", 7.45, 8.29, 2.90, "CMi"),
    # Pegasus (Great Square)
    ("Markab", 23.08, 15.21, 2.49, "Peg"),
    ("Scheat", 23.06, 28.08, 2.42, "Peg"),
    ("Algenib", 0.22, 15.19, 2.83, "Peg"),
    # Virgo
    ("Spica", 13.42, -11.16, 0.97, "Vir"),
    ("Porrima", 12.69, -1.45, 2.74, "Vir"),
    ("Vindemiatrix", 13.04, 10.96, 2.83, "Vir"),
    # Ursa Minor
    ("Polaris", 2.53, 89.26, 1.98, "UMi"),
    ("Kochab", 14.85, 74.16, 2.08, "UMi"),
    ("Pherkad", 15.35, 71.83, 3.00, "UMi"),
    # Draco
    ("Eltanin", 17.94, 51.49, 2.23, "Dra"),
    ("Rastaban", 17.51, 52.30, 2.79, "Dra"),
    ("Thuban", 14.07, 64.38, 3.65, "Dra"),
]


# Constellation edges (pairs of star names) — drawn as stick-figure lines
edges = [
    ("Betelgeuse", "Bellatrix"),
    ("Bellatrix", "Mintaka"),
    ("Mintaka", "Alnilam"),
    ("Alnilam", "Alnitak"),
    ("Betelgeuse", "Alnilam"),
    ("Rigel", "Alnitak"),
    ("Rigel", "Saiph"),
    ("Saiph", "Alnitak"),
    ("Dubhe", "Merak"),
    ("Merak", "Phecda"),
    ("Phecda", "Megrez"),
    ("Megrez", "Alioth"),
    ("Alioth", "Mizar"),
    ("Mizar", "Alkaid"),
    ("Megrez", "Dubhe"),
    ("Caph", "Schedar"),
    ("Schedar", "Gamma Cas"),
    ("Gamma Cas", "Ruchbah"),
    ("Ruchbah", "Segin"),
    ("Regulus", "Chertan"),
    ("Chertan", "Denebola"),
    ("Denebola", "Zosma"),
    ("Zosma", "Algieba"),
    ("Algieba", "Regulus"),
    ("Deneb", "Sadr"),
    ("Sadr", "Gienah Cyg"),
    ("Sadr", "Delta Cyg"),
    ("Sadr", "Albireo"),
    ("Graffias", "Dschubba"),
    ("Dschubba", "Antares"),
    ("Antares", "Wei"),
    ("Wei", "Shaula"),
    ("Shaula", "Lesath"),
    ("Wei", "Sargas"),
    ("Castor", "Pollux"),
    ("Castor", "Tejat"),
    ("Pollux", "Alhena"),
    ("Tejat", "Mebsuta"),
    ("Mebsuta", "Castor"),
    ("Vega", "Sheliak"),
    ("Sheliak", "Sulafat"),
    ("Sulafat", "Vega"),
    ("Altair", "Tarazed"),
    ("Altair", "Alshain"),
    ("Aldebaran", "Elnath"),
    ("Aldebaran", "Alcyone"),
    ("Elnath", "Tianguan"),
    ("Sirius", "Mirzam"),
    ("Sirius", "Adhara"),
    ("Adhara", "Wezen"),
    ("Wezen", "Aludra"),
    ("Mirfak", "Delta Per"),
    ("Mirfak", "Epsilon Per"),
    ("Epsilon Per", "Zeta Per"),
    ("Mirfak", "Algol"),
    ("Alpheratz", "Mirach"),
    ("Mirach", "Almach"),
    ("Arcturus", "Izar"),
    ("Arcturus", "Muphrid"),
    ("Izar", "Nekkar"),
    ("Kaus Australis", "Kaus Media"),
    ("Kaus Media", "Kaus Borealis"),
    ("Kaus Borealis", "Nunki"),
    ("Nunki", "Ascella"),
    ("Ascella", "Kaus Australis"),
    ("Capella", "Menkalinan"),
    ("Menkalinan", "Theta Aur"),
    ("Theta Aur", "Iota Aur"),
    ("Iota Aur", "Capella"),
    ("Nusakan", "Alphecca"),
    ("Alphecca", "Gamma CrB"),
    ("Procyon", "Gomeisa"),
    ("Markab", "Scheat"),
    ("Markab", "Algenib"),
    ("Scheat", "Alpheratz"),
    ("Algenib", "Alpheratz"),
    ("Spica", "Porrima"),
    ("Porrima", "Vindemiatrix"),
    ("Polaris", "Kochab"),
    ("Kochab", "Pherkad"),
    ("Eltanin", "Rastaban"),
    ("Rastaban", "Thuban"),
]


# Further bright catalogue stars that belong to no stick figure
catalog += [
    ("Hamal", 2.12, 23.46, 2.00, None),
    ("Menkar", 3.04, 4.09, 2.53, None),
    ("Diphda", 0.73, -17.99, 2.04, None),
    ("Alphard", 9.46, -8.66, 1.98, None),
    ("Kornephoros", 16.50, 21.49, 2.77, None),
    ("Rasalhague", 17.58, 12.56, 2.07, None),
    ("Sabik", 17.17, -15.72, 2.43, None),
    ("Enif", 21.74, 9.88, 2.39, None),
    ("Alderamin", 21.31, 62.59, 2.45, None),
    ("Fomalhaut", 22.96, -29.62, 1.16, None),
    ("Alphirk", 21.48, 70.56, 3.23, None),
    ("Algenubi", 9.76, 23.77, 2.97, None),
    ("Acubens", 8.97, 11.86, 4.25, None),
    ("Tarf", 8.28, 9.19, 3.52, None),
    ("Dziban", 15.00, 61.51, 3.50, None),
]

links = {}
for a, b in edges:
    links.setdefault(a, []).append(b)

df = pd.DataFrame(catalog, columns=[STAR_ID, RA, DEC, MAGNITUDE, CONSTELLATION])
df[LINKS] = [tuple(links.get(name, ())) for name in df[STAR_ID]]

# Plot: reads only df and the constants above
# Project every star and clip to the circular sky boundary
df["x"], df["y"] = project(df[RA], df[DEC])
df_stars = df[np.hypot(df["x"], df["y"]) < RADIUS_LIMIT].copy()

# Constellation stick-figure segments
star_xy = df_stars.set_index(STAR_ID)[["x", "y"]]
pairs = df_stars[[STAR_ID, LINKS]].explode(LINKS).dropna(subset=[LINKS])
pairs = pairs[pairs[LINKS].isin(star_xy.index)]
df_edges = pd.DataFrame(
    {
        "x": star_xy.loc[pairs[STAR_ID], "x"].to_numpy(),
        "y": star_xy.loc[pairs[STAR_ID], "y"].to_numpy(),
        "xend": star_xy.loc[pairs[LINKS], "x"].to_numpy(),
        "yend": star_xy.loc[pairs[LINKS], "y"].to_numpy(),
    }
)

# Coordinate grid: declination rings + RA meridians, cut at the sky boundary
grid_curves = [project(np.linspace(0, 24, 240), np.full(240, dec_grid)) for dec_grid in DEC_RINGS] + [
    project(np.full(600, ra_h), np.linspace(-89, 89, 600)) for ra_h in range(0, 24, RA_STEP_H)
]
grid_segs = []
for gx, gy in grid_curves:
    gx = np.where(np.hypot(gx, gy) >= RADIUS_LIMIT, np.nan, gx)
    ok = ~(np.isnan(gx[:-1]) | np.isnan(gx[1:]))
    grid_segs.append(pd.DataFrame({"x": gx[:-1][ok], "y": gy[:-1][ok], "xend": gx[1:][ok], "yend": gy[1:][ok]}))
df_grid = pd.concat(grid_segs, ignore_index=True)

# Circular sky boundary
angle = np.linspace(0, 2 * np.pi, 361)
df_boundary = pd.DataFrame({"x": RADIUS_LIMIT * np.cos(angle), "y": RADIUS_LIMIT * np.sin(angle)})

# RA tick labels: just outside the boundary where a meridian enters the disc from the south; meridians
# that never leave the disc (they run into the south pole) are labelled on the RA_POLAR_DEC ring instead
dec_sweep = np.linspace(-89, 89, 1200)
ra_rows = []
for ra_h in range(0, 24, RA_STEP_H):
    mx, my = project(np.full(len(dec_sweep), float(ra_h)), dec_sweep)
    inside = np.flatnonzero(np.hypot(mx, my) < RADIUS_LIMIT)
    if len(inside) and inside[0] > 0:
        px, py = mx[inside[0]], my[inside[0]]
        scale = (RADIUS_LIMIT + RA_LABEL_GAP) / np.hypot(px, py)
        ra_rows.append({"x": px * scale, "y": py * scale, "label": f"{ra_h}h"})
    else:
        px, py = project(float(ra_h), float(RA_POLAR_DEC))
        ra_rows.append({"x": float(px), "y": float(py) - 0.14, "label": f"{ra_h}h"})
df_ra_ticks = pd.DataFrame(ra_rows)

# Dec tick labels on the DEC_LABEL_RA_H meridian, just beside each ring's crossing
tx, ty = project(np.full(len(DEC_RINGS), DEC_LABEL_RA_H), np.array(DEC_RINGS, dtype=float))
keep = np.hypot(tx, ty) < RADIUS_LIMIT - 0.1
df_dec_ticks = pd.DataFrame(
    {"x": tx[keep] + 0.06, "y": ty[keep] + 0.1, "label": [f"{d}°" for d in np.array(DEC_RINGS)[keep]]}
)

# Constellation names at the free spot nearest each group's centroid: the label box must clear the
# stars, the figure lines, the tick labels and the labels already placed (only labels move, never stars)
named_stars = df_stars[df_stars[CONSTELLATION].notna()]
centroids = named_stars.groupby(CONSTELLATION, sort=False)[["x", "y"]].mean()
obstacles = [df_stars[["x", "y"]].to_numpy()]
for t in np.linspace(0, 1, 25):
    obstacles.append(df_edges[["x", "y"]].to_numpy() * (1 - t) + df_edges[["xend", "yend"]].to_numpy() * t)
obstacles.append(df_dec_ticks[["x", "y"]].to_numpy() + [0.15, 0.0])
obstacles.append(df_dec_ticks[["x", "y"]].to_numpy() + [0.3, 0.0])
obstacles = np.vstack(obstacles)
offsets = [(0.0, 0.0)] + [
    (r * np.cos(a), r * np.sin(a))
    for r in np.linspace(0.12, LABEL_REACH, 10)
    for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)
]
placed, label_rows = [], []
for abbr, row in centroids.iterrows():
    text = CONSTELLATION_NAMES.get(abbr, abbr.upper())
    half_w, half_h = LABEL_CHAR_W * len(text) / 2 + 0.04, LABEL_H / 2 + 0.03
    best = None
    for dx, dy in offsets:
        cx, cy = row["x"] + dx, row["y"] + dy
        hits = np.sum((np.abs(obstacles[:, 0] - cx) < half_w) & (np.abs(obstacles[:, 1] - cy) < half_h))
        clash = sum(abs(cx - px) < half_w + pw and abs(cy - py) < half_h + ph for px, py, pw, ph in placed)
        corner = np.hypot(abs(cx) + half_w, abs(cy) + half_h) > RADIUS_LIMIT
        cost = hits + 50 * clash + 50 * corner + 2 * np.hypot(dx, dy)
        if best is None or cost < best[0]:
            best = (cost, cx, cy)
    placed.append((best[1], best[2], half_w, half_h))
    label_rows.append({"x": best[1], "y": best[2], "label": text})
df_labels = pd.DataFrame(label_rows)

# Title (mandated format; fontsize scales if it ever runs long)
TITLE = "star-chart-constellation · python · plotnine · anyplot.ai"
title_size = round(13 * min(1.0, 67 / len(TITLE)))

plot = (
    ggplot()
    # Circular sky boundary
    + geom_path(df_boundary, aes(x="x", y="y"), color=INK_SOFT, size=0.6)
    # Coordinate grid (very subtle structural layer)
    + geom_segment(df_grid, aes(x="x", y="y", xend="xend", yend="yend"), color=GRID_COLOR, size=0.3, alpha=0.14)
    # Constellation stick-figures: Imprint brand green, the leading data series
    + geom_segment(df_edges, aes(x="x", y="y", xend="xend", yend="yend"), color=IMPRINT_PALETTE[0], size=0.7, alpha=0.6)
    # Stars: magnitude drives both size and opacity (brighter = bigger, opaque)
    + geom_point(df_stars, aes(x="x", y="y", size=MAGNITUDE, alpha=MAGNITUDE), color=STAR_COLOR, stroke=0)
    + scale_size_continuous(name="Apparent\nmagnitude", range=(5.0, 0.4), breaks=[0, 1, 2, 3, 4, 5])
    + scale_alpha_continuous(name="Apparent\nmagnitude", range=(1.0, 0.45), breaks=[0, 1, 2, 3, 4, 5])
    + guides(size=guide_legend(), alpha=guide_legend())
    # Constellation names
    + geom_text(
        df_labels,
        aes(x="x", y="y", label="label"),
        color=INK_SOFT,
        size=7,
        alpha=0.9,
        fontstyle="italic",
        fontweight="bold",
    )
    # RA / Dec tick labels
    + geom_text(df_ra_ticks, aes(x="x", y="y", label="label"), color=INK_MUTED, size=7)
    + geom_text(df_dec_ticks, aes(x="x", y="y", label="label"), color=INK_MUTED, size=7, ha="left")
    + coord_fixed(
        ratio=1,
        xlim=(-RADIUS_LIMIT - RA_LABEL_GAP - 0.15, RADIUS_LIMIT + RA_LABEL_GAP + 0.15),
        ylim=(-RADIUS_LIMIT - RA_LABEL_GAP - 0.15, RADIUS_LIMIT + RA_LABEL_GAP + 0.15),
    )
    + labs(title=TITLE)
    + theme_void()
    + theme(
        figure_size=(6, 6),
        dpi=400,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK_SOFT, size=title_size, ha="center", va="top", margin={"b": 12}),
        legend_position=(0.995, 0.03),
        legend_direction="vertical",
        legend_key_spacing_y=0.5,
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_MUTED),
        legend_title=element_text(color=INK, size=7, ha="left"),
        legend_text=element_text(color=INK_SOFT, size=7),
        legend_key=element_blank(),
        plot_margin=0.01,
    )
)

# Save (square 2400×2400 px)
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
