"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = INK  # used with low alpha for the RA/Dec coordinate grid

# Imprint palette position 1 — brand green, the single primary star series.
# A constant green reads on both the cream and near-black surfaces, unlike the
# pale-yellow of a literal night sky which would vanish on the light theme.
BRAND = "#009E73"

# Constants
MAG_LIMIT = 5.5  # faintest magnitude the size scale covers
MAG_BREAKS = (0, 1, 2, 3, 4, 5)  # magnitudes named in the size key
HALO_MAGS = (0.6, 1.2)  # stars brighter than these get a strong / soft glow halo
DEC_RINGS = (60, 30, 0, -30)  # declination circles of the grid, in degrees
RA_STEP_H = 2  # one meridian and one rim label every 2 hours of right ascension
SKY_EDGE_DEC = -48.0  # declination of the circular sky boundary
RIM_LABEL_GAP = 11.0  # distance of the RA hour labels beyond the sky boundary
MERIDIAN_START = 22.0  # meridians start this far from the pole, clear of the Dec labels
NAME_CHAR_W, NAME_H = 3.9, 6.5  # approximate size of an italic name in projected degrees, per character and tall
NAME_LINE = 8.2  # line pitch of a two-line name in projected degrees
NAME_PAD, NAME_GAP = 0.8, 3.0  # clearance between a name and a star or line, and between two names
LINE_COST = 0.2  # cost of one stick-line sample under a name, relative to a star
CROWD_RADIUS = 30.0  # marks within this distance of a figure's centroid count towards its crowding
STAR_R_BASE, STAR_R_PER_MAG = 1.0, 0.45  # drawn star radius in projected degrees: base + per magnitude of brightness
LINE_HALF = 0.8  # half width of a stick line in projected degrees
DEC_LABEL_HALF = (8.0, 3.5)  # half width and half height of a Dec label in projected degrees
NAME_STEP, NAME_MAX_OFFSET = 1.0, 34.0  # search step and farthest search from the figure's centroid
CONSTELLATION_NAMES = {
    "Ori": "Orion",
    "UMa": "Ursa Major",
    "UMi": "Ursa Minor",
    "Cas": "Cassiopeia",
    "Cep": "Cepheus",
    "Dra": "Draco",
    "Leo": "Leo",
    "Cyg": "Cygnus",
    "Sco": "Scorpius",
    "Sgr": "Sagittarius",
    "Gem": "Gemini",
    "Lyr": "Lyra",
    "Aql": "Aquila",
    "CMa": "Canis Major",
    "CMi": "Canis Minor",
    "Tau": "Taurus",
    "Boo": "Bootes",
    "Per": "Perseus",
    "Aur": "Auriga",
    "And": "Andromeda",
    "Peg": "Pegasus",
    "Her": "Hercules",
    "CrB": "Corona Borealis",
    "Vir": "Virgo",
    "Cap": "Capricornus",
    "Ari": "Aries",
    "Oph": "Ophiuchus",
    "Crv": "Corvus",
}
# Where each constellation is centred on the sky (RA hours, Dec degrees): its name is searched from here
CONSTELLATION_CENTRES = {
    "And": (23.9, 44),
    "Aql": (19.6, -4),
    "Ari": (1.8, 15),
    "Aur": (6.5, 44),
    "Boo": (14.5, 8),
    "CMa": (7.5, -18),
    "CMi": (7.0, 0),
    "Cap": (20.9, 4),
    "Cas": (23.8, 51),
    "Cep": (4.0, 71),
    "CrB": (15.5, 12),
    "Crv": (13.0, -20),
    "Cyg": (19.7, 20),
    "Dra": (18.6, 55),
    "Gem": (7.3, 42),
    "Her": (16.0, 40),
    "Leo": (11.0, 26),
    "Lyr": (18.4, 27),
    "Oph": (17.8, -17),
    "Ori": (5.1, 9),
    "Peg": (23.2, 8),
    "Per": (4.1, 54),
    "Sco": (15.6, -9),
    "Sgr": (18.8, -6),
    "Tau": (4.6, 2),
    "UMa": (10.0, 71),
    "UMi": (6.6, 76),
    "Vir": (12.4, 6),
}
# Degree labels: the Dec circle and the RA hour where its label stands, free of stars and names
DEC_LABEL_HOURS = {60: 5.9, 30: 9.2, 0: 1.0, -30: 10.7}

