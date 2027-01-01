""" anyplot.ai
heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import math
import os
from itertools import pairwise

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Constants
# imprint_seq, fields ramp (colored cells fill the plot): (position, hex) stops with their own set per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
MONTH = "Month"  # role: angular
YEAR = "Year"  # role: radial
VISITORS = "Visitors (thousand)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("arrivals.csv")
# Monthly tourist arrivals at a Mediterranean coastal resort: summer peak, quiet winter, steady growth
np.random.seed(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
season = np.array([22, 24, 38, 58, 84, 118, 152, 160, 112, 66, 30, 28], dtype=float)
year_list = [2012, 2013, 2014, 2015, 2016, 2017]
df = pd.DataFrame(
    [
        (m, y, season[j] * (1 + 0.04 * i) + np.random.normal(0, 3.0))
        for i, y in enumerate(year_list)
        for j, m in enumerate(month_names)
    ],
    columns=[MONTH, YEAR, VISITORS],
)

# Plot
table = df.pivot_table(index=YEAR, columns=MONTH, values=VISITORS, sort=False)
months = table.columns.tolist()
years = table.index.tolist()
vmin, vmax = np.nanmin(table.to_numpy()), np.nanmax(table.to_numpy())


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def val_to_hex(val):
    if np.isnan(val):  # a missing cell stays visibly empty, in the muted tone
        return INK_MUTED
    return ramp_color(SEQ_FIELDS, (val - vmin) / (vmax - vmin))


# pygal's Pie draws one series as a single ring (inner_radius sets the hole) with equal sectors,
# starting at 12 o'clock and running clockwise. A multi-series Pie would lay the series out as
# consecutive sectors instead of rings, so each year is its own single-series Pie, scaled to
# its ring radius and nested in one SVG. Ring 0 (the first year) is innermost.
SIZE = 2400
CX, CY = SIZE / 2, 1170
R_HOLE, R_OUT = 260, 860
ring_w = (R_OUT - R_HOLE) / len(years)
PIE_BASE = 1000  # side of each pie chart; its outer radius is 0.9 * PIE_BASE / 2
PIE_R = 0.9 * PIE_BASE / 2

ring_svgs, hit_svgs = [], []
for i, y in enumerate(years):
    r0, r1 = R_HOLE + i * ring_w, R_HOLE + (i + 1) * ring_w
    side = 2 * r1 * (PIE_BASE / 2) / PIE_R
    for layer, svgs in (("cells", ring_svgs), ("hit", hit_svgs)):
        hit = layer == "hit"
        ring_style = Style(
            background="transparent",
            plot_background="transparent",
            colors=tuple("transparent" if hit else val_to_hex(table.loc[y, m]) for m in months),
            opacity=1,
            opacity_hover=1,
            stroke_width=0 if hit else 4,
            stroke_width_hover=0,
            tooltip_font_size=42
            * PIE_BASE
            / side,  # the ring svg is scaled to its radius; keep the text 42 px on the page
        )
        ring = pygal.Pie(
            width=PIE_BASE,
            height=PIE_BASE,
            style=ring_style,
            inner_radius=0.9 * r0 / r1,  # pygal measures the hole against the pie's full radius, not its 0.9 outer edge
            show_legend=False,
            print_values=False,
            margin=0,
        )
        for m in months:
            # equal sectors; colour carries the value. The title is the tooltip's one line, so its value text stays empty
            ring.add(f"{m} {y}: {table.loc[y, m]:.0f}k", 1, formatter=lambda _: "")
        inner = ring.render().decode("utf-8")
        inner = inner[inner.index("<svg") :]
        svgs.append(
            inner.replace(
                "<svg",
                f'<svg x="{CX - side / 2:.2f}" y="{CY - side / 2:.2f}" width="{side:.2f}" height="{side:.2f}" '
                'overflow="visible"',
                1,
            )
        )

# Overlay text: title, subtitle, month labels around the rim, a year label in the January cell of each ring
FONT = "DejaVu Sans, sans-serif"
# Thin page-coloured borders between cells: ring circles and radial seams, drawn over the pies
borders = "".join(
    f'<circle cx="{CX}" cy="{CY}" r="{R_HOLE + k * ring_w:.1f}" fill="none" stroke="{PAGE_BG}" stroke-width="5"/>'
    for k in range(len(years) + 1)
) + "".join(
    f'<line x1="{CX + R_HOLE * math.sin(j * 2 * math.pi / len(months)):.1f}" '
    f'y1="{CY - R_HOLE * math.cos(j * 2 * math.pi / len(months)):.1f}" '
    f'x2="{CX + R_OUT * math.sin(j * 2 * math.pi / len(months)):.1f}" '
    f'y2="{CY - R_OUT * math.cos(j * 2 * math.pi / len(months)):.1f}" stroke="{PAGE_BG}" stroke-width="5"/>'
    for j in range(len(months))
)
texts = [
    f'<text x="{CX}" y="100" text-anchor="middle" fill="{INK}" font-size="60" font-weight="bold" font-family="{FONT}">'
    "heatmap-polar · python · pygal · anyplot.ai</text>",
    f'<text x="{CX}" y="170" text-anchor="middle" fill="{INK_SOFT}" font-size="42" font-family="{FONT}">'
    f"Monthly tourist arrivals; rings run from {years[0]} (inner) to {years[-1]} (outer)</text>",
]
for j, month in enumerate(months):
    angle = (j + 0.5) * 2 * math.pi / len(months)
    lx, ly = CX + (R_OUT + 95) * math.sin(angle), CY - (R_OUT + 95) * math.cos(angle)
    texts.append(
        f'<text x="{lx:.0f}" y="{ly:.0f}" text-anchor="middle" dominant-baseline="central" fill="{INK}" '
        f'font-size="46" font-weight="500" font-family="{FONT}">{month}</text>'
    )
jan_angle = 0.5 * 2 * math.pi / len(months)  # the middle of the January cell
for i, y in enumerate(years):
    r_mid = R_HOLE + (i + 0.5) * ring_w
    texts.append(
        f'<text x="{CX + r_mid * math.sin(jan_angle):.0f}" y="{CY - r_mid * math.cos(jan_angle):.0f}" '
        f'text-anchor="middle" dominant-baseline="central" fill="{INK}" font-size="40" font-weight="bold" '
        f'font-family="{FONT}">{y}</text>'
    )

# Colour bar (pygal has none): horizontal gradient from the same two-stop colormap
cb_w, cb_h = 700, 48
cb_x, cb_y = CX - cb_w / 2, 2250
grad_stops = "".join(f'<stop offset="{p * 100:.1f}%" stop-color="{c}"/>' for p, c in SEQ_FIELDS)
cb_ticks = range(math.ceil(vmin / 50) * 50, int(vmax) + 1, 50)
tick_marks = "".join(
    f'<line x1="{cb_x + (v - vmin) / (vmax - vmin) * cb_w:.1f}" y1="{cb_y + cb_h}" '
    f'x2="{cb_x + (v - vmin) / (vmax - vmin) * cb_w:.1f}" y2="{cb_y + cb_h + 12}" stroke="{INK_MUTED}" stroke-width="3"/>'
    f'<text x="{cb_x + (v - vmin) / (vmax - vmin) * cb_w:.1f}" y="{cb_y + cb_h + 60}" text-anchor="middle" '
    f'fill="{INK_SOFT}" font-size="44" font-family="{FONT}">{v}</text>'
    for v in cb_ticks
)
colorbar = f"""
<defs><linearGradient id="cbGrad" x1="0" y1="0" x2="1" y2="0">{grad_stops}</linearGradient></defs>
<rect x="{cb_x}" y="{cb_y}" width="{cb_w}" height="{cb_h}" fill="url(#cbGrad)"/>
<rect x="{cb_x}" y="{cb_y}" width="{cb_w}" height="{cb_h}" fill="none" stroke="{INK_MUTED}" stroke-width="2"/>
<text x="{CX}" y="{cb_y - 20}" text-anchor="middle" fill="{INK_SOFT}" font-size="44" font-family="{FONT}">{VISITORS}</text>
{tick_marks}
"""

svg_head = (
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">'
    f'<rect width="{SIZE}" height="{SIZE}" fill="{PAGE_BG}"/>'
)
picture = "".join(ring_svgs) + borders + "".join(texts) + colorbar
svg_str = svg_head + picture + "</svg>"
# Interactive page: a transparent copy of the rings on top takes the hover, so one tooltip box draws in front of everything
page_svg = svg_head + f'<g pointer-events="none">{picture}</g><g class="hit">' + "".join(hit_svgs) + "</g></svg>"
hit_css = (
    ".hit .background, .hit .tooltip-box { pointer-events: none; }"  # the pointer passes through backgrounds and boxes
    ".hit svg:not(:hover) .tooltip { display: none !important; }"  # only the hovered ring shows its box
    f".hit .tooltip rect {{ fill: {ELEVATED_BG} !important; stroke: {INK_MUTED} !important; stroke-width: 2px; "
    "fill-opacity: 1; }"
    f".hit .tooltip .legend {{ fill: {INK} !important; font-size: 1em !important; }}"
)

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>body{{margin:0;background:{PAGE_BG};}}{hit_css}</style>"
        f"</head><body>{page_svg}</body></html>"
    )

cairosvg.svg2png(
    bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=SIZE, output_height=SIZE
)
