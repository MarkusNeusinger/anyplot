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
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
SKY_BG = "#FFFDF6" if THEME == "light" else "#0F1117"  # sky disc: atlas paper in light, night sky in dark
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ANYPLOT_AMBER = "#DDCC77"  # warning/caution anchor, reused here for the Sun's ecliptic path

# Imprint sequential ramp for marks (stops per theme); the brightest stars take the high end
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
star_cmap = imprint_seq.reversed()  # low magnitude (bright) -> high end of the ramp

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
        "font.family": "sans-serif",
    },
)

# Constants
SIZE_BRIGHTEST = 170  # marker area (pt^2) of the brightest star; each magnitude step scales it by 10**-0.2
SIZE_FAINTEST = 5  # floor so the faintest stars stay visible
BRIGHT_MAG = 1.0  # stars brighter than this get their own name label
EPSILON = 23.44  # obliquity of the ecliptic (degrees)
NGP_RA, NGP_DEC = 192.86, 27.13  # north galactic pole (degrees), defines the Milky Way plane
DEC_LABEL_RA = 21.0  # meridian (hours) along which the declination rings are labelled


def project(ra_h, dec_deg):
    """Azimuthal equidistant projection about the north celestial pole; RA grows counter-clockwise."""
    r = 90 - np.asarray(dec_deg, dtype=float)
    angle = np.radians(90 + np.asarray(ra_h, dtype=float) * 15)
    return r * np.cos(angle), r * np.sin(angle)


# Columns: set these to your table's column names
STAR = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAG = "Apparent magnitude"  # role: magnitude
CONSTELLATION = "Constellation"  # role: constellation
LINKS = "Links"  # role: links

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

constellation_names = {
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
    "Per": "Perseus",
    "Aur": "Auriga",
    "CMa": "Canis Major",
    "And": "Andromeda",
    "Peg": "Pegasus",
    "Ari": "Aries",
    "Crv": "Corvus",
}

