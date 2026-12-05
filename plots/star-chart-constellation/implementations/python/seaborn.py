"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.cm import ScalarMappable
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ANYPLOT_AMBER = "#DDCC77"  # warning/caution anchor, reused for the Sun's ecliptic path

# Imprint palette, canonical order (the sky chart colours by magnitude, so the ramp below carries the stars)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (stars are points on the page): bright stars sit at the high end,
# which is dark violet on the light page and pale blue on the dark page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
SKY_EDGE_DEC = -50  # declination of the circular sky boundary (degrees)
RA_STEP = 2  # right ascension grid spacing (hours)
DEC_STEP = 15  # declination grid spacing (degrees)
DEC_LABEL_RA = 9  # meridian (hours) that carries the declination tick labels
SIZE_AT_BRIGHTEST = 120  # marker area of the brightest star (points squared)
SIZE_DECAY = 0.2  # decades of marker area lost per magnitude
NGP_RA, NGP_DEC, GAL_L_NCP = 192.85948, 27.12825, 122.93192  # galactic frame (degrees)
MW_HALF_WIDTH = 11  # half-width of the Milky Way band (galactic latitude, degrees)
OBLIQUITY = 23.44  # tilt of the ecliptic (degrees)
CONSTELLATION_NAMES = {
    "Ori": "Orion",
    "UMa": "Ursa Major",
    "UMi": "Ursa Minor",
    "Cas": "Cassiopeia",
    "Cep": "Cepheus",
    "Leo": "Leo",
    "Vir": "Virgo",
    "Cyg": "Cygnus",
    "Gem": "Gemini",
    "Tau": "Taurus",
    "Lyr": "Lyra",
    "Aql": "Aquila",
    "Sco": "Scorpius",
    "Sgr": "Sagittarius",
    "Boo": "Boötes",
    "Her": "Hercules",
    "Dra": "Draco",
    "Per": "Perseus",
    "Aur": "Auriga",
    "CMa": "Canis Major",
    "CMi": "Canis Minor",
    "And": "Andromeda",
    "Peg": "Pegasus",
    "Ari": "Aries",
}


def project(ra_hours, dec_deg):
    """Azimuthal equidistant sky projection about the north celestial pole, seen from inside the sphere:
    radius is the angular distance from the pole, right ascension runs clockwise with 12h at the top."""
    radius = 90 - np.asarray(dec_deg, dtype=float)
    angle = np.radians(90 - (np.asarray(ra_hours, dtype=float) - 12) * 15)
    return radius * np.cos(angle), radius * np.sin(angle)


