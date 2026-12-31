"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"  # semantic anchor — ecliptic reference line

# Imprint sequential ramp (marks stops): faint stars sit at the low end, the brightest at the high end
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
DEC_FLOOR = -46.0  # the chart shows the sky down to this declination
R_MAX = 90.0 - DEC_FLOOR  # radial distance of the circular chart boundary (colatitude, degrees)
MAG_BRIGHT, MAG_FAINT = -1.5, 6.5  # the visual magnitude scale that maps to the size and colour range
NAMED_MAG = 1.0  # stars brighter than this carry a halo and their own name
LEGEND_MAGS = (0, 2, 4)  # magnitudes shown in the size legend
RA_TICK_HOURS = 2  # a right ascension spoke every two hours
DEC_TICKS = (60, 30, 0, -30)  # declination circles, degrees
DEC_LABEL_RA = 8.6  # right ascension (hours) of the spoke that carries the declination labels
NGP_RA, NGP_DEC, NCP_LON = 192.85948, 27.12825, 122.93192  # north galactic pole and the galactic longitude of the NCP
OBLIQUITY = 23.44  # tilt of the ecliptic, degrees
CONSTELLATION_NAMES = {
    "Ori": "Orion",
    "UMa": "Ursa Major",
    "UMi": "Ursa Minor",
    "Cas": "Cassiopeia",
    "Cep": "Cepheus",
    "Leo": "Leo",
    "Sco": "Scorpius",
    "Cyg": "Cygnus",
    "Lyr": "Lyra",
    "Gem": "Gemini",
    "Tau": "Taurus",
    "CMa": "Canis Major",
    "Aql": "Aquila",
    "Boo": "Boötes",
    "Per": "Perseus",
    "Aur": "Auriga",
    "Vir": "Virgo",
    "CrB": "Corona Borealis",
    "Peg": "Pegasus",
    "And": "Andromeda",
    "Dra": "Draco",
    "Her": "Hercules",
    "Sgr": "Sagittarius",
}


def star_size(m):
    """Marker area in points squared: brighter (lower magnitude) stars are larger."""
    brightness = np.clip((MAG_FAINT - m) / (MAG_FAINT - MAG_BRIGHT), 0.0, 1.0)
    return 1.5 + 36.0 * brightness**2.2