# Columns: set these to your table's column names
STAR_ID = "star_id"  # role: star_id
RA = "ra"  # role: ra
DEC = "dec"  # role: dec
MAGNITUDE = "magnitude"  # role: magnitude
CONSTELLATION = "constellation"  # role: constellation
LINKS = "links"  # role: links

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
# One row per star: RA in hours, Dec in degrees, apparent magnitude, constellation
# abbreviation (empty for background stars) and the stars it is joined to, ";" separated.
stars_data = [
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
    ("Merak", 11.03, 56.38, 2.37, "UMa"),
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
    ("Algieba", 10.33, 19.84, 2.28, "Leo"),
    ("Zosma", 11.24, 20.52, 2.56, "Leo"),
    ("Chertan", 11.24, 15.43, 3.33, "Leo"),
    # Cygnus
    ("Deneb", 20.69, 45.28, 1.25, "Cyg"),
    ("Sadr", 20.37, 40.26, 2.23, "Cyg"),
    ("Gienah Cyg", 20.77, 33.97, 2.48, "Cyg"),
    ("Albireo", 19.51, 27.96, 3.08, "Cyg"),
    ("Fawaris", 19.75, 45.13, 2.87, "Cyg"),
    # Scorpius
    ("Antares", 16.49, -26.43, 1.09, "Sco"),
    ("Shaula", 17.56, -37.10, 1.63, "Sco"),
    ("Sargas", 17.62, -42.99, 1.87, "Sco"),
    ("Dschubba", 16.01, -22.62, 2.32, "Sco"),
    ("Graffias", 16.09, -19.81, 2.62, "Sco"),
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
    # Canis Major
    ("Sirius", 6.75, -16.72, -1.46, "CMa"),
    ("Adhara", 6.98, -28.97, 1.50, "CMa"),
    ("Wezen", 7.14, -26.39, 1.84, "CMa"),
    ("Mirzam", 6.38, -17.96, 1.98, "CMa"),
    ("Aludra", 7.40, -29.30, 2.45, "CMa"),
    # Taurus
    ("Aldebaran", 4.60, 16.51, 0.85, "Tau"),
    ("Elnath", 5.44, 28.61, 1.65, "Tau"),
    ("Alcyone", 3.79, 24.11, 2.87, "Tau"),
    ("Tianguan", 5.63, 21.14, 3.00, "Tau"),
    # Bootes
    ("Arcturus", 14.26, 19.18, -0.05, "Boo"),
    ("Izar", 14.75, 27.07, 2.37, "Boo"),
    ("Muphrid", 13.91, 18.40, 2.68, "Boo"),
    # Perseus
    ("Mirfak", 3.41, 49.86, 1.79, "Per"),
    ("Algol", 3.14, 40.96, 2.12, "Per"),
    ("Zeta Per", 3.90, 31.88, 2.85, "Per"),
    # Cepheus
    ("Alderamin", 21.31, 62.59, 2.45, "Cep"),
    ("Alfirk", 21.48, 70.56, 3.23, "Cep"),
    ("Errai", 23.66, 77.63, 3.21, "Cep"),
    ("Iota Cep", 22.83, 66.20, 3.52, "Cep"),
    ("Zeta Cep", 22.18, 58.20, 3.35, "Cep"),
    # Draco
    ("Eltanin", 17.94, 51.49, 2.23, "Dra"),
    ("Rastaban", 17.51, 52.30, 2.79, "Dra"),
    ("Grumium", 17.89, 56.87, 3.75, "Dra"),
    ("Aldhibah", 17.15, 65.71, 3.17, "Dra"),
    ("Altais", 19.21, 67.66, 3.07, "Dra"),
    ("Edasich", 15.41, 58.97, 3.29, "Dra"),
    ("Thuban", 14.07, 64.38, 3.65, "Dra"),
    # Ursa Minor
    ("Polaris", 2.53, 89.26, 1.98, "UMi"),
    ("Yildun", 17.54, 86.59, 4.36, "UMi"),
    ("Epsilon UMi", 16.77, 82.04, 4.21, "UMi"),
    ("Zeta UMi", 15.73, 77.79, 4.32, "UMi"),
    ("Eta UMi", 16.29, 75.76, 4.95, "UMi"),
    ("Kochab", 14.85, 74.16, 2.08, "UMi"),
    ("Pherkad", 15.35, 71.83, 3.05, "UMi"),
    # Andromeda
    ("Alpheratz", 0.14, 29.09, 2.06, "And"),
    ("Mirach", 1.16, 35.62, 2.06, "And"),
    ("Almach", 2.07, 42.33, 2.26, "And"),
    # Pegasus
    ("Markab", 23.08, 15.21, 2.49, "Peg"),
    ("Scheat", 23.06, 28.08, 2.42, "Peg"),
    ("Algenib", 0.22, 15.18, 2.83, "Peg"),
    ("Enif", 21.74, 9.88, 2.39, "Peg"),
    ("Homam", 22.69, 10.83, 3.40, "Peg"),
    # Auriga
    ("Capella", 5.28, 46.00, 0.08, "Aur"),
    ("Menkalinan", 6.00, 44.95, 1.90, "Aur"),
    ("Mahasim", 5.99, 37.21, 2.62, "Aur"),
    ("Hassaleh", 4.95, 33.17, 2.69, "Aur"),
    # Canis Minor
    ("Procyon", 7.66, 5.22, 0.34, "CMi"),
    ("Gomeisa", 7.45, 8.29, 2.89, "CMi"),
    # Hercules
    ("Kornephoros", 16.50, 21.49, 2.77, "Her"),
    ("Zeta Her", 16.69, 31.60, 2.81, "Her"),
    ("Eta Her", 16.71, 38.92, 3.53, "Her"),
    ("Pi Her", 17.25, 36.81, 3.16, "Her"),
    ("Epsilon Her", 17.00, 30.93, 3.92, "Her"),
    ("Sarin", 17.25, 24.84, 3.12, "Her"),
    ("Rasalgethi", 17.24, 14.39, 3.37, "Her"),
    # Corona Borealis
    ("Theta CrB", 15.55, 31.36, 4.14, "CrB"),
    ("Nusakan", 15.46, 29.11, 3.68, "CrB"),
    ("Alphecca", 15.58, 26.71, 2.23, "CrB"),
    ("Gamma CrB", 15.71, 26.30, 3.84, "CrB"),
    ("Delta CrB", 15.83, 26.07, 4.63, "CrB"),
    ("Epsilon CrB", 15.96, 26.88, 4.15, "CrB"),
    # Virgo
    ("Spica", 13.42, -11.16, 0.97, "Vir"),
    ("Porrima", 12.69, -1.45, 2.74, "Vir"),
    ("Vindemiatrix", 13.04, 10.96, 2.85, "Vir"),
    ("Heze", 13.58, -0.60, 3.38, "Vir"),
    ("Zavijava", 11.84, 1.76, 3.59, "Vir"),
    # Sagittarius (the Teapot)
    ("Kaus Australis", 18.40, -34.38, 1.85, "Sgr"),
    ("Nunki", 18.92, -26.30, 2.05, "Sgr"),
    ("Ascella", 19.04, -29.88, 2.60, "Sgr"),
    ("Kaus Media", 18.35, -29.83, 2.70, "Sgr"),
    ("Kaus Borealis", 18.47, -25.42, 2.81, "Sgr"),
    ("Alnasl", 18.10, -30.42, 2.99, "Sgr"),
    ("Tau Sgr", 19.12, -27.67, 3.32, "Sgr"),
    ("Phi Sgr", 18.76, -26.99, 3.17, "Sgr"),
    # Capricornus
    ("Algedi", 20.30, -12.54, 3.57, "Cap"),
    ("Dabih", 20.35, -14.78, 3.08, "Cap"),
    ("Nashira", 21.67, -16.66, 3.68, "Cap"),
    ("Deneb Algedi", 21.78, -16.13, 2.87, "Cap"),
    # Aries
    ("Hamal", 2.12, 23.46, 2.00, "Ari"),
    ("Sheratan", 1.91, 20.81, 2.64, "Ari"),
    ("Mesarthim", 1.90, 19.29, 3.88, "Ari"),
    # Ophiuchus
    ("Rasalhague", 17.58, 12.56, 2.08, "Oph"),
    ("Cebalrai", 17.72, 4.57, 2.76, "Oph"),
    ("Sabik", 17.17, -15.72, 2.43, "Oph"),
    ("Yed Prior", 16.24, -3.69, 2.74, "Oph"),
    ("Yed Posterior", 16.30, -4.69, 3.24, "Oph"),
    # Corvus
    ("Gienah Crv", 12.26, -17.54, 2.59, "Crv"),
    ("Kraz", 12.57, -23.40, 2.65, "Crv"),
    ("Algorab", 12.50, -16.52, 2.95, "Crv"),
    ("Minkar", 12.17, -22.62, 3.02, "Crv"),
    # Bright stars that belong to no stick figure
    ("Alphard", 9.46, -8.66, 1.98, ""),
    ("Fomalhaut", 22.96, -29.62, 1.16, ""),
    ("Diphda", 0.73, -17.99, 2.04, ""),
    ("Menkar", 3.04, 4.09, 2.53, ""),
    ("Mira", 2.32, -2.98, 3.04, ""),
    ("Sadalsuud", 21.53, -5.57, 2.91, ""),
    ("Sadalmelik", 22.10, -0.32, 2.96, ""),
    ("Zubeneschamali", 15.28, -9.38, 2.61, ""),
    ("Zubenelgenubi", 14.85, -16.04, 2.75, ""),
    ("Unukalhai", 15.74, 6.43, 2.65, ""),
    ("Menkent", 14.11, -36.37, 2.06, ""),
    ("Naos", 8.06, -40.00, 2.25, ""),
    ("Furud", 6.34, -30.06, 3.02, ""),
    ("Arneb", 5.55, -17.82, 2.58, ""),
    ("Nihal", 5.47, -20.76, 2.84, ""),
    ("Al Tarf", 8.28, 9.19, 3.52, ""),
    ("Acubens", 8.97, 11.86, 4.25, ""),
    ("Asellus Australis", 8.74, 18.15, 3.94, ""),
    ("Wasat", 7.34, 21.98, 3.53, ""),
    ("Talitha", 8.99, 48.04, 3.14, ""),
    ("Muscida", 8.50, 60.72, 3.35, ""),
    ("Theta UMa", 9.55, 51.68, 3.17, ""),
    ("Tania Australis", 10.37, 41.50, 3.05, ""),
    ("Tania Borealis", 10.29, 42.91, 3.45, ""),
    ("Alula Borealis", 11.31, 33.09, 3.49, ""),
    ("Psi UMa", 11.16, 44.50, 3.01, ""),
    ("Cor Caroli", 12.93, 38.32, 2.89, ""),
    ("Chara", 12.56, 41.36, 4.26, ""),
    ("Seginus", 14.53, 38.31, 3.03, ""),
    ("Nekkar", 15.03, 40.39, 3.50, ""),
    ("Gamma Per", 3.08, 53.51, 2.93, ""),
    ("Delta Per", 3.72, 47.79, 3.01, ""),
    ("Epsilon Per", 3.96, 40.01, 2.89, ""),
    ("Rotanev", 20.63, 14.60, 3.63, ""),
    ("Sualocin", 20.66, 15.91, 3.77, ""),
    ("Meissa", 5.59, 9.93, 3.39, "Ori"),
    # Fainter members of the drawn constellations (no stick lines)
    ("Hatysa", 5.59, -5.91, 2.77, "Ori"),
    ("Phi1 Ori", 5.62, 9.29, 4.39, "Ori"),
    ("Pi3 Ori", 4.83, 6.96, 3.19, "Ori"),
    ("Pi2 Ori", 4.84, 8.90, 4.36, "Ori"),
    ("Pi4 Ori", 4.85, 5.61, 3.69, "Ori"),
    ("Pi5 Ori", 4.91, 2.44, 3.72, "Ori"),
    ("Alcor", 13.42, 54.99, 4.01, "UMa"),
    ("Kappa UMa", 9.06, 47.16, 3.60, "UMa"),
    ("Upsilon UMa", 9.85, 59.04, 3.80, "UMa"),
    ("Chi UMa", 11.77, 47.78, 3.71, "UMa"),
    ("Eta Cas", 0.82, 57.82, 3.44, "Cas"),
    ("Iota Cas", 2.50, 67.40, 4.52, "Cas"),
    ("Adhafera", 10.28, 23.42, 3.44, "Leo"),
    ("Rasalas", 9.88, 26.01, 3.88, "Leo"),
    ("Algenubi", 9.76, 23.77, 2.98, "Leo"),
    ("Subra", 9.68, 9.89, 3.52, "Leo"),
    ("Iota Leo", 11.40, 10.53, 3.94, "Leo"),
    ("Iota Cyg", 19.49, 51.73, 3.79, "Cyg"),
    ("Kappa Cyg", 19.29, 53.37, 3.77, "Cyg"),
    ("Eta Cyg", 19.94, 35.08, 3.89, "Cyg"),
    ("Zeta Cyg", 21.22, 30.23, 3.20, "Cyg"),
    ("Tau Cyg", 21.25, 38.05, 3.72, "Cyg"),
    ("Larawag", 16.84, -34.29, 2.29, "Sco"),
    ("Mu1 Sco", 16.86, -38.05, 3.08, "Sco"),
    ("Girtab", 17.71, -39.03, 2.41, "Sco"),
    ("Iota1 Sco", 17.79, -40.13, 3.03, "Sco"),
    ("Tau Sco", 16.60, -28.22, 2.82, "Sco"),
    ("Pi Sco", 15.98, -26.11, 2.89, "Sco"),
    ("Eta Sco", 17.20, -43.24, 3.33, "Sco"),
    ("Propus", 6.25, 22.51, 3.28, "Gem"),
    ("Alzirr", 6.75, 12.90, 3.35, "Gem"),
    ("Kappa Gem", 7.74, 24.40, 3.57, "Gem"),
    ("Delta2 Lyr", 18.91, 36.90, 4.22, "Lyr"),
    ("Zeta1 Lyr", 18.74, 37.60, 4.36, "Lyr"),
    ("Epsilon Lyr", 18.74, 39.67, 4.00, "Lyr"),
    ("Delta Aql", 19.43, 3.11, 3.36, "Aql"),
    ("Lambda Aql", 19.10, -4.88, 3.44, "Aql"),
    ("Theta Aql", 20.19, -0.82, 3.23, "Aql"),
    ("Theta2 Tau", 4.48, 15.87, 3.40, "Tau"),
    ("Gamma Tau", 4.33, 15.63, 3.65, "Tau"),
    ("Delta1 Tau", 4.38, 17.54, 3.76, "Tau"),
    ("Ain", 4.48, 19.18, 3.53, "Tau"),
    ("Lambda Tau", 4.01, 12.49, 3.47, "Tau"),
    ("Delta Boo", 15.26, 33.31, 3.47, "Boo"),
    ("Rho Boo", 14.53, 30.37, 3.58, "Boo"),
    ("Zeta Boo", 14.69, 13.73, 3.78, "Boo"),
    ("Xi Per", 3.98, 35.79, 4.04, "Per"),
    ("Omicron Per", 3.75, 32.29, 3.83, "Per"),
    ("Nu Per", 3.76, 42.58, 3.77, "Per"),
    ("Chi Dra", 18.35, 72.73, 3.57, "Dra"),
    ("Eta Dra", 16.40, 61.51, 2.74, "Dra"),
    ("Theta Dra", 16.03, 58.57, 4.01, "Dra"),
    ("Kappa Dra", 12.56, 69.79, 3.87, "Dra"),
    ("Delta Cep", 22.49, 58.42, 3.75, "Cep"),
    ("Kappa Cep", 20.14, 77.71, 4.39, "Cep"),
    ("Matar", 22.72, 30.22, 2.94, "Peg"),
    ("Biham", 22.17, 6.20, 3.53, "Peg"),
    ("Sadalbari", 22.83, 24.60, 3.48, "Peg"),
    ("Lambda Peg", 22.78, 23.57, 3.95, "Peg"),
    ("Omicron Her", 18.12, 28.76, 3.83, "Her"),
    ("Mu Her", 17.77, 27.72, 3.42, "Her"),
    ("Theta Her", 17.94, 37.25, 3.86, "Her"),
    ("Iota Her", 17.66, 46.01, 3.80, "Her"),
    ("Xi Her", 17.97, 29.25, 3.70, "Her"),
    ("Mu Sgr", 18.23, -21.06, 3.86, "Sgr"),
    ("Omicron Sgr", 19.08, -21.74, 3.77, "Sgr"),
    ("Xi2 Sgr", 18.96, -21.11, 3.51, "Sgr"),
    ("Pi Sgr", 19.16, -21.02, 2.89, "Sgr"),
    ("Minelauva", 12.93, 3.40, 3.38, "Vir"),
    ("Zaniah", 12.33, -0.67, 3.89, "Vir"),
    ("Mu Vir", 14.72, -5.66, 3.88, "Vir"),
    ("41 Ari", 2.83, 27.26, 3.63, "Ari"),
    ("Zeta Oph", 16.62, -10.57, 2.56, "Oph"),
    ("Lambda Oph", 16.52, 1.98, 3.82, "Oph"),
    ("Kappa Oph", 16.96, 9.38, 3.20, "Oph"),
    ("Theta Oph", 17.36, -25.00, 3.27, "Oph"),
    ("Nu Oph", 17.99, -9.77, 3.34, "Oph"),
    ("Theta Cap", 21.10, -17.23, 4.07, "Cap"),
    ("Zeta Cap", 21.44, -22.41, 3.74, "Cap"),
    ("Iota Cap", 21.37, -16.83, 4.28, "Cap"),
]

