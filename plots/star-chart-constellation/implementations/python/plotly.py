"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome (Imprint tokens)
THEME = os.getenv("ANYPLOT_THEME", "light")
if THEME == "light":
    PAGE_BG = "#FAF8F1"
    ELEVATED_BG = "#FFFDF6"
    INK = "#1A1A17"
    INK_SOFT = "#4A4A44"
    INK_MUTED = "#6B6A63"
    LINE_COL = "rgba(74,74,68,0.52)"
    GRID_COL = "rgba(26,26,23,0.15)"
    EQUATOR_COL = "rgba(26,26,23,0.30)"
    BOUNDARY_COL = "rgba(74,74,68,0.55)"
    MW_COL = "rgba(107,106,99,0.13)"
else:
    PAGE_BG = "#1A1A17"
    ELEVATED_BG = "#242420"
    INK = "#F0EFE8"
    INK_SOFT = "#B8B7B0"
    INK_MUTED = "#A8A79F"
    LINE_COL = "rgba(184,183,176,0.55)"
    GRID_COL = "rgba(240,239,232,0.16)"
    EQUATOR_COL = "rgba(240,239,232,0.32)"
    BOUNDARY_COL = "rgba(184,183,176,0.55)"
    MW_COL = "rgba(168,167,159,0.16)"

# Stars: pale yellow on the dark sky, dark ink on the light ground (spec notes);
# magnitude is carried by marker size alone.
STAR_COL = "#F5EBC0" if THEME == "dark" else "#1A1A17"
# Amber semantic anchor for the ecliptic reference line (constant across themes).
ECLIPTIC_COL = "rgba(221,204,119,0.90)"

# Constants
R_BOUNDARY = 156.0  # outer sky frame, just beyond the southernmost catalogued stars
DEC_RINGS = [60, 30, 0, -30, -60]  # labelled declination circles
DIST_PENALTY = 4.0  # label cost per data unit of distance from its anchor
LABEL_MAG = 0.2  # stars brighter than this magnitude carry their own name label
PLOT_PX = 440  # height of the square plot area in px (600 canvas minus margins)
MAG_FAINT = 6.0  # magnitude drawn at the smallest marker size (naked-eye limit)
MAX_SIZE, MIN_SIZE = 15.0, 1.6  # marker size px of the brightest and faintest star
CONSTELLATION_NAMES = {
    "Ori": "Orion",
    "UMa": "Ursa Major",
    "Cas": "Cassiopeia",
    "Leo": "Leo",
    "Sco": "Scorpius",
    "Cyg": "Cygnus",
    "Lyr": "Lyra",
    "Gem": "Gemini",
    "Tau": "Taurus",
    "CMa": "Canis Major",
    "Aql": "Aquila",
    "Boo": "Boötes",
    "Aur": "Auriga",
    "Per": "Perseus",
    "Vir": "Virgo",
    "Sgr": "Sagittarius",
    "Peg": "Pegasus",
    "And": "Andromeda",
    "CrB": "Corona Borealis",
    "Lib": "Libra",
    "Ari": "Aries",
    "Dra": "Draco",
    "CMi": "Canis Minor",
    "PsA": "Piscis Austrinus",
    "Cen": "Centaurus",
    "Cru": "Crux",
}


# Azimuthal-equidistant projection centred on the North Celestial Pole.
# Co-declination is the true radial distance (deg); RA is the azimuth.
def project(ra_hours, dec_deg):
    ra_rad = np.radians(np.asarray(ra_hours, dtype=float) * 15.0)
    r = 90.0 - np.asarray(dec_deg, dtype=float)
    return r * np.sin(ra_rad), r * np.cos(ra_rad)


# Magnitude -> marker size (brighter / lower magnitude = larger)
def mag_size(m, lo, hi):
    size = MAX_SIZE - (np.asarray(m, dtype=float) - lo) / (hi - lo) * (MAX_SIZE - MIN_SIZE)
    return np.clip(np.nan_to_num(size, nan=MIN_SIZE), MIN_SIZE, MAX_SIZE)


