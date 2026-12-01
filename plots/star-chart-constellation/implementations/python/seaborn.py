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

# Imprint palette (canonical order); the magnitude scale below uses the Imprint sequential ramp
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks: light theme = dark stars on a light ground (printed atlas),
# dark theme = pale stars on a dark sky. Reversed so that brighter stars take the stronger end.
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS).reversed()

# Constants
SKY_EDGE_DEC = -50  # declination of the circular sky boundary
GRID_RA_STEP = 2  # hours between right-ascension meridians
GRID_DEC_STEP = 15  # degrees between declination circles
LABEL_MAG = 1.0  # stars brighter than this get their name printed
RA_LABEL_MERIDIAN = 23  # the meridian that carries the declination tick labels


def project(ra_hours, dec_deg):
    """Azimuthal equidistant projection about the north celestial pole, seen from inside the sky."""
    radius = 90 - np.asarray(dec_deg, dtype=float)
    theta = np.radians(np.asarray(ra_hours, dtype=float) * 15)
    return -radius * np.sin(theta), radius * np.cos(theta)


# Columns: set these to your table's column names
STAR = "Star"  # role: star_id
RA = "Right ascension (h)"  # role: ra
DEC = "Declination (°)"  # role: dec
MAG = "Apparent magnitude"  # role: magnitude
CONSTELLATION = "Constellation (IAU)"  # role: constellation
CONSTELLATION_NAME = "Constellation name"  # role: extra
LINKS = "Linked to"  # role: edges

# Data: replace this block with your own star table, for example df = pd.read_csv("stars.csv").
# LINKS holds the stick-figure edges: the star names this star is joined to, separated by ";"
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
    # Cassiopeia
    "Schedar": (0.68, 56.54, 2.23, "Cas"),
    "Caph": (0.15, 59.15, 2.27, "Cas"),
    "Gamma Cas": (0.95, 60.72, 2.47, "Cas"),
    "Ruchbah": (1.36, 60.24, 2.68, "Cas"),
    "Segin": (1.91, 63.67, 3.37, "Cas"),
    # Leo
    "Regulus": (10.14, 11.97, 1.35, "Leo"),
    "Denebola": (11.82, 14.57, 2.14, "Leo"),
    "Algieba": (10.33, 19.84, 2.28, "Leo"),
    "Zosma": (11.24, 20.52, 2.56, "Leo"),
    "Chertan": (11.24, 15.43, 3.34, "Leo"),
    "Eta Leo": (10.12, 16.76, 3.52, "Leo"),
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
}

constellation_names = {
    "Ori": "Orion",
    "UMa": "Ursa Major",
    "Cas": "Cassiopeia",
    "Leo": "Leo",
    "Cyg": "Cygnus",
    "Gem": "Gemini",
    "Tau": "Taurus",
    "Lyr": "Lyra",
    "Aql": "Aquila",
    "Sco": "Scorpius",
    "Boo": "Boötes",
    "Per": "Perseus",
    "Aur": "Auriga",
    "CMa": "Canis Major",
    "And": "Andromeda",
}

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
    ("Caph", "Schedar"),
    ("Schedar", "Gamma Cas"),
    ("Gamma Cas", "Ruchbah"),
    ("Ruchbah", "Segin"),
    ("Regulus", "Eta Leo"),
    ("Eta Leo", "Algieba"),
    ("Algieba", "Zosma"),
    ("Zosma", "Denebola"),
    ("Regulus", "Chertan"),
    ("Chertan", "Denebola"),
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
]
links = {name: [b for a, b in edges if a == name] for name in stars}

