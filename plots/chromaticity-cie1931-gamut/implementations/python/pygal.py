"""anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-31
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per gamut or marker group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYER_LEGEND = {"white point": "White point", "sample": "Grow-light LEDs (invented)"}
MARKED_NM = [380, 460, *range(470, 621, 10), 700]  # every 10 nm in the open middle, marks at the crowded ends
SRGB_FROM_XYZ = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
FILL_ROWS = 220  # horizontal runs of the chromaticity fill
FILL_COLS = 200
FILL_LEVELS = 24  # steps per sRGB channel the fill is grouped into
FINE_FACTOR = 3  # rows along the line of purples are this many times thinner
PAD_SHARE = 0.08  # room around the locus for its wavelength labels, as a share of its height
LABEL_SHARE = 0.048  # distance of a wavelength label from its mark, as a share of the locus height
LEGEND_COLUMNS = 2
PLOT_HEIGHT = 1774  # pygal's plot box height at this layout, used to give x and y one scale
Y_AXIS_ROOM = 217  # y title and tick labels left of the plot box
LABEL_SHIFT_PX = 28  # pygal prints a label this far right of its point once the style rules apply
CHAR_PX = 24  # width of one label character at the value font size


def polygon_area(px, py):
    """Shoelace area of a closed polygon."""
    return 0.5 * abs(np.dot(px, np.roll(py, -1)) - np.dot(py, np.roll(px, -1)))


def tick_step(span):
    """A 1-2-5 step that gives about ten ticks over span."""
    raw = span / 10
    magnitude = 10 ** math.floor(math.log10(raw))
    return next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw)


def crossings(row_y, x0, y0, x1, y1):
    """Sorted x where the closed outline crosses the horizontal line at row_y."""
    crosses = (y0 - row_y) * (y1 - row_y) < 0
    share = (row_y - y0[crosses]) / (y1[crosses] - y0[crosses])
    return np.sort(x0[crosses] + share * (x1[crosses] - x0[crosses]))


# Columns: set these to your table's column names
LAYER = "Layer"  # role: layer
NAME = "Name"  # role: name
WAVELENGTH = "Wavelength (nm)"  # role: wavelength_nm
CIE_X = "CIE x"  # role: x
CIE_Y = "CIE y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("chromaticities.csv")
# Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
# Colorimetry (1968), Table 2(a), a public-domain work of the US government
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
gamuts = {
    "sRGB": [(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)],
    "Rec. 2020": [(0.708, 0.292), (0.170, 0.797), (0.131, 0.046)],
}
# Invented chromaticities of horticultural grow-light LEDs, not measurements
samples = {
    "Blue LED": (0.200, 0.190),
    "Magenta mix": (0.300, 0.260),
    "Red mix": (0.480, 0.340),
    "Grow white": (0.380, 0.390),
    "Lime LED": (0.280, 0.470),
}
rows = [("locus", "spectral locus", 380 + 5 * i, x, y) for i, (x, y) in enumerate(locus_xy)]
rows += [("gamut", gamut, np.nan, x, y) for gamut, primaries in gamuts.items() for x, y in primaries]
rows += [("white point", "D65", np.nan, 0.3127, 0.3290)]
rows += [("sample", name, np.nan, x, y) for name, (x, y) in samples.items()]
df = pd.DataFrame(rows, columns=[LAYER, NAME, WAVELENGTH, CIE_X, CIE_Y])

# Plot: reads only df and the constants above
points = df.dropna(subset=[CIE_X, CIE_Y])
# The locus is the rows that carry a wavelength; a name with three or more other rows is a gamut
locus = points[points[WAVELENGTH].notna()].sort_values(WAVELENGTH)
others = points[points[WAVELENGTH].isna()]
name_counts = others[NAME].value_counts()
gamut_rows = others[others[NAME].map(name_counts).fillna(0).ge(3)]
marker_rows = others.drop(gamut_rows.index)
gamut_names = list(gamut_rows[NAME].unique())
marker_layers = list(marker_rows[LAYER].dropna().unique())

lx = locus[CIE_X].to_numpy(dtype=float)
ly = locus[CIE_Y].to_numpy(dtype=float)
locus_area = polygon_area(lx, ly)
locus_height = ly.max() - ly.min()
pad = PAD_SHARE * locus_height
x_lo, x_hi = points[CIE_X].min() - pad, points[CIE_X].max() + pad
y_lo, y_hi = points[CIE_Y].min() - pad, points[CIE_Y].max() + pad
units_per_px = (y_hi - y_lo) / PLOT_HEIGHT
step = tick_step(y_hi - y_lo)

# Chromaticity fill: each row inside the outline is split into cells, each cell colored by
# its x, y converted to sRGB at a fixed luminance, clipped outside the sRGB triangle and
# normalized; cells of one color merge into runs, one pygal series per color
edge_x0, edge_y0 = lx, ly
edge_x1, edge_y1 = np.roll(lx, -1), np.roll(ly, -1)
row_step = locus_height / FILL_ROWS
# Below the top of the line of purples the outline's lower edge is that line, so the rows are thinner there
fine_step = row_step / FINE_FACTOR
purple_top = max(ly[0], ly[-1])
fine_count = math.ceil((purple_top - ly.min()) / fine_step)
coarse_start = ly.min() + fine_count * fine_step
coarse_count = round((ly.max() - coarse_start) / row_step)
fill_rows = [(ly.min() + fine_step * (i + 0.5), fine_step) for i in range(fine_count)]
fill_rows += [(coarse_start + row_step * (i + 0.5), row_step) for i in range(coarse_count)]
runs = {}
for row_y, thickness in fill_rows:
    hits = crossings(row_y, edge_x0, edge_y0, edge_x1, edge_y1)
    # A row has height: end it where its top and bottom edges are still inside the outline
    below = crossings(row_y - thickness / 2, edge_x0, edge_y0, edge_x1, edge_y1)
    above = crossings(row_y + thickness / 2, edge_x0, edge_y0, edge_x1, edge_y1)
    if len(below) == len(hits) == len(above):
        stacked = np.stack([hits, below, above])
        lefts, rights = stacked.max(axis=0)[::2], stacked.min(axis=0)[1::2]
    else:
        lefts, rights = hits[::2], hits[1::2]
    for left, right in zip(lefts, rights, strict=False):
        if right <= left:
            continue
        cells = max(1, round((right - left) / (lx.max() - lx.min()) * FILL_COLS))
        bounds = np.linspace(left, right, cells + 1)
        centers = (bounds[:-1] + bounds[1:]) / 2
        xyz = np.stack([centers / row_y, np.ones_like(centers), (1 - centers - row_y) / row_y])
        linear = np.clip(SRGB_FROM_XYZ @ xyz, 0, None)
        peak = linear.max(axis=0)
        linear = np.divide(linear, peak, out=np.zeros_like(linear), where=peak > 0)
        encoded = np.where(linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)
        levels = np.clip(np.round(encoded * (FILL_LEVELS - 1)), 0, FILL_LEVELS - 1).astype(int)
        start = 0
        for cell in range(1, cells + 1):
            if cell == cells or (levels[:, cell] != levels[:, start]).any():
                color = "#" + "".join(f"{round(v * 255 / (FILL_LEVELS - 1)):02X}" for v in levels[:, start])
                runs.setdefault((color, thickness), []).extend([(bounds[start], row_y), (bounds[cell], row_y), None])
                start = cell

# Series order fixes the drawing order: fill, locus, purples, halos, gamuts, labels, markers
label_index = len(runs) + 2 + 2 * len(gamut_names)
series_count = label_index + 1 + len(marker_layers)
series_colors = [
    *[color for color, _ in runs],
    INK,
    INK,
    *[PAGE_BG] * len(gamut_names),
    *[IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(gamut_names))],
    INK_SOFT,
    *[IMPRINT_PALETTE[(len(gamut_names) + i) % len(IMPRINT_PALETTE)] for i in range(len(marker_layers))],
]
# Text on the markers sits on the theme-independent fill, so it stays dark in both themes
text_colors = [INK] * label_index + [INK_SOFT] + ["#1A1A17"] * len(marker_layers)

# pygal reserves a bottom legend row for untitled series too; give that space back
legend_rows = math.ceil((2 + len(gamut_names) + len(marker_layers)) / LEGEND_COLUMNS)
legend_slack = 1.5 * 44 * (series_count // LEGEND_COLUMNS - legend_rows)

# Square canvas, with side margins that give the plot box the shape of the axis ranges
plot_width = PLOT_HEIGHT * (x_hi - x_lo) / (y_hi - y_lo)
margin_side = (2400 - Y_AXIS_ROOM - plot_width) / 2

title = "chromaticity-cie1931-gamut · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(series_colors),
    value_colors=tuple(text_colors),
    title_font_size=58,  # one line within the narrow, equal-scale plot width
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    value_label_font_size=40,
    tooltip_font_size=36,
    stroke_width="inherit",  # lets each series' stroke_style width reach its path
    opacity="1",
    stroke_opacity="1",
)
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    x_title=CIE_X,
    y_title=CIE_Y,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
    x_labels=[round(v, 6) for v in np.arange(math.floor(points[CIE_X].min() / step) * step, x_hi + step * 1e-6, step)],
    y_labels=[round(v, 6) for v in np.arange(math.floor(points[CIE_Y].min() / step) * step, y_hi + step * 1e-6, step)],
    x_value_formatter=lambda v: f"{v:g}",
    value_formatter=lambda v: f"{v:g}",
    show_x_guides=True,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=LEGEND_COLUMNS,
    legend_box_size=36,
    truncate_legend=-1,
    print_labels=True,
    margin_left=margin_side,
    margin_right=margin_side,
    margin_top=40,
    margin_bottom=90 - legend_slack,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
        "inline:.guides line.guide { stroke-opacity: 0.25; }",
        "inline:.text-overlay text { font-weight: bold; transform: translate(-12px, -40px); }",
        "inline:.dots .dot { stroke: #1A1A17; stroke-width: 4px; }",
    ],
)

# Fill runs: butt ends, so the fill stops at the outline
for (_, thickness), run in runs.items():
    chart.add(
        None,
        run,
        show_dots=False,
        allow_interruptions=True,
        stroke_style={"width": thickness / units_per_px * 1.25, "linecap": "butt"},
    )

# Spectral locus with wavelength marks; unmarked points keep an invisible dot for the hover
chart.add(
    "Spectral locus (nm)",
    [
        {
            "value": (x, y),
            "node": {"r": 12 if nm in MARKED_NM else 9, "opacity": 1 if nm in MARKED_NM else 0},
            "formatter": lambda p, nm=nm: f"{nm:.0f} nm: x {p[0]:.4f}, y {p[1]:.4f}",
        }
        for nm, x, y in zip(locus[WAVELENGTH], lx, ly, strict=True)
    ],
    stroke_style={"width": 6, "linejoin": "round"},
)
chart.add(
    "Line of purples", [(lx[0], ly[0]), (lx[-1], ly[-1])], show_dots=False, stroke_style={"width": 6, "linecap": "butt"}
)

# Gamut outlines: a wide page-colored halo under each keeps it readable on the fill
gamut_corners = {
    name: list(zip(group[CIE_X], group[CIE_Y], strict=True)) for name, group in gamut_rows.groupby(NAME, sort=False)
}
for name in gamut_names:
    chart.add(None, [*gamut_corners[name], gamut_corners[name][0]], show_dots=False, stroke_style={"width": 22})
for name in gamut_names:
    corners = gamut_corners[name]
    coverage = polygon_area(*np.array(corners).T) / locus_area
    chart.add(
        f"{name}: {coverage:.1%} of visible",
        [
            {"value": corner, "formatter": lambda p, name=name: f"{name} primary: x {p[0]:.3f}, y {p[1]:.3f}"}
            for corner in [*corners, corners[0]]
        ],
        dots_size=13,
        stroke_style={"width": 9, "linejoin": "round"},
    )

# Wavelength labels: pushed outward along the locus normal, centered on that point
label_points = []
for i, (nm, x, y) in enumerate(zip(locus[WAVELENGTH], lx, ly, strict=True)):
    if nm in MARKED_NM:
        nx = ly[min(i + 1, len(ly) - 1)] - ly[max(i - 1, 0)]
        ny = lx[max(i - 1, 0)] - lx[min(i + 1, len(lx) - 1)]
        if nx * (x - lx.mean()) + ny * (y - ly.mean()) < 0:
            nx, ny = -nx, -ny
        length = math.hypot(nx, ny)
        text = f"{nm:.0f}"
        center_x = x + LABEL_SHARE * locus_height * nx / length
        center_y = y + LABEL_SHARE * locus_height * ny / length
        start_x = center_x - (LABEL_SHIFT_PX + len(text) * CHAR_PX / 2) * units_per_px
        label_points.append({"value": (start_x, center_y), "label": text, "node": {"r": 0}})
chart.add(None, label_points, stroke=False)

# White point and samples: named markers on top of the fill
for layer in marker_layers:
    group = marker_rows[marker_rows[LAYER] == layer]
    legend = LAYER_LEGEND.get(layer, str(layer))
    if len(group) == 1:
        legend = f"{legend} {group[NAME].iloc[0]}"
    chart.add(
        legend,
        [
            {
                "value": (x, y),
                "label": str(name),
                "formatter": lambda p, name=name: f"{name}: x {p[0]:.4f}, y {p[1]:.4f}",
            }
            for name, x, y in zip(group[NAME], group[CIE_X], group[CIE_Y], strict=True)
        ],
        stroke=False,
        dots_size=17,
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