# Constellation stick-figure edges (pairs of star names)
edges = [
    ("Betelgeuse", "Bellatrix"),
    ("Bellatrix", "Mintaka"),
    ("Mintaka", "Alnilam"),
    ("Alnilam", "Alnitak"),
    ("Betelgeuse", "Alnitak"),
    ("Bellatrix", "Rigel"),
    ("Betelgeuse", "Saiph"),
    ("Rigel", "Saiph"),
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
    ("Chertan", "Zosma"),
    ("Zosma", "Denebola"),
    ("Regulus", "Algieba"),
    ("Algieba", "Zosma"),
    ("Deneb", "Sadr"),
    ("Sadr", "Albireo"),
    ("Sadr", "Gienah Cyg"),
    ("Sadr", "Fawaris"),
    ("Graffias", "Dschubba"),
    ("Dschubba", "Antares"),
    ("Antares", "Shaula"),
    ("Shaula", "Lesath"),
    ("Shaula", "Sargas"),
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
    ("Sirius", "Mirzam"),
    ("Sirius", "Adhara"),
    ("Adhara", "Wezen"),
    ("Wezen", "Aludra"),
    ("Aldebaran", "Elnath"),
    ("Aldebaran", "Alcyone"),
    ("Elnath", "Tianguan"),
    ("Arcturus", "Izar"),
    ("Arcturus", "Muphrid"),
    ("Mirfak", "Algol"),
    ("Algol", "Zeta Per"),
    ("Meissa", "Betelgeuse"),
    ("Meissa", "Bellatrix"),
    ("Alderamin", "Alfirk"),
    ("Alfirk", "Errai"),
    ("Errai", "Iota Cep"),
    ("Iota Cep", "Alderamin"),
    ("Alderamin", "Zeta Cep"),
    ("Zeta Cep", "Iota Cep"),
    ("Eltanin", "Rastaban"),
    ("Rastaban", "Grumium"),
    ("Grumium", "Eltanin"),
    ("Grumium", "Aldhibah"),
    ("Aldhibah", "Altais"),
    ("Aldhibah", "Edasich"),
    ("Edasich", "Thuban"),
    ("Polaris", "Yildun"),
    ("Yildun", "Epsilon UMi"),
    ("Epsilon UMi", "Zeta UMi"),
    ("Zeta UMi", "Kochab"),
    ("Kochab", "Pherkad"),
    ("Pherkad", "Eta UMi"),
    ("Eta UMi", "Zeta UMi"),
    ("Alpheratz", "Mirach"),
    ("Mirach", "Almach"),
    ("Markab", "Scheat"),
    ("Scheat", "Alpheratz"),
    ("Alpheratz", "Algenib"),
    ("Algenib", "Markab"),
    ("Markab", "Homam"),
    ("Homam", "Enif"),
    ("Capella", "Menkalinan"),
    ("Menkalinan", "Mahasim"),
    ("Mahasim", "Elnath"),
    ("Elnath", "Hassaleh"),
    ("Hassaleh", "Capella"),
    ("Procyon", "Gomeisa"),
    ("Zeta Her", "Eta Her"),
    ("Eta Her", "Pi Her"),
    ("Pi Her", "Epsilon Her"),
    ("Epsilon Her", "Zeta Her"),
    ("Zeta Her", "Kornephoros"),
    ("Epsilon Her", "Sarin"),
    ("Sarin", "Rasalgethi"),
    ("Theta CrB", "Nusakan"),
    ("Nusakan", "Alphecca"),
    ("Alphecca", "Gamma CrB"),
    ("Gamma CrB", "Delta CrB"),
    ("Delta CrB", "Epsilon CrB"),
    ("Zavijava", "Porrima"),
    ("Porrima", "Vindemiatrix"),
    ("Porrima", "Heze"),
    ("Heze", "Spica"),
    ("Alnasl", "Kaus Media"),
    ("Kaus Media", "Kaus Borealis"),
    ("Kaus Borealis", "Phi Sgr"),
    ("Phi Sgr", "Nunki"),
    ("Nunki", "Tau Sgr"),
    ("Tau Sgr", "Ascella"),
    ("Ascella", "Kaus Australis"),
    ("Kaus Australis", "Alnasl"),
    ("Algedi", "Dabih"),
    ("Dabih", "Nashira"),
    ("Nashira", "Deneb Algedi"),
    ("Hamal", "Sheratan"),
    ("Sheratan", "Mesarthim"),
    ("Rasalhague", "Cebalrai"),
    ("Cebalrai", "Sabik"),
    ("Sabik", "Yed Posterior"),
    ("Yed Posterior", "Yed Prior"),
    ("Gienah Crv", "Algorab"),
    ("Algorab", "Kraz"),
    ("Kraz", "Minkar"),
    ("Minkar", "Gienah Crv"),
]
links = {}
for a, b in edges:
    links.setdefault(a, []).append(b)