# Fainter background stars (mag 3.5-5.5) belong to no constellation: an empty abbreviation
n_bg = 200
star_names = list(stars)
df = pd.DataFrame(
    {
        STAR: star_names + [f"BG{i}" for i in range(n_bg)],
        RA: [stars[s][0] for s in star_names] + list(np.random.uniform(0, 24, n_bg)),
        DEC: [stars[s][1] for s in star_names] + list(np.random.uniform(-45, 70, n_bg)),
        MAG: [stars[s][2] for s in star_names] + list(np.random.uniform(3.5, 5.5, n_bg)),
        CONSTELLATION: [stars[s][3] for s in star_names] + [""] * n_bg,
        CONSTELLATION_NAME: [constellation_names[stars[s][3]] for s in star_names] + [""] * n_bg,
        LINKS: [";".join(links[s]) for s in star_names] + [""] * n_bg,
    }
)

# Plot: reads only df and the constants above
df["x"], df["y"] = project(df[RA], df[DEC])
in_figure = df[CONSTELLATION].fillna("").astype(str) != ""
mag_min, mag_max = df[MAG].min(), df[MAG].max()
faint_mag_lo, faint_mag_hi = df.loc[~in_figure, MAG].min(), df.loc[~in_figure, MAG].max()

# Invert magnitude for sizing: brighter stars (lower mag) -> larger markers
df["size"] = np.interp(df[MAG], [mag_min, mag_max], [120, 7])
df.loc[~in_figure, "size"] = np.interp(df.loc[~in_figure, MAG], [faint_mag_lo, faint_mag_hi], [22, 4])
figure_stars = df[in_figure]
field_stars = df[~in_figure]
position = figure_stars.set_index(STAR)[["x", "y"]]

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

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
sky_radius = 90 - SKY_EDGE_DEC
ax.add_patch(Circle((0, 0), sky_radius, facecolor=ELEVATED_BG, edgecolor=INK_SOFT, linewidth=1.2, zorder=0))

# Milky Way: a faint ring-shaped band between two declination curves around the galactic plane
mw_ra = np.linspace(0, 24, 241)
mw_center = 25 * np.sin(np.radians(mw_ra * 15 - 80)) + 5
outer = np.column_stack(project(mw_ra, mw_center - 18))
inner = np.column_stack(project(mw_ra, mw_center + 18))[::-1]
band = Path(
    np.vstack([outer, inner]),
    [Path.MOVETO] + [Path.LINETO] * (len(outer) - 1) + [Path.MOVETO] + [Path.LINETO] * (len(inner) - 1),
)
ax.add_patch(PathPatch(band, facecolor=INK_MUTED, edgecolor="none", alpha=0.12, zorder=0.5))

# Coordinate grid in the same projection: RA meridians and Dec circles
grid_dec = np.arange(SKY_EDGE_DEC + 5, 90, GRID_DEC_STEP)
for hour in range(0, 24, GRID_RA_STEP):
    gx, gy = project([hour, hour], [90, SKY_EDGE_DEC])
    ax.plot(gx, gy, color=INK, linewidth=0.4, alpha=0.14, zorder=0.6)
    lx, ly = project(hour, SKY_EDGE_DEC - 9)
    ax.text(lx, ly, f"{hour}h", ha="center", va="center", fontsize=9, color=INK_SOFT)
ring_ra = np.linspace(0, 24, 241)
for dec in grid_dec:
    gx, gy = project(ring_ra, np.full_like(ring_ra, dec))
    ax.plot(gx, gy, color=INK, linewidth=0.4, alpha=0.14, zorder=0.6)
    lx, ly = project(RA_LABEL_MERIDIAN, dec)
    ax.annotate(
        f"{dec:+d}°",
        (lx, ly),
        xytext=(3, 0),
        textcoords="offset points",
        fontsize=7,
        color=INK_SOFT,
        va="center",
        path_effects=[pe.withStroke(linewidth=2, foreground=ELEVATED_BG)],
        zorder=1,
    )

# Ecliptic (the Sun's apparent path) as a dashed amber curve
ecl_ra = np.linspace(0, 24, 300)
ex, ey = project(ecl_ra, 23.44 * np.sin(np.radians(ecl_ra * 15 - 90)))
ax.plot(ex, ey, color=ANYPLOT_AMBER, linewidth=1.3, linestyle="--", alpha=0.85, zorder=1)