# (name, RA in hours, Dec in degrees, apparent magnitude, IAU constellation)
catalogue = [
    ("Betelgeuse", 5.92, 7.41, 0.42, "Ori"),
    ("Rigel", 5.24, -8.20, 0.13, "Ori"),
    ("Bellatrix", 5.42, 6.35, 1.64, "Ori"),
    ("Mintaka", 5.53, -0.30, 2.23, "Ori"),
    ("Alnilam", 5.60, -1.20, 1.69, "Ori"),
    ("Alnitak", 5.68, -1.94, 1.77, "Ori"),
    ("Saiph", 5.80, -9.67, 2.09, "Ori"),
    ("Dubhe", 11.06, 61.75, 1.79, "UMa"),
    ("Merak", 11.03, 56.38, 2.37, "UMa"),
    ("Phecda", 11.90, 53.69, 2.44, "UMa"),
    ("Megrez", 12.26, 57.03, 3.31, "UMa"),
    ("Alioth", 12.90, 55.96, 1.77, "UMa"),
    ("Mizar", 13.40, 54.93, 2.27, "UMa"),
    ("Alkaid", 13.79, 49.31, 1.86, "UMa"),
    ("Polaris", 2.53, 89.26, 1.98, "UMi"),
    ("Yildun", 17.54, 86.59, 4.36, "UMi"),
    ("Epsilon UMi", 16.77, 82.04, 4.23, "UMi"),
    ("Zeta UMi", 15.73, 77.79, 4.32, "UMi"),
    ("Eta UMi", 16.29, 75.76, 4.95, "UMi"),
    ("Pherkad", 15.35, 71.83, 3.00, "UMi"),
    ("Kochab", 14.85, 74.16, 2.08, "UMi"),
    ("Schedar", 0.68, 56.54, 2.23, "Cas"),
    ("Caph", 0.15, 59.15, 2.27, "Cas"),
    ("Gamma Cas", 0.95, 60.72, 2.47, "Cas"),
    ("Ruchbah", 1.36, 60.24, 2.68, "Cas"),
    ("Segin", 1.91, 63.67, 3.37, "Cas"),
    ("Alderamin", 21.31, 62.59, 2.51, "Cep"),
    ("Alfirk", 21.48, 70.56, 3.23, "Cep"),
    ("Errai", 23.66, 77.63, 3.21, "Cep"),
    ("Iota Cep", 22.83, 66.20, 3.52, "Cep"),
    ("Regulus", 10.14, 11.97, 1.35, "Leo"),
    ("Denebola", 11.82, 14.57, 2.14, "Leo"),
    ("Algieba", 10.33, 19.84, 2.28, "Leo"),
    ("Zosma", 11.24, 20.52, 2.56, "Leo"),
    ("Chertan", 11.24, 15.43, 3.34, "Leo"),
    ("Eta Leo", 10.12, 16.76, 3.52, "Leo"),
    ("Spica", 13.42, -11.16, 0.97, "Vir"),
    ("Porrima", 12.69, -1.45, 2.74, "Vir"),
    ("Vindemiatrix", 13.04, 10.96, 2.83, "Vir"),
    ("Zavijava", 11.84, 1.76, 3.59, "Vir"),
    ("Heze", 13.58, -0.60, 3.38, "Vir"),
    ("Deneb", 20.69, 45.28, 1.25, "Cyg"),
    ("Sadr", 20.37, 40.26, 2.23, "Cyg"),
    ("Gienah Cyg", 20.77, 33.97, 2.46, "Cyg"),
    ("Delta Cyg", 19.75, 45.13, 2.87, "Cyg"),
    ("Albireo", 19.51, 27.96, 3.08, "Cyg"),
    ("Pollux", 7.76, 28.03, 1.14, "Gem"),
    ("Castor", 7.58, 31.89, 1.58, "Gem"),
    ("Alhena", 6.63, 16.40, 1.93, "Gem"),
    ("Wasat", 7.07, 21.98, 3.53, "Gem"),
    ("Mebsuta", 6.73, 25.13, 2.98, "Gem"),
    ("Tejat", 6.38, 22.51, 2.88, "Gem"),
    ("Aldebaran", 4.60, 16.51, 0.85, "Tau"),
    ("Elnath", 5.44, 28.61, 1.65, "Tau"),
    ("Alcyone", 3.79, 24.11, 2.87, "Tau"),
    ("Tianguan", 5.63, 21.14, 3.00, "Tau"),
    ("Lambda Tau", 4.01, 12.49, 3.47, "Tau"),
    ("Vega", 18.62, 38.78, 0.03, "Lyr"),
    ("Sheliak", 18.83, 33.36, 3.45, "Lyr"),
    ("Sulafat", 18.98, 32.69, 3.24, "Lyr"),
    ("Delta2 Lyr", 18.91, 36.90, 4.30, "Lyr"),
    ("Altair", 19.85, 8.87, 0.77, "Aql"),
    ("Tarazed", 19.77, 10.61, 2.72, "Aql"),
    ("Alshain", 19.92, 6.41, 3.71, "Aql"),
    ("Antares", 16.49, -26.43, 0.96, "Sco"),
    ("Shaula", 17.56, -37.10, 1.63, "Sco"),
    ("Sargas", 17.62, -43.00, 1.87, "Sco"),
    ("Dschubba", 16.01, -22.62, 2.32, "Sco"),
    ("Graffias", 16.09, -19.81, 2.62, "Sco"),
    ("Epsilon Sco", 16.84, -34.29, 2.29, "Sco"),
    ("Mu1 Sco", 16.86, -38.05, 3.04, "Sco"),
    ("Kaus Australis", 18.40, -34.38, 1.85, "Sgr"),
    ("Nunki", 18.92, -26.30, 2.02, "Sgr"),
    ("Ascella", 19.04, -29.88, 2.60, "Sgr"),
    ("Kaus Media", 18.35, -29.83, 2.70, "Sgr"),
    ("Kaus Borealis", 18.47, -25.42, 2.81, "Sgr"),
    ("Alnasl", 18.10, -30.42, 2.99, "Sgr"),
    ("Phi Sgr", 18.76, -26.99, 3.17, "Sgr"),
    ("Tau Sgr", 19.12, -27.67, 3.32, "Sgr"),
    ("Arcturus", 14.26, 19.18, -0.05, "Boo"),
    ("Izar", 14.75, 27.07, 2.37, "Boo"),
    ("Muphrid", 13.91, 18.40, 2.68, "Boo"),
    ("Nekkar", 15.03, 40.39, 3.50, "Boo"),
    ("Mirfak", 3.41, 49.86, 1.79, "Per"),
    ("Algol", 3.14, 40.96, 2.12, "Per"),
    ("Zeta Per", 3.90, 31.88, 2.85, "Per"),
    ("Epsilon Per", 3.96, 40.01, 2.89, "Per"),
    ("Delta Per", 3.72, 47.79, 3.01, "Per"),
    ("Capella", 5.28, 46.00, 0.08, "Aur"),
    ("Menkalinan", 5.99, 44.95, 1.90, "Aur"),
    ("Theta Aur", 5.99, 37.21, 2.62, "Aur"),
    ("Iota Aur", 4.95, 33.17, 2.69, "Aur"),
    ("Sirius", 6.75, -16.72, -1.46, "CMa"),
    ("Adhara", 6.98, -28.97, 1.50, "CMa"),
    ("Wezen", 7.14, -26.39, 1.84, "CMa"),
    ("Mirzam", 6.38, -17.96, 1.98, "CMa"),
    ("Aludra", 7.40, -29.30, 2.45, "CMa"),
    ("Alpheratz", 0.14, 29.09, 2.06, "And"),
    ("Mirach", 1.16, 35.62, 2.05, "And"),
    ("Almach", 2.06, 42.33, 2.17, "And"),
    ("Markab", 23.08, 15.21, 2.49, "Peg"),
    ("Scheat", 23.06, 28.08, 2.42, "Peg"),
    ("Algenib", 0.22, 15.18, 2.83, "Peg"),
    ("Enif", 21.74, 9.88, 2.39, "Peg"),
    ("Hamal", 2.12, 23.46, 2.00, "Ari"),
    ("Sheratan", 1.91, 20.81, 2.64, "Ari"),
    ("Mesarthim", 1.89, 19.29, 3.88, "Ari"),
    ("Gienah Crv", 12.26, -17.54, 2.59, "Crv"),
    ("Kraz", 12.57, -23.40, 2.65, "Crv"),
    ("Algorab", 12.50, -16.52, 2.95, "Crv"),
    ("Minkar", 12.17, -22.62, 3.02, "Crv"),
]