df = pd.DataFrame(
    {
        STAR_ID: [s[0] for s in stars_data],
        RA: [s[1] for s in stars_data],
        DEC: [s[2] for s in stars_data],
        MAGNITUDE: [s[3] for s in stars_data],
        CONSTELLATION: [s[4] for s in stars_data],
        LINKS: [";".join(links.get(s[0], [])) for s in stars_data],
    }
)

# Plot: reads only df and the constants above
# Column names of the derived tables below
PX, PY, PX_END, PY_END = "x", "y", "xend", "yend"
LABEL, RING, NAME = "label", "ring", "name"
BRIGHTNESS = "brightness"  # size channel: magnitudes below MAG_LIMIT, brighter stars larger
# Figure stars: Imprint green on the light page, pale ink on the dark night sky
STAR_COLOR = BRAND if THEME == "light" else INK


# Azimuthal equidistant projection centred on the North Celestial Pole: the angular distance
# from the pole is the radius, right ascension the bearing. RA grows clockwise (0h at the top,
# 6h on the right), as the sky looks from the ground facing the pole, so no constellation is
# mirrored: the stars turn counterclockwise around the pole, against the growing RA.
def sky_xy(ra_hours, dec):
    rho = 90.0 - np.asarray(dec, dtype=float)
    bearing = np.radians(np.asarray(ra_hours, dtype=float) * 15.0)
    return rho * np.sin(bearing), rho * np.cos(bearing)