# Constellation stick figures (thin, semi-transparent) with a soft glow
segments = []
for star, linked in zip(figure_stars[STAR], figure_stars[LINKS].fillna("").astype(str), strict=True):
    for other in filter(None, linked.split(";")):
        if star in position.index and other in position.index:
            segments.append([position.loc[star].to_numpy(), position.loc[other].to_numpy()])
ax.add_collection(LineCollection(segments, colors=INK_SOFT, linewidths=2.6, alpha=0.14, zorder=1))
ax.add_collection(LineCollection(segments, colors=INK_SOFT, linewidths=0.9, alpha=0.6, zorder=1))

# Background field stars via seaborn
sns.scatterplot(
    data=field_stars,
    x="x",
    y="y",
    s=field_stars["size"],
    color=INK_MUTED,
    alpha=0.45,
    edgecolor="none",
    legend=False,
    ax=ax,
    zorder=2,
)

# Constellation stars via seaborn: colour encodes apparent magnitude (Imprint sequential)
sns.scatterplot(
    data=figure_stars,
    x="x",
    y="y",
    hue=MAG,
    palette=imprint_seq,
    hue_norm=(mag_min, mag_max),
    s=figure_stars["size"],
    edgecolor=PAGE_BG,
    linewidth=0.6,
    alpha=0.95,
    legend=False,
    ax=ax,
    zorder=3,
)

# Magnitude colour bar (brighter stars on the left)
cbar = fig.colorbar(
    ScalarMappable(cmap=imprint_seq, norm=Normalize(vmin=mag_min, vmax=mag_max)),
    ax=ax,
    orientation="horizontal",
    fraction=0.035,
    pad=0.07,
    aspect=40,
)
cbar.set_label(f"{MAG} (lower = brighter)", fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, color=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Constellation names at the centroid of their stars; bright stars named beside their dots
text_stroke = [pe.withStroke(linewidth=2.5, foreground=ELEVATED_BG)]
centroids = figure_stars.groupby(CONSTELLATION_NAME)[["x", "y"]].mean()
for name, row in centroids.iterrows():
    push = row[["x", "y"]].to_numpy(dtype=float)
    push = 9 * push / max(np.hypot(*push), 1e-9)  # nudge the name outward from the pole, in points
    ax.annotate(
        name,
        (row["x"], row["y"]),
        xytext=tuple(push),
        textcoords="offset points",
        fontsize=8.5,
        color=INK_SOFT,
        ha="center",
        va="center",
        fontweight="bold",
        fontstyle="italic",
        path_effects=text_stroke,
        zorder=4,
    )

for _, star in figure_stars[figure_stars[MAG] < LABEL_MAG].iterrows():
    ax.annotate(
        star[STAR],
        (star["x"], star["y"]),
        xytext=(4, 3),
        textcoords="offset points",
        fontsize=7.5,
        color=INK,
        fontweight="medium",
        path_effects=text_stroke,
        zorder=4,
    )

# Style: equal aspect keeps the sky boundary circular
rim = sky_radius + 16
ax.set_xlim(-rim, rim)
ax.set_ylim(-rim, rim)
ax.set_aspect("equal")
ax.set_xticks([])
ax.set_yticks([])
ax.set_ylabel("")
ax.set_xlabel(f"{RA} around the rim  ·  {DEC} on the {RA_LABEL_MERIDIAN}h meridian", fontsize=9, color=INK)
ax.set_title(
    "star-chart-constellation · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=22
)
ax.text(
    0.5,
    1.01,
    "Azimuthal equidistant projection  ·  Ecliptic (dashed) & Milky Way (band)",
    transform=ax.transAxes,
    fontsize=8.5,
    color=INK_MUTED,
    ha="center",
    va="bottom",
)
sns.despine(ax=ax, left=True, bottom=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
