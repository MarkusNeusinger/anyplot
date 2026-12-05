"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: bokeh 3.9.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, LabelSet, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome").
# A star chart is intrinsically a night-sky view, so the two themes are read as:
#   dark  -> literal night sky: pale stars on near-black #1A1A17
#   light -> antique engraved star atlas: ink stars on warm cream #FAF8F1
# Star MAGNITUDE is encoded by point SIZE (the real data dimension); the star tone
# only flips with the theme so the chart stays legible on both surfaces.
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the stick figures take position 3 (blue); star tones are the spec's night-sky exception
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Sky-specific theme tones (structural chrome, not categorical data)
STAR_BRIGHT = "#1A1A17" if THEME == "light" else "#FFFDE7"
STAR_MID = "#3D4D6B" if THEME == "light" else "#DDE3F0"
STAR_DIM = "#8089A0" if THEME == "light" else "#9FB0C4"
LINE_COLOR = IMPRINT_PALETTE[2]
GRID_COLOR = "#C2C8D6" if THEME == "light" else "#3D4A66"
GRID_LABEL = "#5F6980" if THEME == "light" else "#8A98BC"
CNAME_COLOR = "#4A5468" if THEME == "light" else "#A9B4CC"  # constellation names
SNAME_COLOR = "#2A2A26" if THEME == "light" else "#E2E7F0"  # bright star names

# Constants
DEC_LIMIT = -30  # declination of the circular sky boundary (degrees)
DEC_STEP = 30  # spacing of the declination parallels (degrees)
RA_STEP = 3  # spacing of the right-ascension meridians (hours)
BRIGHT_STAR_MAG = 1.0  # stars brighter than this carry their own name
SIZE_MIN, SIZE_MAX = 4, 40  # marker diameter range in px, faintest to brightest star
LABEL_PT = 30  # grid, star and constellation labels

