"""anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_point,
    geom_raster,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_identity,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from scipy.spatial import Delaunay


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
# Marks drawn on the colored fill keep one dark core and a light ring in both themes
ON_FILL_DARK = "#1A1A17"
ON_FILL_LIGHT = "#FAF8F1"

# Imprint palette: all eight positions, one per gamut in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LOCUS, GAMUT, WHITE_POINT, SAMPLE = "locus", "gamut", "white point", "sample"
# Filled shapes for the point layers in data order: a diamond for the white point, then circles, squares...
POINT_SHAPES = [23, 21, 22, 24, 25, 21, 22, 24]
# Wavelength marks: every 10 nm through the open middle of the locus, few at its crowded ends
MARKED_NM = {380, *range(460, 630, 10), 700}
# sRGB (D65) from CIE XYZ, IEC 61966-2-1
XYZ_TO_LINEAR_SRGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])


def shoelace_area(xs, ys):
    """Area of the closed polygon through the points in order."""
    return 0.5 * abs(np.dot(xs, np.roll(ys, -1)) - np.dot(ys, np.roll(xs, -1)))


# Columns: set these to your table's column names
LAYER = "Layer"  # role: layer
NAME = "Name"  # role: name
WAVELENGTH = "Wavelength (nm)"  # role: wavelength_nm
CIE_X = "CIE x"  # role: x
CIE_Y = "CIE y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("chromaticities.csv")
# Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
# Colorimetry (1968), Table 2(a), a public-domain work of the US government
locus_nm = np.arange(380, 705, 5)
locus_xy = [
    (0.1741, 0.0050), (0.1740, 0.0050), (0.1738, 0.0049), (0.1736, 0.0049), (0.1733, 0.0048),
    (0.1730, 0.0048), (0.1726, 0.0048), (0.1721, 0.0048), (0.1714, 0.0051), (0.1703, 0.0058),
    (0.1689, 0.0069), (0.1669, 0.0086), (0.1644, 0.0109), (0.1611, 0.0138), (0.1566, 0.0177),
    (0.1510, 0.0227), (0.1440, 0.0297), (0.1355, 0.0399), (0.1241, 0.0578), (0.1096, 0.0868),
    (0.0913, 0.1327), (0.0687, 0.2007), (0.0454, 0.2950), (0.0235, 0.4127), (0.0082, 0.5384),
    (0.0039, 0.6548), (0.0139, 0.7502), (0.0389, 0.8120), (0.0743, 0.8338), (0.1142, 0.8262),
    (0.1547, 0.8059), (0.1929, 0.7816), (0.2296, 0.7543), (0.2658, 0.7243), (0.3016, 0.6923),
    (0.3373, 0.6589), (0.3731, 0.6245), (0.4087, 0.5896), (0.4441, 0.5547), (0.4788, 0.5202),
    (0.5125, 0.4866), (0.5448, 0.4544), (0.5752, 0.4242), (0.6029, 0.3965), (0.6270, 0.3725),
    (0.6482, 0.3514), (0.6658, 0.3340), (0.6801, 0.3197), (0.6915, 0.3083), (0.7006, 0.2993),
    (0.7079, 0.2920), (0.7140, 0.2859), (0.7190, 0.2809), (0.7230, 0.2770), (0.7260, 0.2740),
    (0.7283, 0.2717), (0.7300, 0.2700), (0.7311, 0.2689), (0.7320, 0.2680), (0.7327, 0.2673),
    (0.7334, 0.2666), (0.7340, 0.2660), (0.7344, 0.2656), (0.7346, 0.2654), (0.7347, 0.2653),
]  # fmt: skip
rows = [(LOCUS, "Spectral locus", nm, x, y) for nm, (x, y) in zip(locus_nm, locus_xy, strict=True)]
# Gamut primaries (red, green, blue) from IEC 61966-2-1 and ITU-R BT.2020; D65 from CIE 15
rows += [(GAMUT, "sRGB", np.nan, x, y) for x, y in [(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)]]
rows += [(GAMUT, "Rec. 2020", np.nan, x, y) for x, y in [(0.708, 0.292), (0.170, 0.797), (0.131, 0.046)]]
rows += [(WHITE_POINT, "D65", np.nan, 0.3127, 0.3290)]
# Invented LED chromaticities for a grocery store's display and signage lighting
rows += [
    (SAMPLE, "Meat case", np.nan, 0.425, 0.365),
    (SAMPLE, "Bakery", np.nan, 0.400, 0.420),
    (SAMPLE, "Produce", np.nan, 0.315, 0.455),
    (SAMPLE, "Seafood", np.nan, 0.265, 0.265),
    (SAMPLE, "Red sign", np.nan, 0.550, 0.310),
    (SAMPLE, "Cyan sign", np.nan, 0.035, 0.520),
    (SAMPLE, "Shelf strip", np.nan, 0.030, 0.700),
]
df = pd.DataFrame(rows, columns=[LAYER, NAME, WAVELENGTH, CIE_X, CIE_Y])

# Plot: reads only df and the constants above
# The locus rows are the ones with a wavelength; a name with three or more other rows is a gamut
located = df.dropna(subset=[CIE_X, CIE_Y])
locus = located.dropna(subset=[WAVELENGTH]).sort_values(WAVELENGTH)
others = located[located[WAVELENGTH].isna()]
is_gamut = others.groupby(NAME, sort=False)[NAME].transform("size") >= 3
gamuts = others[is_gamut]
points = others[~is_gamut].copy()
gamut_names = list(dict.fromkeys(gamuts[NAME]))
locus_area = shoelace_area(locus[CIE_X].to_numpy(), locus[CIE_Y].to_numpy())
x_top = locus[CIE_X].max() * 1.09
y_top = locus[CIE_Y].max() * 1.08
# Room below and left of the locus for the outward wavelength labels at its ends
x_low = min(locus[CIE_X].min(), 0) - x_top * 0.06
y_low = min(locus[CIE_Y].min(), 0) - x_top * 0.05

# Fill: each cell's chromaticity at luminance Y = 1 converted to sRGB, clipped and normalized.
# A cell is kept only when its whole extent lies inside the locus (a convex outline, so its four corners decide).
# Coarse cells fill the interior; fine cells fill only the narrow band along the outline, which keeps the page light.
RATIO = 5
FINE = x_top / 800
n_x = int(np.ceil(x_top / (FINE * RATIO))) * RATIO
n_y = int(np.ceil(y_top / (FINE * RATIO))) * RATIO
hull = Delaunay(locus[[CIE_X, CIE_Y]].to_numpy())
lattice_y = np.arange(n_y + 1) * FINE
# One lattice column at a time keeps the point-in-hull lookup small
corner_in = np.array(
    [hull.find_simplex(np.column_stack([np.full(n_y + 1, i * FINE), lattice_y])) >= 0 for i in range(n_x + 1)]
)
fine_in = corner_in[:-1, :-1] & corner_in[1:, :-1] & corner_in[:-1, 1:] & corner_in[1:, 1:]
coarse_in = fine_in.reshape(n_x // RATIO, RATIO, n_y // RATIO, RATIO).all(axis=(1, 3))
fine_touch = corner_in[:-1, :-1] | corner_in[1:, :-1] | corner_in[:-1, 1:] | corner_in[1:, 1:]
under_coarse = np.kron(coarse_in, np.ones((RATIO, RATIO), dtype=bool)).astype(bool)
fine_in &= ~under_coarse
# Backing cells touching the outline: the outline's stroke covers their overhang, so no blended edge shows
# and the coarse cells beside the band, so the coarse edge blends into color instead of the page
padded = np.pad(coarse_in, 1)
deep = np.all([np.roll(np.roll(padded, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)], axis=0)[1:-1, 1:-1]
fine_back = fine_touch & ~np.kron(deep, np.ones((RATIO, RATIO), dtype=bool)).astype(bool)


def cell_fill(mask, step):
    """Colors of the cells where mask is True, as a frame of centers and hex fills."""
    ix, iy = np.nonzero(mask)
    cells = np.column_stack([(ix + 0.5) * step, (iy + 0.5) * step])
    xyz = np.column_stack([cells[:, 0] / cells[:, 1], np.ones(len(cells)), (1 - cells.sum(axis=1)) / cells[:, 1]])
    rgb = np.clip(xyz @ XYZ_TO_LINEAR_SRGB.T, 0, None)
    rgb = rgb / rgb.max(axis=1, keepdims=True)
    rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
    hexes = [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in np.round(rgb * 255).astype(int)]
    return pd.DataFrame({CIE_X: cells[:, 0], CIE_Y: cells[:, 1], "fill": hexes})


fill_coarse = cell_fill(coarse_in, FINE * RATIO)
fill_fine = cell_fill(fine_in, FINE)
fill_back = cell_fill(fine_back, FINE)

# Gamut triangles closed through their first primary, named with their share of the locus area
gamut_label = {}
gamut_paths = []
for name in gamut_names:
    corners = gamuts[gamuts[NAME] == name]
    share = shoelace_area(corners[CIE_X].to_numpy(), corners[CIE_Y].to_numpy()) / locus_area
    gamut_label[name] = f"{name}: {share:.1%} of locus area"
    path = pd.concat([corners, corners.iloc[[0]]])
    path[NAME] = gamut_label[name]
    gamut_paths.append(path)
gamut_paths = pd.concat(gamut_paths) if gamut_paths else gamuts.copy()
# Past eight gamuts the palette repeats; each legend entry still names its triangle and coverage
gamut_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(gamut_names))]

# Wavelength marks: a short tick outward along the locus normal, its label beyond it
marks = locus[locus[WAVELENGTH].isin(MARKED_NM)].copy()
tangent = np.gradient(locus[[CIE_X, CIE_Y]].to_numpy(), axis=0)
normal = np.column_stack([tangent[:, 1], -tangent[:, 0]])
normal = normal / np.hypot(normal[:, 0], normal[:, 1])[:, None]
center = locus[[CIE_X, CIE_Y]].mean().to_numpy()
outward = np.sign(np.sum((locus[[CIE_X, CIE_Y]].to_numpy() - center) * normal, axis=1))[:, None]
normal = pd.DataFrame(normal * outward, index=locus.index).loc[marks.index].to_numpy()
tick = x_top * 0.018
marks["tick_x"] = marks[CIE_X] + normal[:, 0] * tick
marks["tick_y"] = marks[CIE_Y] + normal[:, 1] * tick
marks["label_x"] = marks[CIE_X] + normal[:, 0] * tick * 2.6
marks["label_y"] = marks[CIE_Y] + normal[:, 1] * tick * 2.6
marks["nm"] = [f"{nm:.0f}" for nm in marks[WAVELENGTH]]
ends = locus.iloc[[0, -1]]

# White point and samples: legend entries from their layer, labels away from the nearer locus edge
points["kind"] = points[LAYER].astype("string").str.capitalize()
xy_line = f"x, y|@{{{CIE_X}}}, @{{{CIE_Y}}}"
left_side = points[CIE_X] > center[0] + 0.12
points["label_x"] = points[CIE_X] + np.where(left_side, -1, 1) * x_top * 0.022
points["hjust"] = np.where(left_side, 1.0, 0.0)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_blank(),
    plot_title=element_text(color=INK, size=16),
    plot_caption=element_text(color=INK_MUTED, size=9),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
    legend_position=[0.99, 0.99],
    legend_justification=[1, 1],
    legend_direction="vertical",
)

plot = (
    ggplot()
    + geom_raster(aes(x=CIE_X, y=CIE_Y, fill="fill"), data=fill_back, tooltips="none")
    + geom_raster(aes(x=CIE_X, y=CIE_Y, fill="fill"), data=fill_coarse, tooltips="none")
    + geom_raster(aes(x=CIE_X, y=CIE_Y, fill="fill"), data=fill_fine, tooltips="none")
    + scale_fill_identity()
    + geom_path(aes(x=CIE_X, y=CIE_Y), data=locus, color=INK, size=1.0, tooltips="none")
    + geom_segment(
        x=ends[CIE_X].iloc[0],
        y=ends[CIE_Y].iloc[0],
        xend=ends[CIE_X].iloc[1],
        yend=ends[CIE_Y].iloc[1],
        color=INK,
        size=1.0,
    )
    + geom_segment(aes(x=CIE_X, y=CIE_Y, xend="tick_x", yend="tick_y"), data=marks, color=INK_SOFT, size=0.6)
    + geom_point(
        aes(x=CIE_X, y=CIE_Y),
        data=marks,
        color=INK,
        size=1.6,
        tooltips=layer_tooltips().title(f"@{{{NAME}}}").line(f"@|@{{{WAVELENGTH}}}").line(xy_line),
    )
    + geom_text(aes(x="label_x", y="label_y", label="nm"), data=marks, color=INK_SOFT, size=4.6)
    + geom_path(aes(x=CIE_X, y=CIE_Y, group=NAME), data=gamut_paths, color=ON_FILL_DARK, size=2.8, tooltips="none")
    + geom_path(
        aes(x=CIE_X, y=CIE_Y, color=NAME),
        data=gamut_paths,
        size=1.3,
        tooltips=layer_tooltips().title(f"@{{{NAME}}}").line("primary x, y|@{CIE x}, @{CIE y}"),
    )
    + scale_color_manual(values=gamut_colors, breaks=[gamut_label[n] for n in gamut_names])
    + geom_point(
        aes(x=CIE_X, y=CIE_Y, shape="kind"),
        data=points,
        fill=ON_FILL_DARK,
        color=ON_FILL_LIGHT,
        size=4.2,
        stroke=1.2,
        tooltips=layer_tooltips().title(f"@{{{NAME}}}").line("@kind").line(xy_line),
    )
    + scale_shape_manual(values=POINT_SHAPES)
    + geom_label(
        aes(x="label_x", y=CIE_Y, label=NAME, hjust="hjust"),
        data=points,
        fill=ELEVATED_BG,
        color=INK,
        size=4.8,
        alpha=0.9,
        label_size=0,
        label_padding=0.2,
        tooltips="none",
    )
    + coord_fixed(ratio=1, xlim=[x_low, x_top], ylim=[y_low, y_top])
    + scale_x_continuous(name=CIE_X, expand=[0, 0])
    + scale_y_continuous(name=CIE_Y, expand=[0, 0])
    + labs(
        title="chromaticity-cie1931-gamut · python · letsplot · anyplot.ai",
        caption="Locus wavelengths in nm (NBS Monograph 104, 1968); straight edge: line of purples.\n"
        "Fill is approximate sRGB, clipped outside the sRGB triangle. Samples are invented store LEDs.",
    )
    + anyplot_theme
)

plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
