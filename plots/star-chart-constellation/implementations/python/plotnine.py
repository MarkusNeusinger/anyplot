"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
CENTER_DEC_DEG = 50.0  # ... and declination in degrees (northern sky)
REACH_DEG = 123.0  # angular distance from the centre to the circular sky boundary
RADIUS_LIMIT = 2.0 * np.tan(np.radians(REACH_DEG) / 2.0)  # the same boundary in projection units
RA_LABEL_GAP = 0.2  # distance of the RA labels outside the boundary
DEC_LABEL_RA_H = 12.0  # meridian that carries the declination tick labels
DEC_RINGS = [-60, -40, -20, 0, 20, 40, 60]  # declination grid circles, degrees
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
LABEL_CHAR_W = 0.13  # approximate label width per character, projection units
LABEL_H = 0.24  # approximate label height, projection units
LABEL_REACH = 2.2  # farthest a label may sit from its centroid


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
    ("Ruchbah", 1.43, 60.24, 2.68, "Cas"),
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
    ("Fomalhaut", 22.96, -29.62, 1.16, None),
    ("Algenubi", 9.76, 23.77, 2.97, None),
    ("Acubens", 8.97, 11.86, 4.25, None),
    ("Tarf", 8.28, 9.19, 3.52, None),
    ("Dziban", 17.70, 72.15, 4.57, None),
    ("Athebyne", 16.40, 61.51, 2.74, None),
    ("Rigil Kentaurus", 14.66, -60.83, -0.01, None),
    ("Hadar", 14.06, -60.37, 0.61, None),
    ("Acrux", 12.44, -63.10, 0.77, None),
    ("Mimosa", 12.80, -59.69, 1.25, None),
    ("Gacrux", 12.52, -57.11, 1.59, None),
    ("Gamma Vel", 8.16, -47.34, 1.75, None),
    ("Avior", 8.38, -59.51, 1.86, None),
    ("Alsephina", 8.75, -54.71, 1.93, None),
    ("Pi Pup", 7.29, -37.10, 2.70, None),
    ("Rho Pup", 8.12, -24.30, 2.81, None),
    ("Tau Pup", 6.83, -50.61, 2.94, None),
    ("Nu Pup", 6.63, -43.20, 3.17, None),
    ("Upsilon Car", 9.78, -65.07, 2.97, None),
    ("Iota Cen", 13.34, -36.71, 2.75, None),
    ("Nu Cen", 13.83, -41.69, 3.41, None),
    ("Mu Cen", 13.83, -42.47, 3.04, None),
    ("Kappa Sco", 17.71, -39.03, 2.41, None),
    ("Iota Sco", 17.79, -40.13, 3.03, None),
    ("Mu Sco", 16.86, -38.05, 3.04, None),
    ("Tau Sco", 16.60, -28.22, 2.82, None),
    ("Eta Sgr", 18.29, -36.76, 3.11, None),
    ("Phi Sgr", 18.76, -26.99, 3.17, None),
    ("Tau Sgr", 19.12, -27.67, 3.32, None),
    ("Acamar", 2.97, -40.30, 2.90, None),
    ("Phact", 5.66, -34.07, 2.64, None),
    ("Wazn", 5.85, -35.77, 3.12, None),
    ("Omicron CMa", 7.05, -23.83, 3.02, None),
    ("Furud", 6.34, -30.06, 3.02, None),
    ("Mu Lep", 5.22, -16.21, 3.31, None),
    ("Epsilon Lep", 5.09, -22.37, 3.19, None),
    ("Gamma Lep", 5.74, -22.45, 3.60, None),
    ("Pi Sco", 15.98, -26.11, 2.89, None),
    ("Delta Lup", 15.36, -40.65, 3.22, None),
    ("Epsilon Lup", 15.38, -44.69, 3.37, None),
    ("Delta Cen", 12.14, -50.72, 2.60, None),
    ("Kappa Cen", 14.99, -42.10, 3.13, None),
    ("Zeta Lup", 15.20, -52.10, 3.41, None),
    ("Eta Lup", 16.00, -38.40, 3.41, None),
    # Fainter catalogue stars (magnitude 5 and brighter) in no stick figure
    ("Muscida", 8.51, 60.72, 3.36, None),
    ("Psi UMa", 11.16, 44.50, 3.01, None),
    ("Adhafera", 10.28, 23.42, 3.44, None),
    ("Eta Cas", 0.82, 57.82, 3.44, None),
    ("Errai", 23.66, 77.63, 3.21, None),
    ("Zeta Cep", 22.18, 58.20, 3.35, None),
    ("Aldhibah", 17.15, 65.71, 3.17, None),
    ("Edasich", 15.42, 59.03, 3.29, None),
    ("Seginus", 14.53, 38.31, 3.03, None),
    ("Mu Her", 17.77, 27.72, 3.42, None),
    ("Yed Prior", 16.24, -3.69, 2.74, None),
    ("Yed Posterior", 16.30, -4.69, 3.19, None),
    ("Zeta Oph", 16.62, -10.57, 2.56, None),
    ("Zeta Cyg", 21.22, 30.23, 3.20, None),
    ("Matar", 22.72, 30.22, 2.94, None),
    ("Homam", 22.69, 10.83, 3.40, None),
    ("Delta And", 0.66, 30.86, 3.27, None),
    ("Beta Tri", 2.16, 34.99, 3.00, None),
    ("Mothallah", 1.88, 29.58, 3.41, None),
    ("Sheratan", 1.91, 20.81, 2.64, None),
    ("Gamma Per", 3.08, 53.51, 2.93, None),
    ("Rho Per", 3.05, 38.84, 3.39, None),
    ("Almaaz", 5.03, 43.82, 3.00, None),
    ("Haedus", 5.11, 41.23, 3.18, None),
    ("Propus", 6.25, 22.51, 3.28, None),
    ("Xi Gem", 6.75, 12.90, 3.35, None),
    ("Theta Tau", 4.48, 15.87, 3.40, None),
    ("Pi3 Ori", 4.83, 6.96, 3.19, None),
    ("Eta Ori", 5.41, -2.40, 3.36, None),
    ("Hatysa", 5.59, -5.91, 2.75, None),
    ("Zeta Hya", 8.92, 5.95, 3.11, None),
    ("Epsilon Hya", 8.78, 6.42, 3.38, None),
    ("Gamma Hya", 13.32, -23.17, 3.00, None),
    ("Nu Hya", 10.83, -16.19, 3.11, None),
    ("Heze", 13.58, -0.60, 3.37, None),
    ("Auva", 12.93, 3.40, 3.38, None),
    ("Gienah", 12.26, -17.54, 2.59, None),
    ("Kraz", 12.57, -23.40, 2.65, None),
    ("Algorab", 12.50, -16.52, 2.94, None),
    ("Minkar", 12.17, -22.62, 3.00, None),
    ("Zubeneschamali", 15.28, -9.38, 2.61, None),
    ("Zubenelgenubi", 14.85, -16.04, 2.75, None),
    ("Sigma Lib", 15.07, -25.28, 3.29, None),
    ("Cor Caroli", 12.56, 38.32, 2.89, None),
    ("Sadalsuud", 21.53, -5.57, 2.91, None),
    ("Sadalmelik", 22.10, -0.32, 2.96, None),
    ("Skat", 22.91, -15.82, 3.27, None),
    ("Deneb Algedi", 21.78, -16.13, 2.87, None),
    ("Dabih", 20.35, -14.78, 3.05, None),
    ("Cursa", 5.13, -5.09, 2.79, None),
    ("Zaurak", 3.97, -13.51, 2.95, None),
    ("Arneb", 5.55, -17.82, 2.58, None),
    ("Nihal", 5.47, -20.76, 2.84, None),
    ("Naos", 8.06, -40.00, 2.25, None),
    ("Menkent", 14.11, -36.37, 2.06, None),
    ("Muhlifain", 12.69, -48.96, 2.17, None),
    ("Epsilon Cen", 13.66, -53.47, 2.30, None),
    ("Eta Cen", 14.59, -42.16, 2.31, None),
    ("Zeta Cen", 13.93, -47.29, 2.55, None),
    ("Alpha Lup", 14.70, -47.39, 2.30, None),
    ("Beta Lup", 14.98, -43.13, 2.68, None),
    ("Gamma Lup", 15.59, -41.17, 2.78, None),
    ("Imai", 12.25, -58.75, 2.80, None),
    ("Markeb", 9.37, -55.01, 2.50, None),
    ("Suhail", 9.13, -43.43, 2.21, None),
    ("Aspidiske", 9.28, -59.28, 2.25, None),
    ("Miaplacidus", 9.22, -69.72, 1.68, None),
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

