"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import math
import os
import re
import sys
from itertools import pairwise


sys.path.pop(0)  # prevent this file shadowing the installed pygal package

import cairosvg  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GREY_TILE = "#CCCBC3" if THEME == "light" else "#3A3A36"

FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"

# Imprint palette (all eight positions, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot), (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
F_COL0 = 3  # position of the first column under which the detached rows sit
F_ROW_LABEL = {6: "Ln", 7: "An"}  # row names of the detached rows, by period
TICKS = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5]  # colour-bar ticks; the end labels come from the data

# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
ELECTRONEGATIVITY = "Pauling Electronegativity"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
# Element data: (symbol, atomic_number, group[1-18] or None, period[1-7], en_or_None)
# Lanthanides and actinides carry no group; they keep their period (6 and 7) and
# are laid out in the two detached rows below the main table.
elements = [
    # Period 1
    ("H", 1, 1, 1, 2.20),
    ("He", 2, 18, 1, None),
    # Period 2
    ("Li", 3, 1, 2, 0.98),
    ("Be", 4, 2, 2, 1.57),
    ("B", 5, 13, 2, 2.04),
    ("C", 6, 14, 2, 2.55),
    ("N", 7, 15, 2, 3.04),
    ("O", 8, 16, 2, 3.44),
    ("F", 9, 17, 2, 3.98),
    ("Ne", 10, 18, 2, None),
    # Period 3
    ("Na", 11, 1, 3, 0.93),
    ("Mg", 12, 2, 3, 1.31),
    ("Al", 13, 13, 3, 1.61),
    ("Si", 14, 14, 3, 1.90),
    ("P", 15, 15, 3, 2.19),
    ("S", 16, 16, 3, 2.58),
    ("Cl", 17, 17, 3, 3.16),
    ("Ar", 18, 18, 3, None),
    # Period 4
    ("K", 19, 1, 4, 0.82),
    ("Ca", 20, 2, 4, 1.00),
    ("Sc", 21, 3, 4, 1.36),
    ("Ti", 22, 4, 4, 1.54),
    ("V", 23, 5, 4, 1.63),
    ("Cr", 24, 6, 4, 1.66),
    ("Mn", 25, 7, 4, 1.55),
    ("Fe", 26, 8, 4, 1.83),
    ("Co", 27, 9, 4, 1.88),
    ("Ni", 28, 10, 4, 1.91),
    ("Cu", 29, 11, 4, 1.90),
    ("Zn", 30, 12, 4, 1.65),
    ("Ga", 31, 13, 4, 1.81),
    ("Ge", 32, 14, 4, 2.01),
    ("As", 33, 15, 4, 2.18),
    ("Se", 34, 16, 4, 2.55),
    ("Br", 35, 17, 4, 2.96),
    ("Kr", 36, 18, 4, 3.00),
    # Period 5
    ("Rb", 37, 1, 5, 0.82),
    ("Sr", 38, 2, 5, 0.95),
    ("Y", 39, 3, 5, 1.22),
    ("Zr", 40, 4, 5, 1.33),
    ("Nb", 41, 5, 5, 1.60),
    ("Mo", 42, 6, 5, 2.16),
    ("Tc", 43, 7, 5, 1.90),
    ("Ru", 44, 8, 5, 2.20),
    ("Rh", 45, 9, 5, 2.28),
    ("Pd", 46, 10, 5, 2.20),
    ("Ag", 47, 11, 5, 1.93),
    ("Cd", 48, 12, 5, 1.69),
    ("In", 49, 13, 5, 1.78),
    ("Sn", 50, 14, 5, 1.96),
    ("Sb", 51, 15, 5, 2.05),
    ("Te", 52, 16, 5, 2.10),
    ("I", 53, 17, 5, 2.66),
    ("Xe", 54, 18, 5, 2.60),
    # Period 6
    ("Cs", 55, 1, 6, 0.79),
    ("Ba", 56, 2, 6, 0.89),
    ("La", 57, None, 6, 1.10),
    ("Hf", 72, 4, 6, 1.30),
    ("Ta", 73, 5, 6, 1.50),
    ("W", 74, 6, 6, 2.36),
    ("Re", 75, 7, 6, 1.90),
    ("Os", 76, 8, 6, 2.20),
    ("Ir", 77, 9, 6, 2.20),
    ("Pt", 78, 10, 6, 2.28),
    ("Au", 79, 11, 6, 2.54),
    ("Hg", 80, 12, 6, 2.00),
    ("Tl", 81, 13, 6, 1.62),
    ("Pb", 82, 14, 6, 2.33),
    ("Bi", 83, 15, 6, 2.02),
    ("Po", 84, 16, 6, 2.00),
    ("At", 85, 17, 6, 2.20),
    ("Rn", 86, 18, 6, 2.20),
    # Period 7 (Rf-Og are transactinides, no EN)
    ("Fr", 87, 1, 7, 0.70),
    ("Ra", 88, 2, 7, 0.90),
    ("Ac", 89, None, 7, 1.10),
    ("Rf", 104, 4, 7, None),
    ("Db", 105, 5, 7, None),
    ("Sg", 106, 6, 7, None),
    ("Bh", 107, 7, 7, None),
    ("Hs", 108, 8, 7, None),
    ("Mt", 109, 9, 7, None),
    ("Ds", 110, 10, 7, None),
    ("Rg", 111, 11, 7, None),
    ("Cn", 112, 12, 7, None),
    ("Nh", 113, 13, 7, None),
    ("Fl", 114, 14, 7, None),
    ("Mc", 115, 15, 7, None),
    ("Lv", 116, 16, 7, None),
    ("Ts", 117, 17, 7, None),
    ("Og", 118, 18, 7, None),
    # Lanthanides: no group, period 6
    ("Ce", 58, None, 6, 1.12),
    ("Pr", 59, None, 6, 1.13),
    ("Nd", 60, None, 6, 1.14),
    ("Pm", 61, None, 6, 1.13),
    ("Sm", 62, None, 6, 1.17),
    ("Eu", 63, None, 6, 1.20),
    ("Gd", 64, None, 6, 1.20),
    ("Tb", 65, None, 6, 1.10),
    ("Dy", 66, None, 6, 1.22),
    ("Ho", 67, None, 6, 1.23),
    ("Er", 68, None, 6, 1.24),
    ("Tm", 69, None, 6, 1.25),
    ("Yb", 70, None, 6, 1.10),
    ("Lu", 71, None, 6, 1.27),
    # Actinides: no group, period 7
    ("Th", 90, None, 7, 1.30),
    ("Pa", 91, None, 7, 1.50),
    ("U", 92, None, 7, 1.38),
    ("Np", 93, None, 7, 1.36),
    ("Pu", 94, None, 7, 1.28),
    ("Am", 95, None, 7, 1.30),
    ("Cm", 96, None, 7, 1.30),
    ("Bk", 97, None, 7, 1.30),
    ("Cf", 98, None, 7, 1.30),
    ("Es", 99, None, 7, 1.30),
    ("Fm", 100, None, 7, 1.30),
    ("Md", 101, None, 7, 1.30),
    ("No", 102, None, 7, 1.30),
    ("Lr", 103, None, 7, 1.30),
]