# Columns: set these to your table's column names
STAR = "Star"  # role: star_id
RA = "Right Ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAG = "Apparent magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Links"  # role: links

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# name: (RA hours, Dec degrees, apparent magnitude, IAU constellation)
catalogue = {
    # Orion
    "Betelgeuse": (5.92, 7.41, 0.42, "Ori"),
    "Rigel": (5.24, -8.20, 0.13, "Ori"),
    "Bellatrix": (5.42, 6.35, 1.64, "Ori"),
    "Mintaka": (5.53, -0.30, 2.23, "Ori"),
    "Alnilam": (5.60, -1.20, 1.69, "Ori"),
    "Alnitak": (5.68, -1.94, 1.77, "Ori"),
    "Saiph": (5.80, -9.67, 2.09, "Ori"),
    # Ursa Major (Big Dipper)
    "Dubhe": (11.06, 61.75, 1.79, "UMa"),
    "Merak": (11.03, 56.38, 2.37, "UMa"),
    "Phecda": (11.90, 53.69, 2.44, "UMa"),
    "Megrez": (12.26, 57.03, 3.31, "UMa"),
    "Alioth": (12.90, 55.96, 1.77, "UMa"),
    "Mizar": (13.40, 54.93, 2.27, "UMa"),
    "Alkaid": (13.79, 49.31, 1.86, "UMa"),
    # Ursa Minor
    "Polaris": (2.53, 89.26, 1.98, "UMi"),
    "Yildun": (17.54, 86.59, 4.35, "UMi"),
    "Epsilon UMi": (16.77, 82.04, 4.21, "UMi"),
    "Zeta UMi": (15.74, 77.79, 4.29, "UMi"),
    "Eta UMi": (16.29, 75.76, 4.95, "UMi"),
    "Pherkad": (15.35, 71.83, 3.00, "UMi"),
    "Kochab": (14.85, 74.16, 2.08, "UMi"),
    # Cassiopeia
    "Schedar": (0.68, 56.54, 2.23, "Cas"),
    "Caph": (0.15, 59.15, 2.27, "Cas"),
    "Gamma Cas": (0.95, 60.72, 2.47, "Cas"),
    "Ruchbah": (1.36, 60.24, 2.68, "Cas"),
    "Segin": (1.91, 63.67, 3.37, "Cas"),
    # Cepheus
    "Alderamin": (21.31, 62.59, 2.45, "Cep"),
    "Alfirk": (21.48, 70.56, 3.23, "Cep"),
    "Errai": (23.66, 77.63, 3.21, "Cep"),
    "Iota Cep": (22.83, 66.20, 3.52, "Cep"),
    "Zeta Cep": (22.18, 58.20, 3.35, "Cep"),
    # Leo
    "Regulus": (10.14, 11.97, 1.35, "Leo"),
    "Denebola": (11.82, 14.57, 2.14, "Leo"),
    "Algieba": (10.33, 19.84, 2.28, "Leo"),
    "Zosma": (11.24, 20.52, 2.56, "Leo"),
    "Chertan": (11.24, 15.43, 3.34, "Leo"),
    "Eta Leo": (10.12, 16.76, 3.52, "Leo"),
    # Virgo
    "Spica": (13.42, -11.16, 0.97, "Vir"),
    "Porrima": (12.69, -1.45, 2.74, "Vir"),
    "Vindemiatrix": (13.04, 10.96, 2.83, "Vir"),
    "Heze": (13.58, -0.60, 3.37, "Vir"),
    "Zavijava": (11.84, 1.76, 3.59, "Vir"),
    # Cygnus
    "Deneb": (20.69, 45.28, 1.25, "Cyg"),
    "Sadr": (20.37, 40.26, 2.23, "Cyg"),
    "Gienah Cyg": (20.77, 33.97, 2.46, "Cyg"),
    "Delta Cyg": (19.75, 45.13, 2.87, "Cyg"),
    "Albireo": (19.51, 27.96, 3.08, "Cyg"),
    # Gemini
    "Pollux": (7.76, 28.03, 1.14, "Gem"),
    "Castor": (7.58, 31.89, 1.58, "Gem"),
    "Alhena": (6.63, 16.40, 1.93, "Gem"),
    "Wasat": (7.07, 21.98, 3.53, "Gem"),
    "Mebsuta": (6.73, 25.13, 2.98, "Gem"),
    "Tejat": (6.38, 22.51, 2.88, "Gem"),
    # Taurus
    "Aldebaran": (4.60, 16.51, 0.85, "Tau"),
    "Elnath": (5.44, 28.61, 1.65, "Tau"),
    "Alcyone": (3.79, 24.11, 2.87, "Tau"),
    "Tianguan": (5.63, 21.14, 3.00, "Tau"),
    "Lambda Tau": (4.01, 12.49, 3.47, "Tau"),
    # Lyra
    "Vega": (18.62, 38.78, 0.03, "Lyr"),
    "Sheliak": (18.83, 33.36, 3.45, "Lyr"),
    "Sulafat": (18.98, 32.69, 3.24, "Lyr"),
    "Delta2 Lyr": (18.91, 36.90, 4.30, "Lyr"),
    # Aquila
    "Altair": (19.85, 8.87, 0.77, "Aql"),
    "Tarazed": (19.77, 10.61, 2.72, "Aql"),
    "Alshain": (19.92, 6.41, 3.71, "Aql"),
    # Scorpius
    "Antares": (16.49, -26.43, 0.96, "Sco"),
    "Shaula": (17.56, -37.10, 1.63, "Sco"),
    "Sargas": (17.62, -43.00, 1.87, "Sco"),
    "Dschubba": (16.01, -22.62, 2.32, "Sco"),
    "Graffias": (16.09, -19.81, 2.62, "Sco"),
    "Epsilon Sco": (16.84, -34.29, 2.29, "Sco"),
    "Mu1 Sco": (16.86, -38.05, 3.04, "Sco"),
    # Sagittarius (the Teapot)
    "Kaus Australis": (18.40, -34.38, 1.85, "Sgr"),
    "Nunki": (18.92, -26.30, 2.05, "Sgr"),
    "Ascella": (19.04, -29.88, 2.60, "Sgr"),
    "Kaus Media": (18.35, -29.83, 2.70, "Sgr"),
    "Kaus Borealis": (18.47, -25.42, 2.81, "Sgr"),
    "Alnasl": (18.10, -30.42, 2.99, "Sgr"),
    "Phi Sgr": (18.76, -26.99, 3.17, "Sgr"),
    "Tau Sgr": (19.12, -27.67, 3.32, "Sgr"),
    # Bootes
    "Arcturus": (14.26, 19.18, -0.05, "Boo"),
    "Izar": (14.75, 27.07, 2.37, "Boo"),
    "Muphrid": (13.91, 18.40, 2.68, "Boo"),
    "Nekkar": (15.03, 40.39, 3.50, "Boo"),
    # Hercules
    "Kornephoros": (16.50, 21.49, 2.77, "Her"),
    "Zeta Her": (16.69, 31.60, 2.81, "Her"),
    "Pi Her": (17.25, 36.81, 3.16, "Her"),
    "Eta Her": (16.71, 38.92, 3.53, "Her"),
    "Epsilon Her": (17.00, 30.93, 3.92, "Her"),
    "Sarin": (17.25, 24.84, 3.14, "Her"),
    "Rasalgethi": (17.24, 14.39, 3.31, "Her"),
    # Draco
    "Eltanin": (17.94, 51.49, 2.23, "Dra"),
    "Rastaban": (17.51, 52.30, 2.79, "Dra"),
    "Grumium": (17.89, 56.87, 3.75, "Dra"),
    "Aldhibah": (17.15, 65.71, 3.17, "Dra"),
    "Altais": (19.21, 67.66, 3.07, "Dra"),
    "Edasich": (15.41, 58.97, 3.29, "Dra"),
    "Thuban": (14.07, 64.38, 3.65, "Dra"),
    # Perseus
    "Mirfak": (3.41, 49.86, 1.79, "Per"),
    "Algol": (3.14, 40.96, 2.12, "Per"),
    "Zeta Per": (3.90, 31.88, 2.85, "Per"),
    "Epsilon Per": (3.96, 40.01, 2.89, "Per"),
    "Delta Per": (3.72, 47.79, 3.01, "Per"),
    # Auriga
    "Capella": (5.28, 46.00, 0.08, "Aur"),
    "Menkalinan": (5.99, 44.95, 1.90, "Aur"),
    "Theta Aur": (5.99, 37.21, 2.62, "Aur"),
    "Iota Aur": (4.95, 33.17, 2.69, "Aur"),
    # Canis Major
    "Sirius": (6.75, -16.72, -1.46, "CMa"),
    "Adhara": (6.98, -28.97, 1.50, "CMa"),
    "Wezen": (7.14, -26.39, 1.84, "CMa"),
    "Mirzam": (6.38, -17.96, 1.98, "CMa"),
    "Aludra": (7.40, -29.30, 2.45, "CMa"),
    # Canis Minor
    "Procyon": (7.66, 5.22, 0.34, "CMi"),
    "Gomeisa": (7.45, 8.29, 2.89, "CMi"),
    # Andromeda
    "Alpheratz": (0.14, 29.09, 2.06, "And"),
    "Mirach": (1.16, 35.62, 2.05, "And"),
    "Almach": (2.06, 42.33, 2.17, "And"),
    # Pegasus (the Great Square borrows Alpheratz from Andromeda)
    "Markab": (23.08, 15.21, 2.49, "Peg"),
    "Scheat": (23.06, 28.08, 2.42, "Peg"),
    "Algenib": (0.22, 15.18, 2.83, "Peg"),
    "Enif": (21.74, 9.88, 2.39, "Peg"),
    # Aries
    "Hamal": (2.12, 23.46, 2.00, "Ari"),
    "Sheratan": (1.91, 20.81, 2.64, "Ari"),
    "Mesarthim": (1.89, 19.29, 3.88, "Ari"),
}