stars = df.dropna(subset=[RA, DEC, MAGNITUDE]).copy()
stars[PX], stars[PY] = sky_xy(stars[RA], stars[DEC])

stars[BRIGHTNESS] = MAG_LIMIT - stars[MAGNITUDE]

# Tooltip values are rounded here, after projection, so they read cleanly
stars[MAGNITUDE] = stars[MAGNITUDE].round(2)
stars[RA] = stars[RA].round(2)
stars[DEC] = stars[DEC].round(1)

named = stars[stars[CONSTELLATION].fillna("") != ""]
background = stars[stars[CONSTELLATION].fillna("") == ""]
bright_1 = named[named[MAGNITUDE] < HALO_MAGS[0]]
bright_2 = named[named[MAGNITUDE] < HALO_MAGS[1]]

# Stick figures: one segment per listed link whose two stars are both drawn
pos = {sid: (px, py) for sid, px, py in zip(stars[STAR_ID], stars[PX], stars[PY], strict=True)}
segments = [
    (pos[a], pos[b])
    for a, targets in zip(stars[STAR_ID], stars[LINKS].fillna(""), strict=True)
    for b in targets.split(";")
    if a in pos and b in pos
]
df_edges = pd.DataFrame(
    {
        PX: [s[0][0] for s in segments],
        PY: [s[0][1] for s in segments],
        PX_END: [s[1][0] for s in segments],
        PY_END: [s[1][1] for s in segments],
    }
)

