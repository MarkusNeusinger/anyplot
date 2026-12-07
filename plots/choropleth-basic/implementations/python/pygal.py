"""anyplot.ai
choropleth-basic: Choropleth Map with Regional Coloring
Library: pygal 3.1.3 | Python 3.14.9
"""

import math
import os
from itertools import pairwise

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
NO_DATA = "#8C8B84"

# Imprint palette (categorical positions; the map itself uses the continuous ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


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


def label_color(hex_color):
    """Dark or light text, whichever contrasts more with the tile color."""
    lin = [
        (c / 255 / 12.92) if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4
        for c in (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    ]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#1A1A17" if (lum + 0.05) / 0.0155 > 1.05 / (lum + 0.05) else "#FAF8F1"


# Constants
CLASS_EDGES = [3.0, 4.0, 5.0]  # class bounds of the legend, in percent

# Columns: set these to your table's column names
REGION_ID = "State"  # role: region_id
VALUE = "Unemployment rate (%)"  # role: value
COL = "Tile column"  # role: extra
ROW = "Tile row"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("states.csv")
# Tile grid: each US state is one tile at its approximate geographic position (row 0 = north)
tiles = {
    "AK": (0, 0), "ME": (11, 0),
    "VT": (10, 1), "NH": (11, 1),
    "WA": (1, 2), "ID": (2, 2), "MT": (3, 2), "ND": (4, 2), "MN": (5, 2), "IL": (6, 2),
    "WI": (7, 2), "MI": (8, 2), "NY": (9, 2), "RI": (10, 2), "MA": (11, 2),
    "OR": (1, 3), "NV": (2, 3), "WY": (3, 3), "SD": (4, 3), "IA": (5, 3), "IN": (6, 3),
    "OH": (7, 3), "PA": (8, 3), "NJ": (9, 3), "CT": (10, 3),
    "CA": (1, 4), "UT": (2, 4), "CO": (3, 4), "NE": (4, 4), "MO": (5, 4), "KY": (6, 4),
    "WV": (7, 4), "VA": (8, 4), "MD": (9, 4), "DE": (10, 4),
    "AZ": (2, 5), "NM": (3, 5), "KS": (4, 5), "AR": (5, 5), "TN": (6, 5), "NC": (7, 5), "SC": (8, 5),
    "OK": (4, 6), "LA": (5, 6), "MS": (6, 6), "AL": (7, 6), "GA": (8, 6),
    "HI": (0, 7), "TX": (4, 7), "FL": (9, 7),
}  # fmt: skip
# Unemployment rate by state, annual average 2024 (percent, rounded to 0.1)
rates = {
    "AK": 4.6, "ME": 3.2, "VT": 2.4, "NH": 2.9, "WA": 4.6, "ID": 3.5, "MT": 3.1, "ND": 2.2,
    "MN": 3.2, "IL": 5.0, "WI": 3.0, "MI": 4.6, "NY": 4.4, "RI": 4.7, "MA": 3.8, "OR": 4.2,
    "NV": 5.4, "WY": 3.1, "SD": 1.9, "IA": 3.0, "IN": 4.0, "OH": 4.8, "PA": 3.4, "NJ": 4.7,
    "CT": 3.4, "CA": 5.3, "UT": 3.2, "CO": 4.0, "NE": 2.9, "MO": 3.7, "KY": 5.0, "WV": 4.1,
    "VA": 3.1, "MD": 3.1, "DE": 4.0, "AZ": 4.1, "NM": 4.2, "KS": 3.2, "AR": 3.4, "TN": 3.5,
    "NC": 3.7, "SC": 3.7, "OK": 3.3, "LA": 4.9, "MS": 3.5, "AL": 2.9, "GA": 3.5, "HI": 2.9,
    "TX": 4.1, "FL": 3.3,
}  # fmt: skip
df = pd.DataFrame(
    {
        REGION_ID: list(tiles),
        VALUE: [rates[s] for s in tiles],
        COL: [tiles[s][0] for s in tiles],
        ROW: [tiles[s][1] for s in tiles],
    }
)

# Plot: reads only df and the constants above
n_classes = len(CLASS_EDGES) + 1
class_of = pd.cut(df[VALUE], bins=[-math.inf, *CLASS_EDGES, math.inf], right=False, labels=range(n_classes)).astype(
    "Int64"
)
class_colors = [ramp_color(SEQ_FIELDS, i / (n_classes - 1)) for i in range(n_classes)]
class_labels = (
    [f"under {CLASS_EDGES[0]:g}%"]
    + [f"{lo:g}% to under {hi:g}%" for lo, hi in pairwise(CLASS_EDGES)]
    + [f"{CLASS_EDGES[-1]:g}% and over"]
)
has_missing = bool(class_of.isna().any())

title = "choropleth-basic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(class_colors) + ((NO_DATA,) if has_missing else ()),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    value_colors=tuple(label_color(c) for c in (*class_colors, NO_DATA)),
    opacity="1",
    opacity_hover="0.85",
    stroke_width=0,
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    stroke=False,
    dots_size=78,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    print_values=True,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=n_classes + int(has_missing),
    legend_box_size=44,
    x_title=f"{VALUE}, one tile per state at its approximate location",
    range=(-0.7, df[ROW].max() + 0.7),
    xrange=(-0.7, df[COL].max() + 0.7),
    margin=40,
    truncate_legend=-1,
    include_x_axis=False,
    # pygal anchors value text at the left by default; center each state code on its tile
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.text-overlay text.value { text-anchor: middle !important; transform: translate(-40px, -40px); }",
    ],
)

for k in range(n_classes):
    members = df[class_of == k]
    chart.add(
        class_labels[k],
        [
            {"value": (c, df[ROW].max() - r), "label": f"{s}: {v:.1f}%", "formatter": lambda _, s=s: s}
            for s, v, c, r in zip(members[REGION_ID], members[VALUE], members[COL], members[ROW], strict=True)
        ],
    )
if has_missing:
    members = df[class_of.isna()]
    chart.add(
        "No data",
        [
            {"value": (c, df[ROW].max() - r), "label": f"{s}: no data", "formatter": lambda _, s=s: s}
            for s, c, r in zip(members[REGION_ID], members[COL], members[ROW], strict=True)
        ],
    )

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