# Dec tick labels sit beside each ring's crossing of the DEC_LABEL_RA_H meridian; constellation names
# at the free spot nearest each group's centroid. Every label box must clear the stars, the figure lines
# and the labels already placed (only labels move, never stars); degree labels are placed first.
tx, ty = project(np.full(len(DEC_RINGS), DEC_LABEL_RA_H), np.array(DEC_RINGS, dtype=float))
keep = np.hypot(tx, ty) < RADIUS_LIMIT - 0.1
named_stars = df_stars[df_stars[CONSTELLATION].notna()]
centroids = named_stars.groupby(CONSTELLATION, sort=False)[["x", "y"]].mean()
requests = [
    (f"{d}°", x, y + 0.08, 1.0, None) for d, x, y in zip(np.array(DEC_RINGS)[keep], tx[keep], ty[keep], strict=True)
] + [
    (CONSTELLATION_NAMES.get(abbr, abbr.upper()).replace(" ", "\n"), row["x"], row["y"], LABEL_REACH, abbr)
    for abbr, row in centroids.iterrows()
]
obstacles = [df_stars[["x", "y"]].to_numpy()]
for t in np.linspace(0, 1, 25):
    obstacles.append(df_edges[["x", "y"]].to_numpy() * (1 - t) + df_edges[["xend", "yend"]].to_numpy() * t)