# Columns: set these to your table's column names
STAR_ID = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAGNITUDE = "Apparent magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Linked to"  # role: links

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
# Real catalogue stars: name, RA (hours), Dec (degrees), apparent magnitude, IAU constellation
rows = [
    # Orion
    ("Betelgeuse", 5.92, 7.41, 0.42, "Ori"),
    ("Rigel", 5.24, -8.20, 0.13, "Ori"),
    ("Bellatrix", 5.42, 6.35, 1.64, "Ori"),
    ("Mintaka", 5.53, -0.30, 2.23, "Ori"),
    ("Alnilam", 5.60, -1.20, 1.69, "Ori"),
    ("Alnitak", 5.68, -1.94, 1.77, "Ori"),
    ("Saiph", 5.80, -9.67, 2.09, "Ori"),
    ("Meissa", 5.59, 9.93, 3.47, "Ori"),
    ("Eta Ori", 5.41, -2.40, 3.36, "Ori"),
    ("Pi3 Ori", 4.83, 6.96, 3.19, "Ori"),
    ("Pi4 Ori", 4.85, 5.60, 3.69, "Ori"),
    ("Pi5 Ori", 4.90, 2.44, 3.72, "Ori"),
    ("Tau Ori", 5.30, -6.84, 3.60, "Ori"),
    # Ursa Major
    ("Dubhe", 11.06, 61.75, 1.79, "UMa"),
    ("Merak", 11.03, 56.38, 2.37, "UMa"),
    ("Phecda", 11.90, 53.69, 2.44, "UMa"),
    ("Megrez", 12.26, 57.03, 3.31, "UMa"),
    ("Alioth", 12.90, 55.96, 1.77, "UMa"),
    ("Mizar", 13.40, 54.93, 2.27, "UMa"),
    ("Alkaid", 13.79, 49.31, 1.86, "UMa"),
    ("Psi UMa", 11.16, 44.50, 3.01, "UMa"),
    ("Mu UMa", 10.37, 41.50, 3.05, "UMa"),
    ("Lambda UMa", 10.28, 42.91, 3.45, "UMa"),
    ("Iota UMa", 8.99, 48.04, 3.14, "UMa"),
    ("Theta UMa", 9.55, 51.68, 3.17, "UMa"),
    # Ursa Minor
    ("Polaris", 2.53, 89.26, 1.98, "UMi"),
    ("Kochab", 14.85, 74.16, 2.08, "UMi"),
    ("Pherkad", 15.35, 71.83, 3.00, "UMi"),
    ("Yildun", 17.54, 86.59, 4.35, "UMi"),
    ("Epsilon UMi", 16.77, 82.04, 4.21, "UMi"),
    ("Zeta UMi", 15.73, 77.79, 4.32, "UMi"),
    ("Eta UMi", 16.29, 75.76, 4.95, "UMi"),
    # Cassiopeia
    ("Schedar", 0.68, 56.54, 2.23, "Cas"),
    ("Caph", 0.15, 59.15, 2.27, "Cas"),
    ("Gamma Cas", 0.95, 60.72, 2.47, "Cas"),
    ("Ruchbah", 1.43, 60.24, 2.68, "Cas"),
    ("Segin", 1.91, 63.67, 3.37, "Cas"),
    ("Eta Cas", 0.82, 57.82, 3.44, "Cas"),
    # Cepheus
    ("Alderamin", 21.31, 62.59, 2.51, "Cep"),
    ("Alfirk", 21.48, 70.56, 3.23, "Cep"),
    ("Errai", 23.66, 77.63, 3.21, "Cep"),
    ("Zeta Cep", 22.18, 58.20, 3.35, "Cep"),
    ("Iota Cep", 22.83, 66.20, 3.52, "Cep"),
    # Leo
    ("Regulus", 10.14, 11.97, 1.35, "Leo"),
    ("Denebola", 11.82, 14.57, 2.13, "Leo"),
    ("Algieba", 10.33, 19.84, 2.08, "Leo"),
    ("Zosma", 11.24, 20.52, 2.56, "Leo"),
    ("Chertan", 11.24, 15.43, 3.33, "Leo"),
    ("Eta Leo", 10.12, 16.76, 3.52, "Leo"),
    ("Adhafera", 10.28, 23.42, 3.43, "Leo"),
    ("Rasalas", 9.88, 26.01, 3.88, "Leo"),
    ("Epsilon Leo", 9.76, 23.77, 2.98, "Leo"),
    ("Iota Leo", 11.40, 10.53, 3.94, "Leo"),
    # Scorpius
    ("Antares", 16.49, -26.43, 1.09, "Sco"),
    ("Shaula", 17.56, -37.10, 1.63, "Sco"),
    ("Sargas", 17.62, -42.99, 1.87, "Sco"),
    ("Dschubba", 16.01, -22.62, 2.32, "Sco"),
    ("Acrab", 16.09, -19.81, 2.62, "Sco"),
    ("Wei", 16.84, -34.29, 2.29, "Sco"),
    ("Lesath", 17.53, -37.29, 2.69, "Sco"),
    ("Tau Sco", 16.60, -28.22, 2.82, "Sco"),
    ("Sigma Sco", 16.36, -25.59, 2.89, "Sco"),
    ("Pi Sco", 15.98, -26.11, 2.89, "Sco"),
    ("Girtab", 17.71, -39.03, 2.41, "Sco"),
    ("Mu1 Sco", 16.86, -38.05, 3.08, "Sco"),
    ("Eta Sco", 17.20, -43.24, 3.33, "Sco"),
    # Cygnus
    ("Deneb", 20.69, 45.28, 1.25, "Cyg"),
    ("Sadr", 20.37, 40.26, 2.20, "Cyg"),
    ("Gienah Cyg", 20.77, 33.97, 2.46, "Cyg"),
    ("Delta Cyg", 19.75, 45.13, 2.87, "Cyg"),
    ("Albireo", 19.51, 27.96, 3.08, "Cyg"),
    ("Eta Cyg", 19.94, 35.08, 3.89, "Cyg"),
    ("Iota Cyg", 19.49, 51.73, 3.79, "Cyg"),
    ("Kappa Cyg", 19.29, 53.37, 3.77, "Cyg"),
    # Lyra
    ("Vega", 18.62, 38.78, 0.03, "Lyr"),
    ("Sheliak", 18.83, 33.36, 3.45, "Lyr"),
    ("Sulafat", 18.98, 32.69, 3.24, "Lyr"),
    ("Epsilon1 Lyr", 18.74, 39.67, 4.67, "Lyr"),
    ("Epsilon2 Lyr", 18.75, 39.61, 4.59, "Lyr"),
    ("Delta2 Lyr", 18.91, 36.90, 4.30, "Lyr"),
    ("Zeta1 Lyr", 18.74, 37.60, 4.36, "Lyr"),
    # Gemini
    ("Pollux", 7.76, 28.03, 1.14, "Gem"),
    ("Castor", 7.58, 31.89, 1.58, "Gem"),
    ("Alhena", 6.63, 16.40, 1.93, "Gem"),
    ("Wasat", 7.34, 21.98, 3.53, "Gem"),
    ("Mebsuta", 6.73, 25.13, 2.98, "Gem"),
    ("Tejat", 6.38, 22.51, 2.88, "Gem"),
    ("Propus", 6.25, 22.51, 3.28, "Gem"),
    ("Kappa Gem", 7.74, 24.40, 3.57, "Gem"),
    ("Lambda Gem", 7.30, 16.54, 3.58, "Gem"),
    ("Xi Gem", 6.75, 12.90, 3.35, "Gem"),
    ("Mekbuda", 7.07, 20.57, 3.79, "Gem"),
    # Taurus
    ("Aldebaran", 4.60, 16.51, 0.85, "Tau"),
    ("Elnath", 5.44, 28.61, 1.68, "Tau"),
    ("Alcyone", 3.79, 24.11, 2.87, "Tau"),
    ("Tianguan", 5.63, 21.14, 3.00, "Tau"),
    ("Prima Hyadum", 4.33, 15.63, 3.65, "Tau"),
    ("Ain", 4.48, 19.18, 3.54, "Tau"),
    ("Theta2 Tau", 4.48, 15.87, 3.40, "Tau"),
    ("Delta1 Tau", 4.38, 17.54, 3.76, "Tau"),
    ("Lambda Tau", 4.01, 12.49, 3.47, "Tau"),
    ("Omicron Tau", 3.41, 9.03, 3.60, "Tau"),
    ("Xi Tau", 3.45, 9.73, 3.74, "Tau"),
    # Canis Major
    ("Sirius", 6.75, -16.72, -1.46, "CMa"),
    ("Adhara", 6.98, -28.97, 1.50, "CMa"),
    ("Wezen", 7.14, -26.39, 1.84, "CMa"),
    ("Mirzam", 6.38, -17.96, 1.98, "CMa"),
    ("Aludra", 7.40, -29.30, 2.45, "CMa"),
    ("Furud", 6.34, -30.06, 3.02, "CMa"),
    ("Omicron2 CMa", 7.05, -23.83, 3.02, "CMa"),
    ("Kappa CMa", 6.83, -32.51, 3.50, "CMa"),
    ("Nu2 CMa", 6.61, -19.26, 3.95, "CMa"),
    # Aquila
    ("Altair", 19.85, 8.87, 0.76, "Aql"),
    ("Tarazed", 19.77, 10.61, 2.72, "Aql"),
    ("Alshain", 19.92, 6.41, 3.71, "Aql"),
    ("Theta Aql", 20.19, -0.82, 3.23, "Aql"),
    ("Delta Aql", 19.42, 3.11, 3.36, "Aql"),
    ("Zeta Aql", 19.09, 13.86, 2.99, "Aql"),
    ("Lambda Aql", 19.10, -4.88, 3.44, "Aql"),
    ("Eta Aql", 19.87, 1.01, 3.90, "Aql"),
    # Bootes
    ("Arcturus", 14.26, 19.18, -0.05, "Boo"),
    ("Izar", 14.75, 27.07, 2.37, "Boo"),
    ("Muphrid", 13.91, 18.40, 2.68, "Boo"),
    ("Nekkar", 15.03, 40.39, 3.58, "Boo"),
    ("Seginus", 14.53, 38.31, 3.03, "Boo"),
    ("Delta Boo", 15.26, 33.31, 3.47, "Boo"),
    ("Rho Boo", 14.53, 30.37, 3.58, "Boo"),
    ("Zeta Boo", 14.69, 13.73, 3.78, "Boo"),
    # Perseus
    ("Mirfak", 3.41, 49.86, 1.80, "Per"),
    ("Algol", 3.14, 40.96, 2.12, "Per"),
    ("Zeta Per", 3.90, 31.88, 2.85, "Per"),
    ("Epsilon Per", 3.96, 40.01, 2.89, "Per"),
    ("Delta Per", 3.72, 47.79, 3.01, "Per"),
    ("Gamma Per", 3.08, 53.51, 2.93, "Per"),
    ("Eta Per", 2.85, 55.90, 3.76, "Per"),
    ("Nu Per", 3.75, 42.58, 3.77, "Per"),
    ("Omicron Per", 3.74, 32.29, 3.83, "Per"),
    ("Xi Per", 3.98, 35.79, 4.04, "Per"),
    # Auriga
    ("Capella", 5.27, 45.99, 0.08, "Aur"),
    ("Menkalinan", 5.99, 44.95, 1.90, "Aur"),
    ("Theta Aur", 5.99, 37.21, 2.62, "Aur"),
    ("Hassaleh", 4.95, 33.17, 2.69, "Aur"),
    ("Almaaz", 5.03, 43.82, 2.99, "Aur"),
    ("Haedus", 5.11, 41.23, 3.17, "Aur"),
    # Virgo
    ("Spica", 13.42, -11.16, 0.97, "Vir"),
    ("Porrima", 12.69, -1.45, 2.74, "Vir"),
    ("Vindemiatrix", 13.04, 10.96, 2.83, "Vir"),
    ("Heze", 13.58, -0.60, 3.37, "Vir"),
    ("Zaniah", 12.33, -0.67, 3.89, "Vir"),
    ("Zavijava", 11.84, 1.76, 3.61, "Vir"),
    ("Auva", 12.93, 3.40, 3.38, "Vir"),
    ("Iota Vir", 14.27, -6.00, 4.08, "Vir"),
    ("Mu Vir", 14.72, -5.66, 3.88, "Vir"),
    # Corona Borealis
    ("Alphecca", 15.58, 26.71, 2.23, "CrB"),
    ("Nusakan", 15.46, 29.11, 3.68, "CrB"),
    ("Gamma CrB", 15.71, 26.30, 3.84, "CrB"),
    ("Delta CrB", 15.83, 26.07, 4.59, "CrB"),
    ("Theta CrB", 15.55, 31.36, 4.14, "CrB"),
    ("Epsilon CrB", 15.96, 26.88, 4.15, "CrB"),
    # Pegasus
    ("Enif", 21.74, 9.88, 2.39, "Peg"),
    ("Markab", 23.08, 15.21, 2.49, "Peg"),
    ("Scheat", 23.06, 28.08, 2.42, "Peg"),
    ("Algenib", 0.22, 15.18, 2.83, "Peg"),
    ("Matar", 22.72, 30.22, 2.94, "Peg"),
    ("Homam", 22.69, 10.83, 3.40, "Peg"),
    ("Theta Peg", 22.17, 6.20, 3.53, "Peg"),
    ("Mu Peg", 22.83, 24.60, 3.51, "Peg"),
    ("Iota Peg", 22.12, 25.35, 3.76, "Peg"),
    # Andromeda
    ("Alpheratz", 0.14, 29.09, 2.06, "And"),
    ("Mirach", 1.16, 35.62, 2.05, "And"),
    ("Almach", 2.07, 42.33, 2.17, "And"),
    ("Delta And", 0.66, 30.86, 3.27, "And"),
    ("Mu And", 0.95, 38.50, 3.87, "And"),
    ("Nu And", 0.83, 41.08, 4.53, "And"),
    ("Upsilon And", 1.61, 41.41, 4.09, "And"),
    # Draco
    ("Eltanin", 17.94, 51.49, 2.24, "Dra"),
    ("Rastaban", 17.51, 52.30, 2.79, "Dra"),
    ("Thuban", 14.07, 64.38, 3.65, "Dra"),
    ("Grumium", 17.89, 56.87, 3.75, "Dra"),
    ("Kuma", 17.53, 55.17, 4.87, "Dra"),
    ("Altais", 19.21, 67.66, 3.07, "Dra"),
    ("Aldhibah", 17.15, 65.71, 3.17, "Dra"),
    ("Eta Dra", 16.40, 61.51, 2.74, "Dra"),
    ("Edasich", 15.41, 59.03, 3.29, "Dra"),
    ("Chi Dra", 18.35, 72.73, 3.57, "Dra"),
    # Hercules
    ("Kornephoros", 16.50, 21.49, 2.77, "Her"),
    ("Zeta Her", 16.69, 31.60, 2.81, "Her"),
    ("Rasalgethi", 17.24, 14.39, 3.37, "Her"),
    ("Sarin", 17.25, 24.84, 3.14, "Her"),
    ("Pi Her", 17.25, 36.81, 3.16, "Her"),
    ("Eta Her", 16.71, 38.92, 3.53, "Her"),
    ("Epsilon Her", 17.00, 30.93, 3.92, "Her"),
    ("Mu Her", 17.77, 27.72, 3.42, "Her"),
    ("Gamma Her", 16.37, 19.15, 3.75, "Her"),
    # Sagittarius
    ("Kaus Australis", 18.40, -34.38, 1.85, "Sgr"),
    ("Nunki", 18.92, -26.30, 2.02, "Sgr"),
    ("Ascella", 19.04, -29.88, 2.59, "Sgr"),
    ("Kaus Media", 18.35, -29.83, 2.70, "Sgr"),
    ("Kaus Borealis", 18.47, -25.42, 2.81, "Sgr"),
    ("Nash", 18.10, -30.42, 3.11, "Sgr"),
    ("Phi Sgr", 18.76, -26.99, 3.17, "Sgr"),
    ("Tau Sgr", 19.12, -27.67, 3.32, "Sgr"),
    ("Albaldah", 19.16, -21.02, 2.89, "Sgr"),
    # Bright stars outside the stick figures
    ("Procyon", 7.66, 5.22, 0.40, ""),
    ("Fomalhaut", 22.96, -29.62, 1.16, ""),
    ("Alphard", 9.46, -8.66, 1.98, ""),
    ("Hamal", 2.12, 23.46, 2.01, ""),
    ("Diphda", 0.73, -17.99, 2.04, ""),
    ("Menkent", 14.11, -36.37, 2.06, ""),
    ("Rasalhague", 17.58, 12.56, 2.08, ""),
]