# RA/Dec coordinate grid — concentric Dec circles + radial RA meridians
angle = np.linspace(0, 2 * np.pi, 240)
df_circles = pd.DataFrame(
    [{PX: (90.0 - d) * np.sin(a), PY: (90.0 - d) * np.cos(a), RING: f"d{d}"} for d in DEC_RINGS for a in angle]
)
r_bound = 90.0 - SKY_EDGE_DEC
plot_limit = r_bound + RIM_LABEL_GAP + 6  # square window: sky disc and hour labels; the legend sits in a corner
df_boundary = pd.DataFrame({PX: r_bound * np.sin(angle), PY: r_bound * np.cos(angle)})

ra_hours = list(range(0, 24, RA_STEP_H))
rim_x, rim_y = sky_xy(ra_hours, [SKY_EDGE_DEC] * len(ra_hours))
rim_label_x, rim_label_y = rim_x * (1 + RIM_LABEL_GAP / r_bound), rim_y * (1 + RIM_LABEL_GAP / r_bound)
merid_x, merid_y = rim_x * MERIDIAN_START / r_bound, rim_y * MERIDIAN_START / r_bound
df_merid = pd.DataFrame({PX: merid_x, PY: merid_y, PX_END: rim_x, PY_END: rim_y})

# Points sampled along every stick line, so labels can keep clear of the lines too
seg_t = np.linspace(0, 1, 16)[:, None]
seg_x = (df_edges[PX].to_numpy() + seg_t * (df_edges[PX_END] - df_edges[PX]).to_numpy()).ravel()
seg_y = (df_edges[PY].to_numpy() + seg_t * (df_edges[PY_END] - df_edges[PY]).to_numpy()).ravel()
mark_xy = np.vstack([stars[[PX, PY]].to_numpy(), np.c_[seg_x, seg_y]])