# Columns: set these to your table's column names
STAR_ID = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAGNITUDE = "Magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Links"  # role: links

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
# Bright-star catalogue (real positions, J2000): name, RA in hours, Dec in degrees, magnitude,
# constellation, and the stars its stick-figure lines run to (each line listed at one of its two stars)
catalogue = [
    # Orion
    ("Betelgeuse", 5.919, 7.407, 0.42, "Orion", "Bellatrix;Alnitak;Meissa"),
    ("Rigel", 5.242, -8.202, 0.13, "Orion", "Saiph;Mintaka"),
    ("Bellatrix", 5.419, 6.350, 1.64, "Orion", "Mintaka;Meissa"),
    ("Mintaka", 5.533, -0.299, 2.23, "Orion", "Alnilam"),
    ("Alnilam", 5.604, -1.202, 1.69, "Orion", "Alnitak"),
    ("Alnitak", 5.679, -1.943, 1.77, "Orion", "Saiph"),
    ("Saiph", 5.796, -9.670, 2.09, "Orion", ""),
    ("Meissa", 5.585, 9.934, 3.39, "Orion", ""),
    ("Pi3 Ori", 4.831, 6.961, 3.19, "Orion", ""),
    ("Eta Ori", 5.408, -2.397, 3.36, "Orion", ""),
    ("Tau Ori", 5.579, -6.844, 3.60, "Orion", ""),
    ("Hatysa", 5.590, -5.910, 2.77, "Orion", ""),
    # Ursa Major
    ("Dubhe", 11.062, 61.751, 1.79, "Ursa Major", "Merak"),
    ("Merak", 11.031, 56.382, 2.37, "Ursa Major", "Phecda"),
    ("Phecda", 11.897, 53.695, 2.44, "Ursa Major", "Megrez"),
    ("Megrez", 12.257, 57.033, 3.31, "Ursa Major", "Dubhe;Alioth"),
    ("Alioth", 12.900, 55.960, 1.77, "Ursa Major", "Mizar"),
    ("Mizar", 13.399, 54.925, 2.27, "Ursa Major", "Alkaid"),
    ("Alkaid", 13.792, 49.313, 1.86, "Ursa Major", ""),
    ("Muscida", 8.504, 60.718, 3.36, "Ursa Major", ""),
    ("Talitha", 8.987, 48.042, 3.14, "Ursa Major", ""),
    ("Tania Borealis", 10.372, 42.914, 3.45, "Ursa Major", ""),
    ("Tania Australis", 10.373, 41.499, 3.05, "Ursa Major", ""),
    ("Alula Borealis", 11.309, 33.094, 3.49, "Ursa Major", ""),
    # Cassiopeia
    ("Schedar", 0.675, 56.537, 2.23, "Cassiopeia", "Caph;Gamma Cas"),
    ("Caph", 0.153, 59.150, 2.27, "Cassiopeia", ""),
    ("Gamma Cas", 0.945, 60.717, 2.47, "Cassiopeia", "Ruchbah"),
    ("Ruchbah", 1.430, 60.235, 2.68, "Cassiopeia", "Segin"),
    ("Segin", 1.907, 63.670, 3.37, "Cassiopeia", ""),
    ("Eta Cas", 0.818, 57.815, 3.44, "Cassiopeia", ""),
    # Leo
    ("Regulus", 10.139, 11.967, 1.35, "Leo", "Chertan;Algieba"),
    ("Denebola", 11.818, 14.572, 2.13, "Leo", "Chertan;Zosma"),
    ("Algieba", 10.333, 19.842, 2.28, "Leo", "Zosma;Adhafera"),
    ("Zosma", 11.235, 20.524, 2.56, "Leo", ""),
    ("Chertan", 11.237, 15.430, 3.33, "Leo", ""),
    ("Adhafera", 10.278, 23.417, 3.43, "Leo", "Rasalas"),
    ("Rasalas", 9.879, 26.007, 3.88, "Leo", "Epsilon Leo"),
    ("Epsilon Leo", 9.764, 23.774, 2.98, "Leo", "Algieba"),
    # Cygnus
    ("Deneb", 20.690, 45.280, 1.25, "Cygnus", "Sadr"),
    ("Sadr", 20.370, 40.257, 2.20, "Cygnus", "Albireo;Delta Cyg;Gienah Cyg"),
    ("Gienah Cyg", 20.770, 33.970, 2.46, "Cygnus", ""),
    ("Delta Cyg", 19.750, 45.131, 2.87, "Cygnus", ""),
    ("Albireo", 19.512, 27.960, 3.08, "Cygnus", ""),
    ("Zeta Cyg", 21.215, 30.227, 3.20, "Cygnus", ""),
    ("Iota Cyg", 19.495, 51.730, 3.79, "Cygnus", ""),
    ("Kappa Cyg", 19.285, 53.368, 3.77, "Cygnus", ""),
    ("Eta Cyg", 19.938, 35.083, 3.89, "Cygnus", ""),
    # Scorpius
    ("Antares", 16.490, -26.432, 0.96, "Scorpius", "Sigma Sco"),
    ("Dschubba", 16.005, -22.622, 2.32, "Scorpius", "Graffias;Pi Sco;Sigma Sco"),
    ("Graffias", 16.090, -19.805, 2.62, "Scorpius", ""),
    ("Pi Sco", 15.981, -26.114, 2.89, "Scorpius", ""),
    ("Sigma Sco", 16.353, -25.593, 2.89, "Scorpius", ""),
    # Gemini
    ("Pollux", 7.755, 28.026, 1.14, "Gemini", "Castor;Wasat"),
    ("Castor", 7.577, 31.889, 1.58, "Gemini", "Mebsuta"),
    ("Alhena", 6.629, 16.399, 1.93, "Gemini", "Wasat"),
    ("Tejat", 6.383, 22.514, 2.88, "Gemini", "Mebsuta;Propus"),
    ("Mebsuta", 6.732, 25.131, 2.98, "Gemini", ""),
    ("Wasat", 7.335, 21.982, 3.53, "Gemini", ""),
    ("Propus", 6.248, 22.507, 3.31, "Gemini", ""),
    ("Mekbuda", 7.069, 20.570, 3.79, "Gemini", ""),
    ("Xi Gem", 6.755, 12.896, 3.35, "Gemini", ""),
    ("Kappa Gem", 7.741, 24.398, 3.57, "Gemini", ""),
    ("Lambda Gem", 7.301, 16.540, 3.58, "Gemini", ""),
    # Lyra
    ("Vega", 18.616, 38.784, 0.03, "Lyra", "Zeta Lyr"),
    ("Zeta Lyr", 18.746, 37.605, 4.36, "Lyra", "Delta Lyr;Sheliak"),
    ("Delta Lyr", 18.908, 36.899, 4.22, "Lyra", "Sulafat"),
    ("Sheliak", 18.835, 33.363, 3.45, "Lyra", "Sulafat"),
    ("Sulafat", 18.982, 32.690, 3.24, "Lyra", ""),
    ("Epsilon Lyr", 18.739, 39.670, 4.00, "Lyra", ""),
    # Aquila
    ("Altair", 19.846, 8.868, 0.77, "Aquila", "Tarazed;Alshain;Delta Aql"),
    ("Tarazed", 19.771, 10.613, 2.72, "Aquila", "Zeta Aql"),
    ("Alshain", 19.922, 6.407, 3.71, "Aquila", ""),
    ("Delta Aql", 19.425, 3.115, 3.36, "Aquila", ""),
    ("Zeta Aql", 19.090, 13.863, 2.99, "Aquila", ""),
    ("Theta Aql", 20.188, -0.822, 3.23, "Aquila", ""),
    # Taurus
    ("Aldebaran", 4.599, 16.509, 0.85, "Taurus", "Tianguan;Ain;Alcyone"),
    ("Elnath", 5.438, 28.608, 1.65, "Taurus", "Ain"),
    ("Alcyone", 3.792, 24.105, 2.87, "Taurus", ""),
    ("Tianguan", 5.627, 21.143, 3.00, "Taurus", ""),
    ("Ain", 4.477, 19.180, 3.53, "Taurus", ""),
    ("Gamma Tau", 4.330, 15.628, 3.65, "Taurus", ""),
    ("Theta2 Tau", 4.478, 15.871, 3.40, "Taurus", ""),
    ("Lambda Tau", 4.011, 12.490, 3.47, "Taurus", ""),
    # Canis Major
    ("Sirius", 6.752, -16.716, -1.46, "Canis Major", "Mirzam;Wezen"),
    ("Mirzam", 6.378, -17.956, 1.98, "Canis Major", ""),
    ("Wezen", 7.140, -26.393, 1.84, "Canis Major", "Adhara;Aludra"),
    ("Adhara", 6.977, -28.972, 1.50, "Canis Major", ""),
    ("Aludra", 7.403, -29.303, 2.45, "Canis Major", ""),
    # Perseus
    ("Mirfak", 3.405, 49.861, 1.80, "Perseus", "Gamma Per;Delta Per;Algol"),
    ("Algol", 3.136, 40.956, 2.12, "Perseus", ""),
    ("Gamma Per", 3.080, 53.506, 2.93, "Perseus", ""),
    ("Delta Per", 3.715, 47.788, 3.01, "Perseus", "Epsilon Per"),
    ("Epsilon Per", 3.964, 40.010, 2.89, "Perseus", "Zeta Per"),
    ("Zeta Per", 3.902, 31.884, 2.85, "Perseus", ""),
    ("Eta Per", 2.846, 55.896, 3.76, "Perseus", ""),
    # Auriga
    ("Capella", 5.278, 45.998, 0.08, "Auriga", "Menkalinan;Hassaleh"),
    ("Menkalinan", 5.992, 44.948, 1.90, "Auriga", "Theta Aur"),
    ("Theta Aur", 5.995, 37.213, 2.62, "Auriga", "Hassaleh"),
    ("Hassaleh", 4.950, 33.166, 2.69, "Auriga", ""),
    ("Almaaz", 5.033, 43.823, 3.00, "Auriga", ""),
    ("Hoedus", 5.109, 41.234, 3.17, "Auriga", ""),
    # Bootes
    ("Arcturus", 14.261, 19.182, -0.05, "Boötes", "Izar;Muphrid"),
    ("Izar", 14.750, 27.074, 2.37, "Boötes", "Rho Boo"),
    ("Muphrid", 13.911, 18.398, 2.68, "Boötes", ""),
    ("Rho Boo", 14.531, 30.371, 3.58, "Boötes", "Seginus"),
    ("Seginus", 14.535, 38.308, 3.03, "Boötes", "Nekkar"),
    ("Nekkar", 15.032, 40.391, 3.49, "Boötes", ""),
    ("Delta Boo", 15.258, 33.315, 3.47, "Boötes", ""),
    ("Zeta Boo", 14.686, 13.728, 3.78, "Boötes", ""),
    # Corona Borealis
    ("Alphecca", 15.578, 26.715, 2.23, "Corona Borealis", "Nusakan;Gamma CrB"),
    ("Nusakan", 15.464, 29.106, 3.68, "Corona Borealis", ""),
    ("Gamma CrB", 15.712, 26.296, 3.84, "Corona Borealis", "Delta CrB"),
    ("Delta CrB", 15.826, 26.068, 4.63, "Corona Borealis", "Epsilon CrB"),
    ("Epsilon CrB", 15.960, 26.878, 4.15, "Corona Borealis", ""),
    # Andromeda
    ("Alpheratz", 0.139, 29.091, 2.06, "Andromeda", "Delta And;Algenib;Scheat"),
    ("Delta And", 0.655, 30.861, 3.27, "Andromeda", "Mirach"),
    ("Mirach", 1.162, 35.621, 2.05, "Andromeda", "Almach"),
    ("Almach", 2.065, 42.330, 2.17, "Andromeda", ""),
    ("Mu And", 0.946, 38.499, 3.87, "Andromeda", ""),
    ("Nu And", 0.830, 41.079, 4.53, "Andromeda", ""),
    # Pegasus
    ("Markab", 23.079, 15.205, 2.49, "Pegasus", "Scheat;Algenib;Homam"),
    ("Scheat", 23.063, 28.083, 2.42, "Pegasus", "Matar"),
    ("Algenib", 0.220, 15.184, 2.84, "Pegasus", ""),
    ("Enif", 21.736, 9.875, 2.39, "Pegasus", "Homam"),
    ("Homam", 22.691, 10.831, 3.40, "Pegasus", ""),
    ("Matar", 22.717, 30.221, 2.94, "Pegasus", ""),
    ("Mu Peg", 22.833, 24.601, 3.48, "Pegasus", ""),
    ("Theta Peg", 22.170, 6.198, 3.53, "Pegasus", ""),
    # Draco
    ("Eltanin", 17.943, 51.489, 2.23, "Draco", "Rastaban;Grumium"),
    ("Rastaban", 17.507, 52.301, 2.79, "Draco", "Grumium"),
    ("Thuban", 14.073, 64.376, 3.65, "Draco", "Edasich"),
    ("Edasich", 15.415, 59.003, 3.29, "Draco", "Aldhibah"),
    ("Aldhibah", 17.146, 65.715, 3.17, "Draco", "Rastaban;Altais"),
    ("Altais", 19.209, 67.662, 3.07, "Draco", ""),
    ("Grumium", 17.892, 56.873, 3.75, "Draco", ""),
    ("Eta Dra", 16.399, 61.514, 2.74, "Draco", ""),
    ("Chi Dra", 18.351, 72.733, 3.57, "Draco", ""),
    ("Theta Dra", 16.032, 58.565, 4.01, "Draco", ""),
    ("Kappa Dra", 12.558, 69.788, 3.87, "Draco", ""),
    # Hercules
    ("Rasalgethi", 17.244, 14.390, 3.48, "Hercules", ""),
    ("Kornephoros", 16.504, 21.490, 2.77, "Hercules", "Zeta Her"),
    ("Zeta Her", 16.688, 31.603, 2.81, "Hercules", "Eta Her;Epsilon Her"),
    ("Eta Her", 16.715, 38.922, 3.53, "Hercules", "Pi Her"),
    ("Pi Her", 17.251, 36.809, 3.16, "Hercules", "Epsilon Her;Sarin"),
    ("Epsilon Her", 17.005, 30.926, 3.92, "Hercules", ""),
    ("Sarin", 17.251, 24.839, 3.14, "Hercules", "Rasalgethi"),
    ("Mu Her", 17.774, 27.721, 3.42, "Hercules", ""),
    # Ursa Minor
    ("Polaris", 2.530, 89.264, 1.98, "Ursa Minor", "Yildun"),
    ("Yildun", 17.537, 86.586, 4.36, "Ursa Minor", "Epsilon UMi"),
    ("Epsilon UMi", 16.766, 82.037, 4.21, "Ursa Minor", "Zeta UMi"),
    ("Zeta UMi", 15.734, 77.795, 4.32, "Ursa Minor", "Pherkad;Eta UMi"),
    ("Eta UMi", 16.292, 75.755, 4.95, "Ursa Minor", "Kochab"),
    ("Kochab", 14.845, 74.156, 2.08, "Ursa Minor", "Pherkad"),
    ("Pherkad", 15.345, 71.834, 3.05, "Ursa Minor", ""),
    # Cepheus
    ("Alderamin", 21.310, 62.586, 2.45, "Cepheus", "Alfirk;Zeta Cep"),
    ("Alfirk", 21.478, 70.561, 3.23, "Cepheus", "Errai"),
    ("Errai", 23.655, 77.633, 3.21, "Cepheus", "Iota Cep"),
    ("Iota Cep", 22.828, 66.200, 3.52, "Cepheus", "Alderamin"),
    ("Zeta Cep", 22.181, 58.201, 3.35, "Cepheus", "Iota Cep"),
    ("Delta Cep", 22.486, 58.415, 3.75, "Cepheus", ""),
    ("Eta Cep", 20.754, 61.839, 3.43, "Cepheus", ""),
    # Virgo
    ("Spica", 13.420, -11.161, 0.97, "Virgo", "Heze"),
    ("Porrima", 12.694, -1.449, 2.74, "Virgo", "Vindemiatrix;Heze;Zavijava"),
    ("Vindemiatrix", 13.036, 10.959, 2.83, "Virgo", ""),
    ("Zavijava", 11.845, 1.765, 3.59, "Virgo", ""),
    ("Heze", 13.578, -0.596, 3.38, "Virgo", ""),
    # Canis Minor
    ("Procyon", 7.655, 5.225, 0.34, "Canis Minor", "Gomeisa"),
    ("Gomeisa", 7.452, 8.289, 2.89, "Canis Minor", ""),
    # Libra
    ("Zubenelgenubi", 14.848, -16.042, 2.75, "Libra", "Zubeneschamali;Brachium;Zubenelhakrabi"),
    ("Zubeneschamali", 15.283, -9.383, 2.61, "Libra", "Zubenelhakrabi"),
    ("Brachium", 15.068, -25.282, 3.29, "Libra", ""),
    ("Zubenelhakrabi", 15.592, -14.789, 3.91, "Libra", ""),
    # Ophiuchus
    ("Rasalhague", 17.582, 12.560, 2.08, "Ophiuchus", "Cebalrai;Marfik"),
    ("Cebalrai", 17.724, 4.567, 2.77, "Ophiuchus", "Sabik"),
    ("Sabik", 17.173, -15.725, 2.43, "Ophiuchus", "Han"),
    ("Han", 16.619, -10.567, 2.54, "Ophiuchus", "Yed Posterior"),
    ("Yed Posterior", 16.305, -4.693, 3.24, "Ophiuchus", "Yed Prior"),
    ("Yed Prior", 16.239, -3.694, 2.73, "Ophiuchus", "Marfik"),
    ("Marfik", 16.512, 1.984, 3.82, "Ophiuchus", ""),
    # Cetus
    ("Diphda", 0.726, -17.987, 2.04, "Cetus", "Baten Kaitos"),
    ("Baten Kaitos", 1.858, -10.335, 3.74, "Cetus", "Kaffaljidhma"),
    ("Kaffaljidhma", 2.721, 3.236, 3.47, "Cetus", "Menkar"),
    ("Menkar", 3.038, 4.090, 2.53, "Cetus", ""),
    # Aries
    ("Hamal", 2.120, 23.462, 2.00, "Aries", "Sheratan"),
    ("Sheratan", 1.911, 20.808, 2.64, "Aries", "Mesarthim"),
    ("Mesarthim", 1.892, 19.294, 3.88, "Aries", ""),
    # Corvus
    ("Gienah Crv", 12.263, -17.542, 2.59, "Corvus", "Algorab;Minkar"),
    ("Algorab", 12.498, -16.516, 2.94, "Corvus", "Kraz"),
    ("Kraz", 12.573, -23.397, 2.65, "Corvus", "Minkar"),
    ("Minkar", 12.169, -22.620, 3.02, "Corvus", ""),
    ("Alchiba", 12.140, -24.729, 4.02, "Corvus", ""),
    # Cancer
    ("Al Tarf", 8.275, 9.185, 3.52, "Cancer", "Asellus Australis"),
    ("Asellus Australis", 8.745, 18.154, 3.94, "Cancer", "Asellus Borealis;Acubens"),
    ("Asellus Borealis", 8.721, 21.469, 4.66, "Cancer", "Iota Cnc"),
    ("Acubens", 8.975, 11.858, 4.25, "Cancer", ""),
    ("Iota Cnc", 8.778, 28.760, 4.02, "Cancer", ""),
]
df = pd.DataFrame(catalogue, columns=[STAR_ID, RA, DEC, MAGNITUDE, CONSTELLATION, LINKS])