df = pd.DataFrame(elements, columns=[SYMBOL, ATOMIC_NUMBER, GROUP, PERIOD, ELECTRONEGATIVITY])

# Plot: reads only df and the constants above
EN_MIN = df[ELECTRONEGATIVITY].min()  # 0.70  (Fr)
EN_MAX = df[ELECTRONEGATIVITY].max()  # 3.98  (F)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(hex_c):
    vals = [int(hex_c[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ink_for_tile(hex_c):
    """Whichever of the two inks contrasts more with the tile."""
    lum = luminance(hex_c) + 0.05
    dark, light = "#1A1A17", "#F0EFE8"
    vs_dark = lum / (luminance(dark) + 0.05)
    vs_light = (luminance(light) + 0.05) / lum
    return dark if vs_dark >= vs_light else light


# Layout rows, top to bottom: one per period, then one detached row per period that has
# elements without a group. Tiles are keyed by their column.
main = df[df[GROUP].notna()]
detached = df[df[GROUP].isna()].sort_values(ATOMIC_NUMBER)
periods = sorted(main[PERIOD].unique())
groups = sorted(main[GROUP].unique())
n_cols = len(groups)
column_of = {g: i + 1 for i, g in enumerate(groups)}  # the columns follow the order of the groups
f_periods = sorted(detached[PERIOD].unique())

rows = []  # (row label, {column: record}, gap text or None)
for p in periods:
    in_period = main[main[PERIOD] == p]
    cells = {column_of[r[2]]: r for r in in_period.itertuples(index=False)}
    f_here = detached[detached[PERIOD] == p][ATOMIC_NUMBER]
    gap = f"{f_here.min()}–{f_here.max()}" if len(f_here) else None
    rows.append((str(p), cells, gap))
for p in f_periods:
    part = detached[detached[PERIOD] == p]
    cells = {F_COL0 + k: r for k, r in enumerate(part.itertuples(index=False))}
    rows.append((F_ROW_LABEL.get(p, "f"), cells, None))

TITLE_TEXT = "heatmap-periodic-table · python · pygal · anyplot.ai"

# Geometry in pixels
CANVAS_W, CANVAS_H = 3200, 1800
MARGIN_X = 300  # room for the period labels at the left, mirrored at the right
MARGIN_TOP = 150  # title, then the group numbers
PLOT_TOP = MARGIN_TOP + 76  # pygal adds the title's height to the top margin
Y_LABEL_W = 53  # width pygal reserves for the period labels
TILE_SHARE = 0.89  # share of a column that a bar fills (pygal's bar margins)
H_TILE = 0.955  # tile height in row units; the rest of a row unit is the gap to the next row
F_EXTRA = 0.30  # extra gap between the main body and the detached rows
H_NUM, H_SYM = 0.36, H_TILE - 0.36  # atomic-number band and symbol band of a tile, in row units

# One stack, bottom to top. A tile is two stacked segments of one colour: the upper band
# carries the atomic number, the lower the symbol (label) and the value. A row has an
# ink-dark and an ink-light series per band, so the text colour follows the tile colour.
chart_series = []  # (name, values, value colour, css kind)


def gapped(values_by_col, fn):
    return [fn(values_by_col.get(c)) for c in range(1, n_cols + 1)]


n_main = len(periods)
for idx in range(len(rows) - 1, -1, -1):
    label, cells, gap = rows[idx]
    name = f"Period {label}" if label.isdigit() else f"{label} series"
    for band, height, kind in (("sym", H_SYM, "sym"), ("num", H_NUM, "num")):
        for ink in ("dark", "light"):

            def seg(rec, band=band, height=height, ink=ink):
                if rec is None:
                    return 0
                en = rec[4]
                fill = GREY_TILE if pd.isna(en) else ramp_color(SEQ_FIELDS, (en - EN_MIN) / (EN_MAX - EN_MIN))
                tile_ink = "dark" if ink_for_tile(fill) == "#1A1A17" else "light"
                if tile_ink != ink:
                    return 0
                text = str(rec[1]) if band == "num" else ("" if pd.isna(en) else f"{en:.2f}")
                datum = {"value": height, "color": fill, "formatter": lambda _v, s=text: s}
                if band == "sym":
                    datum["label"] = rec[0]
                return datum

            chart_series.append((name, gapped(cells, seg), "#1A1A17" if ink == "dark" else "#F0EFE8", kind))
    blank = {"value": H_TILE, "color": "transparent", "formatter": lambda _v: " "}
    chart_series.append(
        (
            f"{name} blank",
            [0 if c in cells or (gap and c == F_COL0) else blank for c in range(1, n_cols + 1)],
            INK,
            "spacer",
        )
    )
    if gap is not None:
        vals = [
            {"value": H_TILE, "color": "transparent", "formatter": lambda _v, s=gap: s} if c == F_COL0 else 0
            for c in range(1, n_cols + 1)
        ]
        chart_series.append((f"{name} gap", vals, INK_SOFT, "gap"))
    spacer = (1 - H_TILE) + (F_EXTRA if idx == n_main else 0)
    chart_series.append(
        ("spacer", [{"value": spacer, "color": "transparent", "formatter": lambda _v: " "}] * n_cols, INK, "spacer")
    )

total_units = len(rows) + F_EXTRA
COL_W = (CANVAS_W - 2 * MARGIN_X - Y_LABEL_W) / n_cols  # pixels per column
UNIT = TILE_SHARE * COL_W / H_TILE  # pixels per row unit, so that tiles come out square
PLOT_H = total_units * UNIT
MARGIN_BOTTOM = round(CANVAS_H - PLOT_TOP - PLOT_H)  # what is left holds the colour bar

# Period numbers on the left, at the centre of each row (the stack grows from the bottom)
y_labels = []
for k, (label, _, _) in enumerate(reversed(rows)):
    bottom = k + (F_EXTRA if k >= len(rows) - n_main else 0)
    y_labels.append({"value": bottom + H_TILE / 2, "label": label})

css_rules = [
    ".text-overlay text.label { text-anchor: middle; font-weight: 700 }",
    f".axis.x text {{ transform: translate(0, {-(PLOT_H + 45):.0f}px) }}",
    ".axis.y text { transform: translate(-16px, 0) }",
    ".axis .line, .axis .guide.line { stroke: none }",
]
for i, (_, _, _, kind) in enumerate(chart_series):
    if kind == "num":
        css_rules.append(
            f".text-overlay .serie-{i} text.value {{ text-anchor: start; font-size: 30px; transform: translate(-56px, -5px) }}"
        )
    elif kind == "gap":
        css_rules.append(f".text-overlay .serie-{i} text.value {{ font-size: 34px }}")
css_text = "\n".join(css_rules)

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    value_colors=tuple(c for _, _, c, _ in chart_series),
    font_family=FONT,
    value_font_family=FONT,
    value_label_font_family=FONT,
    title_font_size=66,
    label_font_size=36,
    major_label_font_size=36,
    value_font_size=36,
    value_label_font_size=56,
    opacity="1",
    opacity_hover="1",
    stroke_width=0,
)

chart = pygal.StackedBar(
    width=CANVAS_W,
    height=CANVAS_H,
    title=TITLE_TEXT,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    x_labels=[f"{g:g}" for g in groups],
    y_labels=y_labels,
    range=(0, total_units),
    print_values=True,
    print_labels=True,
    print_zeroes=False,
    style=style,
    margin_left=MARGIN_X,
    margin_right=MARGIN_X,
    margin_top=MARGIN_TOP,
    margin_bottom=MARGIN_BOTTOM,
    css=["file://style.css", "file://graph.css", f"inline:{css_text}"],
)
for name, values, _, _ in chart_series:
    chart.add(name, values)

svg = chart.render().decode()

# Colour bar: a gradient over the table's width with ticks, added to pygal's SVG
plot_x = float(re.search(r'translate\(([\d.]+), [\d.]+\)" class="plot"', svg).group(1))
plot_w = float(re.findall(r'<rect x="0" y="0" width="([\d.]+)" height="[\d.]+" class="background"', svg)[-1])
bar_y = PLOT_TOP + PLOT_H + 70
bar_h = 48
bar_x0 = plot_x + (1 - TILE_SHARE) / 2 * COL_W  # the bar spans the tiles, edge to edge
bar_w = plot_w - (1 - TILE_SHARE) * COL_W


def at(value):
    return bar_x0 + bar_w * (value - EN_MIN) / (EN_MAX - EN_MIN)


stops = "".join(f'<stop offset="{p * 100:.1f}%" stop-color="{c}"/>' for p, c in SEQ_FIELDS)
text = f'fill="{INK_SOFT}" font-family="{FONT}" font-size="36" text-anchor="middle"'
bar = (
    f'<defs><linearGradient id="enRamp" x1="0" x2="1" y1="0" y2="0">{stops}</linearGradient></defs>'
    f'<text x="{bar_x0 + bar_w / 2:.1f}" y="{bar_y - 16:.1f}" fill="{INK}" font-family="{FONT}" '
    f'font-size="40" text-anchor="middle">{ELECTRONEGATIVITY}</text>'
    f'<rect x="{bar_x0:.1f}" y="{bar_y}" width="{bar_w:.1f}" height="{bar_h}" fill="url(#enRamp)"/>'
)
for value, label in [(EN_MIN, f"{EN_MIN:.2f}"), *[(v, f"{v:.1f}") for v in TICKS], (EN_MAX, f"{EN_MAX:.2f}")]:
    bar += (
        f'<line x1="{at(value):.1f}" x2="{at(value):.1f}" y1="{bar_y + bar_h}" y2="{bar_y + bar_h + 12}" '
        f'stroke="{INK_SOFT}" stroke-width="3"/>'
        f'<text x="{at(value):.1f}" y="{bar_y + bar_h + 56}" {text}>{label}</text>'
    )
svg = svg.replace("</svg>", f"{bar}</svg>")

cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w") as fh:
    fh.write(svg)