# Galactic (l, b) -> equatorial (RA hours, Dec deg), J2000 pole constants.
def gal_to_eq(l_deg, b_deg):
    lon = np.radians(l_deg)
    b = np.radians(b_deg)
    a_ngp = np.radians(192.85948)
    d_ngp = np.radians(27.12825)
    l_ncp = np.radians(122.93192)
    sin_d = np.sin(d_ngp) * np.sin(b) + np.cos(d_ngp) * np.cos(b) * np.cos(l_ncp - lon)
    dec = np.arcsin(sin_d)
    yy = np.cos(b) * np.sin(l_ncp - lon)
    xx = np.cos(d_ngp) * np.sin(b) - np.sin(d_ngp) * np.cos(b) * np.cos(l_ncp - lon)
    ra = (a_ngp + np.arctan2(yy, xx)) % (2 * np.pi)
    return np.degrees(ra) / 15.0, np.degrees(dec)


# Columns: set these to your table's column names
STAR = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAGNITUDE = "Apparent magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Linked stars"  # role: links

# Data: replace this block with your own star table (one row per star; stars of
# no constellation have an empty constellation; LINKS lists the stars a star is joined to)

stars = {
    # Orion
    "Betelgeuse": (5.92, 7.41, 0.42, "Ori"),
    "Rigel": (5.24, -8.20, 0.13, "Ori"),
    "Bellatrix": (5.42, 6.35, 1.64, "Ori"),
    "Mintaka": (5.53, -0.30, 2.23, "Ori"),
    "Alnilam": (5.60, -1.20, 1.69, "Ori"),
    "Alnitak": (5.68, -1.94, 1.77, "Ori"),
    "Saiph": (5.80, -9.67, 2.09, "Ori"),
    # Ursa Major
    "Dubhe": (11.06, 61.75, 1.79, "UMa"),
    "Merak": (11.03, 56.38, 2.37, "UMa"),
    "Phecda": (11.90, 53.69, 2.44, "UMa"),
    "Megrez": (12.26, 57.03, 3.31, "UMa"),
    "Alioth": (12.90, 55.96, 1.77, "UMa"),
    "Mizar": (13.40, 54.93, 2.27, "UMa"),
    "Alkaid": (13.79, 49.31, 1.86, "UMa"),
    # Cassiopeia
    "Schedar": (0.68, 56.54, 2.23, "Cas"),
    "Caph": (0.15, 59.15, 2.27, "Cas"),
    "Gamma Cas": (0.95, 60.72, 2.47, "Cas"),
    "Ruchbah": (1.43, 60.24, 2.68, "Cas"),
    "Segin": (1.91, 63.67, 3.37, "Cas"),
    # Leo
    "Regulus": (10.14, 11.97, 1.35, "Leo"),
    "Denebola": (11.82, 14.57, 2.13, "Leo"),
    "Algieba": (10.33, 19.84, 2.08, "Leo"),
    "Zosma": (11.24, 20.52, 2.56, "Leo"),
    "Chertan": (11.24, 15.43, 3.33, "Leo"),
    # Scorpius
    "Antares": (16.49, -26.43, 1.09, "Sco"),
    "Shaula": (17.56, -37.10, 1.63, "Sco"),
    "Sargas": (17.62, -42.99, 1.87, "Sco"),
    "Dschubba": (16.01, -22.62, 2.32, "Sco"),
    "Graffias": (16.09, -19.81, 2.64, "Sco"),
    "Epsilon Sco": (16.84, -34.29, 2.29, "Sco"),
    "Kappa Sco": (17.71, -39.03, 2.41, "Sco"),
    # Cygnus
    "Deneb": (20.69, 45.28, 1.25, "Cyg"),
    "Sadr": (20.37, 40.26, 2.20, "Cyg"),
    "Gienah Cyg": (20.77, 33.97, 2.46, "Cyg"),
    "Delta Cyg": (19.75, 45.13, 2.87, "Cyg"),
    "Albireo": (19.51, 27.96, 3.08, "Cyg"),
    # Lyra
    "Vega": (18.62, 38.78, 0.03, "Lyr"),
    "Sheliak": (18.83, 33.36, 3.45, "Lyr"),
    "Sulafat": (18.98, 32.69, 3.24, "Lyr"),
    "Delta1 Lyr": (18.91, 36.90, 4.22, "Lyr"),
    # Gemini
    "Castor": (7.58, 31.89, 1.58, "Gem"),
    "Pollux": (7.76, 28.03, 1.14, "Gem"),
    "Alhena": (6.63, 16.40, 1.93, "Gem"),
    "Tejat": (6.38, 22.51, 2.88, "Gem"),
    "Mebsuta": (6.73, 25.13, 3.06, "Gem"),
    # Taurus
    "Aldebaran": (4.60, 16.51, 0.85, "Tau"),
    "Elnath": (5.44, 28.61, 1.65, "Tau"),
    "Alcyone": (3.79, 24.11, 2.87, "Tau"),
    "Zeta Tau": (5.63, 21.14, 3.03, "Tau"),
    "Tau Epsilon": (4.48, 19.18, 3.53, "Tau"),
    # Canis Major
    "Sirius": (6.75, -16.72, -1.46, "CMa"),
    "Adhara": (6.98, -28.97, 1.50, "CMa"),
    "Wezen": (7.14, -26.39, 1.84, "CMa"),
    "Mirzam": (6.38, -17.96, 1.98, "CMa"),
    "Aludra": (7.40, -29.30, 2.45, "CMa"),
    # Aquila
    "Altair": (19.85, 8.87, 0.77, "Aql"),
    "Tarazed": (19.77, 10.61, 2.72, "Aql"),
    "Alshain": (19.92, 6.41, 3.71, "Aql"),
    # Boötes
    "Arcturus": (14.26, 19.18, -0.05, "Boo"),
    "Izar": (14.75, 27.07, 2.37, "Boo"),
    "Muphrid": (13.91, 18.40, 2.68, "Boo"),
    # Auriga
    "Capella": (5.28, 46.00, 0.08, "Aur"),
    "Menkalinan": (5.99, 44.95, 1.90, "Aur"),
    "Theta Aur": (5.99, 37.21, 2.62, "Aur"),
    "Iota Aur": (4.95, 33.17, 2.69, "Aur"),
    # Perseus
    "Mirfak": (3.41, 49.86, 1.80, "Per"),
    "Algol": (3.14, 40.96, 2.12, "Per"),
    "Zeta Per": (3.90, 31.88, 2.85, "Per"),
    "Epsilon Per": (3.96, 40.01, 2.89, "Per"),
    # Virgo
    "Spica": (13.42, -11.16, 1.04, "Vir"),
    "Vindemiatrix": (13.04, 10.96, 2.83, "Vir"),
    "Porrima": (12.69, -1.45, 2.74, "Vir"),
    # Sagittarius
    "Kaus Australis": (18.40, -34.38, 1.85, "Sgr"),
    "Nunki": (18.92, -26.30, 2.02, "Sgr"),
    "Ascella": (19.04, -29.88, 2.59, "Sgr"),
    "Kaus Media": (18.35, -29.83, 2.70, "Sgr"),
    "Kaus Borealis": (18.47, -25.42, 2.81, "Sgr"),
    # Pegasus
    "Enif": (21.74, 9.88, 2.39, "Peg"),
    "Scheat": (23.06, 28.08, 2.42, "Peg"),
    "Markab": (23.08, 15.21, 2.49, "Peg"),
    "Algenib": (0.22, 15.18, 2.83, "Peg"),
    # Andromeda
    "Alpheratz": (0.14, 29.09, 2.06, "And"),
    "Mirach": (1.16, 35.62, 2.05, "And"),
    "Almach": (2.07, 42.33, 2.17, "And"),
    # Corona Borealis
    "Alphecca": (15.58, 26.71, 2.23, "CrB"),
    # Libra
    "Zubeneschamali": (15.28, -9.38, 2.61, "Lib"),
    "Zubenelgenubi": (14.85, -16.04, 2.75, "Lib"),
    # Aries
    "Hamal": (2.12, 23.46, 2.00, "Ari"),
    "Sheratan": (1.91, 20.81, 2.64, "Ari"),
    # Draco
    "Eltanin": (17.94, 51.49, 2.23, "Dra"),
    "Rastaban": (17.51, 52.30, 2.79, "Dra"),
    "Thuban": (14.07, 64.38, 3.65, "Dra"),
    "Eta Dra": (16.40, 61.51, 2.74, "Dra"),
    # Canis Minor
    "Procyon": (7.66, 5.22, 0.34, "CMi"),
    "Gomeisa": (7.45, 8.29, 2.90, "CMi"),
    # Pisces Austrinus
    "Fomalhaut": (22.96, -29.62, 1.16, "PsA"),
    # Centaurus
    "Rigil Kentaurus": (14.66, -60.83, -0.01, "Cen"),
    "Hadar": (14.06, -60.37, 0.61, "Cen"),
    # Crux
    "Acrux": (12.44, -63.10, 0.76, "Cru"),
    "Mimosa": (12.80, -59.69, 1.25, "Cru"),
    "Gacrux": (12.52, -57.11, 1.64, "Cru"),
    "Delta Cru": (12.25, -58.75, 2.80, "Cru"),
    # Bright stars outside every stick figure
    "Canopus": (6.40, -52.70, -0.62, None),
    "Achernar": (1.63, -57.24, 0.45, None),
    "Alnair": (22.14, -46.96, 1.73, None),
    "Gamma Vel": (8.16, -47.34, 1.75, None),
    "Avior": (8.38, -59.51, 1.86, None),
    "Alsephina": (8.75, -54.71, 1.93, None),
    "Peacock": (20.43, -56.74, 1.94, None),
    "Polaris": (2.53, 89.26, 1.97, None),
    "Alphard": (9.46, -8.66, 1.99, None),
}

