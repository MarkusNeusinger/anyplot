"""anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import re
import sys


# This file is named pygal.py, so `import pygal` would resolve to it; drop the
# script's own directory from sys.path so the installed pygal package wins.
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Lithology -> Imprint color. Patterns, not hue, carry the geological meaning;
# distinct hues keep the rock types apart. Unknown lithologies take a free palette color.
LITH_COLOR = {
    "sandstone": "#009E73",
    "shale": "#C475FD",
    "limestone": "#4467A3",
    "siltstone": "#BD8233",
    "conglomerate": "#954477",
    "mudstone": "#2ABCCD",
    "dolomite": "#99B314",
}
# FGDC-style fill patterns: (tile width, tile height, hatch marks drawn in the darkened tone "@")
LITH_PATTERN = {
    "sandstone": (  # stipple dots
        34,
        34,
        [
            '<circle cx="9" cy="9" r="3" fill="@"/><circle cx="26" cy="26" r="3" fill="@"/>',
            '<circle cx="26" cy="9" r="2" fill="@"/><circle cx="9" cy="26" r="2" fill="@"/>',
        ],
    ),
    "shale": (  # horizontal dashes
        48,
        20,
        ['<line x1="3" y1="10" x2="32" y2="10" stroke="@" stroke-width="2.5"/>'],
    ),
    "limestone": (  # brick / blocky carbonate
        56,
        34,
        [
            '<line x1="0" y1="0" x2="56" y2="0" stroke="@" stroke-width="2"/>',
            '<line x1="0" y1="17" x2="56" y2="17" stroke="@" stroke-width="2"/>',
            '<line x1="28" y1="0" x2="28" y2="17" stroke="@" stroke-width="2"/>',
            '<line x1="0" y1="17" x2="0" y2="34" stroke="@" stroke-width="2"/>',
            '<line x1="56" y1="17" x2="56" y2="34" stroke="@" stroke-width="2"/>',
        ],
    ),
    "siltstone": (  # short broken dashes
        36,
        26,
        [
            '<line x1="4" y1="7" x2="16" y2="7" stroke="@" stroke-width="2.2"/>',
            '<line x1="20" y1="18" x2="32" y2="18" stroke="@" stroke-width="2.2"/>',
        ],
    ),
    "conglomerate": (  # pebble outlines
        46,
        46,
        [
            '<circle cx="13" cy="13" r="8" fill="none" stroke="@" stroke-width="2.4"/>',
            '<circle cx="33" cy="31" r="9" fill="none" stroke="@" stroke-width="2.4"/>',
            '<circle cx="32" cy="9" r="5" fill="none" stroke="@" stroke-width="2.2"/>',
        ],
    ),
    "mudstone": (  # fine horizontal laminations
        30,
        14,
        ['<line x1="0" y1="7" x2="30" y2="7" stroke="@" stroke-width="1.4"/>'],
    ),
    "dolomite": (  # rhombs
        36,
        36,
        ['<polyline points="18,3 33,18 18,33 3,18 18,3" fill="none" stroke="@" stroke-width="2"/>'],
    ),
}

# Columns: set these to your table's column names
TOP = "Top (m)"  # role: top
BOTTOM = "Bottom (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Age"  # role: age

# Data: synthetic sedimentary section, depth increasing downward (surface = 0 m).
# Replace this block with your own table, for example df = pd.read_csv("section.csv")
df = pd.DataFrame(
    {
        TOP: [0, 12, 25, 38, 50, 68, 82, 90, 108, 118],
        BOTTOM: [12, 25, 38, 50, 68, 82, 90, 108, 118, 135],
        LITHOLOGY: [
            "sandstone",
            "shale",
            "limestone",
            "siltstone",
            "sandstone",
            "shale",
            "conglomerate",
            "limestone",
            "mudstone",
            "dolomite",
        ],
        FORMATION: [
            "Red Mesa Fm",
            "Grey Basin Fm",
            "Chalk Bluff Fm",
            "Iron Creek Mbr",
            "Canyon Wall Fm",
            "Dark Hollow Fm",
            "Boulder Bed Mbr",
            "Shell Bank Fm",
            "Quiet Water Fm",
            "Crystal Ridge Fm",
        ],
        AGE: [
            "Eocene",
            "Paleocene",
            "Paleocene",
            "L. Cretaceous",
            "L. Cretaceous",
            "E. Cretaceous",
            "E. Cretaceous",
            "Jurassic",
            "Jurassic",
            "Triassic",
        ],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(TOP).reset_index(drop=True)
total_depth = layers[BOTTOM].max().item()
lithologies = list(dict.fromkeys(layers[LITHOLOGY]))
rows = layers.to_dict("records")

free_colors = [c for c in IMPRINT_PALETTE if c not in LITH_COLOR.values()]
lith_color = {lith: LITH_COLOR.get(lith, free_colors[i % len(free_colors)]) for i, lith in enumerate(lithologies)}
# Darkened tone for each pattern's hatch marks (theme-independent, like the fill)
LITH_MARK = {
    lith: "#%02X%02X%02X" % tuple(int(c[i : i + 2], 16) * 42 // 100 for i in (1, 3, 5))
    for lith, c in lith_color.items()
}
pattern_names = list(LITH_PATTERN)
lith_pattern = {
    lith: LITH_PATTERN.get(lith, LITH_PATTERN[pattern_names[i % len(pattern_names)]])
    for i, lith in enumerate(lithologies)
}

# Title fontsize scales with title length off the 67-char baseline
title = "column-stratigraphic · python · pygal · anyplot.ai"
title_fs = max(44, round(66 * min(1.0, 67 / len(title))))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(lith_color[row[LITHOLOGY]] for row in reversed(rows)),
    title_font_size=title_fs,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    font_family="'DejaVu Sans Mono', 'Courier New', monospace",
    title_font_family="'DejaVu Sans Mono', 'Courier New', monospace",
    label_font_family="'DejaVu Sans Mono', 'Courier New', monospace",
    stroke_width=2,
    opacity="1",
    opacity_hover="1",
)

# Depth axis: bars stack upward from the base, but ticks read as depth-down
tick_step = max(1, round(total_depth / 27) * 5)
depth_ticks = [*range(0, int(total_depth), tick_step), total_depth]

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=True,
    print_values=False,
    show_y_guides=False,
    show_x_guides=False,
    range=(0, total_depth),
    margin_top=150,
    margin_left=360,
    margin_right=560,
    margin_bottom=320,
    explicit_size=True,
)
chart.y_labels = [{"value": total_depth - d, "label": str(d)} for d in depth_ticks]

# Oldest layer first -> sits at the base; youngest ends up on top (surface)
for row in reversed(rows):
    thickness = float(row[BOTTOM] - row[TOP])
    chart.add(row[FORMATION], [{"value": thickness, "label": str(row[LITHOLOGY]).title()}])

svg = chart.render().decode("utf-8")

# --- Lithology fill patterns (FGDC-style), injected into the SVG <defs> ---
patterns_svg = ""
for lith, base in lith_color.items():
    w, h, marks = lith_pattern[lith]
    patterns_svg += (
        f'<pattern id="pat-{lith}" patternUnits="userSpaceOnUse" width="{w}" height="{h}">'
        f'<rect width="{w}" height="{h}" fill="{base}"/>{"".join(marks).replace("@", LITH_MARK[lith])}</pattern>'
    )

svg = svg.replace("<defs>", "<defs>" + patterns_svg, 1)

# Swap each lithology's flat CSS fill for its pattern; recolor bar edges to ink
for lith, color in lith_color.items():
    svg = svg.replace(f"fill:{color}", f"fill:url(#pat-{lith})")
svg = svg.replace("</style>", f".rect.reactive{{stroke:{INK};stroke-width:2.5}}</style>", 1)

# --- Locate the plot group offset and parse the stacked bar rectangles ---
tx, ty = 0.0, 0.0
plot_m = re.search(r'<g transform="translate\(([\d.]+),\s*([\d.]+)\)" class="plot">', svg)
if plot_m:
    tx, ty = float(plot_m.group(1)), float(plot_m.group(2))

bars = []
for m in re.finditer(r'<rect ([^>]*?)class="rect reactive[^>]*>', svg):
    a = m.group(1)
    xm = re.search(r'x="([\d.]+)"', a)
    ym = re.search(r'y="([\d.]+)"', a)
    wm = re.search(r'width="([\d.]+)"', a)
    hm = re.search(r'height="([\d.]+)"', a)
    if xm and ym and wm and hm:
        bars.append(
            {
                "x": float(xm.group(1)) + tx,
                "y": float(ym.group(1)) + ty,
                "w": float(wm.group(1)),
                "h": float(hm.group(1)),
            }
        )

# Top (smallest y) = youngest = rows[0]; order matches `layers` directly
bars.sort(key=lambda b: b["y"])
overlay = []

if bars:
    bar_left = bars[0]["x"]
    bar_right = bars[0]["x"] + bars[0]["w"]
    form_x = bar_right + 28
    age_x = 150.0

    # Depth axis caption (units) at the top of the left margin
    overlay.append(
        f'<text x="{bar_left - 10:.1f}" y="{bars[0]["y"] - 36:.1f}" '
        f'font-family="DejaVu Sans Mono, monospace" font-size="44" fill="{INK}" '
        f'text-anchor="end" font-weight="bold">Depth (m)</text>'
    )

    # Formation labels to the right of each layer, with a short leader line
    for row, bar in zip(rows, bars, strict=False):
        cy = bar["y"] + bar["h"] / 2
        thickness = row[BOTTOM] - row[TOP]
        overlay.append(
            f'<line x1="{bar_right:.1f}" y1="{cy:.1f}" x2="{form_x - 6:.1f}" y2="{cy:.1f}" '
            f'stroke="{INK_MUTED}" stroke-width="1.5"/>'
        )
        overlay.append(
            f'<text x="{form_x:.1f}" y="{cy:.1f}" '
            f'font-family="DejaVu Sans Mono, monospace" font-size="36" fill="{INK}" '
            f'text-anchor="start" dominant-baseline="central">{row[FORMATION]}</text>'
        )
        overlay.append(
            f'<text x="{form_x:.1f}" y="{cy + 42:.1f}" '
            f'font-family="DejaVu Sans Mono, monospace" font-size="30" fill="{INK_SOFT}" '
            f'text-anchor="start" dominant-baseline="central">{thickness} m</text>'
        )

    # Age-period brackets on the far left, grouping consecutive same-age layers
    groups = []
    cur = rows[0][AGE]
    grp = [bars[0]]
    for row, bar in list(zip(rows, bars, strict=False))[1:]:
        if row[AGE] != cur:
            groups.append({"age": cur, "bars": grp})
            cur, grp = row[AGE], [bar]
        else:
            grp.append(bar)
    groups.append({"age": cur, "bars": grp})

    overlay.append(
        f'<text x="{age_x:.1f}" y="{bars[0]["y"] - 36:.1f}" '
        f'font-family="DejaVu Sans Mono, monospace" font-size="44" fill="{INK}" '
        f'text-anchor="middle" font-weight="bold">Period</text>'
    )
    for g in groups:
        ys = [b["y"] for b in g["bars"]] + [b["y"] + b["h"] for b in g["bars"]]
        y_top, y_bot = min(ys) + 3, max(ys) - 3
        y_mid = (y_top + y_bot) / 2
        overlay.append(
            f'<line x1="{age_x:.1f}" y1="{y_top:.1f}" x2="{age_x:.1f}" y2="{y_bot:.1f}" '
            f'stroke="{INK_SOFT}" stroke-width="3"/>'
            f'<line x1="{age_x:.1f}" y1="{y_top:.1f}" x2="{age_x + 16:.1f}" y2="{y_top:.1f}" '
            f'stroke="{INK_SOFT}" stroke-width="3"/>'
            f'<line x1="{age_x:.1f}" y1="{y_bot:.1f}" x2="{age_x + 16:.1f}" y2="{y_bot:.1f}" '
            f'stroke="{INK_SOFT}" stroke-width="3"/>'
        )
        overlay.append(
            f'<text x="{age_x - 26:.1f}" y="{y_mid:.1f}" '
            f'transform="rotate(-90 {age_x - 26:.1f} {y_mid:.1f})" '
            f'font-family="DejaVu Sans Mono, monospace" font-size="38" fill="{INK_SOFT}" '
            f'text-anchor="middle">{g["age"]}</text>'
        )

    # Bottom legend: one swatch per unique lithology, in first-appearance order
    seen = lithologies
    sw = 52
    n_cols = 4
    col_w = (2400 - 240) / n_cols
    for i, lith in enumerate(seen):
        lx = 120 + (i % n_cols) * col_w
        leg_y = 2400 - 200 + (i // n_cols) * 90
        overlay.append(
            f'<rect x="{lx:.1f}" y="{leg_y - sw / 2:.1f}" width="{sw}" height="{sw}" '
            f'fill="url(#pat-{lith})" stroke="{INK}" stroke-width="2"/>'
        )
        overlay.append(
            f'<text x="{lx + sw + 14:.1f}" y="{leg_y:.1f}" '
            f'font-family="DejaVu Sans Mono, monospace" font-size="44" fill="{INK_SOFT}" '
            f'text-anchor="start" dominant-baseline="central">{lith}</text>'
        )

svg = svg.replace("</svg>", "\n".join(overlay) + "\n</svg>")
svg = svg.replace(">No data<", "><")

# Save interactive HTML (pygal's SVG keeps tooltips) and rasterised PNG
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png", output_width=2400, output_height=2400)