obstacles = np.vstack(obstacles)
# Greedy first pass, then a few passes that re-place each name against the others' final boxes
slots = [None] * len(requests)
for sweep in range(4):
    for i, (text, ax, ay, reach, abbr) in enumerate(requests):
        if sweep and abbr is None:
            continue
        own = named_stars.loc[named_stars[CONSTELLATION] == abbr, ["x", "y"]].to_numpy()
        other = named_stars.loc[named_stars[CONSTELLATION] != abbr, ["x", "y"]].to_numpy()
        lines = text.split("\n")
        half_w, half_h = LABEL_CHAR_W * max(map(len, lines)) / 2 + 0.05, LABEL_H * len(lines) / 2 + 0.05
        others = [slot for j, slot in enumerate(slots) if slot is not None and j != i]
        radii = np.linspace(0.0, reach, 33)
        angles = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        dx = np.concatenate([[0.0], np.outer(radii[1:], np.cos(angles)).ravel()])
        dy = np.concatenate([[0.0], np.outer(radii[1:], np.sin(angles)).ravel()])
        cx, cy = ax + dx, ay + dy
        # Stars under each candidate box, boxes already placed, and the circular sky boundary
        hits = (
            (np.abs(obstacles[:, 0][None, :] - cx[:, None]) < half_w)
            & (np.abs(obstacles[:, 1][None, :] - cy[:, None]) < half_h)
        ).sum(axis=1)
        clash = np.zeros(len(cx))
        for px, py, pw, ph in others:
            clash += (np.abs(cx - px) < half_w + pw) & (np.abs(cy - py) < half_h + ph)
        corner = np.hypot(np.abs(cx) + half_w, np.abs(cy) + half_h) > RADIUS_LIMIT
        cost = 2000 * hits + 100000 * clash + 100000 * corner + 2 * np.hypot(dx, dy)
        if abbr is not None:
            own_d = np.hypot(
                np.maximum(np.abs(own[:, 0][None, :] - cx[:, None]) - half_w, 0),
                np.maximum(np.abs(own[:, 1][None, :] - cy[:, None]) - half_h, 0),
            ).min(axis=1)
            other_d = np.hypot(
                np.maximum(np.abs(other[:, 0][None, :] - cx[:, None]) - half_w, 0),
                np.maximum(np.abs(other[:, 1][None, :] - cy[:, None]) - half_h, 0),
            ).min(axis=1)
            cost = cost + 40 * own_d + 30000 * (own_d > other_d)
        best = (None, cx[np.argmin(cost)], cy[np.argmin(cost)])
        slots[i] = (best[1], best[2], half_w, half_h)
label_rows = [
    {"x": slot[0], "y": slot[1], "label": request[0], "is_dec": request[4] is None}
    for slot, request in zip(slots, requests, strict=True)
]
df_labels = pd.DataFrame(label_rows)
df_dec_ticks = df_labels[df_labels["is_dec"]]
df_labels = df_labels[~df_labels["is_dec"]]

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
        size=8,
        alpha=0.9,
        fontstyle="italic",
        fontweight="bold",
    )
    # RA / Dec tick labels
    + geom_text(df_ra_ticks, aes(x="x", y="y", label="label"), color=INK_MUTED, size=8)
    + geom_text(df_dec_ticks, aes(x="x", y="y", label="label"), color=INK_MUTED, size=8)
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
        legend_title=element_text(color=INK, size=8, ha="left"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_key=element_blank(),
        plot_margin=0.01,
    )
)

# Save (square 2400×2400 px)
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