# Constellation stick figures: each line is listed once, at one of its two stars
edges = [
    # Orion
    ("Betelgeuse", "Bellatrix"),
    ("Betelgeuse", "Mintaka"),
    ("Bellatrix", "Mintaka"),
    ("Mintaka", "Alnilam"),
    ("Alnilam", "Alnitak"),
    ("Rigel", "Alnitak"),
    ("Rigel", "Saiph"),
    ("Saiph", "Alnitak"),
    ("Meissa", "Betelgeuse"),
    ("Meissa", "Bellatrix"),
    # Ursa Major (Big Dipper)
    ("Dubhe", "Merak"),
    ("Merak", "Phecda"),
    ("Phecda", "Megrez"),
    ("Megrez", "Alioth"),
    ("Alioth", "Mizar"),
    ("Mizar", "Alkaid"),
    ("Megrez", "Dubhe"),
    # Ursa Minor (Little Dipper)
    ("Polaris", "Yildun"),
    ("Yildun", "Epsilon UMi"),
    ("Epsilon UMi", "Zeta UMi"),
    ("Zeta UMi", "Eta UMi"),
    ("Eta UMi", "Pherkad"),
    ("Pherkad", "Kochab"),
    ("Kochab", "Zeta UMi"),
    # Cassiopeia
    ("Caph", "Schedar"),
    ("Schedar", "Gamma Cas"),
    ("Gamma Cas", "Ruchbah"),
    ("Ruchbah", "Segin"),
    # Cepheus
    ("Alderamin", "Alfirk"),
    ("Alfirk", "Errai"),
    ("Errai", "Iota Cep"),
    ("Iota Cep", "Zeta Cep"),
    ("Zeta Cep", "Alderamin"),
    # Leo
    ("Regulus", "Eta Leo"),
    ("Eta Leo", "Algieba"),
    ("Algieba", "Adhafera"),
    ("Adhafera", "Rasalas"),
    ("Rasalas", "Epsilon Leo"),
    ("Algieba", "Zosma"),
    ("Zosma", "Denebola"),
    ("Regulus", "Chertan"),
    ("Chertan", "Denebola"),
    # Scorpius
    ("Acrab", "Dschubba"),
    ("Dschubba", "Antares"),
    ("Antares", "Wei"),
    ("Wei", "Shaula"),
    ("Shaula", "Lesath"),
    ("Wei", "Sargas"),
    # Cygnus (Northern Cross)
    ("Deneb", "Sadr"),
    ("Sadr", "Albireo"),
    ("Sadr", "Gienah Cyg"),
    ("Sadr", "Delta Cyg"),
    # Lyra
    ("Vega", "Sheliak"),
    ("Vega", "Sulafat"),
    ("Sheliak", "Sulafat"),
    # Gemini
    ("Castor", "Pollux"),
    ("Castor", "Mebsuta"),
    ("Mebsuta", "Tejat"),
    ("Pollux", "Wasat"),
    ("Wasat", "Alhena"),
    # Taurus
    ("Aldebaran", "Ain"),
    ("Ain", "Prima Hyadum"),
    ("Aldebaran", "Elnath"),
    ("Ain", "Alcyone"),
    ("Elnath", "Tianguan"),
    # Canis Major
    ("Sirius", "Mirzam"),
    ("Sirius", "Adhara"),
    ("Adhara", "Wezen"),
    ("Wezen", "Aludra"),
    ("Adhara", "Furud"),
    # Aquila
    ("Altair", "Tarazed"),
    ("Altair", "Alshain"),
    ("Altair", "Theta Aql"),
    ("Altair", "Delta Aql"),
    # Bootes
    ("Arcturus", "Muphrid"),
    ("Arcturus", "Izar"),
    ("Izar", "Seginus"),
    ("Seginus", "Nekkar"),
    # Perseus
    ("Mirfak", "Delta Per"),
    ("Mirfak", "Epsilon Per"),
    ("Epsilon Per", "Algol"),
    ("Algol", "Zeta Per"),
    # Auriga
    ("Capella", "Menkalinan"),
    ("Menkalinan", "Theta Aur"),
    ("Theta Aur", "Hassaleh"),
    ("Hassaleh", "Almaaz"),
    ("Almaaz", "Capella"),
    # Virgo
    ("Spica", "Heze"),
    ("Heze", "Porrima"),
    ("Porrima", "Zaniah"),
    ("Porrima", "Vindemiatrix"),
    # Corona Borealis
    ("Alphecca", "Nusakan"),
    ("Alphecca", "Gamma CrB"),
    ("Gamma CrB", "Delta CrB"),
    # Pegasus (Great Square)
    ("Markab", "Scheat"),
    ("Algenib", "Alpheratz"),
    ("Markab", "Enif"),
    ("Markab", "Algenib"),
    # Andromeda
    ("Alpheratz", "Mirach"),
    ("Mirach", "Almach"),
    ("Alpheratz", "Scheat"),
    # Draco
    ("Eltanin", "Rastaban"),
    ("Rastaban", "Kuma"),
    ("Kuma", "Grumium"),
    ("Eltanin", "Grumium"),
    # Hercules
    ("Kornephoros", "Zeta Her"),
    ("Zeta Her", "Eta Her"),
    ("Eta Her", "Pi Her"),
    ("Kornephoros", "Rasalgethi"),
    ("Rasalgethi", "Sarin"),
    ("Sarin", "Pi Her"),
    # Sagittarius (Teapot)
    ("Kaus Australis", "Kaus Media"),
    ("Kaus Media", "Kaus Borealis"),
    ("Kaus Borealis", "Nunki"),
    ("Nunki", "Ascella"),
    ("Ascella", "Kaus Australis"),
    ("Nash", "Kaus Media"),
]
linked = {}
for first, second in edges:
    linked.setdefault(first, []).append(second)