# Plot: reads only df and the constants above
CANVAS = 2400  # square canvas: a sky projection has no preferred horizontal axis
BORDER = 110  # equal borders keep the plot area square, so 1 data unit is the same px on both axes


def stereo_radius(dec_deg):
    """Radius of a declination on the north-polar stereographic projection."""
    d = np.deg2rad(dec_deg)
    return np.cos(d) / (1 + np.sin(d))


def star_size(mag):
    """Marker diameter in px: brighter (lower magnitude) is larger."""
    return SIZE_MIN + (SIZE_MAX - SIZE_MIN) * (mag_max - mag) / (mag_max - mag_min)


def star_tone(mag):
    """Three-step star tone by magnitude, brightest tone for the theme first."""
    frac = (mag - mag_min) / (mag_max - mag_min)
    return np.where(frac < 0.3, STAR_BRIGHT, np.where(frac < 0.6, STAR_MID, STAR_DIM))


def label_spot(anchor, w, h, gaps, dots, dot_r, taken, limit):
    """Pick the centre of a w x h px label near anchor that touches the fewest star dots and labels."""
    best, best_hits = anchor, None
    offsets = [(0.0, 0.0)] + [
        (np.cos(np.deg2rad(a)) * (w / 2 + g), np.sin(np.deg2rad(a)) * (h / 2 + g))
        for g in gaps
        for a in (90, 270, 0, 180, 45, 135, 315, 225, 60, 120, 240, 300, 20, 160, 200, 340)
    ]
    for ox, oy in offsets:
        cx, cy = anchor[0] + ox, anchor[1] + oy
        gap_x = np.maximum(np.abs(dots[:, 0] - cx) - w / 2, 0)
        gap_y = np.maximum(np.abs(dots[:, 1] - cy) - h / 2, 0)
        hits = int((gap_x**2 + gap_y**2 < dot_r**2).sum())
        for tx, ty, tw, th in taken:
            hits += 20 * int(abs(cx - tx) < (w + tw) / 2 + 8 and abs(cy - ty) < (h + th) / 2 + 4)
        hits += 5 * int(np.hypot(abs(cx) + w / 2, abs(cy) + h / 2) > limit)
        if best_hits is None or hits < best_hits:
            best, best_hits = (cx, cy), hits
        if hits == 0:
            break
    return best


