"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import sys
from itertools import pairwise


sys.path.pop(0)  # prevent this file shadowing the installed pygal package

import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GREY_TILE = "#CCCBC3" if THEME == "light" else "#3A3A36"
INK_LIGHT = "#F0EFE8"
INK_DARK = "#1A1A17"

FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"

# Imprint palette (all eight positions, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored tiles fill the plot): (position, hex) stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
ELECTRONEGATIVITY = "Pauling Electronegativity"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
# Element data: (symbol, atomic_number, group/column[1-18], period[1-7], en_or_None)
# La-Lu (57-71) and Ac-Lr (89-103) carry period 6 and 7 and the column 3-17 they
# take in the two detached rows under the main table.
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
    # Period 6 (La-Lu below)
    ("Cs", 55, 1, 6, 0.79),
    ("Ba", 56, 2, 6, 0.89),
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
    # Period 7 (Ac-Lr below; Rf-Og are transactinides without a value)
    ("Fr", 87, 1, 7, 0.70),
    ("Ra", 88, 2, 7, 0.90),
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
    # Lanthanides La-Lu: period 6, columns 3-17 of the first detached row
    ("La", 57, 3, 6, 1.10),
    ("Ce", 58, 4, 6, 1.12),
    ("Pr", 59, 5, 6, 1.13),
    ("Nd", 60, 6, 6, 1.14),
    ("Pm", 61, 7, 6, 1.13),
    ("Sm", 62, 8, 6, 1.17),
    ("Eu", 63, 9, 6, 1.20),
    ("Gd", 64, 10, 6, 1.20),
    ("Tb", 65, 11, 6, 1.10),
    ("Dy", 66, 12, 6, 1.22),
    ("Ho", 67, 13, 6, 1.23),
    ("Er", 68, 14, 6, 1.24),
    ("Tm", 69, 15, 6, 1.25),
    ("Yb", 70, 16, 6, 1.10),
    ("Lu", 71, 17, 6, 1.27),
    # Actinides Ac-Lr: period 7, columns 3-17 of the second detached row
    ("Ac", 89, 3, 7, 1.10),
    ("Th", 90, 4, 7, 1.30),
    ("Pa", 91, 5, 7, 1.50),
    ("U", 92, 6, 7, 1.38),
    ("Np", 93, 7, 7, 1.36),
    ("Pu", 94, 8, 7, 1.28),
    ("Am", 95, 9, 7, 1.30),
    ("Cm", 96, 10, 7, 1.30),
    ("Bk", 97, 11, 7, 1.30),
    ("Cf", 98, 12, 7, 1.30),
    ("Es", 99, 13, 7, 1.30),
    ("Fm", 100, 14, 7, 1.30),
    ("Md", 101, 15, 7, 1.30),
    ("No", 102, 16, 7, 1.30),
    ("Lr", 103, 17, 7, 1.30),
]

df = pd.DataFrame(elements, columns=[SYMBOL, ATOMIC_NUMBER, GROUP, PERIOD, ELECTRONEGATIVITY])

# Plot: reads only df and the constants above
EN_MIN = df[ELECTRONEGATIVITY].min()  # 0.70  (Fr)
EN_MAX = df[ELECTRONEGATIVITY].max()  # 3.98  (F)