# Constellation line connections (pairs of star names)
edges = [
    # Orion
    ("Betelgeuse", "Bellatrix"),
    ("Bellatrix", "Mintaka"),
    ("Mintaka", "Alnilam"),
    ("Alnilam", "Alnitak"),
    ("Alnitak", "Saiph"),
    ("Saiph", "Rigel"),
    ("Rigel", "Mintaka"),
    ("Betelgeuse", "Alnitak"),
    # Ursa Major (Big Dipper)
    ("Dubhe", "Merak"),
    ("Merak", "Phecda"),
    ("Phecda", "Megrez"),
    ("Megrez", "Alioth"),
    ("Alioth", "Mizar"),
    ("Mizar", "Alkaid"),
    ("Megrez", "Dubhe"),
    # Cassiopeia
    ("Caph", "Schedar"),
    ("Schedar", "Gamma Cas"),
    ("Gamma Cas", "Ruchbah"),
    ("Ruchbah", "Segin"),
    # Leo
    ("Regulus", "Chertan"),
    ("Chertan", "Denebola"),
    ("Denebola", "Zosma"),
    ("Zosma", "Algieba"),
    ("Algieba", "Regulus"),
    # Scorpius
    ("Graffias", "Dschubba"),
    ("Dschubba", "Antares"),
    ("Antares", "Epsilon Sco"),
    ("Epsilon Sco", "Shaula"),
    ("Shaula", "Kappa Sco"),
    ("Kappa Sco", "Sargas"),
    # Cygnus
    ("Deneb", "Sadr"),
    ("Sadr", "Gienah Cyg"),
    ("Sadr", "Delta Cyg"),
    ("Sadr", "Albireo"),
    # Lyra
    ("Vega", "Sheliak"),
    ("Vega", "Sulafat"),
    ("Sheliak", "Sulafat"),
    # Gemini
    ("Castor", "Pollux"),
    ("Pollux", "Mebsuta"),
    ("Mebsuta", "Tejat"),
    ("Castor", "Mebsuta"),
    ("Pollux", "Alhena"),
    # Taurus
    ("Aldebaran", "Tau Epsilon"),
    ("Tau Epsilon", "Alcyone"),
    ("Aldebaran", "Zeta Tau"),
    ("Zeta Tau", "Elnath"),
    # Canis Major
    ("Sirius", "Mirzam"),
    ("Sirius", "Adhara"),
    ("Adhara", "Wezen"),
    ("Wezen", "Aludra"),
    # Aquila
    ("Altair", "Tarazed"),
    ("Altair", "Alshain"),
    # Boötes
    ("Arcturus", "Izar"),
    ("Arcturus", "Muphrid"),
    # Auriga
    ("Capella", "Menkalinan"),
    ("Menkalinan", "Theta Aur"),
    ("Theta Aur", "Iota Aur"),
    ("Iota Aur", "Capella"),
    # Perseus
    ("Mirfak", "Algol"),
    ("Mirfak", "Epsilon Per"),
    ("Epsilon Per", "Zeta Per"),
    # Andromeda
    ("Alpheratz", "Mirach"),
    ("Mirach", "Almach"),
    # Pegasus (Great Square)
    ("Alpheratz", "Scheat"),
    ("Scheat", "Markab"),
    ("Markab", "Algenib"),
    ("Algenib", "Alpheratz"),
    # Sagittarius (Teapot)
    ("Kaus Australis", "Kaus Media"),
    ("Kaus Media", "Kaus Borealis"),
    ("Kaus Borealis", "Nunki"),
    ("Nunki", "Ascella"),
    ("Ascella", "Kaus Australis"),
    # Aries
    ("Hamal", "Sheratan"),
    # Draco
    ("Eltanin", "Rastaban"),
    ("Rastaban", "Eta Dra"),
    ("Eta Dra", "Thuban"),
    # Canis Minor
    ("Procyon", "Gomeisa"),
    # Centaurus
    ("Rigil Kentaurus", "Hadar"),
    # Crux
    ("Acrux", "Gacrux"),
    ("Mimosa", "Delta Cru"),
    # Libra
    ("Zubeneschamali", "Zubenelgenubi"),
]