# Grid tick labels: Dec rings along one sparse meridian, RA hours around the rim
dec_x, dec_y = sky_xy([DEC_LABEL_HOURS[d] for d in DEC_RINGS], DEC_RINGS)
df_declab = pd.DataFrame({PX: dec_x, PY: dec_y, LABEL: [f"{d}°" for d in DEC_RINGS]})
df_ralab = pd.DataFrame({PX: rim_label_x, PY: rim_label_y, LABEL: [f"{h}h" for h in ra_hours]})

# Constellation names: each name sits as near the centroid of its figure as it can without
# touching a star, a line, another name or the sky boundary; candidate spots fill a grid around it
obst_xy = np.vstack([mark_xy, df_declab[[PX, PY]].to_numpy()])
# Half extent of every obstacle: a star its drawn radius, a line sample its stroke, a Dec label its text box
star_r = STAR_R_BASE + STAR_R_PER_MAG * stars[BRIGHTNESS].to_numpy()
n_seg, n_dec = len(mark_xy) - len(stars), len(df_declab)
star_r = (
    star_r + np.where(stars[MAGNITUDE] < HALO_MAGS[1], 4.0, 0.0) + np.where(stars[MAGNITUDE] < HALO_MAGS[0], 3.0, 0.0)
)
obst_w = np.concatenate([star_r, np.full(n_seg, LINE_HALF), np.full(n_dec, DEC_LABEL_HALF[0])])
obst_h = np.concatenate([star_r, np.full(n_seg, LINE_HALF), np.full(n_dec, DEC_LABEL_HALF[1])])
# A star or Dec label under a name costs a full hit, one sample of a thin translucent line a fraction
obst_cost = np.concatenate([np.ones(len(stars)), np.full(n_seg, LINE_COST), np.ones(n_dec)])
grid = np.arange(-NAME_MAX_OFFSET, NAME_MAX_OFFSET + NAME_STEP, NAME_STEP)
offsets = np.array([(dx, dy) for dx in grid for dy in grid if np.hypot(dx, dy) <= NAME_MAX_OFFSET])
name_boxes = []
name_rows = []
# The most crowded figures choose their spot first, while the sky around them is still free
centroids = named.groupby(CONSTELLATION)[[PX, PY]].mean()
crowd = {
    abbr: (np.hypot(obst_xy[:, 0] - c[PX], obst_xy[:, 1] - c[PY]) < CROWD_RADIUS).sum()
    for abbr, c in centroids.iterrows()
}
for abbr, grp in sorted(named.groupby(CONSTELLATION), key=lambda g: -crowd[g[0]]):
    # Two-word names stack on two lines, as on a printed star atlas, to fit between the figures
    name = CONSTELLATION_NAMES.get(abbr, abbr).replace(" ", "\n")
    lines = name.split("\n")
    half_w, half_h = NAME_CHAR_W * max(map(len, lines)) / 2, (NAME_H + NAME_LINE * (len(lines) - 1)) / 2
    if abbr in CONSTELLATION_CENTRES:
        (cx,), (cy,) = sky_xy([CONSTELLATION_CENTRES[abbr][0]], [CONSTELLATION_CENTRES[abbr][1]])
    else:
        cx, cy = grp[PX].mean(), grp[PY].mean()
    sx, sy = cx + offsets[:, 0], cy + offsets[:, 1]
    # Cost of a spot: marks under the name, plus a heavy penalty for hitting another name or
    # leaving the disc; the cheapest spot wins, the nearest to the centroid on ties
    # Only the marks within reach of the search area can lie under a name
    near = np.hypot(obst_xy[:, 0] - cx, obst_xy[:, 1] - cy) < NAME_MAX_OFFSET + half_w + half_h + 10
    ox, oy, ow, oh = obst_xy[near, 0], obst_xy[near, 1], obst_w[near], obst_h[near]
    under = (np.abs(sx[:, None] - ox) < half_w + ow + NAME_PAD) & (np.abs(sy[:, None] - oy) < half_h + oh + NAME_PAD)
    on_name = np.zeros(len(sx), dtype=bool)
    for bx, by, bw, bh in name_boxes:
        on_name |= (np.abs(sx - bx) < half_w + bw + NAME_GAP) & (np.abs(sy - by) < half_h + bh + NAME_GAP)
    off_disc = np.hypot(np.abs(sx) + half_w, np.abs(sy) + half_h) >= r_bound - 4
    # A name must stand nearer a star of its own figure than any star of another figure
    dist_all = np.hypot(sx[:, None] - named[PX].to_numpy(), sy[:, None] - named[PY].to_numpy())
    is_own = (named[CONSTELLATION] == abbr).to_numpy()
    foreign = np.maximum(dist_all[:, is_own].min(axis=1) - dist_all[:, ~is_own].min(axis=1) + NAME_PAD, 0)
    costs = 100 * (under @ obst_cost[near]) + np.hypot(sx - cx, sy - cy) + 1e4 * foreign + 1e6 * (on_name | off_disc)
    x, y = sx[np.argmin(costs)], sy[np.argmin(costs)]
    name_boxes.append((x, y, half_w, half_h))
    name_rows.append({PX: x, PY: y, NAME: name})