# Stereographic projection, north celestial pole at the centre. Only the sky down to DEC_LIMIT is drawn.
r_limit = float(stereo_radius(DEC_LIMIT))
view_range = r_limit + 0.17  # room outside the boundary circle for the RA labels
px_per_unit = (CANVAS - 2 * BORDER) / (2 * view_range)
label_px = LABEL_PT * 4 / 3

stars = df[df[DEC] >= DEC_LIMIT].reset_index(drop=True)
ra_rad = np.deg2rad(stars[RA].to_numpy() * 15)
r = stereo_radius(stars[DEC].to_numpy())
stars["x"] = -r * np.cos(ra_rad)  # RA increases right to left, as the sky is seen from the ground
stars["y"] = r * np.sin(ra_rad)

mag_min, mag_max = stars[MAGNITUDE].min(), stars[MAGNITUDE].max()
stars["size"] = star_size(stars[MAGNITUDE].to_numpy())
stars["tone"] = star_tone(stars[MAGNITUDE].to_numpy())

dots = np.column_stack([stars["x"], stars["y"]]) * px_per_unit
dot_r = stars["size"].to_numpy() / 2 + 6
limit_px = r_limit * px_per_unit - 4
taken = []  # (cx, cy, w, h) of every label placed so far, in px


def text_width(text):
    return 0.58 * label_px * len(text)