# Detached series: lanthanides (57-71) and actinides (89-103) take the two rows below the table
LANTHANIDES = (57, 71)
ACTINIDES = (89, 103)
df["row"] = df[PERIOD].rank(method="dense").astype(int)  # rank: 1..7 whatever the period numbering
df[GROUP] = df[GROUP].rank(method="dense").astype(int)
N_PERIODS = int(df["row"].max())
df.loc[df[ATOMIC_NUMBER].between(*LANTHANIDES), "row"] = N_PERIODS + 1
df.loc[df[ATOMIC_NUMBER].between(*ACTINIDES), "row"] = N_PERIODS + 2
N_COLS = int(df[GROUP].max())
N_ROWS = N_PERIODS + 2


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def relative_luminance(hex_c):
    vals = [int(hex_c[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ink_for_tile(hex_c):
    """The tile text color, light or dark, whichever contrasts more with the tile."""
    lum = relative_luminance(hex_c)
    contrast_light = (relative_luminance(INK_LIGHT) + 0.05) / (lum + 0.05)
    contrast_dark = (lum + 0.05) / (relative_luminance(INK_DARK) + 0.05)
    return INK_LIGHT if contrast_light > contrast_dark else INK_DARK


# Canvas and layout: landscape 3200x1800. A cell is 1 unit tall; the group-number row
# and the gap above the detached rows are fractions of a unit.
CANVAS_W = 3200
CANVAS_H = 1800
HEADER_UNITS = 0.45  # row of group numbers above period 1
GAP_UNITS = 0.3  # empty band between period 7 and the detached rows
TOP_MARGIN = 120  # room for the title
BOTTOM_MARGIN = 190  # room for the color bar
UNIT = (CANVAS_H - TOP_MARGIN - BOTTOM_MARGIN) / (N_ROWS - 2 + HEADER_UNITS + GAP_UNITS + 2)
COL_W = UNIT / 0.88  # bars keep a 6 % margin on each side of their column
SIDE_MARGIN = (CANVAS_W - N_COLS * COL_W) / 2
TILE_GAP = 8  # page-colored outline that separates the tiles (px)

TITLE_TEXT = "heatmap-periodic-table · python · pygal · anyplot.ai"

# Grid rows, drawn bottom-up because a stacked bar grows upward: An, Ln, gap, period 7 ... 1, group numbers
STACK_ORDER = [N_ROWS, N_ROWS - 1, None, *range(N_PERIODS, -1, -1)]
ROW_LABELS = {N_ROWS: "An", N_ROWS - 1: "Ln", **{p: str(p) for p in range(1, N_PERIODS + 1)}}
cell_by_position = {
    (row, col): (sym, an, en)
    for sym, an, col, row, en in df[[SYMBOL, ATOMIC_NUMBER, GROUP, "row", ELECTRONEGATIVITY]].itertuples(
        index=False, name=None
    )
}

# Gap in group 3 of periods 6 and 7 names the elements of the detached rows
GAP_LABELS = {(6, 3): f"{LANTHANIDES[0]}–{LANTHANIDES[1]}", (7, 3): f"{ACTINIDES[0]}–{ACTINIDES[1]}"}


def cell_datum(row, col):
    """The pygal datum of one grid cell: unit height, colored by the tile's value."""
    if row is None:
        return {"value": GAP_UNITS, "color": "transparent", "formatter": lambda _: ""}
    if row == 0:
        return {"value": HEADER_UNITS, "color": "transparent", "formatter": lambda _, g=col: f"Group {g}"}
    if (row, col) not in cell_by_position:
        return {"value": 1, "color": "transparent", "formatter": lambda _: ""}
    sym, an, en = cell_by_position[(row, col)]
    if pd.isna(en):
        return {"value": 1, "color": GREY_TILE, "formatter": lambda _, s=sym, a=an: f"{s} ({a}): no value"}
    color = ramp_color(SEQ_FIELDS, (en - EN_MIN) / (EN_MAX - EN_MIN))
    return {"value": 1, "color": color, "formatter": lambda _, s=sym, a=an, v=en: f"{s} ({a}): {v:.2f}"}


# Pygal Style: carries all theme tokens into the rendering engine
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=60,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
)

chart = pygal.StackedBar(
    width=CANVAS_W,
    height=CANVAS_H,
    title=TITLE_TEXT,
    show_legend=False,
    show_x_labels=False,
    show_y_guides=False,
    show_x_guides=False,
    rounded_bars=4,
    range=(0, N_ROWS - 2 + HEADER_UNITS + GAP_UNITS + 2),
    margin_left=SIDE_MARGIN,
    margin_right=SIDE_MARGIN,
    margin_top=0,
    margin_bottom=BOTTOM_MARGIN,
    style=custom_style,
    print_values=False,
)

# One series per grid row; every cell a datum, so pygal draws, colors and tool-tips the tiles
for row in STACK_ORDER:
    chart.add(ROW_LABELS.get(row, ""), [cell_datum(row, col) for col in range(1, N_COLS + 1)])

# Period numbers and the two detached-row labels at the left, at each row's center
centers, floor = {}, 0.0
for row in STACK_ORDER:
    height = GAP_UNITS if row is None else HEADER_UNITS if row == 0 else 1
    centers[row] = floor + height / 2
    floor += height
chart.y_labels = [{"value": centers[row], "label": label} for row, label in ROW_LABELS.items()]

# Tile text, group numbers and the color bar are small extras on the tree pygal has drawn
SVG = ""  # pygal's tree has no namespace prefix
cell_order = [(row, col) for row in STACK_ORDER for col in range(1, N_COLS + 1)]
BAR_TICKS = [EN_MIN, EN_MAX] + [
    v
    for v in (0.5 * k for k in range(1, 20))
    if EN_MIN + 0.08 * (EN_MAX - EN_MIN) < v < EN_MAX - 0.08 * (EN_MAX - EN_MIN)
]


def add_text(parent, content, x, y, fill, size, anchor="middle", weight="400"):
    node = parent.makeelement(
        f"{SVG}text",
        {
            "x": f"{x:.1f}",
            "y": f"{y:.1f}",
            "fill": fill,
            "text-anchor": anchor,
            "style": f"font-size:{size}px;font-family:{FONT};font-weight:{weight};pointer-events:none",
        },
    )
    node.text = content
    parent.append(node)


def annotate(root):
    overlay = next(g for g in root.iter(f"{SVG}g") if g.get("class") == "plot text-overlay")
    bars = [g for g in root.iter(f"{SVG}g") if g.get("class") == "bar"]
    for bar, (row, col) in zip(bars, cell_order, strict=True):
        rect = bar.find(f"{SVG}rect")
        x, y, w, h = (float(rect.get(k)) for k in ("x", "y", "width", "height"))
        fill = bar.get("style").split(";")[0]  # pygal writes "fill: <datum color>; stroke: <datum color>"
        bar.set("style", f"{fill}; stroke: {PAGE_BG}; stroke-width: {TILE_GAP}")
        if row == 0:
            add_text(overlay, str(col), x + w / 2, y + h / 2 + 13, INK_MUTED, 36)
        elif (row, col) in GAP_LABELS:
            add_text(overlay, GAP_LABELS[(row, col)], x + w / 2, y + h / 2 + 12, INK_SOFT, 34)
        elif (row, col) in cell_by_position:
            sym, an, en = cell_by_position[(row, col)]
            ink = ink_for_tile(GREY_TILE if pd.isna(en) else ramp_color(SEQ_FIELDS, (en - EN_MIN) / (EN_MAX - EN_MIN)))
            add_text(overlay, str(an), x + 10, y + 32, ink, 30, "start")
            add_text(overlay, sym, x + w / 2, y + h * 0.66, ink, 52, weight="700")
            if pd.notna(en):
                add_text(overlay, f"{en:.2f}", x + w / 2, y + h - 12, ink, 33)

    # Color bar below the table, as wide as the columns
    rects = [b.find(f"{SVG}rect") for b in bars]
    left = min(float(r.get("x")) for r in rects)
    width = max(float(r.get("x")) + float(r.get("width")) for r in rects) - left
    top = max(float(r.get("y")) + float(r.get("height")) for r in rects) + 75
    defs = root.makeelement(f"{SVG}defs", {})
    grad = defs.makeelement(f"{SVG}linearGradient", {"id": "cbGrad", "x1": "0", "y1": "0", "x2": "1", "y2": "0"})
    for pos, color in SEQ_FIELDS:
        grad.append(grad.makeelement(f"{SVG}stop", {"offset": f"{pos * 100:.1f}%", "stop-color": color}))
    defs.append(grad)
    root.insert(0, defs)
    overlay.append(
        overlay.makeelement(
            f"{SVG}rect",
            {"x": f"{left:.1f}", "y": f"{top:.1f}", "width": f"{width:.1f}", "height": "24", "fill": "url(#cbGrad)"},
        )
    )
    add_text(overlay, ELECTRONEGATIVITY, left + width / 2, top - 18, INK, 44)
    for val in BAR_TICKS:
        tx = left + (val - EN_MIN) / (EN_MAX - EN_MIN) * width
        add_text(overlay, f"{val:.2f}" if val in (EN_MIN, EN_MAX) else f"{val:.1f}", tx, top + 72, INK_SOFT, 38)
    return root


chart.add_xml_filter(annotate)

chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as fh:
    fh.write(chart.render())
