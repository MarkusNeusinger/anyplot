"""anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Created: 2026-12-31
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per gamut, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYER_LABELS = {"white point": "White point", "sample": "Sample source (invented values)"}
POINT_MARKERS = ["o", "D", "s", "^"]
# Marks on the colour fill sit on bright colours in both themes: dark ink with a light halo
ON_FILL_INK = "#1A1A17"
ON_FILL_HALO = "#FAF8F1"
# XYZ -> linear sRGB (IEC 61966-2-1)
XYZ_TO_SRGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
LABEL_STEP_NM = 10  # candidate wavelength labels sit on multiples of this
MIN_LABEL_GAP = 0.03  # chromaticity distance below which a further label would crowd
GAMUT_STYLES = ["-", (0, (5, 2))]
LABEL_SIDE = {"Hα nebula": 2}  # name placed directly above its mark (index 2 of the eight directions)


def shoelace_area(xs, ys):
    """Area of a closed polygon given its vertices."""
    return 0.5 * abs(np.dot(xs, np.roll(ys, 1)) - np.dot(ys, np.roll(xs, 1)))


def min_distance(points, starts, ends):
    """Smallest distance from any of the points to any segment (a zero-length segment is a point)."""
    d = ends - starts
    t = np.clip(((points[:, None] - starts) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-9), 0, 1)
    return np.linalg.norm(points[:, None] - (starts + t[..., None] * d), axis=-1).min()


def text_box(anchor, d, offset, width, height):
    """Points over a label's box placed `offset` pixels from its mark in direction d, aligned away from it."""
    corner = anchor + offset * d
    x0 = corner[0] - width * (0.5 - 0.5 * np.sign(round(d[0], 3)))
    y0 = corner[1] - height * (0.5 - 0.5 * np.sign(round(d[1], 3)))
    fx, fy = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 3))
    return np.column_stack([x0 + fx.ravel() * width, y0 + fy.ravel() * height])


# Columns: set these to your table's column names
LAYER = "Layer"  # role: layer
NAME = "Name"  # role: name
WAVELENGTH = "Wavelength (nm)"  # role: wavelength_nm
CIE_X = "CIE x"  # role: x
CIE_Y = "CIE y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("chromaticities.csv")
# Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
# Colorimetry (1968), Table 2(a), a public-domain work of the US government
locus_points = [
    (380, 0.1741, 0.0050), (385, 0.1740, 0.0050), (390, 0.1738, 0.0049), (395, 0.1736, 0.0049),
    (400, 0.1733, 0.0048), (405, 0.1730, 0.0048), (410, 0.1726, 0.0048), (415, 0.1721, 0.0048),
    (420, 0.1714, 0.0051), (425, 0.1703, 0.0058), (430, 0.1689, 0.0069), (435, 0.1669, 0.0086),
    (440, 0.1644, 0.0109), (445, 0.1611, 0.0138), (450, 0.1566, 0.0177), (455, 0.1510, 0.0227),
    (460, 0.1440, 0.0297), (465, 0.1355, 0.0399), (470, 0.1241, 0.0578), (475, 0.1096, 0.0868),
    (480, 0.0913, 0.1327), (485, 0.0687, 0.2007), (490, 0.0454, 0.2950), (495, 0.0235, 0.4127),
    (500, 0.0082, 0.5384), (505, 0.0039, 0.6548), (510, 0.0139, 0.7502), (515, 0.0389, 0.8120),
    (520, 0.0743, 0.8338), (525, 0.1142, 0.8262), (530, 0.1547, 0.8059), (535, 0.1929, 0.7816),
    (540, 0.2296, 0.7543), (545, 0.2658, 0.7243), (550, 0.3016, 0.6923), (555, 0.3373, 0.6589),
    (560, 0.3731, 0.6245), (565, 0.4087, 0.5896), (570, 0.4441, 0.5547), (575, 0.4788, 0.5202),
    (580, 0.5125, 0.4866), (585, 0.5448, 0.4544), (590, 0.5752, 0.4242), (595, 0.6029, 0.3965),
    (600, 0.6270, 0.3725), (605, 0.6482, 0.3514), (610, 0.6658, 0.3340), (615, 0.6801, 0.3197),
    (620, 0.6915, 0.3083), (625, 0.7006, 0.2993), (630, 0.7079, 0.2920), (635, 0.7140, 0.2859),
    (640, 0.7190, 0.2809), (645, 0.7230, 0.2770), (650, 0.7260, 0.2740), (655, 0.7283, 0.2717),
    (660, 0.7300, 0.2700), (665, 0.7311, 0.2689), (670, 0.7320, 0.2680), (675, 0.7327, 0.2673),
    (680, 0.7334, 0.2666), (685, 0.7340, 0.2660), (690, 0.7344, 0.2656), (695, 0.7346, 0.2654),
    (700, 0.7347, 0.2653),
]  # fmt: skip
rows = [("locus", "Spectral locus", nm, x, y) for nm, x, y in locus_points]
# Gamut primaries (red, green, blue) from IEC 61966-2-1 and ITU-R BT.2020
rows += [("gamut", "sRGB", np.nan, x, y) for x, y in [(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)]]
rows += [("gamut", "Rec. 2020", np.nan, x, y) for x, y in [(0.708, 0.292), (0.170, 0.797), (0.131, 0.046)]]
rows += [("white point", "D65", np.nan, 0.3127, 0.3290)]
# Invented chromaticities of modelled sources, not measurements
rows += [
    ("sample", "M dwarf", np.nan, 0.470, 0.405),
    ("sample", "K giant", np.nan, 0.372, 0.368),
    ("sample", "B star", np.nan, 0.255, 0.250),
    ("sample", "[O III] nebula", np.nan, 0.083, 0.575),
    ("sample", "Hα nebula", np.nan, 0.500, 0.310),
]
df = pd.DataFrame(rows, columns=[LAYER, NAME, WAVELENGTH, CIE_X, CIE_Y])

