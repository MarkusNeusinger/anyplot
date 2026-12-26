"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import math
import os

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style
from pygal.util import decorate


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per department, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TINT_START = 0.25  # share of white mixed into a department's first team arc
TINT_STEP = 0.1  # further share per team, so neighboring arcs stay apart
BLUE_TINT_START = 0.45  # the blue Operations arcs stay light enough for dark text (4.5:1)
INNER_SHARE = 0.62  # the department wedges take the inner 62 % of the radius, the team ring the outer third
TEAM_FONT = 32
DEPT_FONT = 40
DARK_TEXT = "#1A1A17"  # names on every fill except the blue Operations wedge
LIGHT_TEXT = "#F0EFE8"  # names on the blue Operations wedge
LIGHT_FILL = "#4467A3"  # the department fill that takes light text


def tint(hex_color, share):
    """Mix a hex color with white; share 0 keeps the color."""
    return "#" + "".join(f"{round(int(hex_color[i : i + 2], 16) * (1 - share) + 255 * share):02X}" for i in (1, 3, 5))


# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: level_1
TEAM = "Team"  # role: level_2
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Technology"] * 3 + ["Business"] * 3 + ["Operations"] * 3 + ["Marketing"] * 3,
        TEAM: [
            "Backend Engineering",
            "Frontend Engineering",
            "Data Science",
            "Sales",
            "Finance",
            "Legal",
            "IT Support",
            "Human Resources",
            "Facilities",
            "Brand Design",
            "Digital Marketing",
            "Content Marketing",
        ],
        BUDGET: [200, 175, 45, 160, 105, 45, 85, 45, 40, 45, 30, 25],
    }
)

# Plot
# One pygal series per department: in a multi-series Pie, pygal sizes each
# series' inner wedge by that series' own sum and subdivides its outer ring by
# the series' datapoints, which is a two-level sunburst. The slice step below
# is pygal's own with a wider outer ring, names set along the radius and the
# value in each tooltip; the last datapoint of a series feeds the inner wedge.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=3,
)

chart = pygal.Pie(
    style=custom_style,
    width=2400,
    height=2400,
    title="sunburst-basic · python · pygal · anyplot.ai",
    show_legend=False,
    margin=230,
    # Names never take the pointer, so hovering a name shows its segment's tooltip
    css=["file://style.css", "file://graph.css", "inline:.text-overlay text{pointer-events:none}"],
)


def name_label(serie_node, name, fill, angle_mid, r_mid, font, arc_room):
    """Write a name along the radius at r_mid, on two lines when it is long and the arc has room."""
    words = name.split(" ")
    lines = [name]
    if len(words) > 1 and len(name) > 10 and arc_room >= 2.3 * font:
        cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
        lines = [" ".join(words[:cut]), " ".join(words[cut:])]
    color = LIGHT_TEXT if fill == LIGHT_FILL else DARK_TEXT
    cx, cy = (chart.width - chart.margin_box.x) / 2, (chart.height - chart.margin_box.y) / 2
    x, y = cx + r_mid * math.sin(angle_mid), cy - r_mid * math.cos(angle_mid)
    rotation = math.degrees(angle_mid) - 90 + (180 if math.sin(angle_mid) < 0 else 0)
    node = chart.svg.node(
        serie_node["text_overlay"], "text", transform=f"translate({x:.1f},{y:.1f}) rotate({rotation:.2f})"
    )
    node.set("style", f"fill:{color};font-size:{font}px;text-anchor:middle")
    for k, line in enumerate(lines):
        dy = (k - (len(lines) - 1) / 2) * font * 1.15 + font / 3
        chart.svg.node(node, "tspan", x=0, y=f"{dy:.1f}").text = line


def slice_two_rings(serie, start_angle, total):
    """pygal's Pie.slice with a wide outer ring: inner wedge to INNER_SHARE, team arcs beyond it."""
    serie_node = chart.svg.serie(serie)
    slices = chart.svg.node(serie_node["plot"], class_="slices")
    center = ((chart.width - chart.margin_box.x) / 2.0, (chart.height - chart.margin_box.y) / 2.0)
    radius = min(center)
    inner = radius * INNER_SHARE
    first = start_angle
    metas = POINTS[serie.title]
    for i, meta in enumerate(metas):
        value = meta["value"]
        angle = 2 * math.pi * value / total
        slice_ = decorate(chart.svg, chart.svg.node(slices, class_="slice"), meta)
        chart.svg.slice(
            serie_node, slice_, radius, inner, angle, start_angle, center, f"{meta['name']} {value}", i, meta
        )
        name_label(
            serie_node,
            str(meta["name"]),
            meta["fill"],
            start_angle + angle / 2,
            (radius + inner) / 2,
            TEAM_FONT,
            angle * inner,
        )
        start_angle += angle
    angle = start_angle - first
    dept_slice = chart.svg.node(slices, class_="big_slice")
    chart.svg.slice(
        serie_node, dept_slice, inner, 0, angle, first, center, f"{serie.title} {sum(serie.values)}", i, None
    )
    name_label(serie_node, serie.title, metas[0]["dept_fill"], first + angle / 2, inner / 2, DEPT_FONT, 99999)
    return angle


chart.slice = slice_two_rings
POINTS = {}  # each department's team points, which the slice step reads for names and fills

for i, (dept, group) in enumerate(df.groupby(DEPARTMENT, sort=False)):
    group = group.sort_values(BUDGET, ascending=False)
    base = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    start = BLUE_TINT_START if base == LIGHT_FILL else TINT_START
    points = [
        {
            "value": row[BUDGET],
            "color": tint(base, start + TINT_STEP * k),
            "name": row[TEAM],
            "fill": tint(base, start + TINT_STEP * k) if base != LIGHT_FILL else "",
            "dept_fill": base,
        }
        for k, (_, row) in enumerate(group.iterrows())
    ]
    POINTS[dept] = points
    chart.add(dept, points)

svg = chart.render(is_unicode=True)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", dpi=72)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