df = pd.DataFrame(
    {
        STAR_ID: [row[0] for row in rows],
        RA: [row[1] for row in rows],
        DEC: [row[2] for row in rows],
        MAGNITUDE: [row[3] for row in rows],
        CONSTELLATION: [row[4] for row in rows],
        LINKS: [";".join(linked.get(row[0], [])) for row in rows],
    }
)

# Plot: reads only df and the constants above
# North-polar azimuthal-equidistant projection: theta = right ascension, r = colatitude (90° - Dec),
# so the declination circles are equally spaced and the sky boundary is a circle.
theta = df[RA].to_numpy(float) * np.pi / 12.0
colat = 90.0 - df[DEC].to_numpy(float)
mag = df[MAGNITUDE].to_numpy(float)
sizes = star_size(mag)
brightness = np.clip((MAG_FAINT - mag) / (MAG_FAINT - MAG_BRIGHT), 0.0, 1.0)


def star_color(b):
    """Light: the Imprint ramp by brightness; dark: pale ink stars on the night sky, size alone carries magnitude."""
    if THEME == "light":
        return imprint_seq(b)
    return np.tile(to_rgba(INK), (np.size(b), 1)).reshape(np.shape(b) + (4,))


star_colors = star_color(brightness)
position = {name: i for i, name in enumerate(df[STAR_ID])}

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.1, 0.1, 0.8, 0.8], projection="polar", facecolor=PAGE_BG)
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)  # right ascension grows clockwise from the top, the sky seen from inside
ax.set_rlim(0, R_MAX)