p = figure(
    width=CANVAS,
    height=CANVAS,
    title="star-chart-constellation · python · bokeh · anyplot.ai",
    tools="pan,wheel_zoom,box_zoom,reset",
    toolbar_location=None,  # bokeh's default toolbar shrinks the saved PNG below height=
    match_aspect=True,
    min_border=BORDER,
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.x_range = Range1d(-view_range, view_range)
p.y_range = Range1d(-view_range, view_range)

# RA/Dec grid in the same projection as the stars; the outermost parallel is the sky boundary
parallels = np.arange(DEC_LIMIT, 90, DEC_STEP)
theta = np.linspace(0, 2 * np.pi, 361)
for dec_grid in parallels[1:]:
    rg = stereo_radius(dec_grid)
    p.line(
        rg * np.cos(theta), rg * np.sin(theta), line_color=GRID_COLOR, line_alpha=0.8, line_width=2, line_dash="dotted"
    )
p.line(r_limit * np.cos(theta), r_limit * np.sin(theta), line_color=INK_SOFT, line_alpha=0.7, line_width=3.5)
meridians = np.arange(0, 24, RA_STEP)
dec_span = np.linspace(DEC_LIMIT, 89.9, 120)
for hour in meridians:
    a = np.deg2rad(hour * 15)
    p.line(
        -stereo_radius(dec_span) * np.cos(a),
        stereo_radius(dec_span) * np.sin(a),
        line_color=GRID_COLOR,
        line_alpha=0.8,
        line_width=2,
        line_dash="dotted",
    )

# RA labels just outside the boundary circle
ra_a = np.deg2rad(meridians * 15)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource(
            {
                "x": -(r_limit + 0.085) * np.cos(ra_a),
                "y": (r_limit + 0.085) * np.sin(ra_a),
                "text": [f"{h}h" for h in meridians],
            }
        ),
        text_font_size=f"{LABEL_PT}pt",
        text_color=GRID_LABEL,
        text_align="center",
        text_baseline="middle",
    )
)