df_names = pd.DataFrame(name_rows)

# One hover box for every star, figure or not (lets-plot tooltips)
star_tooltips = (
    layer_tooltips()
    .title(f"@{{{STAR_ID}}}")
    .line(f"Constellation|@{{{CONSTELLATION}}}")
    .line(f"Magnitude|@{{{MAGNITUDE}}}")
    .line(f"RA|@{{{RA}}}h")
    .line(f"Dec|@{{{DEC}}}°")
)

plot = (
    ggplot()
    # Coordinate grid
    + geom_path(aes(x=PX, y=PY, group=RING), data=df_circles, color=GRID, size=0.4, alpha=0.13)
    + geom_segment(aes(x=PX, y=PY, xend=PX_END, yend=PY_END), data=df_merid, color=GRID, size=0.4, alpha=0.13)
    + geom_path(aes(x=PX, y=PY), data=df_boundary, color=GRID, size=0.8, alpha=0.30)
    # Constellation stick-figure lines
    + geom_segment(aes(x=PX, y=PY, xend=PX_END, yend=PY_END), data=df_edges, color=STAR_COLOR, size=0.7, alpha=0.45)
    # Faint background stars
    + geom_point(
        aes(x=PX, y=PY, size=BRIGHTNESS), data=background, color=INK_MUTED, alpha=0.75, shape=16, tooltips=star_tooltips
    )
    # Glow halo beneath the brightest stars
    + geom_point(aes(x=PX, y=PY), data=bright_2, color=STAR_COLOR, alpha=0.07, size=13, shape=16)
    + geom_point(aes(x=PX, y=PY), data=bright_1, color=STAR_COLOR, alpha=0.10, size=19, shape=16)
    # Named constellation stars (with interactive tooltips — a lets-plot feature)
    + geom_point(
        aes(x=PX, y=PY, size=BRIGHTNESS), data=named, color=STAR_COLOR, alpha=0.95, shape=16, tooltips=star_tooltips
    )
    # Brighter (lower magnitude) = larger: the reversed scale feeds the native size key
    + scale_size(
        range=[1.4, 7],
        breaks=[MAG_LIMIT - m for m in MAG_BREAKS],
        labels=[str(m) for m in MAG_BREAKS],
        name="Magnitude",
    )
    + guides(size=guide_legend(ncol=2))
    # Constellation name labels
    + geom_text(aes(x=PX, y=PY, label=NAME), data=df_names, color=INK_SOFT, size=6, fontface="italic")
    # Grid tick labels
    + geom_text(aes(x=PX, y=PY, label=LABEL), data=df_declab, color=INK_MUTED, size=6.5)
    + geom_text(aes(x=PX, y=PY, label=LABEL), data=df_ralab, color=INK_MUTED, size=6.5)
    + labs(
        title="star-chart-constellation · python · letsplot · anyplot.ai",
        caption="Azimuthal equidistant projection · point size ∝ brightness (lower magnitude = brighter)\n"
        "Grey stars stand outside the figures",
    )
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=[-plot_limit, plot_limit])
    + scale_y_continuous(limits=[-plot_limit, plot_limit])
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid=element_blank(),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        axis_text=element_blank(),
        axis_title=element_blank(),
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_caption=element_text(size=11, color=INK_MUTED),
        # The square panel leaves its corners outside the round sky empty: the key goes there
        legend_position=[1, 0],
        legend_justification=[1, 0],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=11, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
    )
)

# The fixed aspect narrows the plot box; a one-panel grid paints the whole square canvas
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save (square → 2400 × 2400 px at scale 4)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