# Constellation stick-figure edges (pairs of star names)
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
    ("Nunki", "Ascella"),
    ("Ascella", "Kaus Australis"),
    ("Ascella", "Tau Sgr"),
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
    ("Markab", "Enif"),
    ("Hamal", "Sheratan"),
    ("Sheratan", "Mesarthim"),
    ("Gienah Crv", "Algorab"),
    ("Algorab", "Kraz"),
    ("Kraz", "Minkar"),
    ("Minkar", "Gienah Crv"),
]
links_of = {}
for first, second in edges:
    links_of.setdefault(first, []).append(second)

df = pd.DataFrame(catalogue, columns=[STAR, RA, DEC, MAG, CONSTELLATION])
df[CONSTELLATION] = df[CONSTELLATION].map(constellation_names)
df[LINKS] = df[STAR].map(lambda name: ";".join(links_of.get(name, [])) or None)

# Fainter field stars (mag 3.5-5.5), spread evenly over the part of the sky the chart shows
n_field = 260
field = pd.DataFrame(
    {
        STAR: [f"Field {i}" for i in range(n_field)],
        RA: np.random.uniform(0, 24, n_field),
        DEC: np.degrees(np.arcsin(np.random.uniform(np.sin(np.radians(-50)), 1, n_field))),
        MAG: np.random.uniform(3.5, 5.5, n_field),
        CONSTELLATION: None,
        LINKS: None,
    }
)
df = pd.concat([df, field], ignore_index=True)

