""" anyplot.ai
choropleth-basic: Choropleth Map with Regional Coloring
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-31
"""

import math
import os
from itertools import pairwise

import pandas as pd
from pygal.style import Style
from pygal_maps_world.maps import World


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
NO_DATA_FILL = "#A8A79F" if THEME == "light" else "#5C5B55"

# Imprint palette (the map uses the sequential field ramp below instead)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (filled map regions), low to high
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


# Constants
CLASS_BOUNDS = [4, 7, 12, 18, 24]  # class edges in percent: six classes, the last one open-ended
NO_DATA_LABEL = "No data"

# Columns: set these to your table's column names
REGION = "Country code"  # role: region_id
SHARE = "Aged 65 and over, 2024 (%)"  # role: value

# Data: World Bank, World Development Indicators, indicator SP.POP.65UP.TO.ZS (CC BY 4.0), 2024.
# Replace this block with your own table, for example df = pd.read_csv("share_65_plus.csv")
raw = (
    "ad 15.9, ae 1.8, af 2.4, al 16.9, am 13.7, ao 2.9, ar 12.4, at 20.6, au 17.7, az 8.6, ba 22.2, bd 6.5, "
    "be 20.6, bf 2.7, bg 22.0, bh 3.9, bi 2.5, bj 3.1, bn 6.9, bo 5.6, br 11.0, bt 6.5, bw 4.0, by 17.7, "
    "bz 5.0, ca 19.8, cd 3.1, cf 2.2, cg 3.0, ch 20.0, ci 2.6, cl 14.1, cm 2.8, cn 14.7, co 9.8, cr 12.2, "
    "cu 16.6, cv 6.9, cy 14.6, cz 20.8, de 23.2, dj 4.9, dk 20.9, do 7.9, dz 6.6, ec 8.3, ee 21.3, eg 5.1, "
    "er 4.2, es 21.1, et 3.2, fi 23.9, fr 22.1, ga 4.1, gb 19.5, ge 15.6, gh 3.7, gl 10.8, gm 3.1, gn 3.5, "
    "gq 3.7, gr 23.9, gt 4.8, gu 12.6, gw 3.2, gy 6.7, hk 22.7, hn 4.4, hr 23.2, ht 4.7, hu 21.0, id 7.3, "
    "ie 15.9, il 12.6, in 7.1, iq 3.4, ir 8.2, is 15.6, it 24.6, jm 8.2, jo 4.5, jp 29.8, ke 3.0, kg 5.7, "
    "kh 6.2, kp 12.4, kr 19.3, kw 3.1, kz 8.7, la 4.7, lb 10.1, li 20.7, lk 12.1, lr 3.3, ls 3.9, lt 20.2, "
    "lu 15.5, lv 21.7, ly 5.0, ma 8.1, mc 36.2, md 16.2, me 17.8, mg 3.4, mk 18.0, ml 2.4, mm 7.3, mn 5.1, "
    "mo 14.3, mr 3.2, mt 20.2, mu 13.5, mv 4.6, mw 2.6, mx 8.2, my 7.7, mz 2.8, na 3.7, ne 2.6, ng 3.0, "
    "ni 5.5, nl 20.5, no 18.8, np 6.5, nz 17.2, om 2.6, pa 9.4, pe 9.2, pg 3.5, ph 5.5, pk 4.3, pl 20.1, "
    "pr 24.7, ps 3.8, pt 24.5, py 6.5, ro 20.0, rs 22.7, ru 17.2, rw 3.9, sa 3.0, sc 8.5, sd 3.3, se 20.7, "
    "sg 13.7, si 21.8, sk 18.5, sl 3.2, sm 22.4, sn 3.6, so 2.6, sr 7.9, st 3.9, sv 8.1, sy 4.7, sz 4.3, "
    "td 2.1, tg 3.5, th 15.4, tj 3.9, tl 5.3, tm 4.5, tn 9.5, tr 10.3, tz 3.0, ua 19.0, ug 2.2, us 17.9, "
    "uy 16.0, uz 5.9, ve 9.7, vn 9.0, ye 2.5, za 6.7, zm 1.9, zw 3.6"
)
pairs = [item.split() for item in raw.split(", ")]
df = pd.DataFrame({REGION: [code for code, _ in pairs], SHARE: [float(value) for _, value in pairs]})

# Plot: reads only df and the constants above
n_classes = len(CLASS_BOUNDS) + 1
class_colors = [ramp_color(SEQ_FIELDS, i / (n_classes - 1)) for i in range(n_classes)]
edges = [-math.inf, *CLASS_BOUNDS, math.inf]
labels = (
    [f"Under {CLASS_BOUNDS[0]}"]
    + [f"{lo} to {hi}" for lo, hi in pairwise(CLASS_BOUNDS)]
    + [f"{CLASS_BOUNDS[-1]} and over"]
)
class_of = pd.cut(df[SHARE], bins=edges, right=False, labels=False)

# Regions of the map that the table lacks (Antarctica is hidden below)
no_data_codes = sorted(set(World.x_labels) - set(df[REGION]) - {"aq"})

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=PAGE_BG,
    colors=(*class_colors, NO_DATA_FILL),
    title_font_size=66,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    opacity="1",
    stroke_opacity="1",
)

worldmap = World(
    style=custom_style,
    width=3200,
    height=1800,
    title="choropleth-basic · python · pygal · anyplot.ai",
    x_title=SHARE,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=n_classes + 1,
    legend_box_size=44,
    margin=10,
    margin_bottom=50,
    margin_left=60,
    margin_right=60,
    spacing=10,
    value_formatter=lambda v: f"{v:.1f} %",
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.map-element { fill-opacity: 1 !important; stroke: " + PAGE_BG + " !important; stroke-width: 0.7; }",
        "inline:.map-element:not(.series) { fill: " + NO_DATA_FILL + "; }",
        "inline:.aq { display: none; }",
        "inline:#countries { transform: translate(-148px, -10px) scale(1.12); }",
    ],
)

# One series per class, so each class has one flat fill and one legend swatch
for k in range(n_classes):
    members = df[class_of == k]
    worldmap.add(labels[k], list(zip(members[REGION], members[SHARE], strict=True)))
worldmap.add(
    NO_DATA_LABEL,
    [(code, 0) for code in no_data_codes],
    formatter=lambda point: f"{World.area_names[point[0]]}: no data",
)

# Save outputs
worldmap.render_to_file(f"plot-{THEME}.svg")
worldmap.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(worldmap.render())