# Constellation stick-figure lines (pairs of star names)
edges = [
    ("Betelgeuse", "Bellatrix"),
    ("Bellatrix", "Mintaka"),
    ("Mintaka", "Alnilam"),
    ("Alnilam", "Alnitak"),
    ("Betelgeuse", "Alnitak"),
    ("Bellatrix", "Rigel"),
    ("Alnitak", "Saiph"),
    ("Saiph", "Rigel"),
    ("Dubhe", "Merak"),
    ("Merak", "Phecda"),
    ("Phecda", "Megrez"),
    ("Megrez", "Alioth"),
    ("Alioth", "Mizar"),
    ("Mizar", "Alkaid"),
    ("Megrez", "Dubhe"),
    ("Polaris", "Yildun"),
    ("Yildun", "Epsilon UMi"),
    ("Epsilon UMi", "Zeta UMi"),
    ("Zeta UMi", "Eta UMi"),
    ("Eta UMi", "Pherkad"),
    ("Pherkad", "Kochab"),
    ("Kochab", "Zeta UMi"),
    ("Caph", "Schedar"),
    ("Schedar", "Gamma Cas"),
    ("Gamma Cas", "Ruchbah"),
    ("Ruchbah", "Segin"),
    ("Alderamin", "Alfirk"),
    ("Alfirk", "Errai"),
    ("Errai", "Iota Cep"),
    ("Iota Cep", "Alderamin"),
    ("Alderamin", "Zeta Cep"),
    ("Zeta Cep", "Iota Cep"),
    ("Regulus", "Eta Leo"),
    ("Eta Leo", "Algieba"),
    ("Algieba", "Zosma"),
    ("Zosma", "Denebola"),
    ("Regulus", "Chertan"),
    ("Chertan", "Denebola"),
    ("Zavijava", "Porrima"),
    ("Porrima", "Vindemiatrix"),
    ("Porrima", "Heze"),
    ("Heze", "Spica"),
    ("Deneb", "Sadr"),
    ("Sadr", "Gienah Cyg"),
    ("Sadr", "Delta Cyg"),
    ("Sadr", "Albireo"),
    ("Castor", "Pollux"),
    ("Castor", "Mebsuta"),
    ("Mebsuta", "Tejat"),
    ("Pollux", "Wasat"),
    ("Wasat", "Alhena"),
    ("Tejat", "Alhena"),
    ("Aldebaran", "Lambda Tau"),
    ("Aldebaran", "Elnath"),
    ("Aldebaran", "Alcyone"),
    ("Elnath", "Tianguan"),
    ("Vega", "Sheliak"),
    ("Vega", "Sulafat"),
    ("Sheliak", "Sulafat"),
    ("Vega", "Delta2 Lyr"),
    ("Altair", "Tarazed"),
    ("Altair", "Alshain"),
    ("Graffias", "Dschubba"),
    ("Dschubba", "Antares"),
    ("Antares", "Epsilon Sco"),
    ("Epsilon Sco", "Mu1 Sco"),
    ("Mu1 Sco", "Shaula"),
    ("Shaula", "Sargas"),
    ("Alnasl", "Kaus Australis"),
    ("Kaus Australis", "Kaus Media"),
    ("Kaus Media", "Alnasl"),
    ("Kaus Media", "Kaus Borealis"),
    ("Kaus Borealis", "Phi Sgr"),
    ("Phi Sgr", "Nunki"),
    ("Nunki", "Tau Sgr"),
    ("Tau Sgr", "Ascella"),
    ("Ascella", "Kaus Australis"),
    ("Arcturus", "Izar"),
    ("Arcturus", "Muphrid"),
    ("Izar", "Nekkar"),
    ("Zeta Her", "Eta Her"),
    ("Eta Her", "Pi Her"),
    ("Pi Her", "Epsilon Her"),
    ("Epsilon Her", "Zeta Her"),
    ("Zeta Her", "Kornephoros"),
    ("Epsilon Her", "Sarin"),
    ("Sarin", "Rasalgethi"),
    ("Thuban", "Edasich"),
    ("Edasich", "Aldhibah"),
    ("Aldhibah", "Altais"),
    ("Altais", "Eltanin"),
    ("Eltanin", "Rastaban"),
    ("Rastaban", "Grumium"),
    ("Grumium", "Eltanin"),
    ("Mirfak", "Delta Per"),
    ("Mirfak", "Epsilon Per"),
    ("Epsilon Per", "Zeta Per"),
    ("Mirfak", "Algol"),
    ("Capella", "Menkalinan"),
    ("Menkalinan", "Theta Aur"),
    ("Theta Aur", "Iota Aur"),
    ("Iota Aur", "Capella"),
    ("Sirius", "Mirzam"),
    ("Sirius", "Adhara"),
    ("Adhara", "Wezen"),
    ("Wezen", "Aludra"),
    ("Procyon", "Gomeisa"),
    ("Alpheratz", "Mirach"),
    ("Mirach", "Almach"),
    ("Markab", "Scheat"),
    ("Scheat", "Alpheratz"),
    ("Alpheratz", "Algenib"),
    ("Algenib", "Markab"),
    ("Markab", "Enif"),
    ("Hamal", "Sheratan"),
    ("Sheratan", "Mesarthim"),
]
links = {name: ";".join(b for a, b in edges if a == name) for name in catalogue}