# Dec labels: each sits on the half-way ray between two meridians where it clears the stars best
dec_x, dec_y, dec_text = [], [], []
for dec_grid in parallels:
    text = f"{dec_grid:+d}°" if dec_grid else "0°"
    w, h = text_width(text) + 10, label_px + 6
    rays = np.deg2rad((meridians + RA_STEP / 2) * 15)
    centres = np.column_stack([-np.cos(rays), np.sin(rays)]) * stereo_radius(dec_grid) * px_per_unit
    clearance = []
    for cx, cy in centres:
        gap_x = np.maximum(np.abs(dots[:, 0] - cx) - w / 2, 0)
        gap_y = np.maximum(np.abs(dots[:, 1] - cy) - h / 2, 0)
        clearance.append((np.hypot(gap_x, gap_y) - dot_r).min())
    cx, cy = centres[int(np.argmax(clearance))]
    taken.append((cx, cy, w, h))
    dec_x.append(cx / px_per_unit)
    dec_y.append(cy / px_per_unit)
    dec_text.append(text)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource({"x": dec_x, "y": dec_y, "text": dec_text}),
        text_font_size=f"{LABEL_PT}pt",
        text_color=GRID_LABEL,
        text_align="center",
        text_baseline="middle",
        background_fill_color=PAGE_BG,
        background_fill_alpha=0.9,
    )
)