links = {name: [] for name in stars}
for first, second in edges:
    links[first].append(second)

df = pd.DataFrame(
    {
        STAR: list(stars),
        RA: [v[0] for v in stars.values()],
        DEC: [v[1] for v in stars.values()],
        MAGNITUDE: [v[2] for v in stars.values()],
        CONSTELLATION: [v[3] for v in stars.values()],
        LINKS: [tuple(v) for v in links.values()],
    }
)

# Plot: reads only df and the constants above
star_names = df[STAR].tolist()
mag = df[MAGNITUDE].to_numpy(dtype=float)
star_x, star_y = project(df[RA], df[DEC])
position = dict(zip(star_names, zip(star_x, star_y, strict=True), strict=True))

mag_min, mag_max = min(df[MAGNITUDE].min(), 0.0), MAG_FAINT  # NaN-skipping
sizes = mag_size(mag, mag_min, mag_max)

fig = go.Figure()

# Milky Way band - faint filled great-circle ribbon (galactic latitude +/-12 deg)
gl = np.linspace(0, 360, 361)
mw_ra_top, mw_dec_top = gal_to_eq(gl, 12.0)
mw_ra_bot, mw_dec_bot = gal_to_eq(gl[::-1], -12.0)
mw_xt, mw_yt = project(mw_ra_top, mw_dec_top)
mw_xb, mw_yb = project(mw_ra_bot, mw_dec_bot)
fig.add_trace(
    go.Scatter(
        x=np.concatenate([mw_xt, mw_xb]),
        y=np.concatenate([mw_yt, mw_yb]),
        mode="lines",
        fill="toself",
        fillcolor=MW_COL,
        line={"width": 0},
        name="Milky Way",
        hoverinfo="skip",
        showlegend=True,
    )
)

