"""anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
from matplotlib.path import Path
from mizani.breaks import breaks_extended
from plotnine import (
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
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per gamut in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAMUT = "gamut"  # layer values named by the spec; locus rows are found by their wavelength
WHITE_POINT = "white point"
SAMPLE = "sample"
LABEL_STEP_NM = 10  # wavelength labels every 10 nm where the locus is spread out
DENSE_RANGE_NM = (460, 620)  # beyond this range only the two end wavelengths are labeled
XYZ_TO_LINEAR_SRGB = np.array(
    [[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]
)  # IEC 61966-2-1, D65


def polygon_area(px, py):
    """Shoelace area of a closed polygon."""
    return 0.5 * abs(np.dot(px, np.roll(py, -1)) - np.dot(py, np.roll(px, -1)))


def box_hits(cx, cy, w, h, ox, oy):
    """Number of obstacle points inside a label box centered at (cx, cy)."""
    return int(np.sum((np.abs(ox - cx) < w / 2) & (np.abs(oy - cy) < h / 2)))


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
gamuts = [
    ("sRGB", 0.64, 0.33),
    ("sRGB", 0.30, 0.60),
    ("sRGB", 0.15, 0.06),
    ("Rec. 2020", 0.708, 0.292),
    ("Rec. 2020", 0.170, 0.797),
    ("Rec. 2020", 0.131, 0.046),
]
# Invented chromaticities of light sources around the home, not measurements
samples = [
    ("Desk lamp", 0.46, 0.41),
    ("Aquarium LED", 0.24, 0.21),
    ("Salt lamp", 0.52, 0.30),
    ("Green LED", 0.08, 0.68),
    ("Cyan LED", 0.08, 0.47),
    ("Party string", 0.40, 0.26),
]
df = pd.concat(
    [
        pd.DataFrame(
            {
                LAYER: "locus",
                NAME: "Spectral locus",
                WAVELENGTH: [w for w, _, _ in locus],
                CIE_X: [x for _, x, _ in locus],
                CIE_Y: [y for _, _, y in locus],
            }
        ),
        pd.DataFrame(
            {
                LAYER: GAMUT,
                NAME: [n for n, _, _ in gamuts],
                CIE_X: [x for _, x, _ in gamuts],
                CIE_Y: [y for _, _, y in gamuts],
            }
        ),
        pd.DataFrame({LAYER: [WHITE_POINT], NAME: ["D65"], CIE_X: [0.3127], CIE_Y: [0.3290]}),
        pd.DataFrame(
            {
                LAYER: SAMPLE,
                NAME: [n for n, _, _ in samples],
                CIE_X: [x for _, x, _ in samples],
                CIE_Y: [y for _, _, y in samples],
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
points = df.dropna(subset=[CIE_X, CIE_Y])
# Locus rows are the ones with a wavelength; the other layers keep their spec names or, renamed, their data order
on_locus = points[WAVELENGTH].notna()
other_layers = [v for v in points.loc[~on_locus, LAYER].dropna().unique() if v not in set(points.loc[on_locus, LAYER])]
roles = [GAMUT, WHITE_POINT, SAMPLE]
known = any(v in roles for v in other_layers)
layer_role = {v: v for v in other_layers} if known else dict(zip(other_layers, roles, strict=False))
point_role = points[LAYER].map(layer_role)
locus_df = points[on_locus].sort_values(WAVELENGTH)
lx, ly = locus_df[CIE_X].to_numpy(float), locus_df[CIE_Y].to_numpy(float)
locus_area = polygon_area(lx, ly)

# Fill: each grid chromaticity at Y = 1 -> XYZ -> linear sRGB, clipped, normalized, gamma-encoded
x_lo, x_hi, y_lo, y_hi = lx.min(), lx.max(), ly.min(), ly.max()
step = max(x_hi - x_lo, y_hi - y_lo) / 240
gx, gy = np.meshgrid(np.arange(x_lo, x_hi + step, step), np.arange(y_lo, y_hi + step, step))
gx, gy = gx.ravel(), gy.ravel()
inside = Path(np.column_stack([lx, ly])).contains_points(np.column_stack([gx, gy]))
gx, gy = gx[inside], gy[inside]
xyz = np.vstack([gx / gy, np.ones_like(gx), (1 - gx - gy) / gy])
rgb = np.clip(XYZ_TO_LINEAR_SRGB @ xyz, 0, None)
rgb = rgb / rgb.max(axis=0, keepdims=True)
rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
rgb8 = np.round(np.clip(rgb, 0, 1) * 255).astype(int)
fill_df = pd.DataFrame({CIE_X: gx, CIE_Y: gy, "fill": [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in rgb8.T]})

# Outline: spectral locus plus the straight line of purples from its first to its last wavelength
purples = pd.DataFrame({CIE_X: [lx[-1], lx[0]], CIE_Y: [ly[-1], ly[0]]})

# Wavelength marks: every LABEL_STEP_NM inside the dense range, only the two ends outside it
wl = locus_df[WAVELENGTH].to_numpy(float)
labelled = ((wl % LABEL_STEP_NM == 0) & (wl >= DENSE_RANGE_NM[0]) & (wl <= DENSE_RANGE_NM[1])) | np.isin(
    wl, [wl.min(), wl.max()]
)
center_x, center_y = lx.mean(), ly.mean()
dx, dy = lx - center_x, ly - center_y
norm = np.hypot(dx, dy)
ux, uy = dx / norm, dy / norm
span = max(x_hi - x_lo, y_hi - y_lo)
marks = pd.DataFrame(
    {
        "x0": lx[labelled],
        "y0": ly[labelled],
        "x1": (lx + 0.014 * span * ux)[labelled],
        "y1": (ly + 0.014 * span * uy)[labelled],
        "tx": (lx + 0.045 * span * ux)[labelled],
        "ty": (ly + 0.045 * span * uy)[labelled],
        "label": [f"{w:.0f}" for w in wl[labelled]],
    }
)

# Gamuts: closed triangles, legend labels carry each one's share of the area inside the outline
gamut_df = points[point_role == GAMUT]
gamut_names = gamut_df[NAME].unique().tolist()
gamut_labels = {
    g: f"{g} ({100 * polygon_area(t[CIE_X].to_numpy(float), t[CIE_Y].to_numpy(float)) / locus_area:.1f}% of visible area)"
    for g, t in gamut_df.groupby(NAME, sort=False)
}
gamut_closed = pd.concat(
    [gamut_df.iloc[:0]] + [t.iloc[list(range(len(t))) + [0]] for _, t in gamut_df.groupby(NAME, sort=False)]
)
gamut_closed["Gamut"] = gamut_closed[NAME].map(gamut_labels)
gamut_order = [gamut_labels[g] for g in gamut_names]

white_df = points[point_role == WHITE_POINT]
sample_df = points[point_role == SAMPLE]
sample_df = sample_df.assign(label=sample_df[NAME].astype(str) + "*")

# Sample labels: each takes the offset (above, below, right, left) whose box crosses the fewest outline points
edges = [np.column_stack([lx, ly]), np.column_stack([lx[[-1, 0]], ly[[-1, 0]]])]
edges += [t[[CIE_X, CIE_Y]].to_numpy(float) for _, t in gamut_closed.groupby("Gamut", sort=False)]
ox, oy = [], []
for e in edges:
    for (ax0, ay0), (ax1, ay1) in zip(e[:-1], e[1:], strict=True):
        t = np.linspace(0, 1, 60)
        ox.append(ax0 + t * (ax1 - ax0))
        oy.append(ay0 + t * (ay1 - ay0))
ox, oy = np.concatenate(ox), np.concatenate(oy)
for wx, wy in white_df[[CIE_X, CIE_Y]].to_numpy(float):  # keep clear of the white point and its label
    ox = np.append(ox, wx + np.linspace(-0.07, 0.07, 30) * span)
    oy = np.append(oy, np.full(30, wy + 0.04 * span))
mark_x, mark_y = sample_df[CIE_X].to_numpy(float), sample_df[CIE_Y].to_numpy(float)
ox, oy = np.append(ox, np.repeat(mark_x, 5)), np.append(oy, np.repeat(mark_y, 5))  # labels never cover a sample mark
char_w, box_h, gap = 0.0125 * span, 0.042 * span, 0.025 * span
label_x, label_y, label_text = [], [], []
# Samples whose label takes a fixed side (kx, ky as in the options below); a long name breaks into two lines
fixed_side = {"Desk lamp*": (-1, 0), "Salt lamp*": (0, 1), "Aquarium LED*": (1, 0)}
two_lines = {"Aquarium LED*"}
for sx, sy, text in sample_df[[CIE_X, CIE_Y, "label"]].itertuples(index=False):
    shown = text.replace(" ", "\n", 1) if text in two_lines else text
    rows = shown.split("\n")
    w = max(len(r) for r in rows) * char_w + 0.02 * span
    h = box_h * len(rows)
    options = [
        (sx + kx * (gap + w / 2), sy + ky * (gap + h / 2))
        for kx, ky in [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]
    ]
    if text in fixed_side:
        kx, ky = fixed_side[text]
        cx, cy = sx + kx * (gap + w / 2), sy + ky * (gap + h / 2)
    else:
        cx, cy = min(options, key=lambda c: box_hits(c[0], c[1], w, h, ox, oy))
    label_x.append(cx)
    label_y.append(cy)
    label_text.append(shown)
    # placed boxes become obstacles for the next label
    bx, by = np.meshgrid(np.linspace(cx - w / 2, cx + w / 2, 20), np.linspace(cy - h / 2, cy + h / 2, 6))
    ox, oy = np.append(ox, bx.ravel()), np.append(oy, by.ravel())
sample_df = sample_df.assign(label_x=label_x, label_y=label_y, label_shown=label_text)

title = "chromaticity-cie1931-gamut · python · plotnine · anyplot.ai"
title_size = round(12 * (67 / len(title) if len(title) > 67 else 1.0))

plot = (
    ggplot()
    + geom_raster(fill_df, aes(x=CIE_X, y=CIE_Y, fill="fill"), interpolation="bilinear")
    + scale_fill_identity()
    + geom_path(locus_df, aes(x=CIE_X, y=CIE_Y), color=INK, size=0.9)
    + geom_path(purples, aes(x=CIE_X, y=CIE_Y), color=INK, size=0.9)
    + geom_segment(marks, aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK, size=0.7)
    + geom_text(marks, aes(x="tx", y="ty", label="label"), color=INK_SOFT, size=8)
    + geom_path(gamut_closed, aes(x=CIE_X, y=CIE_Y, group="Gamut"), color=PAGE_BG, size=2.6)
    + geom_path(gamut_closed, aes(x=CIE_X, y=CIE_Y, color="Gamut"), size=1.3)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=gamut_order, name="Display gamut")
    + geom_point(sample_df, aes(x=CIE_X, y=CIE_Y), shape="D", fill=INK, color=PAGE_BG, size=3.2, stroke=0.8)
    + geom_label(
        sample_df,
        aes(x="label_x", y="label_y", label="label_shown"),
        size=8,
        color=INK,
        fill=ELEVATED_BG,
        label_size=0,
        alpha=0.85,
    )
    + geom_point(white_df, aes(x=CIE_X, y=CIE_Y), shape="o", fill=PAGE_BG, color=INK, size=4.5, stroke=1.2)
    + geom_label(
        white_df,
        aes(x=CIE_X, y=CIE_Y, label=NAME),
        nudge_y=0.04 * span,
        size=9,
        color=INK,
        fill=ELEVATED_BG,
        label_size=0,
        alpha=0.85,
        fontweight="bold",
    )
    + coord_fixed(ratio=1)
    + scale_x_continuous(
        name=CIE_X, breaks=breaks_extended(n=9), limits=(x_lo - 0.11 * span, x_hi + 0.08 * span), expand=(0, 0)
    )
    + scale_y_continuous(
        name=CIE_Y, breaks=breaks_extended(n=10), limits=(y_lo - 0.07 * span, y_hi + 0.06 * span), expand=(0, 0)
    )
    + labs(
        title=title,
        caption="* invented samples  ·  locus: NBS Monograph 104 (1968), Table 2(a)  ·  fill approximate outside sRGB",
    )
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=title_size),
        plot_caption=element_text(color=INK_SOFT, size=8),
        legend_position=(0.97, 0.97),
        legend_justification=(1, 1),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(color=INK, size=8),
        legend_text=element_text(color=INK_SOFT, size=8),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