# Constellation stick figures: every link names a star of the table; a link to a star beyond the boundary is skipped
position = {sid: (x, y) for sid, x, y in zip(stars[STAR_ID], stars["x"], stars["y"], strict=True)}
seg_x, seg_y = [], []
for sid, links in zip(stars[STAR_ID], stars[LINKS].fillna(""), strict=True):
    for other in str(links).split(";"):
        if other in position:
            seg_x.append([position[sid][0], position[other][0]])
            seg_y.append([position[sid][1], position[other][1]])
p.multi_line(seg_x, seg_y, line_color=LINE_COLOR, line_alpha=0.65, line_width=3)

# Obstacles for the labels: the star dots plus points sampled along every stick-figure line
steps = np.linspace(0, 1, 25)
line_pts = np.array(
    [
        (sx[0] + (sx[1] - sx[0]) * t, sy[0] + (sy[1] - sy[0]) * t)
        for sx, sy in zip(seg_x, seg_y, strict=True)
        for t in steps
    ]
).reshape(-1, 2)
obstacles = np.vstack([dots, line_pts * px_per_unit])
obstacle_r = np.concatenate([dot_r, np.full(len(line_pts), 5.0)])

# Stars: size by magnitude
source = ColumnDataSource(stars)
star_glyphs = p.scatter(x="x", y="y", size="size", color="tone", alpha=0.95, line_color=None, source=source)
p.add_tools(
    HoverTool(
        renderers=[star_glyphs],
        tooltips=[
            (STAR_ID, f"@{{{STAR_ID}}}"),
            (MAGNITUDE, f"@{{{MAGNITUDE}}}{{0.0}}"),
            (CONSTELLATION, f"@{{{CONSTELLATION}}}"),
        ],
    )
)

