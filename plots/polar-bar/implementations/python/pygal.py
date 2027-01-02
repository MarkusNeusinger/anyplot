""" anyplot.ai
polar-bar: Polar Bar Chart (Wind Rose)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import math
import os
import re
from itertools import pairwise

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the ordered speed classes use imprint_seq steps, not the categorical positions
# imprint_seq, marks stops (colored bars sitting on the page): green to dark violet on light, olive to pale blue on dark
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
STEPS_PER_SECTOR = 16  # angular samples per direction; pygal's Radar draws wedges as dense polygons
BAR_FILL = 0.8  # share of each direction's sector covered by its bar
MARGIN = 60

# Columns: set these to your table's column names
DIRECTION = "Direction"  # role: direction
SPEED = "Wind speed"  # role: extra
FREQUENCY = "Frequency (%)"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
speeds = {
    "Calm (0-5 km/h)": [6, 4, 3, 2, 4, 5, 8, 7],
    "Light (5-15 km/h)": [4, 3, 2, 2, 3, 5, 7, 6],
    "Moderate (15-25 km/h)": [2, 1, 1, 1, 1, 3, 5, 4],
    "Strong (25+ km/h)": [1.5, 0.5, 0.5, 0.5, 0.5, 1.5, 3.5, 2.5],
}
df = pd.DataFrame(
    [
        {DIRECTION: d, SPEED: speed, FREQUENCY: value}
        for speed, values in speeds.items()
        for d, value in zip(directions, values, strict=True)
    ]
)

# Plot: stack the speed classes per direction, then sample each bar as a wedge
table = df.pivot_table(index=DIRECTION, columns=SPEED, values=FREQUENCY, sort=False)
cumulative = table.cumsum(axis=1)
groups = list(table.columns)
n_dirs = len(table.index)
half_bar = BAR_FILL * STEPS_PER_SECTOR / 2

# Each direction owns STEPS_PER_SECTOR samples centred on its compass angle;
# samples outside the bar's half-width drop to zero so the wedge edges run radially
sample_dir = []
in_bar = []
for i in range(n_dirs * STEPS_PER_SECTOR):
    offset = (i + STEPS_PER_SECTOR // 2) % STEPS_PER_SECTOR - STEPS_PER_SECTOR // 2
    sample_dir.append(round(i / STEPS_PER_SECTOR) % n_dirs)
    in_bar.append(abs(offset) < half_bar)

# pygal's Radar runs counter-clockwise; reverse after the first sample for compass order
sample_dir = sample_dir[:1] + sample_dir[:0:-1]
in_bar = in_bar[:1] + in_bar[:0:-1]

top = float(cumulative.max().max())


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Ordered speed classes: evenly spaced steps along the imprint_seq marks ramp
seq_colors = [ramp_color(SEQ_MARKS, i / max(len(groups) - 1, 1)) for i in range(len(groups))]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    # Outermost cumulative ring is drawn first, so the steps run in reverse
    colors=tuple(reversed(seq_colors)),
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=40,
    stroke_width=1,
    opacity=1,
    opacity_hover=0.85,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
)

chart = pygal.Radar(
    width=2400,
    height=2400,
    style=custom_style,
    title="polar-bar · python · pygal · anyplot.ai",
    x_title=f"Rings: {FREQUENCY} of all observations",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=36,
    fill=True,
    stroke=True,
    show_dots=True,
    range=(0, top * 1.08),
    value_formatter=lambda v: f"{v:g}%",
    x_value_formatter=lambda v: "",
    show_minor_x_labels=False,
    margin=MARGIN,
    spacing=40,
)

chart.x_labels = [str(table.index[d]) if i % STEPS_PER_SECTOR == 0 else "" for i, d in enumerate(sample_dir)]
chart.x_labels_major = [str(label) for label in table.index]

# Outer (cumulative) segments first so each inner class paints over its share; the invisible
# dots on each wedge carry the hover text: direction, class and the segment's own percentage
for group in reversed(groups):
    points = []
    for d, bar in zip(sample_dir, in_bar, strict=True):
        own = table[group].iloc[d]
        if bar and pd.notna(own):
            points.append(
                {
                    "value": float(cumulative[group].iloc[d]),
                    "label": f"{table.index[d]} · {group}",
                    "formatter": lambda _, v=float(own): f"{v:g}%",
                    "node": {"r": 16, "opacity": 0},
                }
            )
        else:
            points.append({"value": 0, "node": {"r": 0, "opacity": 0}})
    chart.add(str(group), points)

# Radar stretches its polar box to the plot box; widen the side margins until the box is square
PLOT_BOX = r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot">\s*<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)" class="background"'
tx, ty, box_w, box_h = map(float, re.search(PLOT_BOX, chart.render().decode()).groups())
chart.margin_left = chart.margin_right = MARGIN + max(box_w - box_h, 0) / 2
chart.margin_top = chart.margin_bottom = MARGIN + max(box_h - box_w, 0) / 2

svg = chart.render().decode()
tx, ty, box_w, box_h = map(float, re.search(PLOT_BOX, svg).groups())
cx, cy = box_w / 2, box_h / 2

# Compass letters stand upright: pygal rotates the diagonal ones along their spoke
x_axis = re.search(r'<g class="axis x web">.*?(?=<g class="series)', svg, re.S).group(0)
svg = svg.replace(x_axis, re.sub(r' transform="rotate\([^"]*\)"', "", x_axis), 1)

# The line under the rose is a caption: as large as the compass letters, not as the title
svg = svg.replace('class="title">Rings', 'class="title" style="font-size: 48px">Rings', 1)

# Ring numbers pygal writes on the N spoke, under the tallest bar: move them into the gap between the
# two neighbouring directions with the shortest bars, where no bar reaches, and drop the centre label
totals = cumulative.iloc[:, -1].tolist()
quiet = min(range(n_dirs), key=lambda i: max(totals[i], totals[(i + 1) % n_dirs]))
gap = math.radians((quiet + 0.5) * 360 / n_dirs)
axis = re.search(r'<g class="axis y web">(?:<g class="guides">.*?</g>)+</g>', svg, re.S).group(0)
svg = svg.replace(axis, "", 1)


def ring_label(m):
    radius = cy - float(m["y"])
    # A number wider than the gap between the two bars at its radius would touch a bar: leave it out
    gap_width = 2 * radius * math.sin(math.radians(360 / n_dirs * (1 - BAR_FILL) / 2))
    if radius < 10 or gap_width < 0.35 * 48 * len(m["num"]):
        return ""
    x, y = f"{cx + radius * math.sin(gap):.1f}", f"{cy - radius * math.cos(gap):.1f}"
    # The pale outline is the same text written twice, so a number stays legible where it crosses a bar
    halo = f'<text x="{x}" y="{y}" class="{m["cls"]}" style="text-anchor: middle; fill: {PAGE_BG}; stroke: {PAGE_BG}; stroke-width: 12px">{m["num"]}</text>'
    return halo + f'<text x="{x}" y="{y}" class="{m["cls"]}" style="text-anchor: middle">{m["num"]}</text>'


axis = re.sub(r'<text x="[\d.]+" y="(?P<y>[\d.]+)" class="(?P<cls>[^"]*)">(?P<num>[^<]*)</text>', ring_label, axis)

# Rings and numbers go back above the bars, before the title group; the hover box stays above them
overlay = f'<g class="plot" pointer-events="none" transform="translate({tx:g}, {ty:g})">{axis}</g>'
svg = svg.replace('<g class="titles"', overlay + '<g class="titles"', 1)

# Save: the PNG and the page come from the same SVG text
cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
