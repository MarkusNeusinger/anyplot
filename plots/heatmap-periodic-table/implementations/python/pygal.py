"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import math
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
df["row"] = df[PERIOD]
df.loc[df[ATOMIC_NUMBER].between(*LANTHANIDES), "row"] = 8
df.loc[df[ATOMIC_NUMBER].between(*ACTINIDES), "row"] = 9
N_COLS = int(df[GROUP].max())


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def tile_color(en):
    if pd.isna(en):
        return GREY_TILE
    return ramp_color(SEQ_FIELDS, (en - EN_MIN) / (EN_MAX - EN_MIN))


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


# Canvas and layout: landscape 3200x1800
CANVAS_W = 3200
CANVAS_H = 1800
TILE_W = 144  # tile width (px)
TILE_H = 140  # tile height (px)
GAP = 7  # gap between tiles (px)
STRIDE_X = TILE_W + GAP
STRIDE_Y = TILE_H + GAP
LEFT = 270  # x of the left edge of column 1
TOP = 195  # y of the top edge of period 1
GRID_W = (N_COLS - 1) * STRIDE_X + TILE_W  # width of the 18 columns
FBLOCK_EXTRA = 39  # extra space between period 7 and the detached rows

TITLE_TEXT = "heatmap-periodic-table · python · pygal · anyplot.ai"

# Pygal Style: carries all theme tokens into the rendering engine
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=60,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
)


def tile_xy(col, row):
    """Return (x, y) top-left corner for a tile at (col, row), 1-indexed."""
    x = LEFT + (col - 1) * STRIDE_X
    y = TOP + (row - 1) * STRIDE_Y + (FBLOCK_EXTRA if row > 7 else 0)
    return x, y


def text_attrs(x, y, fill, size, anchor="middle", extra=""):
    return {
        "x": f"{x:.1f}",
        "y": f"{y:.1f}",
        "text-anchor": anchor,
        "fill": fill,
        "style": f"font-size:{size}px;font-family:{FONT};pointer-events:none;{extra}",
    }


class PeriodicHeatmap(pygal.Bar):
    """Pygal chart that lays the periodic table out tile by tile."""

    def _plot(self):
        root = self.svg.root

        # Full-canvas background: covers any chrome pygal draws around the plot
        self.svg.node(root, "rect", x=0, y=0, width=CANVAS_W, height=CANVAS_H, fill=PAGE_BG)

        # Title
        n = self.svg.node(root, "text", attrib=text_attrs(CANVAS_W / 2, 78, INK, 60, extra="font-weight:500"))
        n.text = TITLE_TEXT

        # Group numbers in a row of their own between title and tiles
        for g in range(1, N_COLS + 1):
            gx, _ = tile_xy(g, 1)
            n = self.svg.node(root, "text", attrib=text_attrs(gx + TILE_W / 2, TOP - 35, INK_MUTED, 36))
            n.text = str(g)

        # Period numbers and the two detached-row labels to the left of the table
        for label, row in [(str(p), p) for p in range(1, 8)] + [("Ln", 8), ("An", 9)]:
            _, ty = tile_xy(1, row)
            extra = "font-style:italic" if row > 7 else ""
            n = self.svg.node(
                root, "text", attrib=text_attrs(LEFT - 20, ty + TILE_H / 2 + 13, INK_MUTED, 36, "end", extra)
            )
            n.text = label

        # Gap in group 3 of periods 6 and 7 names the elements of the detached rows
        for row, (first, last) in [(6, LANTHANIDES), (7, ACTINIDES)]:
            gx, gy = tile_xy(3, row)
            n = self.svg.node(root, "text", attrib=text_attrs(gx + TILE_W / 2, gy + TILE_H / 2 + 12, INK_SOFT, 34))
            n.text = f"{first}–{last}"

        # Element tiles, each a hover target that names the element and its value
        for sym, an, col, en, row in df[[SYMBOL, ATOMIC_NUMBER, GROUP, ELECTRONEGATIVITY, "row"]].itertuples(
            index=False
        ):
            x, y = tile_xy(col, row)
            fill = tile_color(en)
            ink = ink_for_tile(fill)
            value_text = "no value" if pd.isna(en) else f"{en:.2f}"

            tile = self.svg.node(root, "g")
            self.svg.node(
                tile,
                "rect",
                class_="reactive tooltip-trigger",
                x=x,
                y=y,
                width=TILE_W,
                height=TILE_H,
                fill=fill,
                rx=3,
                ry=3,
            )
            self._tooltip_data(tile, f"{sym} ({an}): {value_text}", x + TILE_W / 2, y + TILE_H / 2)
            for name in ("label", "x_label", "xlink"):  # the tooltip script reads these siblings
                self.svg.node(tile, "desc", class_=name)

            n = self.svg.node(tile, "text", attrib=text_attrs(x + 9, y + 31, ink, 30, "start"))
            n.text = str(an)
            n = self.svg.node(tile, "text", attrib=text_attrs(x + TILE_W / 2, y + 88, ink, 52, extra="font-weight:700"))
            n.text = sym
            if pd.notna(en):
                n = self.svg.node(tile, "text", attrib=text_attrs(x + TILE_W / 2, y + 131, ink, 33))
                n.text = value_text

        # Color bar below the table, as wide as the columns
        cb_x, cb_w, cb_h = LEFT, GRID_W, 24
        cb_y = 1722
        defs = self.svg.node(root, "defs")
        grad = self.svg.node(
            defs, "linearGradient", attrib={"id": "cbGrad", "x1": "0", "y1": "0", "x2": "1", "y2": "0"}
        )
        for pos, color in SEQ_FIELDS:
            self.svg.node(grad, "stop", attrib={"offset": f"{pos * 100:.1f}%", "stop-color": color})

        n = self.svg.node(root, "text", attrib=text_attrs(cb_x + cb_w / 2, 1705, INK, 40))
        n.text = ELECTRONEGATIVITY
        self.svg.node(
            root,
            "rect",
            attrib={"x": str(cb_x), "y": str(cb_y), "width": str(cb_w), "height": str(cb_h), "fill": "url(#cbGrad)"},
        )

        # Tick labels: exact end values plus every 0.5 between them, kept clear of the ends
        ticks = [EN_MIN, EN_MAX]
        ticks += [
            v
            for v in (0.5 * k for k in range(1, 20))
            if EN_MIN + 0.08 * (EN_MAX - EN_MIN) < v < EN_MAX - 0.08 * (EN_MAX - EN_MIN)
        ]
        for val in ticks:
            tx = cb_x + (val - EN_MIN) / (EN_MAX - EN_MIN) * cb_w
            self.svg.node(
                root,
                "line",
                attrib={
                    "x1": f"{tx:.1f}",
                    "y1": f"{cb_y + cb_h}",
                    "x2": f"{tx:.1f}",
                    "y2": f"{cb_y + cb_h + 8}",
                    "stroke": INK_SOFT,
                    "stroke-width": "2",
                },
            )
            n = self.svg.node(root, "text", attrib=text_attrs(tx, 1785, INK_SOFT, 34))
            n.text = f"{val:.2f}" if val in (EN_MIN, EN_MAX) else f"{val:.1f}"


chart = PeriodicHeatmap(
    width=CANVAS_W,
    height=CANVAS_H,
    title=None,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    style=custom_style,
    margin=0,
)

# pygal calls _plot() only for a chart that has a series
chart.add("EN", [1.0])

chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as fh:
    fh.write(chart.render())