# Plot: reads only df and the constants above
stars = df.dropna(subset=[RA, DEC, MAG]).sort_values(
    MAG, ascending=False, ignore_index=True
)  # faintest first; rows without a position or magnitude cannot be drawn
x_star, y_star = project(stars[RA], stars[DEC])
mag_lo, mag_hi = stars[MAG].min(), stars[MAG].max()
sizes = np.maximum(SIZE_BRIGHTEST * 10 ** (-0.2 * (stars[MAG] - mag_lo)), SIZE_FAINTEST)
r_max = (90 - stars[DEC].min()) + 3  # rim of the chart, a little beyond the southernmost star
in_figure = stars[CONSTELLATION].notna()

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
ax.set_aspect("equal")
rim = r_max + 17
ax.set_xlim(-rim, rim)
ax.set_ylim(-rim, rim)
sky = Circle((0, 0), r_max, facecolor=SKY_BG, edgecolor="none", zorder=0)
ax.add_patch(sky)


def clipped(artist):
    artist.set_clip_path(sky)
    return artist


# Milky Way: the galactic plane as a faint band, ten degrees either side
ra_plane = np.linspace(0, 24, 361)
dec_plane = np.degrees(np.arctan(-np.cos(np.radians(ra_plane * 15 - NGP_RA)) / np.tan(np.radians(NGP_DEC))))
outer = np.column_stack(project(ra_plane, dec_plane - 10))
inner = np.column_stack(project(ra_plane, dec_plane + 10))
band = Path.make_compound_path(Path(outer, closed=True), Path(inner[::-1], closed=True))
clipped(ax.add_patch(PathPatch(band, facecolor=INK_MUTED, edgecolor="none", alpha=0.14, zorder=1)))

# Coordinate grid: declination rings every 15 degrees, right ascension meridians every 2 hours
for dec_ring in range(-45, 90, 15):
    ax.add_patch(
        Circle((0, 0), 90 - dec_ring, fill=False, edgecolor=INK, linewidth=0.4, alpha=0.14, zorder=1, clip_path=sky)
    )
for ra_line in range(0, 24, 2):
    gx, gy = project(np.full(2, ra_line), [90, 90 - r_max])
    ax.plot(gx, gy, color=INK, linewidth=0.4, alpha=0.14, zorder=1)
    tx, ty = project(ra_line, 90 - (r_max + 7))
    ax.text(tx, ty, f"{ra_line}h", ha="center", va="center", fontsize=8, color=INK_SOFT)

# Ecliptic (the Sun's apparent path) as a dashed amber curve
ecl_ra = np.linspace(0, 24, 361)
ecl_dec = np.degrees(np.arctan(np.tan(np.radians(EPSILON)) * np.sin(np.radians(ecl_ra * 15))))
ex, ey = project(ecl_ra, ecl_dec)
ax.plot(ex, ey, color=ANYPLOT_AMBER, linewidth=1.2, linestyle=(0, (5, 3)), alpha=0.9, zorder=2)

# Constellation stick figures: thin, semi-transparent lines between exactly the linked pairs
position = {name: (x, y) for name, x, y in zip(stars[STAR], x_star, y_star, strict=True)}
for name, links in zip(stars[STAR], stars[LINKS], strict=True):
    if isinstance(links, str):
        for other in links.split(";"):
            if other in position:
                ax.plot(
                    [position[name][0], position[other][0]],
                    [position[name][1], position[other][1]],
                    color=INK_SOFT,
                    linewidth=0.9,
                    alpha=0.6,
                    zorder=3,
                )

# Every star on one magnitude scale: size and colour both fall with magnitude
sns.scatterplot(
    x=x_star,
    y=y_star,
    hue=stars[MAG],
    hue_norm=(mag_lo, mag_hi),
    palette=star_cmap,
    s=sizes,
    edgecolor=SKY_BG,
    linewidth=0.3,
    legend=False,
    ax=ax,
    zorder=4,
)

# Sky boundary on top of the band and the grid
ax.add_patch(Circle((0, 0), r_max, fill=False, edgecolor=INK_SOFT, linewidth=1.0, zorder=5))

