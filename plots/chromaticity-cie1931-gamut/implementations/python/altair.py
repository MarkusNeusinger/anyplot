""" anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-31
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (the diagram's colors are the chromaticities themselves, so the
# chart's own marks stay in the theme inks)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

alt.data_transformers.disable_max_rows()

# Constants
FILL_CELLS = 220  # cells of the colored fill along the locus's longer side
LABEL_SPACING = 0.036  # least distance between two labelled wavelength marks, as a share of the locus size
LABEL_OFFSET = 0.046  # distance of a wavelength label from its mark, as a share of the locus size
# Linear sRGB from CIE XYZ (IEC 61966-2-1, D65)
XYZ_TO_SRGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])


def polygon_area(px, py):
    """Shoelace area of a closed polygon."""
    return 0.5 * abs(np.dot(px, np.roll(py, 1)) - np.dot(py, np.roll(px, 1)))


def inside_polygon(px, py, vx, vy):
    """Even-odd rule: which points (px, py) lie inside the closed polygon (vx, vy)."""
    inside = np.zeros(px.shape, dtype=bool)
    for x1, y1, x2, y2 in zip(vx, vy, np.roll(vx, 1), np.roll(vy, 1), strict=True):
        if y1 != y2:
            inside ^= ((y1 > py) != (y2 > py)) & (px < x1 + (x2 - x1) * (py - y1) / (y2 - y1))
    return inside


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
gamuts = {
    "sRGB": [(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)],
    "Rec. 2020": [(0.708, 0.292), (0.170, 0.797), (0.131, 0.046)],
}
# Invented chromaticities of display and device light sources (not measurements)
samples = {
    "Phone OLED green": (0.12, 0.62),
    "Status LED amber": (0.54, 0.41),
    "Night-mode white": (0.40, 0.37),
    "Status LED cyan": (0.10, 0.33),
    "Keyboard LED violet": (0.23, 0.09),
}
rows = [("locus", "Spectral locus", nm, x, y) for nm, x, y in locus]
rows += [("gamut", name, np.nan, x, y) for name, corners in gamuts.items() for x, y in corners]
rows += [("white point", "D65", np.nan, 0.3127, 0.3290)]
rows += [("sample", name, np.nan, x, y) for name, (x, y) in samples.items()]
df = pd.DataFrame(rows, columns=[LAYER, NAME, WAVELENGTH, CIE_X, CIE_Y])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FX, FY, FW, FN = CIE_X.translate(ESCAPE), CIE_Y.translate(ESCAPE), WAVELENGTH.translate(ESCAPE), NAME.translate(ESCAPE)

# Rows with a wavelength trace the locus; a name with three or more rows is a gamut, the rest are points
has_wavelength = df[WAVELENGTH].notna()
locus_df = df[has_wavelength].dropna(subset=[CIE_X, CIE_Y]).sort_values(WAVELENGTH).reset_index(drop=True)
others = df[~has_wavelength].dropna(subset=[CIE_X, CIE_Y])
rows_per_name = others.groupby(NAME, sort=False)[NAME].transform("size")
gamut_df = others[rows_per_name >= 3].copy()
points_df = others[rows_per_name < 3].copy()

# Sizes from the locus: label distances, axis ranges rounded up to the next tenth
lx, ly = locus_df[CIE_X].to_numpy(), locus_df[CIE_Y].to_numpy()
span = max(np.ptp(lx), np.ptp(ly))
offset = LABEL_OFFSET * span
x_top = float(np.ceil((lx.max() + offset) * 10) / 10)
y_top = float(np.ceil((ly.max() + offset) * 10) / 10)

# Share of the visible (x, y) area each gamut triangle covers
outline_area = polygon_area(lx, ly)
shares = {
    name: polygon_area(group[CIE_X].to_numpy(), group[CIE_Y].to_numpy()) / outline_area * 100
    for name, group in gamut_df.groupby(NAME, sort=False)
}
gamut_df["Gamut"] = gamut_df[NAME].map(lambda name: f"{name}: {shares[name]:.1f} % of visible area")
gamut_df["corner"] = gamut_df.groupby(NAME, sort=False).cumcount()
gamut_path = pd.concat([gamut_df, gamut_df[gamut_df["corner"] == 0].assign(corner=len(gamut_df))])

# Colored fill: each cell's chromaticity at Y = 1 in sRGB, clipped and normalized
step = span / FILL_CELLS
gx, gy = np.meshgrid(np.arange(lx.min(), lx.max(), step) + step / 2, np.arange(ly.min(), ly.max(), step) + step / 2)
gx, gy = gx.ravel(), gy.ravel()
inside = inside_polygon(gx, gy, lx, ly)
cx, cy = gx[inside], gy[inside]
xyz = np.column_stack([cx / cy, np.ones_like(cx), (1 - cx - cy) / cy])
rgb = np.clip(xyz @ XYZ_TO_SRGB.T, 0, None)
rgb = rgb / rgb.max(axis=1, keepdims=True)
rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
fill_df = pd.DataFrame(
    {
        CIE_X: cx,
        CIE_Y: cy,
        # cells overlap a little so no seams show between neighbours
        "x0": cx - 0.55 * step,
        "x1": cx + 0.55 * step,
        "y0": cy - 0.55 * step,
        "y1": cy + 0.55 * step,
        "Approximate sRGB": [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in np.round(rgb * 255).astype(int)],
    }
)

# Wavelength marks: every 10 nm where they have room, thinned at the crowded ends
marks = locus_df[(locus_df[WAVELENGTH] % 10 == 0) | (locus_df.index == len(locus_df) - 1)]
kept = [marks.index[0]]
for i in marks.index[1:]:
    gap = np.hypot(*(locus_df.loc[i, [CIE_X, CIE_Y]] - locus_df.loc[kept[-1], [CIE_X, CIE_Y]]))
    if gap >= LABEL_SPACING * span:
        kept.append(i)
    elif i == locus_df.index[-1]:
        kept[-1] = i
labels_df = locus_df.loc[kept].copy()
# each label sits outward from the centre of the colored area
dx, dy = labels_df[CIE_X] - cx.mean(), labels_df[CIE_Y] - cy.mean()
radius = np.hypot(dx, dy)
labels_df["label_x"] = labels_df[CIE_X] + offset * dx / radius
labels_df["label_y"] = labels_df[CIE_Y] + offset * dy / radius
labels_df["label"] = labels_df[WAVELENGTH].map(lambda nm: f"{nm:.0f}")

points_df["Marker"] = points_df[LAYER].astype(str).str.capitalize()

# Equal scale on both axes: the longer side of the view gets the longer range; both axes
# start a label's distance below the locus so the labels at its ends stay inside the view
low = float(min(0.0, lx.min(), ly.min()) - offset - 0.012 * span)
x_span, y_span = x_top - low, y_top - low
x_scale = alt.Scale(
    domainMin=low, domainMax=alt.ExprRef(f"{low} + max({x_span}, {y_span} * width / height)"), nice=False
)
y_scale = alt.Scale(
    domainMin=low, domainMax=alt.ExprRef(f"{low} + max({y_span}, {x_span} * height / width)"), nice=False
)
x_enc = alt.X(FX, type="quantitative", title=CIE_X, scale=x_scale, axis=alt.Axis(tickCount=9, format=".1f"))
y_enc = alt.Y(FY, type="quantitative", title=CIE_Y, scale=y_scale, axis=alt.Axis(tickCount=10, format=".1f"))
xy_tooltip = [alt.Tooltip(FX, title=CIE_X, format=".4f"), alt.Tooltip(FY, title=CIE_Y, format=".4f")]

fill = (
    alt.Chart(fill_df)
    .mark_rect(strokeWidth=0)
    .encode(
        x=alt.X("x0", type="quantitative", scale=x_scale, title=CIE_X),
        x2="x1",
        y=alt.Y("y0", type="quantitative", scale=y_scale, title=CIE_Y),
        y2="y1",
        color=alt.Color("Approximate sRGB", type="nominal", scale=None),
        tooltip=[*xy_tooltip, alt.Tooltip("Approximate sRGB", title="Approximate sRGB")],
    )
)

outline_line = (
    alt.Chart(pd.concat([locus_df, locus_df.head(1)]).reset_index(drop=True))
    .transform_window(step="row_number()")
    .mark_line(color=INK, strokeWidth=2.2, strokeJoin="round")
    .encode(x=x_enc, y=y_enc, order=alt.Order("step", type="quantitative"))
)
locus_hover = (
    alt.Chart(locus_df)
    .mark_circle(size=90, opacity=0)
    .encode(x=x_enc, y=y_enc, tooltip=[alt.Tooltip(FW, title=WAVELENGTH, format=".0f"), *xy_tooltip])
)
wavelength_marks = (
    alt.Chart(labels_df)
    .mark_circle(size=34, color=INK, opacity=1)
    .encode(x=x_enc, y=y_enc, tooltip=[alt.Tooltip(FW, title=WAVELENGTH, format=".0f"), *xy_tooltip])
)
wavelength_labels = (
    alt.Chart(labels_df)
    .mark_text(fontSize=10, color=INK_SOFT)
    .encode(
        x=alt.X("label_x", type="quantitative", scale=x_scale),
        y=alt.Y("label_y", type="quantitative", scale=y_scale),
        text="label",
    )
)

gamut_base = alt.Chart(gamut_path).encode(
    x=x_enc, y=y_enc, order=alt.Order("corner", type="quantitative"), detail=alt.Detail(FN, type="nominal")
)
gamut_halo = gamut_base.mark_line(color=PAGE_BG, strokeWidth=6.5, strokeJoin="round")
gamut_lines = gamut_base.mark_line(color=INK, strokeWidth=2.4, strokeJoin="round").encode(
    strokeDash=alt.StrokeDash(
        "Gamut",
        type="nominal",
        sort=None,
        title="Gamut triangles",
        scale=alt.Scale(range=[[1, 0], [9, 5], [2, 4], [12, 3, 2, 3]]),
        legend=alt.Legend(symbolType="stroke", symbolStrokeWidth=2.4, symbolSize=500, symbolStrokeColor=INK),
    )
)
gamut_corners = (
    alt.Chart(gamut_df)
    .mark_point(filled=True, size=70, color=INK, stroke=PAGE_BG, strokeWidth=1.5, opacity=1)
    .encode(x=x_enc, y=y_enc, tooltip=[alt.Tooltip(FN, title="Gamut"), *xy_tooltip])
)

point_marks = (
    alt.Chart(points_df)
    .mark_point(filled=True, size=150, strokeWidth=1.6, opacity=1)
    .encode(
        x=x_enc,
        y=y_enc,
        # every point carries its name on the plot, so the marker kinds need no legend
        shape=alt.Shape(
            "Marker",
            type="nominal",
            sort=None,
            scale=alt.Scale(range=["diamond", "circle", "square", "triangle-up"]),
            legend=None,
        ),
        fill=alt.Fill("Marker", type="nominal", sort=None, scale=alt.Scale(range=[INK, PAGE_BG]), legend=None),
        # the darker of the two theme inks outlines every point, so a light mark keeps an edge on the pale fill
        stroke=alt.value(INK if THEME == "light" else PAGE_BG),
        tooltip=[alt.Tooltip(FN, title=NAME), alt.Tooltip("Marker", title=LAYER), *xy_tooltip],
    )
)
point_label_base = alt.Chart(points_df).encode(x=x_enc, y=y_enc, text=alt.Text(FN, type="nominal"))
point_halo = point_label_base.mark_text(
    align="left",
    dx=9,
    fontSize=10,
    fontWeight="bold",
    color=PAGE_BG,
    stroke=PAGE_BG,
    strokeWidth=3.5,
    strokeJoin="round",
)
point_labels = point_label_base.mark_text(align="left", dx=9, fontSize=10, fontWeight="bold", color=INK)

chart = (
    alt.layer(
        fill,
        outline_line,
        locus_hover,
        gamut_halo,
        gamut_lines,
        gamut_corners,
        wavelength_marks,
        wavelength_labels,
        point_marks,
        point_halo,
        point_labels,
    )
    .resolve_scale(color="independent", shape="independent", fill="independent")
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "chromaticity-cie1931-gamut · python · altair · anyplot.ai",
            subtitle=[
                "Spectral locus in nm (NBS Monograph 104, 1968); fill approximate sRGB, clipped outside sRGB",
                "Sample chromaticities are invented",
            ],
            fontSize=16,
            subtitleFontSize=11,
            subtitleColor=INK_MUTED,
            anchor="start",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
    )
    .configure_title(color=INK)
    .configure_legend(
        orient="top-right",
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        labelLimit=260,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