# Faint field stars that belong to no figure: uniform over the charted sky, magnitude 3.5 to 5.0
n_field = 260
field_dec = np.degrees(np.arcsin(np.random.uniform(np.sin(np.radians(SKY_EDGE_DEC)), 1, n_field)))
field = pd.DataFrame(
    {
        STAR: [f"Field {i + 1}" for i in range(n_field)],
        RA: np.random.uniform(0, 24, n_field),
        DEC: field_dec,
        MAG: np.random.uniform(3.5, 5.0, n_field),
        CONSTELLATION: "",
        LINKS: "",
    }
)
named = pd.DataFrame(
    {
        STAR: list(catalogue),
        RA: [v[0] for v in catalogue.values()],
        DEC: [v[1] for v in catalogue.values()],
        MAG: [v[2] for v in catalogue.values()],
        CONSTELLATION: [v[3] for v in catalogue.values()],
        LINKS: [links[name] for name in catalogue],
    }
)
df = pd.concat([named, field], ignore_index=True)

# Plot: reads only df and the constants above
rim = 90 - SKY_EDGE_DEC
plottable = df.dropna(subset=[RA, DEC, MAG])  # a star without a position or magnitude cannot be placed
x_sky, y_sky = project(plottable[RA], plottable[DEC])
mag_min, mag_max = plottable[MAG].min(), plottable[MAG].max()
# One size scale for every star: area falls by SIZE_DECAY decades per magnitude
stars = plottable.assign(
    x=x_sky,
    y=y_sky,
    area=SIZE_AT_BRIGHTEST * 10 ** (-SIZE_DECAY * (plottable[MAG] - mag_min)),
    fig=plottable[CONSTELLATION].fillna("") != "",
)
star_cmap = imprint_seq.reversed()  # low magnitude (bright) maps to the high end of the ramp

