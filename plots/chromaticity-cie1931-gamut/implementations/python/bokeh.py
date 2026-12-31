""" anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 84/100 | Created: 2026-12-31
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DARK_INK = "#1A1A17"  # halo under the outlines: the colored fill is the same in both themes
LIGHT_INK = "#F0EFE8"

# Imprint palette: all eight positions, one per gamut in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LOCUS = "locus"  # the layer names of the spec's Data section
GAMUT = "gamut"
WHITE_POINT = "white point"
SAMPLE = "sample"
MARK_STEP_NM = 10  # wavelength marks on multiples of this step ...
MIN_MARK_GAP = 0.03  # ... unless closer than this (in x, y units) to a mark already placed
XYZ_TO_LINEAR_SRGB = np.array(
    [[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]
)  # IEC 61966-2-1, D65


def polygon_area(xy):
    """Shoelace area of a polygon given as an (n, 2) array of corners."""
    return 0.5 * abs(np.dot(xy[:, 0], np.roll(xy[:, 1], 1)) - np.dot(xy[:, 1], np.roll(xy[:, 0], 1)))


def inside_polygon(px, py, xy):
    """Even-odd ray test: True where the points (px, py) fall inside the closed polygon xy."""
    inside = np.zeros(px.shape, dtype=bool)
    for (x0, y0), (x1, y1) in zip(xy, np.roll(xy, -1, axis=0), strict=True):
        crosses = (y0 > py) != (y1 > py)
        inside ^= crosses & (px < x0 + (py - y0) * (x1 - x0) / np.where(y1 == y0, 1e-12, y1 - y0))
    return inside


# Columns: set these to your table's column names
LAYER = "Layer"  # role: layer
NAME = "Name"  # role: name
WAVELENGTH = "Wavelength (nm)"  # role: wavelength_nm
X = "CIE x"  # role: x
Y = "CIE y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("chromaticities.csv")
# Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
# Colorimetry (1968), Table 2(a), a public-domain work of the US government
locus_xy = [
    (0.1741, 0.0050),
    (0.1740, 0.0050),
    (0.1738, 0.0049),
    (0.1736, 0.0049),
    (0.1733, 0.0048),
    (0.1730, 0.0048),
    (0.1726, 0.0048),
    (0.1721, 0.0048),
    (0.1714, 0.0051),
    (0.1703, 0.0058),
    (0.1689, 0.0069),
    (0.1669, 0.0086),
    (0.1644, 0.0109),
    (0.1611, 0.0138),
    (0.1566, 0.0177),
    (0.1510, 0.0227),
    (0.1440, 0.0297),
    (0.1355, 0.0399),
    (0.1241, 0.0578),
    (0.1096, 0.0868),
    (0.0913, 0.1327),
    (0.0687, 0.2007),
    (0.0454, 0.2950),
    (0.0235, 0.4127),
    (0.0082, 0.5384),
    (0.0039, 0.6548),
    (0.0139, 0.7502),
    (0.0389, 0.8120),
    (0.0743, 0.8338),
    (0.1142, 0.8262),
    (0.1547, 0.8059),
    (0.1929, 0.7816),
    (0.2296, 0.7543),
    (0.2658, 0.7243),
    (0.3016, 0.6923),
    (0.3373, 0.6589),
    (0.3731, 0.6245),
    (0.4087, 0.5896),
    (0.4441, 0.5547),
    (0.4788, 0.5202),
    (0.5125, 0.4866),
    (0.5448, 0.4544),
    (0.5752, 0.4242),
    (0.6029, 0.3965),
    (0.6270, 0.3725),
    (0.6482, 0.3514),
    (0.6658, 0.3340),
    (0.6801, 0.3197),
    (0.6915, 0.3083),
    (0.7006, 0.2993),
    (0.7079, 0.2920),
    (0.7140, 0.2859),
    (0.7190, 0.2809),
    (0.7230, 0.2770),
    (0.7260, 0.2740),
    (0.7283, 0.2717),
    (0.7300, 0.2700),
    (0.7311, 0.2689),
    (0.7320, 0.2680),
    (0.7327, 0.2673),
    (0.7334, 0.2666),
    (0.7340, 0.2660),
    (0.7344, 0.2656),
    (0.7346, 0.2654),
    (0.7347, 0.2653),
]
locus = pd.DataFrame(locus_xy, columns=[X, Y])
locus[LAYER] = LOCUS
locus[NAME] = "Spectral locus"
locus[WAVELENGTH] = np.arange(380, 701, 5, dtype=float)
# Display primaries from the standards; the bioluminescent emissions are invented chromaticities
others = pd.DataFrame(
    [
        (GAMUT, "sRGB", 0.64, 0.33),
        (GAMUT, "sRGB", 0.30, 0.60),
        (GAMUT, "sRGB", 0.15, 0.06),
        (GAMUT, "Rec. 2020", 0.708, 0.292),
        (GAMUT, "Rec. 2020", 0.170, 0.797),
        (GAMUT, "Rec. 2020", 0.131, 0.046),
        (WHITE_POINT, "D65", 0.3127, 0.3290),
        (SAMPLE, "Firefly lantern", 0.405, 0.545),
        (SAMPLE, "Foxfire fungus", 0.215, 0.520),
        (SAMPLE, "Glowworm", 0.255, 0.655),
        (SAMPLE, "Dinoflagellate bloom", 0.145, 0.120),
        (SAMPLE, "Deep-sea jellyfish", 0.105, 0.255),
        (SAMPLE, "Railroad worm head lamp", 0.590, 0.365),
    ],
    columns=[LAYER, NAME, X, Y],
)
df = pd.concat([locus, others], ignore_index=True)[[LAYER, NAME, WAVELENGTH, X, Y]]

# Plot: reads only df and the constants above
spectrum = df[df[WAVELENGTH].notna()].sort_values(WAVELENGTH).reset_index(drop=True)  # only locus rows have one
gamuts = df[df[LAYER] == GAMUT]
whites = df[df[LAYER] == WHITE_POINT]
samples = df[df[LAYER] == SAMPLE]
outline = spectrum[[X, Y]].to_numpy()
locus_area = polygon_area(outline)

# Equal scale on a square canvas: the y span sets x span through the frame's pixel ratio
W, H = 2400, 2400
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 200, 60, 130, 190
frame_w, frame_h = W - BORDER_LEFT - BORDER_RIGHT, H - BORDER_TOP - BORDER_BOTTOM
y_lo, y_hi = df[Y].min() - 0.06, df[Y].max() + 0.07
x_lo = df[X].min() - 0.075
x_hi = x_lo + (y_hi - y_lo) * frame_w / frame_h

# Fill: every grid point inside the outline in approximate sRGB (fixed luminance, then normalized)
grid_x = np.linspace(x_lo, x_hi, 640)
grid_y = np.linspace(y_lo, y_hi, int(640 * (y_hi - y_lo) / (x_hi - x_lo)))
gx, gy = np.meshgrid(grid_x, grid_y)
gy_safe = np.maximum(gy, 1e-4)  # points at y <= 0 lie outside the outline and stay transparent
xyz = np.stack([gx / gy_safe, np.ones_like(gx), (1 - gx - gy) / gy_safe], axis=-1)
rgb = np.clip(xyz @ XYZ_TO_LINEAR_SRGB.T, 0, None)
rgb = rgb / np.nanmax(rgb, axis=-1, keepdims=True)
rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
inside = inside_polygon(gx, gy, outline)
rgba = np.zeros(gx.shape + (4,), dtype=np.uint8)
rgba[..., :3] = np.nan_to_num(np.round(rgb * 255)).astype(np.uint8)
rgba[..., 3] = np.where(inside, 255, 0)
fill_image = rgba.view(dtype=np.uint32).reshape(gx.shape)

title = "chromaticity-cie1931-gamut · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    title=title,
    x_axis_label=X,
    y_axis_label=Y,
    x_range=Range1d(x_lo, x_hi),
    y_range=Range1d(y_lo, y_hi),
    toolbar_location=None,
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
)
p.image_rgba(image=[fill_image], x=x_lo, y=y_lo, dw=x_hi - x_lo, dh=y_hi - y_lo)

# Spectral locus closed by the straight line of purples
p.line(x=outline[:, 0], y=outline[:, 1], line_color=INK, line_width=5)
p.line(x=outline[[0, -1], 0], y=outline[[0, -1], 1], line_color=INK, line_width=4, line_dash=[18, 12])
locus_dots = p.scatter(x=X, y=Y, source=ColumnDataSource(spectrum), size=7, color=INK)

# Wavelength marks: multiples of the step, thinned greedily where the curve crowds
candidates = spectrum[spectrum[WAVELENGTH] % MARK_STEP_NM == 0]
candidates = pd.concat([spectrum.iloc[[0, -1]], candidates]).drop_duplicates(WAVELENGTH)
kept = []
for _, row in candidates.iterrows():
    if all(np.hypot(row[X] - k[X], row[Y] - k[Y]) >= MIN_MARK_GAP for k in kept):
        kept.append(row)
marks = pd.DataFrame(kept).sort_values(WAVELENGTH)
centre_x, centre_y = (outline.min(axis=0) + outline.max(axis=0)) / 2  # labels point away from the middle
direction = np.column_stack([marks[X] - centre_x, marks[Y] - centre_y])
direction = direction / np.linalg.norm(direction, axis=1, keepdims=True)
p.segment(
    x0=marks[X],
    y0=marks[Y],
    x1=marks[X] + 0.014 * direction[:, 0],
    y1=marks[Y] + 0.014 * direction[:, 1],
    line_color=INK,
    line_width=4,
)
mark_source = ColumnDataSource(
    {
        "x": marks[X] + 0.034 * direction[:, 0],
        "y": marks[Y] + 0.034 * direction[:, 1],
        "text": [f"{w:.0f}" for w in marks[WAVELENGTH]],
    }
)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=mark_source,
        text_font_size="27pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)

# Gamut triangles: a dark halo under each colored outline keeps it readable on the fill
legend_items = []
gamut_corners = []
for i, (gamut, corners) in enumerate(gamuts.groupby(NAME, sort=False)):
    closed = pd.concat([corners, corners.iloc[[0]]])
    share = polygon_area(corners[[X, Y]].to_numpy()) / locus_area
    halo = p.line(x=closed[X], y=closed[Y], line_color=DARK_INK, line_width=15, line_alpha=0.85)
    edge = p.line(
        x=closed[X], y=closed[Y], line_color=IMPRINT_PALETTE[i], line_width=7, line_dash="solid" if i == 0 else [24, 10]
    )
    corner = p.scatter(
        x=X, y=Y, source=ColumnDataSource(corners), size=22, color=IMPRINT_PALETTE[i], line_color=DARK_INK, line_width=4
    )
    gamut_corners.append(corner)
    legend_items.append(LegendItem(label=f"{gamut} gamut ({share:.1%} of the diagram)", renderers=[halo, edge, corner]))

# D65 white point and the invented samples, each named beside its mark
white = p.scatter(
    x=X,
    y=Y,
    source=ColumnDataSource(whites),
    marker="circle_cross",
    size=38,
    fill_color=LIGHT_INK,
    line_color=DARK_INK,
    line_width=4,
)
sample_marks = p.scatter(
    x=X,
    y=Y,
    source=ColumnDataSource(samples),
    marker="diamond",
    size=40,
    fill_color=IMPRINT_PALETTE[3],
    line_color=DARK_INK,
    line_width=4,
)
legend_items.append(LegendItem(label=f"{', '.join(whites[NAME])} white point", renderers=[white]))
legend_items.append(LegendItem(label="Bioluminescence (invented values)", renderers=[sample_marks]))
for layer_rows in (whites, samples):
    # names on the long-wavelength side sit left of their mark, clear of the locus labels
    on_right = layer_rows[X] > centre_x + 0.1
    named = layer_rows.assign(align=np.where(on_right, "right", "left"), offset=np.where(on_right, -30, 30))
    p.add_layout(
        LabelSet(
            x=X,
            y=Y,
            text=NAME,
            source=ColumnDataSource(named),
            x_offset="offset",
            text_align="align",
            y_offset=-2,
            text_font_size="26pt",
            text_color=INK,
            text_baseline="middle",
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.85,
            border_line_color=INK_SOFT,
            border_line_alpha=0.6,
        )
    )

legend = Legend(items=legend_items, location="top_right")
p.add_layout(legend)

# Hover: wavelength on the locus, name and chromaticity on the other marks
p.add_tools(
    HoverTool(
        renderers=[locus_dots],
        tooltips=[(WAVELENGTH, f"@{{{WAVELENGTH}}}{{0}}"), (X, f"@{{{X}}}{{0.0000}}"), (Y, f"@{{{Y}}}{{0.0000}}")],
    )
)
p.add_tools(
    HoverTool(
        renderers=[*gamut_corners, white, sample_marks],
        tooltips=[
            (LAYER, f"@{{{LAYER}}}"),
            (NAME, f"@{{{NAME}}}"),
            (X, f"@{{{X}}}{{0.000}}"),
            (Y, f"@{{{Y}}}{{0.000}}"),
        ],
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
for axis in (p.xaxis, p.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.major_tick_line_color = None
    axis.minor_tick_line_color = None
for grid in (p.xgrid, p.ygrid):
    grid.grid_line_color = INK
    grid.grid_line_alpha = 0.15
p.legend.label_text_font_size = "30pt"
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = 56
p.legend.glyph_width = 70
p.legend.label_standoff = 16
p.legend.spacing = 14
p.legend.padding = 24
p.legend.margin = 30
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.click_policy = "none"

# Save
output_file(f"plot-{THEME}.html", title=title)
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
