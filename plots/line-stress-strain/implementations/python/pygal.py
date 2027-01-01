"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (first series always brand green) + semantic anchors.
# Series color order below matches the exact chart.add() call order further down
# (pygal has no per-series color override, so this is how each series gets its hue).
ANYPLOT_NEUTRAL = INK  # baseline / reference-line role (theme-adaptive)
ANYPLOT_MUTED = INK_MUTED  # secondary construction-line role (theme-adaptive)
YIELD_COLOR = "#2ABCCD"  # its own Imprint hue, so the yield dot's legend swatch differs from the tangent's
UTS_COLOR = "#BD8233"  # distinct Imprint hue so UTS reads apart from the Yield dot without the legend
# The last entry belongs to the region-label series, which pygal draws as text only
SERIES_COLORS = (
    "#009E73",
    "#C475FD",
    "#4467A3",
    ANYPLOT_NEUTRAL,
    ANYPLOT_MUTED,
    YIELD_COLOR,
    UTS_COLOR,
    "#AE3030",
    INK,
)

# Constants
OFFSET_STRAIN = 0.002  # the 0.2% offset of the yield method
ELASTIC_FIT_SHARE = 0.5  # the modulus is fitted through the origin on the samples below this share of the peak stress
SLOPE_TOLERANCE = 0.1  # the elastic region ends at the first segment whose slope leaves the modulus by this share
ELASTIC_LABEL_SHARE = 0.6  # the elastic label sits beside the steep elastic line, this share of the way up it
PLASTIC_LABEL_SHARE = 0.1  # the plastic label hangs under the curve this share of the way into its strain range


def round_ticks(top):
    """Ticks from 0 to top at the power of ten just below top: between 1 and 10 of them, for any data."""
    step = 10 ** np.floor(np.log10(top))
    return (np.arange(np.floor(top / step) + 1) * step).tolist()


def hover(point):
    """Hover text of an (strain, stress) point: strain to four decimals, stress in whole MPa."""
    return f"{point[0]:.4f}, {point[1]:.0f} MPa"


def hoverable(points):
    """Points with an invisible dot each, so a line series answers hover on the page and the picture stays the same."""
    return [{"value": (x, y), "node": {"r": 9, "opacity": 0}} for x, y in points]


def no_hover(point):
    """Hover text of the region labels: none."""
    return ""


# Columns: set these to your table's column names
STRAIN = "Engineering Strain (mm/mm)"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# Mild steel tensile test: elastic modulus, Luders plateau, strain hardening, necking to fracture
np.random.seed(42)
YOUNGS_MODULUS = 200_000  # MPa (200 GPa)
ELASTIC_LIMIT_STRAIN = 250.0 / YOUNGS_MODULUS  # end of the linear region, at 250 MPa
YIELD_STRESS = 250.0
UTS_STRAIN, UTS_STRESS = 0.21, 400.0
FRACTURE_STRAIN, FRACTURE_STRESS = 0.30, 330.0
PLATEAU_STRAIN_END = 0.02  # Luders plateau before strain hardening ramps up

elastic_strain = np.linspace(0, ELASTIC_LIMIT_STRAIN, 20)
elastic_stress = YOUNGS_MODULUS * elastic_strain

plateau_strain = np.linspace(ELASTIC_LIMIT_STRAIN, PLATEAU_STRAIN_END, 40)
plateau_stress = YIELD_STRESS + np.random.normal(0, 1.5, plateau_strain.size)

hardening_strain = np.linspace(PLATEAU_STRAIN_END, UTS_STRAIN, 140)
hardening_progress = (hardening_strain - PLATEAU_STRAIN_END) / (UTS_STRAIN - PLATEAU_STRAIN_END)
hardening_stress = YIELD_STRESS + (UTS_STRESS - YIELD_STRESS) * hardening_progress**0.4
hardening_stress += np.random.normal(0, 1.5, hardening_strain.size)

necking_strain = np.linspace(UTS_STRAIN, FRACTURE_STRAIN, 60)
necking_progress = (necking_strain - UTS_STRAIN) / (FRACTURE_STRAIN - UTS_STRAIN)
necking_stress = UTS_STRESS - (UTS_STRESS - FRACTURE_STRESS) * necking_progress**1.3
necking_stress += np.random.normal(0, 1.5, necking_strain.size)

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([elastic_strain, plateau_strain, hardening_strain, necking_strain]),
        STRESS: np.concatenate([elastic_stress, plateau_stress, hardening_stress, necking_stress]),
    }
)

# Plot: the regions and critical points are read off the curve in df
curve = df.dropna(subset=[STRAIN, STRESS]).reset_index(drop=True)
strain = curve[STRAIN].to_numpy(dtype=float)
stress = curve[STRESS].to_numpy(dtype=float)