sns.set_theme(
    style="ticks",
    context="notebook",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "font.family": "sans-serif",
    },
)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.9)
ax.set_aspect("equal")
ax.axis("off")
reach = rim * 1.1
ax.set_xlim(-reach, reach)
ax.set_ylim(-reach, reach)

# Sky disc with its circular boundary
sky = Circle((0, 0), rim, facecolor=ELEVATED_BG, edgecolor=INK_SOFT, linewidth=1.2, zorder=0)
ax.add_patch(sky)

# Milky Way: a faint ring around the galactic plane (|b| < MW_HALF_WIDTH), clipped to the disc
gal_l = np.radians(np.linspace(0, 360, 721))
ngp_dec, ngp_ra = np.radians(NGP_DEC), np.radians(NGP_RA)


def galactic_edge(lat_deg):
    lat = np.radians(lat_deg)
    d_l = np.radians(GAL_L_NCP) - gal_l
    sin_dec = np.sin(lat) * np.sin(ngp_dec) + np.cos(lat) * np.cos(ngp_dec) * np.cos(d_l)
    ra = ngp_ra + np.arctan2(
        np.cos(lat) * np.sin(d_l), np.cos(ngp_dec) * np.sin(lat) - np.sin(ngp_dec) * np.cos(lat) * np.cos(d_l)
    )
    ra_h = (np.degrees(ra) / 15) % 24
    order = np.argsort(ra_h)
    return project(ra_h[order], np.degrees(np.arcsin(sin_dec))[order])