# Milky Way: a faint filled band where the galactic latitude is small
grid_theta, grid_r = np.meshgrid(np.linspace(0, 2 * np.pi, 361), np.linspace(0, R_MAX, 140))
grid_ra, grid_dec = grid_theta, np.radians(90.0 - grid_r)
sin_b = np.sin(grid_dec) * np.sin(np.radians(NGP_DEC)) + np.cos(grid_dec) * np.cos(np.radians(NGP_DEC)) * np.cos(
    grid_ra - np.radians(NGP_RA)
)
galactic_lat = np.degrees(np.arcsin(np.clip(sin_b, -1.0, 1.0)))
ax.contourf(
    grid_theta,
    grid_r,
    np.abs(galactic_lat),
    levels=[0, 6, 12, 18],
    colors=[to_rgba(INK_MUTED, 0.20), to_rgba(INK_MUTED, 0.11), to_rgba(INK_MUTED, 0.05)],
    zorder=0,
)

# Constellation stick figures: thin and fainter than the stars, joining exactly the linked pairs
figure_points = {}  # per constellation: points along its stars and lines, in (theta, colatitude)
for i, targets in enumerate(df[LINKS].fillna("").astype(str)):
    for target in filter(None, (t.strip() for t in targets.split(";"))):
        j = position.get(target)
        if j is None:
            continue
        t_end = theta[j]
        # take the short way around the right ascension circle
        if t_end - theta[i] > np.pi:
            t_end -= 2 * np.pi
        elif theta[i] - t_end > np.pi:
            t_end += 2 * np.pi
        ax.plot([theta[i], t_end], [colat[i], colat[j]], color=INK_SOFT, linewidth=0.9, alpha=0.55, zorder=2)
        along = np.linspace(0.0, 1.0, 14)[:, None]
        figure_points.setdefault(df[CONSTELLATION][i], []).append(
            np.hstack([theta[i] + along * (t_end - theta[i]), colat[i] + along * (colat[j] - colat[i])])
        )

