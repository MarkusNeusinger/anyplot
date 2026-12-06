""" anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
"""

import os

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the layout in canvas pixels
WIDTH, HEIGHT = 3200, 1800
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"
TOP, BOTTOM = 270, 1640  # vertical room of the columns
FIRST_X, LAST_X = 150, 2800  # centers of the first and the last column; labels sit right of every block
BLOCK_W = 56
BLOCK_GAP = 30
LABEL_PAD = 20
BAND_OPACITY = 0.42 if THEME == "light" else 0.6  # the dark page darkens a translucent band more


def xml_text(value):
    """Text that is safe inside SVG markup."""
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Columns: set these to your table's column names; one row per band
QUARTER = "Quarter"  # role: time_point
PLAN = "Plan"  # role: category
NEXT_QUARTER = "Next quarter"  # role: extra
NEXT_PLAN = "Next plan"  # role: extra
MOVED = "Customers per transition"  # role: flow
CUSTOMERS = "Customers"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("plan_moves.csv")
# An invented cohort of 10,000 accounts followed over four quarters: per quarter, how many customers of each plan
# are on each plan (Free, Basic, Pro, Churned) one quarter later
_quarters = ["Q1", "Q2", "Q3", "Q4"]
_plans = ["Free", "Basic", "Pro", "Churned"]
_moves = {
    "Q1": {"Free": [4100, 700, 200, 600], "Basic": [250, 2150, 300, 200], "Pro": [50, 120, 1250, 80]},
    "Q2": {
        "Free": [3300, 500, 150, 450],
        "Basic": [180, 2300, 330, 160],
        "Pro": [40, 110, 1520, 80],
        "Churned": [60, 20, 0, 800],
    },
    "Q3": {
        "Free": [2600, 420, 140, 420],
        "Basic": [150, 2280, 360, 140],
        "Pro": [30, 100, 1800, 70],
        "Churned": [70, 30, 0, 1390],
    },
}
df = pd.DataFrame(
    [
        (quarter, plan, _quarters[i + 1], to_plan, customers)
        for i, quarter in enumerate(_quarters[:-1])
        for plan, row in _moves[quarter].items()
        for to_plan, customers in zip(_plans, row, strict=True)
        if customers > 0
    ],
    columns=[QUARTER, PLAN, NEXT_QUARTER, NEXT_PLAN, MOVED],
)
# The block a band leaves holds exactly the customers its bands carry on
df[CUSTOMERS] = df.groupby([QUARTER, PLAN], sort=False)[MOVED].transform("sum")

# Plot: reads only df and the constants above
bands = df.dropna(subset=[QUARTER, PLAN, NEXT_QUARTER, NEXT_PLAN, MOVED])
bands = bands[bands[MOVED].astype(float) > 0]
quarters = [q for q in pd.unique(df[[QUARTER, NEXT_QUARTER]].to_numpy().ravel()) if pd.notna(q)]
plans = [p for p in pd.unique(df[[PLAN, NEXT_PLAN]].to_numpy().ravel()) if pd.notna(p)]
quarter_rank = {quarter: i for i, quarter in enumerate(quarters)}
plan_rank = {plan: i for i, plan in enumerate(plans)}
color = {plan: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, plan in enumerate(plans)}

# Block sizes: the block's value; where the table gives none, the bands it sends, else the bands it receives
sent = df.groupby([QUARTER, PLAN], sort=False)[CUSTOMERS].max().astype(float).dropna()
outgoing = bands.groupby([QUARTER, PLAN], sort=False)[MOVED].sum().astype(float)
incoming = bands.groupby([NEXT_QUARTER, NEXT_PLAN], sort=False)[MOVED].sum().astype(float)
size = {**incoming.to_dict(), **outgoing.to_dict(), **sent.to_dict()}
columns = [[(quarter, plan) for plan in plans if size.get((quarter, plan), 0) > 0] for quarter in quarters]

# One scale for the whole diagram: the fullest column fills the vertical room
room = BOTTOM - TOP
scale = min(
    ((room - BLOCK_GAP * (len(column) - 1)) / sum(size[key] for key in column) for column in columns if column),
    default=0.0,
)
x_of = {quarter: FIRST_X + i * (LAST_X - FIRST_X) / max(len(quarters) - 1, 1) for i, quarter in enumerate(quarters)}
top_of = {}
for column in columns:
    y = TOP + (room - BLOCK_GAP * (len(column) - 1) - scale * sum(size[key] for key in column)) / 2
    for key in column:
        top_of[key] = y
        y += size[key] * scale + BLOCK_GAP

