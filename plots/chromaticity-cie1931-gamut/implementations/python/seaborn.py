"""anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Created: 2026-12-31
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Polygon


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
HALO = "#1A1A17"  # dark halo in both themes: the colored fill is bright everywhere

# Imprint palette: all eight positions, one per gamut in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
LOCUS = "locus"  # values of the layer column
GAMUT = "gamut"
WHITE_POINT = "white point"
SAMPLE = "sample"
LABEL_STEP_NM = 10  # wavelength labels every 10 nm inside the uncrowded middle of the locus
LABEL_RANGE_NM = (460, 620)
# CIE XYZ to linear sRGB (IEC 61966-2-1, D65)
XYZ_TO_SRGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])


def shoelace(pts):
    """Area of a closed polygon from its vertices."""
    return 0.5 * abs(np.dot(pts[:, 0], np.roll(pts[:, 1], 1)) - np.dot(pts[:, 1], np.roll(pts[:, 0], 1)))


# Columns: set these to your table's column names
LAYER = "Layer"  # role: layer
NAME = "Name"  # role: name
WAVELENGTH = "Wavelength (nm)"  # role: wavelength_nm
CIE_X = "CIE x"  # role: x
CIE_Y = "CIE y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("chromaticities.csv")
# Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
# Colorimetry (1968), Table 2(a), a public-domain work of the US government
locus = [
    (380, 0.1741, 0.0050),
    (385, 0.1740, 0.0050),
    (390, 0.1738, 0.0049),
    (395, 0.1736, 0.0049),
    (400, 0.1733, 0.0048),
    (405, 0.1730, 0.0048),
    (410, 0.1726, 0.0048),
    (415, 0.1721, 0.0048),
    (420, 0.1714, 0.0051),
    (425, 0.1703, 0.0058),
    (430, 0.1689, 0.0069),
    (435, 0.1669, 0.0086),
    (440, 0.1644, 0.0109),
    (445, 0.1611, 0.0138),
    (450, 0.1566, 0.0177),
    (455, 0.1510, 0.0227),
    (460, 0.1440, 0.0297),
    (465, 0.1355, 0.0399),
    (470, 0.1241, 0.0578),
    (475, 0.1096, 0.0868),
    (480, 0.0913, 0.1327),
    (485, 0.0687, 0.2007),
    (490, 0.0454, 0.2950),
    (495, 0.0235, 0.4127),
    (500, 0.0082, 0.5384),
    (505, 0.0039, 0.6548),
    (510, 0.0139, 0.7502),
    (515, 0.0389, 0.8120),
    (520, 0.0743, 0.8338),
    (525, 0.1142, 0.8262),
    (530, 0.1547, 0.8059),
    (535, 0.1929, 0.7816),
    (540, 0.2296, 0.7543),
    (545, 0.2658, 0.7243),
    (550, 0.3016, 0.6923),
    (555, 0.3373, 0.6589),
    (560, 0.3731, 0.6245),
    (565, 0.4087, 0.5896),
    (570, 0.4441, 0.5547),
    (575, 0.4788, 0.5202),
    (580, 0.5125, 0.4866),
    (585, 0.5448, 0.4544),
    (590, 0.5752, 0.4242),
    (595, 0.6029, 0.3965),
    (600, 0.6270, 0.3725),
    (605, 0.6482, 0.3514),
    (610, 0.6658, 0.3340),
    (615, 0.6801, 0.3197),
    (620, 0.6915, 0.3083),
    (625, 0.7006, 0.2993),
    (630, 0.7079, 0.2920),
    (635, 0.7140, 0.2859),
    (640, 0.7190, 0.2809),
    (645, 0.7230, 0.2770),
    (650, 0.7260, 0.2740),
    (655, 0.7283, 0.2717),
    (660, 0.7300, 0.2700),
    (665, 0.7311, 0.2689),
    (670, 0.7320, 0.2680),
    (675, 0.7327, 0.2673),
    (680, 0.7334, 0.2666),
    (685, 0.7340, 0.2660),
    (690, 0.7344, 0.2656),
    (695, 0.7346, 0.2654),
    (700, 0.7347, 0.2653),
]
others = [
    (GAMUT, "sRGB", 0.640, 0.330),
    (GAMUT, "sRGB", 0.300, 0.600),
    (GAMUT, "sRGB", 0.150, 0.060),
    (GAMUT, "Rec. 2020", 0.708, 0.292),
    (GAMUT, "Rec. 2020", 0.170, 0.797),
    (GAMUT, "Rec. 2020", 0.131, 0.046),
    (WHITE_POINT, "D65", 0.3127, 0.3290),
    # Invented chromaticities of light sources used in clinics
    (SAMPLE, "Surgical light 4500 K", 0.362, 0.366),
    (SAMPLE, "Exam lamp 3000 K", 0.437, 0.404),
    (SAMPLE, "Phototherapy blue LED", 0.148, 0.070),
    (SAMPLE, "Pulse oximeter red LED", 0.660, 0.315),
    (SAMPLE, "Retinal camera green LED", 0.200, 0.680),
    (SAMPLE, "Dental curing LED", 0.165, 0.032),
]
df = pd.concat(
    [
        pd.DataFrame(
            {
                LAYER: LOCUS,
                NAME: "Spectral locus",
                WAVELENGTH: [w for w, _, _ in locus],
                CIE_X: [x for _, x, _ in locus],
                CIE_Y: [y for _, _, y in locus],
            }
        ),
        pd.DataFrame(others, columns=[LAYER, NAME, CIE_X, CIE_Y]),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
spectral = df[df[LAYER] == LOCUS].dropna(subset=[CIE_X, CIE_Y]).sort_values(WAVELENGTH)
gamuts = df[df[LAYER] == GAMUT].dropna(subset=[CIE_X, CIE_Y])
whites = df[df[LAYER] == WHITE_POINT]
samples = df[df[LAYER] == SAMPLE]
outline = spectral[[CIE_X, CIE_Y]].to_numpy()  # Polygon closes it with the line of purples


locus_area = shoelace(outline)
x_max = max(0.8, np.nanmax(df[CIE_X]) * 1.05)
y_max = max(0.9, np.nanmax(df[CIE_Y]) * 1.05)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)

# Fill: each chromaticity at Y = 1 converted to sRGB, clipped and normalized, ending at the outline
gx, gy = np.meshgrid(np.linspace(0.001, x_max, 700), np.linspace(0.001, y_max, 700))
xyz = np.stack([gx / gy, np.ones_like(gx), (1 - gx - gy) / gy], axis=-1)
rgb = np.clip(xyz @ XYZ_TO_SRGB.T, 0, None)
rgb = rgb / np.maximum(rgb.max(axis=-1, keepdims=True), 1e-9)
rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
boundary = Polygon(outline, closed=True, facecolor="none", edgecolor=INK, linewidth=1.4, zorder=3)
ax.add_patch(boundary)
fill = ax.imshow(rgb, extent=(0.001, x_max, 0.001, y_max), origin="lower", interpolation="bilinear", zorder=1)
fill.set_clip_path(boundary)

# Spectral locus with its wavelength marks
sns.lineplot(
    data=spectral, x=CIE_X, y=CIE_Y, sort=False, estimator=None, color=INK, linewidth=1.4, ax=ax, zorder=3, legend=False
)
in_middle = spectral[WAVELENGTH].between(*LABEL_RANGE_NM) & (spectral[WAVELENGTH] % LABEL_STEP_NM == 0)
at_ends = spectral[WAVELENGTH].isin([spectral[WAVELENGTH].min(), spectral[WAVELENGTH].max()])
marked = spectral[in_middle | at_ends]
sns.scatterplot(
    data=marked, x=CIE_X, y=CIE_Y, color=INK, s=14, edgecolor=PAGE_BG, linewidth=0.4, ax=ax, zorder=5.5, legend=False
)
center = outline.mean(axis=0)
tangent = np.gradient(outline, axis=0) if len(outline) > 1 else outline  # direction of the outline at each locus point
edge_margin = 0.08  # labels this close to an axis go sideways so they stay clear of the spine
for idx, row in marked.iterrows():
    away = np.array([row[CIE_X], row[CIE_Y]]) - center
    tx, ty = tangent[spectral.index.get_loc(idx)]
    direction = np.array([ty, -tx]) / np.hypot(tx, ty)  # normal to the outline, pointing outward
    if direction @ away < 0:
        direction = -direction
    offset = direction * 7
    if row[CIE_X] < edge_margin * x_max and direction[0] < 0:
        direction = np.array([1.0, 0.0])
        offset = direction * 6
    if row[CIE_Y] < edge_margin * y_max and direction[1] < 0:
        direction = np.array([np.sign(direction[0]), 0.0])
        offset = np.array([direction[0] * 9, 2])
    ax.annotate(
        f"{row[WAVELENGTH]:.0f}",
        xy=(row[CIE_X], row[CIE_Y]),
        xytext=offset,
        textcoords="offset points",
        ha="left" if direction[0] > 0.4 else "right" if direction[0] < -0.4 else "center",
        va="bottom" if direction[1] > 0.4 else "top" if direction[1] < -0.4 else "center",
        fontsize=7.5,
        color=INK_SOFT,
        path_effects=[pe.withStroke(linewidth=2, foreground=PAGE_BG)],
        zorder=8,
    )

# Gamut triangles, closed by repeating each first primary, with a dark halo over the fill
closed = pd.concat([gamuts.iloc[:0]] + [pd.concat([g, g.iloc[[0]]]) for _, g in gamuts.groupby(NAME, sort=False)])
gamut_names = list(gamuts[NAME].unique())
coverage = {
    name: shoelace(gamuts.loc[gamuts[NAME] == name, [CIE_X, CIE_Y]].to_numpy()) / locus_area for name in gamut_names
}
closed[NAME] = closed[NAME].map(lambda name: f"{name} · {coverage[name]:.1%} of visible area")
sns.lineplot(
    data=closed,
    x=CIE_X,
    y=CIE_Y,
    hue=NAME,
    palette=IMPRINT_PALETTE[: len(gamut_names)],
    sort=False,
    estimator=None,
    linewidth=2.2,
    path_effects=[pe.Stroke(linewidth=4.2, foreground=HALO), pe.Normal()],
    ax=ax,
    zorder=5,
)

# White point and invented samples
halo_text = [pe.withStroke(linewidth=2.2, foreground=PAGE_BG)]
sns.scatterplot(
    data=whites,
    x=CIE_X,
    y=CIE_Y,
    marker="P",
    s=110,
    color="#FFFFFF",
    edgecolor=HALO,
    linewidth=1.2,
    label="White point",
    ax=ax,
    zorder=6,
)
sns.scatterplot(
    data=samples,
    x=CIE_X,
    y=CIE_Y,
    marker="o",
    s=46,
    color=INK,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    label="Samples (invented)",
    ax=ax,
    zorder=6,
)
LED_SUFFIX = "LED"  # names ending in this sit outside the horseshoe, on a leader line
# Where each LED name goes, in data coordinates: (x, y, horizontal alignment, leader start on the text box)
led_spots = {
    "Retinal camera green LED": (0.42, 0.70, "left", (0.0, 0.5)),
    "Pulse oximeter red LED": (0.67, 0.13, "center", (0.5, 1.0)),
    "Phototherapy blue LED": (0.36, 0.045, "left", (0.0, 0.5)),
    "Dental curing LED": (0.33, 0.010, "left", (0.0, 0.5)),
}
# The green LED's leader bows upward so it passes above the 550 nm mark and its label
BOWED = {"Retinal camera green LED": {"connectionstyle": "arc3,rad=-0.5"}}
leader = {"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.8, "shrinkA": 1, "shrinkB": 3}
for _, row in pd.concat([whites, samples]).iterrows():
    name = row[NAME]
    if name.endswith(LED_SUFFIX):
        text_x, text_y, ha, relpos = led_spots[name]
        ax.annotate(
            name,
            xy=(row[CIE_X], row[CIE_Y]),
            xytext=(text_x, text_y),
            textcoords="data",
            ha=ha,
            va="center",
            fontsize=8,
            color=INK,
            arrowprops={**leader, "relpos": relpos, **BOWED.get(name, {})},
            zorder=7,
        )
    else:
        # Temperature names break before the number ("Exam lamp / 3000 K"); both labels sit right beside their points
        label = name.rsplit(" ", 2)[0] + "\n" + name.split()[-2] + " K" if name.endswith(" K") else name
        ax.annotate(
            label,
            xy=(row[CIE_X], row[CIE_Y]),
            xytext=(7, 4) if row[LAYER] == WHITE_POINT else (-8, 7) if row[CIE_Y] > 0.39 else (8, 0),
            textcoords="offset points",
            ha="right" if row[CIE_Y] > 0.39 and row[LAYER] != WHITE_POINT else "left",
            va="baseline" if row[LAYER] == WHITE_POINT else "center",
            fontsize=8,
            color=INK,
            path_effects=halo_text,
            zorder=7,
        )

# Style
ax.set_aspect("equal")
ax.set_xlim(0, x_max)
ax.set_ylim(0, y_max)
ax.set_xlabel(CIE_X, fontsize=10)
ax.set_ylabel(CIE_Y, fontsize=10)
ax.set_title("chromaticity-cie1931-gamut · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.tick_params(axis="both", labelsize=8)
ax.grid(True, linewidth=0.6)
ax.set_axisbelow(True)
sns.despine(ax=ax)
ax.legend(fontsize=8, loc="upper right", frameon=True, title=None)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