# Declination labels along one meridian
dec_labels = []
for dec_tick in range(-30, 90, 30):
    lx, ly = project(DEC_LABEL_RA, dec_tick)
    label = ax.text(
        lx,
        ly,
        f"{dec_tick:+d}°" if dec_tick else "0°",
        ha="center",
        va="center",
        fontsize=7.5,
        color=INK_SOFT,
        zorder=5,
        path_effects=[pe.withStroke(linewidth=2.0, foreground=SKY_BG)],
    )
    dec_labels.append(label)

# Magnitude colour bar (brightest at the top)
cbar = fig.colorbar(
    ScalarMappable(cmap=star_cmap, norm=Normalize(vmin=mag_lo, vmax=mag_hi)),
    ax=ax,
    fraction=0.035,
    pad=0.02,
    shrink=0.55,
)
cbar.set_label(MAG, fontsize=10, color=INK)
cbar.ax.invert_yaxis()
cbar.ax.tick_params(labelsize=8, color=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Style
ax.set_xticks([])
ax.set_yticks([])
sns.despine(ax=ax, left=True, bottom=True)
ax.set_xlabel(f"{RA}, around the rim", fontsize=10, color=INK)
ax.set_ylabel(f"{DEC}, rings from +90° at the centre", fontsize=10, color=INK)
ax.set_title(
    "star-chart-constellation · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=22
)
ax.text(
    0.5,
    1.012,
    "Azimuthal equidistant projection about the north celestial pole · ecliptic dashed, Milky Way shaded",
    transform=ax.transAxes,
    fontsize=7.5,
    color=INK_MUTED,
    ha="center",
    va="bottom",
)
plt.tight_layout()

# Labels: each name takes the free spot closest to its anchor (clear of stars and of the labels placed before)
renderer = fig.canvas.get_renderer()
star_px = ax.transData.transform(np.column_stack([x_star, y_star]))
star_radius = np.sqrt(sizes.to_numpy()) / 2 * fig.dpi / 72
taken = [label.get_window_extent(renderer) for label in dec_labels]


def place(anchor, text, offsets, **kwargs):
    best, best_score = None, np.inf
    for dx, dy in offsets:
        ha = "center" if abs(dx) < 1 else ("left" if dx > 0 else "right")
        va = "center" if abs(dy) < 1 else ("bottom" if dy > 0 else "top")
        note = ax.annotate(text, anchor, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va, **kwargs)
        box = note.get_window_extent(renderer)
        near = (
            (star_px[:, 0] > box.x0 - star_radius)
            & (star_px[:, 0] < box.x1 + star_radius)
            & (star_px[:, 1] > box.y0 - star_radius)
            & (star_px[:, 1] < box.y1 + star_radius)
        )
        centre = ax.transData.inverted().transform([(box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2])
        score = (
            0.4 * (star_radius[near] / 10 + 1).sum()
            + 100 * sum(box.padded(10, 6).overlaps(other) for other in taken)
            + 100 * (np.hypot(*centre) > r_max - 4)
            + 0.3 * np.hypot(dx, dy)
        )
        if score < best_score:
            if best is not None:
                best[0].remove()
            best, best_score = (note, box), score
        else:
            note.remove()
    taken.append(best[1])


ring = np.radians(np.arange(0, 360, 45))
star_offsets = [(r * np.cos(a), r * np.sin(a)) for r in (9, 15) for a in ring]
constellation_offsets = [(0, 0)] + [
    (r * np.cos(a), r * np.sin(a)) for r in (8, 14, 20) for a in np.radians(np.arange(0, 360, 30))
]
halo = [pe.withStroke(linewidth=2.2, foreground=SKY_BG)]

for _, star in stars[stars[MAG] < BRIGHT_MAG].iterrows():
    place(
        (position[star[STAR]]),
        star[STAR],
        star_offsets,
        fontsize=7.5,
        color=INK,
        fontweight="medium",
        path_effects=halo,
        zorder=6,
    )

for name, group in stars[in_figure].groupby(CONSTELLATION, sort=False):
    gx, gy = project(group[RA], group[DEC])
    place(
        (gx.mean(), gy.mean()),
        name,
        constellation_offsets,
        fontsize=7.5,
        color=INK_SOFT,
        fontweight="bold",
        fontstyle="italic",
        path_effects=halo,
        zorder=6,
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