# Plot: reads only df and the constants above
# Locus rows are the ones that carry a wavelength; every other layer is a polygon (each name has three or
# more corners, as a gamut does) or a set of labelled points (the white point, the samples)
locus = df[df[WAVELENGTH].notna()].dropna(subset=[CIE_X, CIE_Y]).sort_values(WAVELENGTH)
others = df[df[WAVELENGTH].isna()]
layers = [(layer, rows) for layer, rows in others.groupby(LAYER, sort=False)]
polygon_layers = [rows for _, rows in layers if rows.groupby(NAME, sort=False).size().min() >= 3]
point_layers = [(layer, rows) for layer, rows in layers if rows.groupby(NAME, sort=False).size().min() < 3]
lx, ly, lnm = locus[CIE_X].to_numpy(), locus[CIE_Y].to_numpy(), locus[WAVELENGTH].to_numpy()
locus_area = shoelace_area(lx, ly)
x_min = min(0.0, np.nanmin(df[CIE_X])) - 0.06  # room for the wavelength labels left of the locus
x_max = max(0.8, np.nanmax(df[CIE_X]) + 0.05)
y_min = min(0.0, np.nanmin(df[CIE_Y])) - 0.04  # room for the labels below the blue end of the locus
y_max = max(0.9, np.nanmax(df[CIE_Y]) + 0.05)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)
ax.set_aspect("equal")
fig.subplots_adjust(left=0.1, right=0.97, bottom=0.08, top=0.93)
ax.apply_aspect()  # fixes the data-to-pixel mapping the sample labels are placed with

# Colour fill: each chromaticity at fixed luminance Y = 1, to linear sRGB, clipped, normalized, gamma-encoded
gx, gy = np.meshgrid(np.linspace(0, x_max, 800), np.linspace(1e-3, y_max, 900))
xyz = np.stack([gx / gy, np.ones_like(gx), (1 - gx - gy) / gy], axis=-1)
linear = np.clip(xyz @ XYZ_TO_SRGB.T, 0, None)
linear /= np.maximum(linear.max(axis=-1, keepdims=True), 1e-9)
srgb = np.where(linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)
outline = Polygon(np.column_stack([lx, ly]), closed=True, facecolor="none", edgecolor=INK_SOFT, linewidth=1.2, zorder=3)
ax.add_patch(outline)
fill = ax.imshow(srgb, origin="lower", extent=(0, x_max, 1e-3, y_max), interpolation="bilinear", zorder=2)
fill.set_clip_path(outline)

# Wavelength marks: the two ends of the locus first, then multiples of the step, each skipped where it
# would crowd a mark already placed
tangent = np.column_stack([np.gradient(lx), np.gradient(ly)])
normal = np.column_stack([tangent[:, 1], -tangent[:, 0]])
normal /= np.linalg.norm(normal, axis=1, keepdims=True)
outward = np.sign(np.sum(normal * (np.column_stack([lx, ly]) - [lx.mean(), ly.mean()]), axis=1))
normal *= outward[:, None]
placed = []
middle = [i for i in np.flatnonzero(lnm % LABEL_STEP_NM == 0) if 0 < i < len(lnm) - 1]
for i in [0, len(lnm) - 1, *middle]:
    point = np.array([lx[i], ly[i]])
    label_at = point + 0.03 * normal[i]
    crowded = any(np.hypot(*(point - p)) < MIN_LABEL_GAP for p in placed)
    if crowded or not (x_min < label_at[0] < x_max and y_min < label_at[1] < y_max):
        continue
    placed.append(point)
    tick_end = point + 0.012 * normal[i]
    ax.plot([point[0], tick_end[0]], [point[1], tick_end[1]], color=INK_SOFT, linewidth=1.0, zorder=4)
    ax.text(*label_at, f"{lnm[i]:.0f}", fontsize=8, color=INK_SOFT, ha="center", va="center", zorder=4)