outer_x, outer_y = galactic_edge(-MW_HALF_WIDTH)
inner_x, inner_y = galactic_edge(MW_HALF_WIDTH)
ring = np.vstack([np.column_stack([outer_x, outer_y]), np.column_stack([inner_x, inner_y])[::-1]])
codes = np.full(len(ring), Path.LINETO)
codes[0] = codes[len(outer_x)] = Path.MOVETO
band = PathPatch(Path(ring, codes), facecolor=INK_MUTED, edgecolor="none", alpha=0.16, zorder=0.5)
ax.add_patch(band)
band.set_clip_path(sky)

# Coordinate grid in the same projection: one ring per DEC_STEP, one spoke per RA_STEP
for dec_ring in np.arange(90 - DEC_STEP, SKY_EDGE_DEC, -DEC_STEP):
    ax.add_patch(Circle((0, 0), 90 - dec_ring, fill=False, edgecolor=INK, linewidth=0.5, alpha=0.14, zorder=0.6))
for ra_spoke in np.arange(0, 24, RA_STEP):
    spoke_x, spoke_y = project([ra_spoke, ra_spoke], [90, SKY_EDGE_DEC])
    ax.plot(spoke_x, spoke_y, color=INK, linewidth=0.5, alpha=0.14, zorder=0.6)
    tick_x, tick_y = project([ra_spoke, ra_spoke], [SKY_EDGE_DEC, SKY_EDGE_DEC - 4])
    ax.plot(tick_x, tick_y, color=INK_SOFT, linewidth=0.8, zorder=0.6)
    label_x, label_y = project(ra_spoke, SKY_EDGE_DEC - 11)
    ax.text(label_x, label_y, f"{ra_spoke}h", fontsize=9, color=INK_SOFT, ha="center", va="center")

# Declination tick labels along one meridian, sitting on small page-coloured plates
for dec_ring in np.arange(90 - DEC_STEP, SKY_EDGE_DEC, -DEC_STEP):
    label_x, label_y = project(DEC_LABEL_RA, dec_ring)
    ax.text(
        label_x,
        label_y,
        f"{dec_ring:+.0f}°".replace("-", "−"),
        fontsize=8,
        color=INK_SOFT,
        ha="center",
        va="center",
        bbox={"facecolor": ELEVATED_BG, "edgecolor": "none", "pad": 1.0},
        zorder=0.7,
    )

# Ecliptic: the Sun's apparent path, dashed amber
ecl_lon = np.radians(np.linspace(0, 360, 721))
ecl_dec = np.degrees(np.arcsin(np.sin(np.radians(OBLIQUITY)) * np.sin(ecl_lon)))
ecl_ra = (np.degrees(np.arctan2(np.cos(np.radians(OBLIQUITY)) * np.sin(ecl_lon), np.cos(ecl_lon))) / 15) % 24
ecl_order = np.argsort(ecl_ra)
ecl_x, ecl_y = project(ecl_ra[ecl_order], ecl_dec[ecl_order])
ax.plot(
    np.append(ecl_x, ecl_x[0]),
    np.append(ecl_y, ecl_y[0]),
    color=ANYPLOT_AMBER,
    linewidth=1.4,
    linestyle="--",
    zorder=0.8,
)