# Elastic modulus: a least-squares line through the origin over the low-stress samples
low = stress <= ELASTIC_FIT_SHARE * stress.max()
modulus = float(np.sum(stress[low] * strain[low]) / np.sum(strain[low] ** 2))

# Regions: elastic while each segment keeps the modulus' slope, necking after the peak stress
with np.errstate(divide="ignore", invalid="ignore"):
    slopes = np.diff(stress) / np.diff(strain)
departs = np.flatnonzero(~(np.abs(slopes - modulus) <= SLOPE_TOLERANCE * modulus))
elastic_end = int(departs[0]) if departs.size else len(curve) - 1
peak = int(np.argmax(stress))
elastic = curve.iloc[: elastic_end + 1]
plastic = curve.iloc[elastic_end + 1 : peak + 1]
necking = curve.iloc[peak + 1 :]

# 0.2% offset yield: where the offset line first rises through the curve, interpolated between samples
offset_gap = modulus * (strain - OFFSET_STRAIN) - stress
crossings = np.flatnonzero((offset_gap[:-1] < 0) & (offset_gap[1:] >= 0))
if crossings.size:
    cross = int(crossings[0])
    share = -offset_gap[cross] / (offset_gap[cross + 1] - offset_gap[cross])
    yield_strain = strain[cross] + share * (strain[cross + 1] - strain[cross])
    yield_stress = stress[cross] + share * (stress[cross + 1] - stress[cross])
    yield_points = [(yield_strain, yield_stress)]
    yield_label = f"Yield Point (0.2% Offset) — {yield_stress:.0f} MPa"
else:  # the specimen breaks before the offset line reaches the curve
    yield_stress = stress.max()
    yield_points = []
    yield_label = "Yield Point (0.2% Offset) — not reached"

# Construction lines for the 0.2% offset yield method (both capped at the same stress, the next
# hundred MPa above the yield, so the parallel, 0.002-strain-shifted geometry reads clearly)
construction_cap = (np.floor(yield_stress / 100) + 1) * 100
tangent_strain = (0, construction_cap / modulus)
offset_strain = (OFFSET_STRAIN, construction_cap / modulus + OFFSET_STRAIN)