# Gamut triangles: Imprint colour on a dark halo, so the outline holds on any part of the fill
halo = [pe.Stroke(linewidth=4.2, foreground=ON_FILL_INK), pe.Normal()]
handles = [Line2D([], [], color=INK_SOFT, linewidth=1.2, label=f"{locus[NAME].iloc[0]} (labels in nm)")]
gamuts = pd.concat(polygon_layers) if polygon_layers else others.iloc[:0]
edges = []  # gamut corners in pixels, which the sample labels keep clear of
for i, (gamut, corners) in enumerate(gamuts.groupby(NAME, sort=False)):
    gxs, gys = corners[CIE_X].to_numpy(), corners[CIE_Y].to_numpy()
    edges.append(ax.transData.transform(np.column_stack([gxs, gys])))
    share = shoelace_area(gxs, gys) / locus_area
    style = GAMUT_STYLES[i % len(GAMUT_STYLES)]
    colour = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]  # past eight gamuts the line style keeps them apart
    ax.plot(
        np.append(gxs, gxs[0]),
        np.append(gys, gys[0]),
        color=colour,
        linewidth=2.2,
        linestyle=style,
        path_effects=halo,
        zorder=5,
    )
    ax.scatter(gxs, gys, s=28, color=colour, edgecolors=ON_FILL_INK, linewidths=0.8, zorder=6)
    handles.append(
        Line2D(
            [],
            [],
            color=colour,
            linewidth=2.2,
            linestyle=style,
            path_effects=halo,
            label=f"{gamut} ({share:.1%} of the horseshoe area)",
        )
    )

# Point layers: the first (the white point) as a dark star, the rest as light rings; each mark is named on
# the side (of eight) where its text keeps the widest gap to the outlines and the other marks
edges.append(ax.transData.transform(np.column_stack([lx, ly])))  # the locus outline, closed by the purples
marks = ax.transData.transform(others[[CIE_X, CIE_Y]].to_numpy())
starts = np.vstack([*edges, marks])
ends = np.vstack([*(np.roll(e, -1, axis=0) for e in edges), marks])
px_per_pt = fig.dpi / 72
renderer = fig.canvas.get_renderer()
directions = [np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
text_halo = [pe.withStroke(linewidth=2.4, foreground=ON_FILL_HALO)]
for j, (layer, rows) in enumerate(point_layers):
    lead = j == 0
    marker = "*" if lead else POINT_MARKERS[(j - 1) % len(POINT_MARKERS)]
    face, edge = (ON_FILL_INK, ON_FILL_HALO) if lead else (ON_FILL_HALO, ON_FILL_INK)
    ax.scatter(
        rows[CIE_X],
        rows[CIE_Y],
        s=150 if lead else 55,
        marker=marker,
        color=face,
        edgecolors=edge,
        linewidths=0.8 if lead else 1.4,
        zorder=7,
    )
    size = 9 if lead else 8
    for _, row in rows.iterrows():
        label = ax.annotate(
            row[NAME], (row[CIE_X], row[CIE_Y]), xytext=(0, 0), textcoords="offset points", fontsize=size,
            fontweight="bold" if lead else "normal", color=ON_FILL_INK, path_effects=text_halo, zorder=8,
        )  # fmt: skip
        extent = label.get_window_extent(renderer)  # the rendered size of this name
        anchor = ax.transData.transform((row[CIE_X], row[CIE_Y]))
        best = max(
            [directions[LABEL_SIDE[row[NAME]]]] if row[NAME] in LABEL_SIDE else directions,
            key=lambda d: min_distance(text_box(anchor, d, 10 * px_per_pt, extent.width, extent.height), starts, ends),
        )
        label.xyann = tuple(10 * best)
        label.set_horizontalalignment({1: "left", 0: "center", -1: "right"}[int(np.sign(round(best[0], 3)))])
        label.set_verticalalignment({1: "bottom", 0: "center", -1: "top"}[int(np.sign(round(best[1], 3)))])
    # The key sits on a light chip, like the mark on the bright fill, so its ring and fill read the same in both themes
    chip = Line2D([], [], marker="o", linestyle="none", markersize=12, color=ON_FILL_HALO, markeredgewidth=0)
    key = Line2D(
        [], [], marker=marker, linestyle="none", markersize=11 if lead else 7, color=face, markeredgecolor=edge,
        markeredgewidth=0.8 if lead else 1.4,
    )  # fmt: skip
    handles.append(((chip, key), LAYER_LABELS.get(layer, str(layer))))

# Style
title = "chromaticity-cie1931-gamut · python · matplotlib · anyplot.ai"
ax.set_title(
    title,
    fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12,
    fontweight="medium",
    color=INK,
    pad=12,
)
ax.set_xlabel(CIE_X, fontsize=10, color=INK)
ax.set_ylabel(CIE_Y, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.grid(True, alpha=0.12, color=INK, linewidth=0.6, zorder=0)
ax.set_axisbelow(True)
line_handles = [h for h in handles if isinstance(h, Line2D)]
point_handles = [h for h in handles if not isinstance(h, Line2D)]
leg = ax.legend(
    [*line_handles, *(h for h, _ in point_handles)],
    [*(h.get_label() for h in line_handles), *(t for _, t in point_handles)],
    loc="upper right", fontsize=7.5, frameon=True, borderpad=0.8, handlelength=2.6, labelspacing=0.7,
)  # fmt: skip
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