# Constellation stick figures: thin, semi-transparent, ending on their stars
position = stars.set_index(STAR)[["x", "y"]]
segments = [
    [position.loc[name].to_numpy(), position.loc[target].to_numpy()]
    for name, link_text in zip(stars[STAR], stars[LINKS].fillna(""), strict=True)
    for target in link_text.split(";")
    if target in position.index
]
ax.add_collection(LineCollection(segments, colors=INK_SOFT, linewidths=0.9, alpha=0.55, zorder=1))

# Every star on one magnitude scale; colour and area both follow brightness
sns.scatterplot(
    data=stars,
    x="x",
    y="y",
    hue=MAG,
    palette=star_cmap,
    hue_norm=(mag_min, mag_max),
    s=stars["area"],
    edgecolor=ELEVATED_BG,
    linewidth=0.3,
    legend=False,
    ax=ax,
    zorder=3,
)

# Magnitude colour bar in the empty lower-right corner of the square canvas
cax = ax.inset_axes([0.78, 0.09, 0.21, 0.014])
cbar = fig.colorbar(ScalarMappable(cmap=star_cmap, norm=Normalize(mag_min, mag_max)), cax=cax, orientation="horizontal")
cbar.ax.invert_xaxis()
cbar.set_ticks(np.arange(np.ceil(mag_min), mag_max, 2))
cbar.set_label(MAG, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=8, color=INK_SOFT, labelcolor=INK_SOFT, length=2)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Constellation names near the centroid of each figure's stars
halo = [pe.withStroke(linewidth=2.5, foreground=ELEVATED_BG)]
figure_stars = stars[stars["fig"]]
centroids = figure_stars.groupby(CONSTELLATION)[["x", "y"]].mean()
for abbr, centre in centroids.iterrows():
    members = figure_stars[figure_stars[CONSTELLATION] == abbr]
    spread = np.hypot(members["x"] - centre["x"], members["y"] - centre["y"]).max()
    away = centre.to_numpy() / max(np.hypot(centre["x"], centre["y"]), 1e-9)
    ax.text(
        *(centre.to_numpy() + away * (spread * 1.0 + 5)),
        CONSTELLATION_NAMES.get(abbr, abbr),
        fontsize=7.5,
        color=INK,
        fontweight="bold",
        fontstyle="italic",
        ha="center",
        va="center",
        path_effects=halo,
        zorder=2,
    )

# Name the brightest stars (magnitude below 1), set just outside the star away from the pole
for _, star in stars[stars[MAG] < 1.0].iterrows():
    away = np.array([star["x"], star["y"]]) / max(np.hypot(star["x"], star["y"]), 1e-9)
    ax.annotate(
        star[STAR],
        (star["x"], star["y"]),
        xytext=tuple(away * 9),
        textcoords="offset points",
        fontsize=7.5,
        color=INK,
        ha="left" if away[0] >= 0 else "right",
        va="bottom" if away[1] >= 0 else "top",
        path_effects=halo,
        zorder=4,
    )

# Titles and axis captions (the axes are polar, so the two scales are explained on the chart)
fig.text(
    0.5,
    0.965,
    "star-chart-constellation · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="normal",
    color=INK,
    ha="center",
    va="center",
)
fig.text(
    0.5,
    0.93,
    "Azimuthal equidistant projection about the north celestial pole  ·  ecliptic (dashed), Milky Way (band)",
    fontsize=8,
    color=INK_MUTED,
    ha="center",
    va="center",
)
fig.text(0.015, 0.88, f"Rim: {RA}\nRings: {DEC}", fontsize=8, color=INK_SOFT, ha="left", va="center", linespacing=1.5)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