# Ecliptic: the great circle tilted by the obliquity, traced in RA/Dec and projected
ecl_lon = np.linspace(0, 2 * np.pi, 720)
ecl_dec = np.degrees(np.arcsin(np.sin(np.radians(OBLIQUITY)) * np.sin(ecl_lon)))
ecl_ra = np.arctan2(np.cos(np.radians(OBLIQUITY)) * np.sin(ecl_lon), np.cos(ecl_lon)) % (2 * np.pi)
ecl_r = 90.0 - ecl_dec
ecl_ra[:-1][np.abs(np.diff(ecl_ra)) > np.pi] = np.nan  # break the curve at the right ascension seam
ax.plot(ecl_ra, ecl_r, color=AMBER, linewidth=0.9, alpha=0.7, linestyle=(0, (7, 4)), zorder=2)

# Stars: halos on the brightest, then every star sized and coloured by magnitude
bright = mag < NAMED_MAG
ax.scatter(
    theta[bright], colat[bright], s=sizes[bright] * 2.4, c=star_colors[bright], alpha=0.12, edgecolors="none", zorder=2
)
ax.scatter(theta, colat, s=sizes, c=star_colors, edgecolors=PAGE_BG, linewidths=0.3, zorder=3)

# Grid and tick labels
ax.grid(True, color=INK, linewidth=0.5, alpha=0.16, linestyle=(0, (4, 6)))
ax.set_axisbelow(True)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_alpha(0.5)
ax.spines["polar"].set_linewidth(1.0)
ax.set_xticks(np.arange(0, 24, RA_TICK_HOURS) * np.pi / 12.0)
ax.set_xticklabels([f"{h}h" for h in range(0, 24, RA_TICK_HOURS)])
ax.set_rticks([90.0 - d for d in DEC_TICKS])
ax.set_yticklabels(["0°" if d == 0 else f"{d:+d}°".replace("-", "−") for d in DEC_TICKS])
ax.set_rlabel_position(DEC_LABEL_RA * 15.0)
ax.tick_params(axis="x", colors=INK_SOFT, labelsize=8, pad=3)
ax.tick_params(axis="y", colors=INK_MUTED, labelsize=8)
for tick_label in ax.get_yticklabels():
    tick_label.set_path_effects([pe.withStroke(linewidth=2, foreground=PAGE_BG, alpha=0.7)])

