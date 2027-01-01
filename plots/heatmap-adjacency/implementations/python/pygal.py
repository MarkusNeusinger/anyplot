"""anyplot.ai
heatmap-adjacency: Network Adjacency Matrix Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import math
import os
import re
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
ABSENT = "#DEDBD4" if THEME == "light" else "#34342F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled cells (fields stops)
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


# Columns: set these to your table's column names
SOURCE = "Researcher"  # role: source
TARGET = "Collaborator"  # role: target
WEIGHT = "Strength"  # role: weight

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Research collaboration network: 24 researchers in 3 departments, undirected, ordered by department
rng = np.random.default_rng(42)
departments = {
    "Genomics": ["AH", "BO", "CM", "DN", "EK", "FP", "GR", "HS"],
    "Ecology": ["IT", "JU", "KV", "LW", "MX", "NY", "OZ", "PA"],
    "Physics": ["QB", "RC", "SD", "TE", "UF", "VG", "WH", "XI"],
}
people = [(name, dept) for dept, names in departments.items() for name in names]
n_people = len(people)
strength = np.zeros((n_people, n_people))
for i in range(n_people):
    for j in range(i + 1, n_people):
        same_dept = people[i][1] == people[j][1]
        if rng.random() < (0.78 if same_dept else 0.07):
            weight = rng.uniform(0.55, 1.0) if same_dept else rng.uniform(0.1, 0.45)
            strength[i, j] = strength[j, i] = round(weight, 2)
df = pd.DataFrame(
    [
        {SOURCE: people[i][0], TARGET: people[j][0], WEIGHT: strength[i, j]}
        for i in range(n_people)
        for j in range(n_people)
        if strength[i, j] > 0
    ]
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=SOURCE, columns=TARGET, values=WEIGHT, sort=False)
names = list(table.index)
table = table.reindex(index=names, columns=names)
lo, hi = 0.0, float(np.ceil(np.nanmax(table.to_numpy()) * 4) / 4)
n_nodes = len(names)

SIZE = 2400
MARGIN_RIGHT = 330
# Hover box: normal text color, the pointer passes through it to the cells underneath
HOVER_CSS = f".tooltip text {{ fill: {INK} !important; }} .tooltip .value {{ font-size: 1em !important; }} .tooltip {{ pointer-events: none; }}"
chart = pygal.StackedBar(
    width=SIZE,
    height=SIZE,
    title="heatmap-adjacency · python · pygal · anyplot.ai",
    x_title=f"{TARGET} (initials)",
    y_title=SOURCE,
    show_legend=False,
    show_y_guides=False,
    show_x_guides=False,
    margin_right=MARGIN_RIGHT,
    tooltip_fancy_mode=False,
    css=["file://style.css", "file://graph.css", f"inline:{HOVER_CSS}"],
    margin_top=40,
    margin_bottom=40,
    spacing=0,
    x_label_rotation=0,
    style=Style(
        background=PAGE_BG,
        plot_background=PAGE_BG,
        foreground=INK,
        foreground_strong=INK,
        foreground_subtle=INK_MUTED,
        guide_stroke_color=INK_MUTED,
        major_guide_stroke_color=INK_MUTED,
        colors=IMPRINT_PALETTE,
        opacity="1",
        opacity_hover="1",
        title_font_size=66,
        tooltip_font_size=44,
        label_font_size=44,
        major_label_font_size=44,
        stroke_width=0,
    ),
)
chart.x_labels = names
chart.y_labels = [{"value": i + 0.5, "label": name} for i, name in enumerate(reversed(names))]
# Series 0 stacks at the bottom, so the first row is added last
for row in reversed(names):
    cells = []
    for col in names:
        w = table.loc[row, col]
        color = ABSENT if np.isnan(w) else ramp_color(SEQ_FIELDS, (w - lo) / (hi - lo))
        text = "no edge" if np.isnan(w) else f"{w:.2f}"
        # The hover box shows the pair and, through the cell's formatter, its strength instead of the stacking height 1
        cells.append({"value": 1, "color": color, "label": f"{row} – {col}", "formatter": lambda _, text=text: text})
    chart.add(row, cells)

# Colorbar drawn beside the plot area, from the chart's own view geometry
svg = chart.render().decode()
plot_dx, plot_dy = map(float, re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', svg).groups())
rects = [
    tuple(map(float, m))
    for m in re.findall(r'<rect x="[\d.]+" y="([\d.]+)" [^>]*height="([\d.]+)" class="rect reactive', svg)
]
bar_x = SIZE - MARGIN_RIGHT + 60
bar_w = 56
bar_top = plot_dy + min(y for y, _ in rects)
bar_h = plot_dy + max(y + h for y, h in rects) - bar_top
steps = 120
bar = [f'<text x="{bar_x}" y="{bar_top - 30}" font-family="sans-serif" font-size="40" fill="{INK}">{WEIGHT}</text>']
for k in range(steps):
    t = 1 - k / steps
    bar.append(
        f'<rect x="{bar_x}" y="{bar_top + k * bar_h / steps:.1f}" width="{bar_w}" height="{bar_h / steps + 1:.1f}"'
        f' fill="{ramp_color(SEQ_FIELDS, t)}"/>'
    )
for tick in np.linspace(lo, hi, 5):
    y = bar_top + (1 - (tick - lo) / (hi - lo)) * bar_h
    bar.append(
        f'<line x1="{bar_x + bar_w}" y1="{y:.1f}" x2="{bar_x + bar_w + 12}" y2="{y:.1f}" stroke="{INK_SOFT}" stroke-width="3"/>'
    )
    bar.append(
        f'<text x="{bar_x + bar_w + 20}" y="{y + 15:.1f}" font-family="sans-serif" font-size="44" fill="{INK_SOFT}">{tick:.2f}</text>'
    )
# The colorbar goes in below the hover layer, so the hover box lies above it
svg = re.sub(r'(<g [^>]*class="plot tooltip-overlay")', lambda m: "".join(bar) + m.group(1), svg, count=1)

cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w") as f:
    f.write(
        f"<!DOCTYPE html><html><head><style>body{{margin:0;background:{PAGE_BG};}}</style></head><body>{svg}</body></html>"
    )