# Title - fontsize scales down only if the string exceeds the ~67-char baseline
title = "line-stress-strain · python · pygal · anyplot.ai"
title_font_size = 66 if len(title) <= 67 else max(44, round(66 * 67 / len(title)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,  # pygal's default guide color is black, lost on the dark page
    major_guide_stroke_color=INK_MUTED,
    colors=SERIES_COLORS,
    value_colors=(INK,) * len(SERIES_COLORS),  # the region labels print in ink on the page
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    value_font_size=36,  # pygal also offsets a printed label by this many pixels from its point
    value_label_font_size=44,
    stroke_width=5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=STRAIN,
    y_title=STRESS,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,  # three wide columns keep the longest entries clear of their neighbours
    legend_box_size=30,
    show_x_guides=False,
    show_y_guides=True,
    show_dots=False,
    print_labels=True,
    margin=70,
    margin_bottom=60,
    margin_left=210,
    margin_right=90,
    xrange=(0, 0.33),
    range=(0, 440),
    x_labels_major_count=7,
    show_minor_x_labels=False,
    truncate_legend=-1,
)
chart.x_labels = [round(v, 2) for v in np.linspace(0, 0.30, 7)]

# Curve, split into the three labeled mechanical regions
chart.add(
    "Elastic",
    hoverable(zip(elastic[STRAIN], elastic[STRESS], strict=True)),
    show_dots=True,
    stroke_style={"width": 5},
    formatter=hover,
)
chart.add(
    "Plastic (Strain Hardening)",
    hoverable(zip(plastic[STRAIN], plastic[STRESS], strict=True)),
    show_dots=True,
    stroke_style={"width": 5},
    formatter=hover,
)
chart.add(
    "Necking",
    hoverable(zip(necking[STRAIN], necking[STRESS], strict=True)),
    show_dots=True,
    stroke_style={"width": 5},
    formatter=hover,
)

# 0.2% offset construction: elastic-modulus tangent + its 0.002-strain-shifted twin
chart.add(
    f"Elastic Modulus (E ≈ {modulus / 1000:.0f} GPa)",
    hoverable([(tangent_strain[0], 0), (tangent_strain[1], construction_cap)]),
    show_dots=True,
    stroke_style={"width": 4, "dasharray": "18, 14"},
    formatter=hover,
)
chart.add(
    "0.2% Offset Line",
    hoverable([(offset_strain[0], 0), (offset_strain[1], construction_cap)]),
    show_dots=True,
    stroke_style={"width": 4, "dasharray": "18, 14"},
    formatter=hover,
)

# Critical points
chart.add(yield_label, yield_points, show_dots=True, dots_size=11, stroke=False, formatter=hover)
chart.add(
    f"Ultimate Tensile Strength — {stress[peak]:.0f} MPa",
    [(strain[peak], stress[peak])],
    show_dots=True,
    dots_size=11,
    stroke=False,
    formatter=hover,
)
chart.add(
    f"Fracture Point — {stress[-1]:.0f} MPa",
    [(strain[-1], stress[-1])],
    show_dots=True,
    dots_size=11,
    stroke=False,
    formatter=hover,
)

# Region labels: pygal prints a point's label to the right of and below the point, so each anchor
# sits where that text clears the curve: partway up the steep elastic line, early on the rising
# plastic curve, and under the start of the falling necking curve. The series has no title, which
# keeps it out of the legend, and no visible dots
elastic_anchor = elastic.iloc[(elastic[STRAIN] - ELASTIC_LABEL_SHARE * elastic[STRAIN].max()).abs().argmin()]
region_labels = [{"value": (elastic_anchor[STRAIN], elastic_anchor[STRESS]), "label": "Elastic"}]
if len(plastic):
    plastic_start, plastic_end = plastic[STRAIN].iloc[0], plastic[STRAIN].iloc[-1]
    plastic_target = plastic_start + PLASTIC_LABEL_SHARE * (plastic_end - plastic_start)
    plastic_anchor = plastic.iloc[(plastic[STRAIN] - plastic_target).abs().argmin()]
    region_labels.append(
        {"value": (plastic_anchor[STRAIN], plastic_anchor[STRESS]), "label": "Plastic (Strain Hardening)"}
    )
if len(necking):
    region_labels.append({"value": (necking[STRAIN].iloc[0], (stress[peak] + stress[-1]) / 2), "label": "Necking"})
chart.add(None, region_labels, show_dots=True, dots_size=0, stroke=False, formatter=no_hover)

# Zoomed inset: the elastic line, the modulus tangent and the 0.2% offset line fill only the first
# percent of the main strain axis, so a second pygal XY chart redraws that corner at its own scale,
# in the empty space under the plastic and necking curve
INSET_X, INSET_Y, INSET_W, INSET_H = 1180, 760, 1880, 560
inset_x_max = offset_strain[1] * 1.1  # a little past the offset line's top end
inset_y_max = construction_cap * 1.05
inset_style = Style(
    background="transparent",
    plot_background=PAGE_BG,
    foreground=INK_MUTED,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=SERIES_COLORS[:2] + SERIES_COLORS[3:6],  # elastic, plastic, tangent, offset, yield: the main hues
    title_font_size=44,
    label_font_size=44,
    major_label_font_size=44,
    stroke_width=4,
)
inset = pygal.XY(
    width=INSET_W,
    height=INSET_H,
    explicit_size=True,  # the nested SVG keeps its own size instead of filling the page
    style=inset_style,
    title="Zoom: Elastic Modulus & 0.2% Offset Region",
    x_title="Strain (mm/mm)",
    y_title="Stress (MPa)",
    show_legend=False,
    show_dots=False,
    show_x_guides=True,
    xrange=(0, inset_x_max),
    range=(0, inset_y_max),
    x_labels_major_count=5,  # at most a few labelled ticks at this small size
    y_labels_major_count=4,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    margin=16,
)
inset.x_labels = round_ticks(inset_x_max)  # for mild steel 0.001 apart, so the 0.002 offset falls on a tick
inset.y_labels = round_ticks(inset_y_max)
sliver = plastic[plastic[STRAIN] <= inset_x_max]
inset.add("Elastic", list(zip(elastic[STRAIN], elastic[STRESS], strict=True)), formatter=hover)
inset.add("Plastic (Strain Hardening)", list(zip(sliver[STRAIN], sliver[STRESS], strict=True)), formatter=hover)
inset.add(
    "Elastic Modulus",
    [(tangent_strain[0], 0), (tangent_strain[1], construction_cap)],
    stroke_style={"width": 3, "dasharray": "12, 10"},
    formatter=hover,
)
inset.add(
    "0.2% Offset Line",
    [(offset_strain[0], 0), (offset_strain[1], construction_cap)],
    stroke_style={"width": 3, "dasharray": "12, 10"},
    formatter=hover,
)
inset.add(yield_label, yield_points, show_dots=True, dots_size=9, stroke=False, formatter=hover)

# Save: the inset's SVG goes into the main chart's SVG, so the PNG and the HTML both carry it
svg_markup = chart.render().decode("utf-8")
inset_markup = inset.render(disable_xml_declaration=True)
svg_markup = svg_markup.replace("</svg>", f'<g transform="translate({INSET_X}, {INSET_Y})">{inset_markup}</g></svg>')

cairosvg.svg2png(
    bytestring=svg_markup.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800
)

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_markup.encode("utf-8"))
