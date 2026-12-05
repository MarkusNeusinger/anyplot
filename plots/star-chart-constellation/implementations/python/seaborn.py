""" anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-05
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"
ANYPLOT_AMBER = "#DDCC77"  # the Sun's path (ecliptic)

sns.set_theme(
    style="ticks",
    context="notebook",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.13,
        "grid.linewidth": 0.5,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
        "font.family": "sans-serif",
    },
)

# Constants
# IAU constellation abbreviations and their names; any other abbreviation is shown as given
CONSTELLATION_NAMES = {
    "Ori": "Orion",
    "UMa": "Ursa Major",
    "UMi": "Ursa Minor",
    "Cas": "Cassiopeia",
    "Cep": "Cepheus",
    "Dra": "Draco",
    "Leo": "Leo",
    "Vir": "Virgo",
    "Cyg": "Cygnus",
    "Gem": "Gemini",
    "Tau": "Taurus",
    "Lyr": "Lyra",
    "Aql": "Aquila",
    "Her": "Hercules",
    "Sco": "Scorpius",
    "Sgr": "Sagittarius",
    "Boo": "Boötes",
    "Per": "Perseus",
    "Aur": "Auriga",
    "CMa": "Canis Major",
    "And": "Andromeda",
    "Peg": "Pegasus",
}
SOUTH_LIMIT = -45  # declination (°) at the chart's circular edge
OBLIQUITY = 23.44  # tilt of the ecliptic to the celestial equator (°)
NGP_RA, NGP_DEC, NCP_L = 192.85948, 27.12825, 122.93192  # J2000 galactic frame (°)
MILKY_WAY_HALF_WIDTH = 10  # galactic latitude (°) either side of the plane
BRIGHT_LIMIT = 1.0  # stars brighter than this magnitude get their name


def galactic_to_equatorial(lon, lat):
    """Galactic longitude/latitude (°) to right ascension (h) and declination (°)."""
    lon, lat, ngp_dec = np.radians(lon), np.radians(lat), np.radians(NGP_DEC)
    d_lon = np.radians(NCP_L) - lon
    dec = np.arcsin(np.sin(lat) * np.sin(ngp_dec) + np.cos(lat) * np.cos(ngp_dec) * np.cos(d_lon))
    ra = np.radians(NGP_RA) + np.arctan2(
        np.cos(lat) * np.sin(d_lon), np.sin(lat) * np.cos(ngp_dec) - np.cos(lat) * np.sin(ngp_dec) * np.cos(d_lon)
    )
    return np.degrees(ra) % 360 / 15, np.degrees(dec)


# Columns: set these to your table's column names
STAR = "Star"  # role: star_id
RA = "Right Ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAGNITUDE = "Apparent magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Links"  # role: links

# Data - Named stars with RA (hours, J2000), Dec (degrees), apparent magnitude, IAU constellation
np.random.seed(42)

stars = {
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
    # Ursa Minor (Little Dipper)
    "Polaris": (2.53, 89.26, 1.98, "UMi"),
    "Yildun": (17.54, 86.59, 4.36, "UMi"),
    "Epsilon UMi": (16.77, 82.04, 4.21, "UMi"),
    "Zeta UMi": (15.73, 77.79, 4.32, "UMi"),
    "Kochab": (14.85, 74.16, 2.08, "UMi"),
    "Pherkad": (15.35, 71.83, 3.05, "UMi"),
    "Eta UMi": (16.29, 75.76, 4.95, "UMi"),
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
    # Draco
    "Eltanin": (17.94, 51.49, 2.24, "Dra"),
    "Rastaban": (17.51, 52.30, 2.79, "Dra"),
    "Grumium": (17.89, 56.87, 3.75, "Dra"),
    "Altais": (19.21, 67.66, 3.07, "Dra"),
    "Aldhibah": (17.15, 65.71, 3.17, "Dra"),
    "Eta Dra": (16.40, 61.51, 2.73, "Dra"),
    "Edasich": (15.42, 58.97, 3.29, "Dra"),
    "Thuban": (14.07, 64.38, 3.65, "Dra"),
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
    "Zavijava": (11.84, 1.76, 3.61, "Vir"),
    "Minelauva": (12.93, 3.40, 3.38, "Vir"),
    "Heze": (13.58, -0.60, 3.37, "Vir"),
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
    # Hercules (Keystone)
    "Zeta Her": (16.69, 31.60, 2.81, "Her"),
    "Eta Her": (16.71, 38.92, 3.48, "Her"),
    "Pi Her": (17.25, 36.81, 3.16, "Her"),
    "Epsilon Her": (17.00, 30.93, 3.92, "Her"),
    "Kornephoros": (16.50, 21.49, 2.77, "Her"),
    "Sarin": (17.25, 24.84, 3.14, "Her"),
    "Rasalgethi": (17.24, 14.39, 3.10, "Her"),
    # Scorpius
    "Antares": (16.49, -26.43, 0.96, "Sco"),
    "Shaula": (17.56, -37.10, 1.63, "Sco"),
    "Sargas": (17.62, -43.00, 1.87, "Sco"),
    "Dschubba": (16.01, -22.62, 2.32, "Sco"),
    "Graffias": (16.09, -19.81, 2.62, "Sco"),
    "Epsilon Sco": (16.84, -34.29, 2.29, "Sco"),
    "Mu1 Sco": (16.86, -38.05, 3.04, "Sco"),
    # Sagittarius (Teapot)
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
    # Andromeda
    "Alpheratz": (0.14, 29.09, 2.06, "And"),
    "Mirach": (1.16, 35.62, 2.05, "And"),
    "Almach": (2.06, 42.33, 2.17, "And"),
    # Pegasus (Great Square with Alpheratz)
    "Markab": (23.08, 15.21, 2.49, "Peg"),
    "Scheat": (23.06, 28.08, 2.42, "Peg"),
    "Algenib": (0.22, 15.18, 2.83, "Peg"),
    "Enif": (21.74, 9.88, 2.39, "Peg"),
    "Homam": (22.69, 10.83, 3.40, "Peg"),
    "Matar": (22.72, 30.22, 2.94, "Peg"),
}

star_names = list(stars.keys())
named_stars = pd.DataFrame(
    {
        STAR: star_names,
        RA: [stars[s][0] for s in star_names],
        DEC: [stars[s][1] for s in star_names],
        MAGNITUDE: [stars[s][2] for s in star_names],
        CONSTELLATION: [stars[s][3] for s in star_names],
    }
)

# ~200 fainter field stars spread evenly over the visible sky (mag <= 5.5 keeps the chart uncluttered)
n_bg = 200
bg_df = pd.DataFrame(
    {
        STAR: [f"BG{i}" for i in range(n_bg)],
        RA: np.random.uniform(0, 24, n_bg),
        DEC: np.degrees(np.arcsin(np.random.uniform(np.sin(np.radians(-44)), 1, n_bg))),
        MAGNITUDE: np.random.uniform(3.5, 5.5, n_bg),
        CONSTELLATION: "---",
    }
)

# Constellation stick-figure lines (pairs of star names), each listed at its first star
figure_lines = [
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
    ("Zeta UMi", "Kochab"),
    ("Kochab", "Pherkad"),
    ("Pherkad", "Eta UMi"),
    ("Eta UMi", "Zeta UMi"),
    ("Caph", "Schedar"),
    ("Schedar", "Gamma Cas"),
    ("Gamma Cas", "Ruchbah"),
    ("Ruchbah", "Segin"),
    ("Alderamin", "Alfirk"),
    ("Alfirk", "Errai"),
    ("Errai", "Iota Cep"),
    ("Iota Cep", "Zeta Cep"),
    ("Zeta Cep", "Alderamin"),
    ("Rastaban", "Eltanin"),
    ("Eltanin", "Grumium"),
    ("Grumium", "Rastaban"),
    ("Grumium", "Altais"),
    ("Altais", "Aldhibah"),
    ("Aldhibah", "Eta Dra"),
    ("Eta Dra", "Edasich"),
    ("Edasich", "Thuban"),
    ("Regulus", "Eta Leo"),
    ("Eta Leo", "Algieba"),
    ("Algieba", "Zosma"),
    ("Zosma", "Denebola"),
    ("Regulus", "Chertan"),
    ("Chertan", "Denebola"),
    ("Zavijava", "Porrima"),
    ("Porrima", "Minelauva"),
    ("Minelauva", "Vindemiatrix"),
    ("Porrima", "Spica"),
    ("Minelauva", "Heze"),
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
    ("Zeta Her", "Eta Her"),
    ("Eta Her", "Pi Her"),
    ("Pi Her", "Epsilon Her"),
    ("Epsilon Her", "Zeta Her"),
    ("Zeta Her", "Kornephoros"),
    ("Epsilon Her", "Sarin"),
    ("Sarin", "Rasalgethi"),
    ("Graffias", "Dschubba"),
    ("Dschubba", "Antares"),
    ("Antares", "Epsilon Sco"),
    ("Epsilon Sco", "Mu1 Sco"),
    ("Mu1 Sco", "Shaula"),
    ("Shaula", "Sargas"),
    ("Alnasl", "Kaus Media"),
    ("Kaus Media", "Kaus Australis"),
    ("Kaus Australis", "Alnasl"),
    ("Kaus Media", "Kaus Borealis"),
    ("Kaus Borealis", "Phi Sgr"),
    ("Phi Sgr", "Kaus Media"),
    ("Phi Sgr", "Nunki"),
    ("Nunki", "Tau Sgr"),
    ("Tau Sgr", "Ascella"),
    ("Ascella", "Phi Sgr"),
    ("Ascella", "Kaus Australis"),
    ("Arcturus", "Izar"),
    ("Arcturus", "Muphrid"),
    ("Izar", "Nekkar"),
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
    ("Alpheratz", "Mirach"),
    ("Mirach", "Almach"),
    ("Markab", "Scheat"),
    ("Scheat", "Alpheratz"),
    ("Alpheratz", "Algenib"),
    ("Algenib", "Markab"),
    ("Markab", "Homam"),
    ("Homam", "Enif"),
    ("Scheat", "Matar"),
]
links = {name: ";".join(s2 for s1, s2 in figure_lines if s1 == name) for name in star_names}
named_stars[LINKS] = named_stars[STAR].map(links)
bg_df[LINKS] = ""
df = pd.concat([named_stars, bg_df], ignore_index=True)

# Plot - azimuthal equidistant projection centred on the north celestial pole:
# angle = right ascension (0h at the top, growing clockwise), radius = 90° − declination
THETA, RADIUS = "theta", "radius"
sky = df.assign(theta=np.radians(df[RA].astype(float) * 15), radius=90 - df[DEC].astype(float))
sky = sky[sky[RADIUS] <= 90 - SOUTH_LIMIT]

# Stick-figure edges from each star's links; a star on any line is a figure star,
# every other star belongs to the faint background field
link_lists = sky[LINKS].fillna("").astype(str).str.split(";")
edges = [
    (star, target.strip())
    for star, targets in zip(sky[STAR], link_lists, strict=True)
    for target in targets
    if target.strip()
]
named_mask = sky[STAR].isin({star for edge in edges for star in edge})
located = sky[[THETA, RADIUS]].notna().all(axis=1)
figure_stars = sky[named_mask & located]
field_stars = sky[~named_mask & located]
star_lookup = figure_stars.set_index(STAR)[[THETA, RADIUS]].to_dict("index")

# Brighter stars (lower magnitude) get larger points: seaborn maps the size range in reverse
mag_range = (sky[MAGNITUDE].min(), sky[MAGNITUDE].max())
star_sizes = (115, 3)
key_mags = np.arange(np.ceil(mag_range[0]), np.floor(mag_range[1]) + 1, 2)
key_sizes = np.interp(key_mags, mag_range, star_sizes)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"})
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_rlim(0, 90 - SOUTH_LIMIT)
ax.set_axisbelow(True)
fig.subplots_adjust(left=0.07, right=0.93, top=0.855, bottom=0.075)  # fixed now, so label offsets stay true

# Milky Way: the band of galactic latitude ±10° around the galactic plane, traced in RA/Dec
lon = np.linspace(0, 360, 721)
band_theta = np.linspace(0, 2 * np.pi, 721)
band_edges = []
for lat in (-MILKY_WAY_HALF_WIDTH, MILKY_WAY_HALF_WIDTH):
    edge_ra, edge_dec = galactic_to_equatorial(lon, np.full_like(lon, lat))
    order = np.argsort(edge_ra)
    band_edges.append(np.interp(band_theta, np.radians(edge_ra[order] * 15), 90 - edge_dec[order], period=2 * np.pi))
ax.fill_between(band_theta, *band_edges, color=INK_MUTED, alpha=0.12, linewidth=0, zorder=0)

# Ecliptic: tan(dec) = tan(obliquity) · sin(RA)
ecl_theta = np.linspace(0, 2 * np.pi, 361)
ecl_dec = np.degrees(np.arctan(np.tan(np.radians(OBLIQUITY)) * np.sin(ecl_theta)))
ax.plot(ecl_theta, 90 - ecl_dec, color=ANYPLOT_AMBER, linewidth=1.1, linestyle=(0, (5, 3)), alpha=0.9, zorder=1)

# Constellation stick figures: thin, semi-transparent brand-green lines; the shorter way round 0h
for s1, s2 in edges:
    if s1 in star_lookup and s2 in star_lookup:
        t1, r1 = star_lookup[s1][THETA], star_lookup[s1][RADIUS]
        t2, r2 = star_lookup[s2][THETA], star_lookup[s2][RADIUS]
        t2 = t1 + (t2 - t1 + np.pi) % (2 * np.pi) - np.pi
        ax.plot([t1, t2], [r1, r2], color=BRAND, linewidth=0.9, alpha=0.6, solid_capstyle="round", zorder=2)

# Stars via seaborn: one shared magnitude → size scale, figure stars in full ink, field stars muted
sns.scatterplot(
    data=field_stars,
    x=THETA,
    y=RADIUS,
    size=MAGNITUDE,
    sizes=star_sizes,
    size_norm=mag_range,
    color=INK_MUTED,
    alpha=0.6,
    edgecolor="none",
    legend=False,
    ax=ax,
    zorder=3,
)
sns.scatterplot(
    data=figure_stars,
    x=THETA,
    y=RADIUS,
    size=MAGNITUDE,
    sizes=star_sizes,
    size_norm=mag_range,
    color=INK,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    legend=False,
    ax=ax,
    zorder=4,
)

# Label placement: each label takes the spot near its anchor that keeps the most room
# to the stars, the figure lines and the labels already set (all in points on the canvas)
ax.apply_aspect()  # the polar disc squares its box at draw time; do it now so the transform is final
pt_per_px = 72 / fig.dpi
star_pts = ax.transData.transform(sky.loc[located, [THETA, RADIUS]].to_numpy()) * pt_per_px
star_radii = np.sqrt(np.interp(sky.loc[located, MAGNITUDE], mag_range, star_sizes)) / 2
rim_theta = np.linspace(0, 2 * np.pi, 180)
rim_pts = ax.transData.transform(np.column_stack([rim_theta, np.full(180, 90 - SOUTH_LIMIT)])) * pt_per_px
obstacles = [np.column_stack([star_pts, star_radii]), np.column_stack([rim_pts, np.full(180, 2)])]
for s1, s2 in edges:
    if s1 in star_lookup and s2 in star_lookup:
        ends = ax.transData.transform([list(star_lookup[s1].values()), list(star_lookup[s2].values())]) * pt_per_px
        obstacles.append(np.column_stack([np.linspace(*ends, 7)[1:-1], np.zeros(5)]))


def place_label(anchor, text, fontsize, min_gap, gaps):
    """Offset (points) for a centred label around anchor that sits farthest from the obstacles."""
    half_w, half_h = 0.34 * fontsize * len(text), 0.5 * fontsize
    blocked = np.vstack(obstacles)
    best, best_score = (0.0, 0.0), -np.inf
    for gap in min_gap + np.asarray(gaps):
        for angle in np.radians(np.arange(0, 360, 22.5)):
            offset = np.array([np.cos(angle) * (gap + half_w), np.sin(angle) * (gap + half_h)])
            samples = anchor + offset + np.column_stack([np.linspace(-half_w, half_w, 7), np.zeros(7)])
            dist = np.hypot(*(samples[:, None, :] - blocked[None, :, :2]).transpose(2, 0, 1)) - blocked[:, 2]
            score = min(dist.min() - half_h, 6) - 0.1 * gap
            if score > best_score:
                best, best_score = tuple(offset), score
    placed = anchor + best + np.column_stack([np.linspace(-half_w, half_w, 7), np.zeros(7)])
    obstacles.append(np.column_stack([placed, np.full(7, half_h + 1.5)]))
    return best


text_stroke = [pe.withStroke(linewidth=2.4, foreground=PAGE_BG)]

# Names of the brightest stars, next to their point
for _, star in figure_stars[figure_stars[MAGNITUDE] < BRIGHT_LIMIT].iterrows():
    anchor = ax.transData.transform((star[THETA], star[RADIUS])) * pt_per_px
    marker_r = np.sqrt(np.interp(star[MAGNITUDE], mag_range, star_sizes)) / 2
    ax.annotate(
        star[STAR],
        xy=(star[THETA], star[RADIUS]),
        xytext=place_label(anchor, star[STAR], 6.5, marker_r + 1, (0, 3)),
        textcoords="offset points",
        fontsize=6.5,
        color=INK,
        fontstyle="italic",
        ha="center",
        va="center",
        path_effects=text_stroke,
        zorder=5,
    )

# Constellation names near the centroid of each figure, averaged on the chart plane
plane = figure_stars.assign(
    px=figure_stars[RADIUS] * np.sin(figure_stars[THETA]), py=figure_stars[RADIUS] * np.cos(figure_stars[THETA])
)
centroids = plane.groupby(CONSTELLATION, sort=False)[["px", "py"]].mean()
for abbr, row in centroids.iterrows():
    name = CONSTELLATION_NAMES.get(abbr, abbr).upper()
    centroid = (np.arctan2(row["px"], row["py"]), np.hypot(row["px"], row["py"]))
    ax.annotate(
        name,
        xy=centroid,
        xytext=place_label(ax.transData.transform(centroid) * pt_per_px, name, 6, -8, (0, 6, 12, 18)),
        textcoords="offset points",
        fontsize=6,
        color=BRAND,
        fontweight="bold",
        ha="center",
        va="center",
        path_effects=text_stroke,
        zorder=5,
    )

# Grid: RA hour spokes and declination rings, both labelled
ax.set_xticks(np.radians(np.arange(0, 360, 30)))
ax.set_xticklabels([f"{h}h" for h in range(0, 24, 2)])
dec_rings = np.arange(60, SOUTH_LIMIT - 1, -30)
ax.set_yticks(90 - dec_rings)
ax.set_yticklabels([f"{d:+d}°" for d in dec_rings])
ax.set_rlabel_position(142.5)
ax.tick_params(axis="x", labelsize=8, pad=2)
ax.tick_params(axis="y", labelsize=6.5, labelcolor=INK_MUTED)
ax.grid(True)
ax.spines["polar"].set_edgecolor(INK_SOFT)
ax.spines["polar"].set_linewidth(0.8)
ax.set_xlabel("")
ax.set_ylabel("")

# Keys in the free corners: magnitude → point size (bottom left), guide curves (bottom right)
key_style = {"frameon": False, "fontsize": 6.5, "title_fontsize": 7, "labelcolor": INK_SOFT, "borderaxespad": 0}
size_key = ax.legend(
    [ax.scatter([], [], s=size, color=INK, edgecolor=PAGE_BG, linewidth=0.5) for size in key_sizes],
    [f"{mag:+.0f}" for mag in key_mags],
    title=MAGNITUDE,
    loc="lower left",
    bbox_to_anchor=(-0.07, -0.07),
    ncols=len(key_mags),
    columnspacing=0.8,
    handletextpad=0.2,
    **key_style,
)
ax.add_artist(size_key)
ax.legend(
    [
        plt.Line2D([], [], color=ANYPLOT_AMBER, linewidth=1.1, linestyle=(0, (5, 3))),
        plt.Rectangle((0, 0), 1, 1, color=INK_MUTED, alpha=0.2, linewidth=0),
        plt.Line2D([], [], color=BRAND, linewidth=0.9, alpha=0.6),
    ],
    ["Ecliptic", "Milky Way (|b| < 10°)", "Constellation figure"],
    loc="lower right",
    bbox_to_anchor=(1.07, -0.07),
    handlelength=2.2,
    **key_style,
)

ax.set_title("star-chart-constellation · python · seaborn · anyplot.ai", fontsize=11, fontweight="medium", pad=34)
ax.text(
    0.5,
    1.07,
    f"Azimuthal equidistant projection · north celestial pole at centre · to {SOUTH_LIMIT:+d}° declination",
    transform=ax.transAxes,
    fontsize=7,
    color=INK_MUTED,
    ha="center",
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