# Coordinate grid - declination rings + right-ascension spokes
ring_x, ring_y = [], []
for dec_ring in DEC_RINGS:
    if dec_ring == 0:
        continue  # equator drawn separately, emphasised
    rr = 90.0 - dec_ring
    th = np.linspace(0, 2 * np.pi, 240)
    ring_x.extend((rr * np.cos(th)).tolist() + [None])
    ring_y.extend((rr * np.sin(th)).tolist() + [None])

spoke_x, spoke_y = [], []
for h in range(0, 24, 2):
    a = np.radians(h * 15)
    spoke_x.extend([0.0, 150.0 * np.sin(a), None])
    spoke_y.extend([0.0, 150.0 * np.cos(a), None])

fig.add_trace(
    go.Scatter(
        x=ring_x + spoke_x,
        y=ring_y + spoke_y,
        mode="lines",
        line={"color": GRID_COL, "width": 0.7},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Celestial equator (dec = 0) - emphasised reference circle
th = np.linspace(0, 2 * np.pi, 300)
fig.add_trace(
    go.Scatter(
        x=90.0 * np.cos(th),
        y=90.0 * np.sin(th),
        mode="lines",
        line={"color": EQUATOR_COL, "width": 1.0},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Outer sky boundary
fig.add_trace(
    go.Scatter(
        x=R_BOUNDARY * np.cos(th),
        y=R_BOUNDARY * np.sin(th),
        mode="lines",
        line={"color": BOUNDARY_COL, "width": 1.2},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Ecliptic - amber dashed great circle (23.44 deg inclined to the equator)
ecl_lon = np.linspace(0, 360, 361)
obliquity = np.radians(23.44)
ecl_ra = np.degrees(np.arctan2(np.sin(np.radians(ecl_lon)) * np.cos(obliquity), np.cos(np.radians(ecl_lon)))) / 15.0
ecl_dec = np.degrees(np.arcsin(np.sin(np.radians(ecl_lon)) * np.sin(obliquity)))
ecl_x, ecl_y = project(ecl_ra % 24, ecl_dec)
fig.add_trace(
    go.Scatter(
        x=ecl_x,
        y=ecl_y,
        mode="lines",
        line={"color": ECLIPTIC_COL, "width": 1.4, "dash": "dash"},
        name="Ecliptic",
        hoverinfo="skip",
        showlegend=True,
    )
)

# Constellation stick-figure lines (projected, single trace with separators)
line_x, line_y = [], []
for s1, partners in zip(df[STAR], df[LINKS], strict=True):
    for s2 in partners if isinstance(partners, (tuple, list)) else ():
        if s2 in position:
            line_x.extend([float(position[s1][0]), float(position[s2][0]), None])
            line_y.extend([float(position[s1][1]), float(position[s2][1]), None])

fig.add_trace(
    go.Scatter(
        x=line_x, y=line_y, mode="lines", line={"color": LINE_COL, "width": 1.2}, hoverinfo="skip", showlegend=False
    )
)

# Stars - size encodes magnitude
fig.add_trace(
    go.Scatter(
        x=star_x,
        y=star_y,
        mode="markers",
        marker={"size": sizes, "color": STAR_COL, "opacity": 0.95, "line": {"width": 0}},
        text=[
            f"{name}<br>Mag {m:.2f}" + (f"<br>{CONSTELLATION_NAMES.get(abbr, abbr)}" if isinstance(abbr, str) else "")
            for name, m, abbr in zip(star_names, mag, df[CONSTELLATION], strict=True)
        ],
        hoverinfo="text",
        showlegend=False,
    )
)

# Legend keys for the marker size scale (magnitude)
for key_mag in (0, 2, 4):
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"size": float(mag_size(key_mag, mag_min, mag_max)), "color": STAR_COL},
            name=f"Mag {key_mag}",
        )
    )

# Annotations: constellation labels, grid labels, brightest-star labels
ann = []
units_per_px = 2 * (R_BOUNDARY + 14) / PLOT_PX
star_r = sizes / 2 * units_per_px + 0.5  # dot radii in data units

# Obstacles a label must stay clear of: star dots, stick-figure lines, placed labels
seg_x1, seg_x2 = np.array(line_x[0::3], dtype=float), np.array(line_x[1::3], dtype=float)
seg_y1, seg_y2 = np.array(line_y[0::3], dtype=float), np.array(line_y[1::3], dtype=float)
t = np.linspace(0, 1, 14)
edge_x = (seg_x1[:, None] * (1 - t) + seg_x2[:, None] * t).ravel()
edge_y = (seg_y1[:, None] * (1 - t) + seg_y2[:, None] * t).ravel()
boxes = []  # (centre x, centre y, width, height) of every placed label


def clash(cx, cy, w, h):
    dots = np.sum((np.abs(star_x - cx) < w / 2 + star_r) & (np.abs(star_y - cy) < h / 2 + star_r))
    lines = np.sum((np.abs(edge_x - cx) < w / 2) & (np.abs(edge_y - cy) < h / 2))
    labels = sum(abs(bx - cx) < (bw + w) / 2 and abs(by - cy) < (bh + h) / 2 for bx, by, bw, bh in boxes)
    outside = max(0.0, np.hypot(cx, cy) + w / 2 - (R_BOUNDARY - 2))
    return 400 * dots + lines + 1500 * labels + 20 * outside


# Declination ring labels (placed along a clear gap between spokes)
for dec_ring in DEC_RINGS:
    rr = 90.0 - dec_ring
    a = np.radians(135)
    dec_label = f"{dec_ring:+d}°" if dec_ring != 0 else "0°"
    ann.append(
        {
            "x": float(rr * np.sin(a)),
            "y": float(rr * np.cos(a)),
            "text": dec_label,
            "showarrow": False,
            "font": {"size": 11, "color": INK_MUTED, "family": "Arial"},
        }
    )
    boxes.append((rr * np.sin(a), rr * np.cos(a), 6 * 11 * units_per_px, 14 * units_per_px))

# North Celestial Pole marker at the centre
ann.append(
    {"x": 0, "y": -7, "text": "NCP", "showarrow": False, "font": {"size": 10.5, "color": INK_MUTED, "family": "Arial"}}
)
boxes.append((0.0, -7.0, 4 * 10.5 * units_per_px, 14 * units_per_px))

# Right-ascension labels sit outside the rim; reserve their boxes
for h in range(0, 24, 2):
    a = np.radians(h * 15)
    boxes.append(((R_BOUNDARY + 6) * np.sin(a), (R_BOUNDARY + 6) * np.cos(a), 4 * 10 * units_per_px, 14 * units_per_px))

# Label specs: brightest stars first (anchored on their dot), then every constellation
# name (anchored on the centroid of its stars)
specs = []
groups = {
    abbr: np.flatnonzero((df[CONSTELLATION] == abbr).fillna(False).to_numpy(dtype=bool))
    for abbr in df[CONSTELLATION].dropna().unique()
}
for abbr in groups:
    members = groups[abbr]
    specs.append(
        (
            CONSTELLATION_NAMES.get(abbr, abbr),
            float(np.nanmean(star_x[members])),
            float(np.nanmean(star_y[members])),
            11,
            INK_SOFT,
            0.0,
        )
    )

for i, name in enumerate(star_names):
    if mag[i] < LABEL_MAG:
        specs.append((name, float(star_x[i]), float(star_y[i]), 10, INK, float(star_r[i])))
angles = np.radians(np.arange(0, 360, 15))
for text, ax, ay, fs, color, r0 in specs:
    w, h = (len(text) * 0.54 * fs + 3) * units_per_px, 1.35 * fs * units_per_px
    candidates = [(0.0, 0.0)] if r0 == 0 else []
    for extra in np.arange(0, 50, 2.0):
        for ang in angles:
            candidates.append((np.cos(ang) * (w / 2 + r0 + extra), np.sin(ang) * (h / 2 + r0 + extra)))
    costs = [clash(ax + ox, ay + oy, w, h) + DIST_PENALTY * np.hypot(ox, oy) for ox, oy in candidates]
    ox, oy = candidates[int(np.argmin(costs))]
    boxes.append((ax + ox, ay + oy, w, h))
    ann.append(
        {
            "x": float(ax + ox),
            "y": float(ay + oy),
            "text": text,
            "showarrow": False,
            "font": {"size": fs, "color": color, "family": "Arial"},
        }
    )

# Right-ascension labels around the outer rim
for h in range(0, 24, 2):
    a = np.radians(h * 15)
    ann.append(
        {
            "x": float((R_BOUNDARY + 6) * np.sin(a)),
            "y": float((R_BOUNDARY + 6) * np.cos(a)),
            "text": f"{h}h",
            "showarrow": False,
            "font": {"size": 10, "color": INK_SOFT, "family": "Arial"},
        }
    )

axis_off = {"visible": False, "showgrid": False, "zeroline": False, "range": [-(R_BOUNDARY + 14), R_BOUNDARY + 14]}

fig.update_layout(
    title={
        "text": "star-chart-constellation · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK, "family": "Arial"},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={**axis_off, "scaleanchor": "y", "scaleratio": 1},
    yaxis=dict(axis_off),
    margin={"l": 40, "r": 40, "t": 70, "b": 90},
    annotations=ann,
    legend={
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.02,
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT, "family": "Arial"},
    },
)

# Save - square 2400 x 2400 (600 x 600 @ scale 4)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