# Labels: placed in inches from measured text boxes so no name touches another name, a star or a tick label
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
star_in = ax.transData.transform(np.column_stack([theta, colat])) / fig.dpi
centre = ax.transData.transform((0.0, 0.0)) / fig.dpi
disc_radius = np.hypot(*(ax.transData.transform((0.0, R_MAX)) / fig.dpi - centre))
star_half = np.sqrt(sizes) / 144.0 + 0.012  # marker radius in inches, plus a little air


def text_half(text):
    box = text.get_window_extent(renderer)
    return np.array([box.width, box.height]) / fig.dpi / 2.0 + 0.012


def place(text, pos):
    text.set_position(pos)
    text.set_transform(fig.dpi_scale_trans)


tick_boxes = [tick_label.get_window_extent(renderer) for tick_label in ax.get_yticklabels()]
fixed_c = [star_in[np.isfinite(star_in).all(axis=1)]]
fixed_h = [np.repeat(star_half[np.isfinite(star_in).all(axis=1), None], 2, axis=1)]
fixed_c.append(np.array([[(b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2] for b in tick_boxes]) / fig.dpi)
fixed_h.append(np.array([[b.width, b.height] for b in tick_boxes]) / fig.dpi / 2.0 + 0.01)
# the ecliptic curve is an obstacle too: names keep clear of it
ecl_in = ax.transData.transform(np.column_stack([ecl_ra, ecl_r])[::4]) / fig.dpi
ecl_in = ecl_in[np.isfinite(ecl_in).all(axis=1)]
fixed_c.append(ecl_in)
fixed_h.append(np.full(ecl_in.shape, 0.045))

# Names of the brightest stars: the first of eight spots around the star that is free
name_style = {"fontsize": 8, "color": INK, "zorder": 5}
name_halo = [pe.withStroke(linewidth=2, foreground=PAGE_BG, alpha=0.8)]
for i in np.flatnonzero(bright & np.isfinite(star_in).all(axis=1))[
    np.argsort(mag[bright & np.isfinite(star_in).all(axis=1)])
]:
    text = ax.text(0, 0, df[STAR_ID][i], ha="center", va="center", path_effects=name_halo, **name_style)
    half = text_half(text)
    best = None
    for dx, dy in [(1, 0), (1, 1), (1, -1), (0, 1), (0, -1), (-1, 0), (-1, 1), (-1, -1)]:
        gap = star_half[i] + 0.01
        pos = star_in[i] + np.array([dx * (half[0] + gap), dy * (half[1] + gap)])
        pen = half + np.vstack(fixed_h) - np.abs(pos - np.vstack(fixed_c))
        hits = int(((pen > 0).all(axis=1)).sum()) - 1  # the star's own box never overlaps; the margin does not count
        outside = np.hypot(*(np.abs(pos - centre) + half)) > disc_radius - 0.03
        score = hits + 10 * outside
        if best is None or score < best[0]:
            best = (score, pos)
        if score <= 0:
            break
    place(text, best[1])
    fixed_c.append(best[1][None, :])
    fixed_h.append(half[None, :])

# Constellation names: seeded at the centroid of each figure, then moved to the free spot nearest to its own figure
# that is clear of every star, line and name and lies nearer to its own figure than to any other
groups = {abbr: members for abbr, members in df.groupby(CONSTELLATION, sort=False).indices.items() if abbr}


def figure_inches(abbr, members):
    """The figure's stars and points along its lines, in inches."""
    pts = [np.column_stack([theta[members], colat[members]])] + [p.reshape(-1, 2) for p in figure_points.get(abbr, [])]
    return ax.transData.transform(np.vstack(pts)) / fig.dpi


own_pts = {abbr: figure_inches(abbr, members) for abbr, members in groups.items()}
line_pts = np.vstack([ax.transData.transform(p.reshape(-1, 2)) / fig.dpi for ps in figure_points.values() for p in ps])
fixed_c.append(line_pts)  # stick figures are obstacles too: a name never sits on a line
fixed_h.append(np.full(line_pts.shape, 0.008))
seeds, labels, keys = [], [], []
for abbr, members in groups.items():
    ct = np.arctan2(np.mean(np.sin(theta[members])), np.mean(np.cos(theta[members])))
    seeds.append(ax.transData.transform((ct, np.mean(colat[members]))) / fig.dpi)
    keys.append(abbr)
    text = ax.text(
        0,
        0,
        CONSTELLATION_NAMES.get(abbr, abbr),
        ha="center",
        va="center",
        fontsize=8,
        fontstyle="italic",
        color=INK_SOFT,
        zorder=4,
        path_effects=[pe.withStroke(linewidth=2.5, foreground=PAGE_BG, alpha=0.7)],
    )
    labels.append(text)
seeds = np.array(seeds)
halves = np.array([text_half(t) for t in labels])
obs_c, obs_h = np.vstack(fixed_c), np.vstack(fixed_h)
search = np.arange(-1.2, 1.2001, 0.04)
shifts = np.array([(dx, dy) for dx in search for dy in search])
shifts = shifts[np.argsort(np.hypot(shifts[:, 0], shifts[:, 1]))]  # nearest candidates first


def gap_to(spots, half, points):
    """Distance from each name box (centred on a spot) to the nearest point, over the points within reach."""
    reach = np.abs(spots.max(axis=0) - spots.min(axis=0)) / 2 + half + 0.3
    near = points[(np.abs(points - spots.mean(axis=0)) < reach).all(axis=1)]
    if len(near) == 0:
        return np.full(len(spots), np.inf)
    out = np.empty(len(spots))
    for start in range(0, len(spots), 400):
        gap = np.maximum(np.abs(spots[start : start + 400, None, :] - near[None, :, :]) - half, 0.0)
        out[start : start + 400] = np.hypot(gap[..., 0], gap[..., 1]).min(axis=1)
    return out


spots_of, penalty = {}, {}
for i, abbr in enumerate(keys):
    spots = seeds[i] + shifts
    outside = np.hypot(*(np.abs(spots - centre) + halves[i]).T) > disc_radius - 0.04
    own_d = gap_to(spots, halves[i], own_pts[abbr])
    other = np.vstack([pts for k, pts in own_pts.items() if k != abbr])
    other_d = gap_to(spots, halves[i], other)
    nearer_other = other_d < own_d + 0.005  # the name must stand clearly nearer to its own figure
    spots_of[i], penalty[i] = spots, 1000 * outside + 500 * nearer_other + own_d


def blocked(i, centre_xy, half_xy):
    """Candidate spots of name i that overlap a box."""
    return (halves[i] + half_xy - np.abs(spots_of[i] - centre_xy) > 0).all(axis=1)


hits = {
    i: (halves[i] + obs_h[None, :, :] - np.abs(spots_of[i][:, None, :] - obs_c[None, :, :]) > 0).all(axis=2).sum(axis=1)
    for i in spots_of
}
pending = list(range(len(keys)))
while pending:  # the name with the fewest good spots left chooses first
    costs = {i: 1000 * hits[i] + penalty[i] for i in pending}
    i = min(pending, key=lambda k: ((costs[k] < 500).sum(), -halves[k, 0]))
    best = np.argmin(costs[i])
    pending.remove(i)
    for k in pending:
        hits[k] = hits[k] + blocked(k, spots_of[i][best], halves[i])
    place(labels[i], spots_of[i][best])

# Legends sit in the bottom corners, outside the circular chart
feature_legend = ax.legend(
    handles=[
        Line2D([0], [0], color=AMBER, lw=1.2, linestyle=(0, (5, 3)), label="Ecliptic"),
        Patch(facecolor=INK_MUTED, alpha=0.35, edgecolor="none", label="Milky Way"),
    ],
    loc="lower left",
    bbox_to_anchor=(0.02, 0.05),
    bbox_transform=fig.transFigure,
    fontsize=8,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    framealpha=0.9,
    handlelength=1.8,
)
plt.setp(feature_legend.get_texts(), color=INK_SOFT)
ax.add_artist(feature_legend)
size_legend = ax.legend(
    handles=[
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=star_color((MAG_FAINT - m) / (MAG_FAINT - MAG_BRIGHT)),
            markeredgecolor=PAGE_BG,
            markeredgewidth=0.3,
            markersize=np.sqrt(star_size(m)),
            label=f"{m:g}",
        )
        for m in LEGEND_MAGS
    ],
    loc="lower right",
    bbox_to_anchor=(0.98, 0.05),
    bbox_transform=fig.transFigure,
    ncol=len(LEGEND_MAGS),
    title=f"{MAGNITUDE} (brighter = larger)",
    fontsize=8,
    title_fontsize=8,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    framealpha=0.9,
    columnspacing=1.2,
    handletextpad=0.4,
)
plt.setp(size_legend.get_texts(), color=INK_SOFT)
size_legend.get_title().set_color(INK)

# Title and footer
fig.text(
    0.5,
    0.972,
    "star-chart-constellation · python · matplotlib · anyplot.ai",
    ha="center",
    va="center",
    fontsize=12,
    fontweight="medium",
    color=INK,
)
fig.text(
    0.5, 0.014, f"{RA} around the rim · {DEC} on the circles", ha="center", va="center", fontsize=8, color=INK_SOFT
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