# Names of the brightest stars, placed where they clear every dot
named = stars[stars[MAGNITUDE] < BRIGHT_STAR_MAG]
name_x, name_y, name_text = [], [], []
for idx, sid in zip(named.index, named[STAR_ID], strict=True):
    w, h = text_width(sid) + 10, label_px + 6
    cx, cy = label_spot(dots[idx], w, h, [6, 30, 70], obstacles, obstacle_r, taken, limit_px)
    taken.append((cx, cy, w, h))
    name_x.append(cx / px_per_unit)
    name_y.append(cy / px_per_unit)
    name_text.append(sid)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource({"x": name_x, "y": name_y, "text": name_text}),
        text_font_size=f"{LABEL_PT}pt",
        text_color=SNAME_COLOR,
        text_align="center",
        text_baseline="middle",
    )
)

# Constellation names at the centroid of their stars, moved to the nearest spot clear of dots and other labels
centroids = stars.groupby(CONSTELLATION, sort=False)[["x", "y"]].mean() * px_per_unit
counts = stars.groupby(CONSTELLATION, sort=False).size()
con_x, con_y, con_text = [], [], []
for name in counts.sort_values(ascending=False).index:
    w, h = text_width(name) + 10, label_px + 6
    cx, cy = label_spot(
        centroids.loc[name].to_numpy(), w, h, [10, 45, 90, 140, 200, 280], obstacles, obstacle_r, taken, limit_px
    )
    taken.append((cx, cy, w, h))
    con_x.append(cx / px_per_unit)
    con_y.append(cy / px_per_unit)
    con_text.append(name)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource({"x": con_x, "y": con_y, "text": con_text}),
        text_font_size=f"{LABEL_PT}pt",
        text_color=CNAME_COLOR,
        text_font_style="italic",
        text_align="center",
        text_baseline="middle",
    )
)

# Magnitude scale legend in the empty bottom-left corner, outside the sky disc
legend_mags = np.arange(np.ceil(mag_min), np.floor(mag_max) + 1)
legend_x = -view_range + 0.12 + 0.18 * np.arange(len(legend_mags))
legend_y = -view_range + 0.30
p.add_layout(
    Label(
        x=legend_x[0] - 0.05,
        y=legend_y + 0.17,
        text=MAGNITUDE,
        text_font_size="34pt",
        text_color=INK,
        text_font_style="bold",
        text_baseline="middle",
    )
)
p.scatter(
    legend_x, [legend_y] * len(legend_mags), size=star_size(legend_mags), color=star_tone(legend_mags), alpha=0.95
)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource(
            {"x": legend_x, "y": [legend_y - 0.10] * len(legend_mags), "text": [f"{m:g}" for m in legend_mags]}
        ),
        text_font_size=f"{LABEL_PT}pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None
p.outline_line_color = None

# Save — interactive HTML + headless-Chrome screenshot (export_png is unavailable here)
output_file(f"plot-{THEME}.html", title="Star Chart with Constellations")
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={CANVAS},{CANVAS}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(CANVAS, CANVAS)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Pin the viewport exactly and paint the page in the theme colour, so no browser white shows at the canvas edge
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": CANVAS, "height": CANVAS, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