# Bands stack inside their blocks in the order of the blocks they reach (or come from), which keeps crossings few
records = [
    (quarter, plan, next_quarter, next_plan, float(moved))
    for quarter, plan, next_quarter, next_plan, moved in bands[
        [QUARTER, PLAN, NEXT_QUARTER, NEXT_PLAN, MOVED]
    ].itertuples(index=False, name=None)
    if (quarter, plan) in top_of and (next_quarter, next_plan) in top_of
]
leave_y, reach_y = {}, {}
cursor = dict(top_of)
for k in sorted(range(len(records)), key=lambda k: (quarter_rank[records[k][2]], plan_rank[records[k][3]])):
    leave_y[k] = cursor[records[k][:2]]
    cursor[records[k][:2]] += records[k][4] * scale
cursor = dict(top_of)
for k in sorted(range(len(records)), key=lambda k: (quarter_rank[records[k][0]], plan_rank[records[k][1]])):
    reach_y[k] = cursor[records[k][2:4]]
    cursor[records[k][2:4]] += records[k][4] * scale

parts = ['<g id="alluvial">']
# Wide bands first, so the thin ones stay visible on top
for k in sorted(range(len(records)), key=lambda k: -records[k][4]):
    quarter, plan, next_quarter, next_plan, moved = records[k]
    x0, x1 = x_of[quarter] + BLOCK_W / 2, x_of[next_quarter] - BLOCK_W / 2
    xm, a, b, h = (x0 + x1) / 2, leave_y[k], reach_y[k], moved * scale
    path = (
        f"M{x0:.1f},{a:.1f} C{xm:.1f},{a:.1f} {xm:.1f},{b:.1f} {x1:.1f},{b:.1f} "
        f"L{x1:.1f},{b + h:.1f} C{xm:.1f},{b + h:.1f} {xm:.1f},{a + h:.1f} {x0:.1f},{a + h:.1f} Z"
    )
    tip = xml_text(f"{quarter} {plan} → {next_quarter} {next_plan}: {moved:,.0f}")
    parts.append(f'<path d="{path}" fill="{color[plan]}" fill-opacity="{BAND_OPACITY}"><title>{tip}</title></path>')

for (quarter, plan), y in top_of.items():
    tip = xml_text(f"{quarter} {plan}: {size[(quarter, plan)]:,.0f}")
    parts.append(
        f'<rect x="{x_of[quarter] - BLOCK_W / 2:.1f}" y="{y:.1f}" width="{BLOCK_W}" '
        f'height="{size[(quarter, plan)] * scale:.1f}" fill="{color[plan]}"><title>{tip}</title></rect>'
    )


def label(x, y, text, font_size, fill, weight="normal", anchor="start"):
    """A text with a page-colored halo, so it reads where it crosses a band."""
    attrs = f'x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{font_size}" font-weight="{weight}" '
    attrs += f'text-anchor="{anchor}"'
    halo = f'stroke="{PAGE_BG}" stroke-width="10" stroke-linejoin="round" fill="{PAGE_BG}"'
    return f'<text {attrs} {halo}>{xml_text(text)}</text><text {attrs} fill="{fill}">{xml_text(text)}</text>'


# Category labels at every block: the name, and the block's value where the block is tall enough for two lines
for (quarter, plan), y in top_of.items():
    x, h = x_of[quarter] + BLOCK_W / 2 + LABEL_PAD, size[(quarter, plan)] * scale
    if h >= 88:
        parts.append(label(x, y + h / 2 - 6, plan, 44, INK, weight="bold"))
        parts.append(label(x, y + h / 2 + 38, f"{size[(quarter, plan)]:,.0f}", 36, INK_SOFT))
    else:
        parts.append(label(x, y + h / 2 + 16, plan, 44, INK, weight="bold"))

# Column headers: one per time point
for quarter, x in x_of.items():
    parts.append(label(x, TOP - 52, quarter, 52, INK, weight="bold", anchor="middle"))
parts.append(
    label(WIDTH / 2, HEIGHT - 62, f"Block height: {CUSTOMERS}  ·  band width: {MOVED}", 38, INK_SOFT, anchor="middle")
)
parts.append("</g>")

# pygal sets the canvas, the page and the title; the alluvial blocks and bands are drawn into its SVG
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=IMPRINT_PALETTE,
    font_family=FONT,
    title_font_size=66,
)
chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=style,
    title="alluvial-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    no_data_text="",
)
svg = chart.render(is_unicode=True).replace("</svg>", "".join(parts) + "</svg>")

# Save
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w") as f:
    f.write(
        "<!DOCTYPE html>\n<html>\n<head>\n<meta charset='utf-8'>\n"
        "<title>alluvial-basic · python · pygal · anyplot.ai</title>\n"
        f"<style>body {{ margin: 0; background: {PAGE_BG}; }} svg {{ display: block; width: 100%; height: auto; }}"
        "</style>\n</head>\n<body>\n" + svg[svg.index("<svg") :] + "\n</body>\n</html>\n"
    )
