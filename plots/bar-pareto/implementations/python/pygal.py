"""anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import re

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (Imprint style guide — default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_VITAL = IMPRINT_PALETTE[0]  # vital-few bars
COLOR_TRIVIAL = INK_MUTED  # semantic muted anchor — trivial-many (de-emphasised)
COLOR_LINE = IMPRINT_PALETTE[2]  # cumulative percentage line
COLOR_THRESHOLD = "#DDCC77"  # Imprint amber — 80% warning threshold

# Constants
THRESHOLD_PCT = 80.0  # the 80/20 reference line the spec asks for

# Columns: set these to your table's column names
DEFECT = "Defect Type"  # role: category
FREQUENCY = "Frequency (Count)"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("defects.csv")
df = pd.DataFrame(
    {
        DEFECT: ["Scratches", "Dents", "Misalignment", "Cracks", "Discoloration", "Warping", "Contamination", "Burrs"],
        FREQUENCY: [142, 98, 84, 56, 42, 31, 18, 9],
    }
)

# Plot: reads only df and the constants above
table = df.sort_values(FREQUENCY, ascending=False, kind="stable")
categories = table[DEFECT].astype(str).tolist()
counts = table[FREQUENCY].tolist()

cumulative_pct = (table[FREQUENCY].cumsum() / table[FREQUENCY].sum() * 100).round(1).tolist()
vital_few_count = sum(1 for p in cumulative_pct if p <= THRESHOLD_PCT)

title = "bar-pareto · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(IMPRINT_PALETTE[0],),
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    value_colors=(INK,),
    value_font_size=36,
    legend_font_size=44,
    stroke_width=2.5,
    opacity="1",
)

chart = pygal.Bar(
    width=3200,
    height=1800,
    title=title,
    x_title=DEFECT,
    y_title=FREQUENCY,
    style=custom_style,
    show_legend=False,
    print_values=True,
    print_values_position="top",
    value_formatter=lambda x: f"{x:,.0f}",
    show_y_guides=False,
    show_x_guides=False,
    margin=20,
    margin_top=170,
    margin_bottom=180,
    margin_left=200,
    margin_right=420,
    spacing=18,
    rounded_bars=6,
    truncate_label=-1,
    x_label_rotation=30,
)

chart.x_labels = categories
chart.add("Defect Count", counts)

# Render SVG then inject cumulative-line overlays
svg_str = chart.render().decode("utf-8")

# Recolor trivial-many bars via inline style override
bar_rects = list(re.finditer(r'<rect\s[^>]*class="rect reactive tooltip-trigger"[^>]*/>', svg_str))
for i in reversed(range(len(bar_rects))):
    if i >= vital_few_count:
        m = bar_rects[i]
        old_rect = m.group(0)
        new_rect = old_rect.replace(
            'class="rect reactive tooltip-trigger"',
            f'class="rect reactive tooltip-trigger" style="fill:{COLOR_TRIVIAL};stroke:{COLOR_TRIVIAL}"',
        )
        svg_str = svg_str[: m.start()] + new_rect + svg_str[m.end() :]

# Overlays are drawn in the coordinates of pygal's plot group, which is translated inside the canvas
plot_dx, plot_dy = (
    float(v) for v in re.search(r'<g transform="translate\(([\d.]+),\s*([\d.]+)\)" class="plot">', svg_str).groups()
)
# Width of the plot area: the percentage axis stands at its right edge
plot_width = float(re.search(r'class="plot">\s*<rect x="0" y="0" width="([\d.]+)"', svg_str).group(1))

# Extract bar geometry for overlay coordinate mapping
bar_matches_pos = re.findall(r'<rect\s[^>]*class="rect reactive tooltip-trigger"[^>]*/>', svg_str)

bar_centers_x = []
bar_tops_y = []
bar_bottoms_y = []

for bar_svg in bar_matches_pos:
    x_m = re.search(r'\bx="([^"]+)"', bar_svg)
    y_m = re.search(r'\by="([^"]+)"', bar_svg)
    w_m = re.search(r'\bwidth="([^"]+)"', bar_svg)
    h_m = re.search(r'\bheight="([^"]+)"', bar_svg)
    if x_m and y_m and w_m and h_m:
        x = float(x_m.group(1))
        y = float(y_m.group(1))
        w = float(w_m.group(1))
        h = float(h_m.group(1))
        bar_centers_x.append(x + w / 2)
        bar_tops_y.append(y)
        bar_bottoms_y.append(y + h)

# Derive plot coordinate system from bar geometry
y_base = max(bar_bottoms_y)
pixels_per_count = (y_base - min(bar_tops_y)) / max(counts)

# The count axis ends at the tallest bar, which is also the 100% level
y_axis_max = max(counts)

y_plot_top = y_base - pixels_per_count * y_axis_max
plot_height = y_base - y_plot_top

# Cumulative percentage pixel coordinates (centred on each bar top)
cum_points = []
for i, pct in enumerate(cumulative_pct):
    cx = bar_centers_x[i]
    cy = y_base - (pct / 100.0) * plot_height
    cum_points.append((cx, cy))

# 80% reference dashed line
y_80 = y_base - THRESHOLD_PCT / 100.0 * plot_height
x_left = 0.0  # count axis
x_right = plot_width  # percentage axis

ref_line_svg = f'''
<g id="reference-80">
  <line x1="{x_left:.1f}" y1="{y_80:.1f}" x2="{x_right:.1f}" y2="{y_80:.1f}"
    stroke="{COLOR_THRESHOLD}" stroke-width="7" stroke-dasharray="28,16" />
</g>
'''

# Cumulative line, dots, and percentage labels
points_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in cum_points)

cumulative_svg = f'''
<g id="cumulative-overlay">
  <polyline points="{points_str}"
    fill="none" stroke="{COLOR_LINE}" stroke-width="5"
    stroke-linecap="round" stroke-linejoin="round" />
'''

for i, (cx, cy) in enumerate(cum_points):
    pct_val = cumulative_pct[i]
    # Above left of the marker: the line arrives from below left and leaves up right
    lx = cx - 24
    ly = cy - 30
    anchor = "end"
    # Below right where the dashed 80% line would meet the label
    if ly - 30 < y_80 + 10 and ly + 10 > y_80 - 10:
        lx = cx + 22
        ly = cy + 48
        anchor = "start"
    cumulative_svg += f'''
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="10"
    fill="{COLOR_LINE}" stroke="{PAGE_BG}" stroke-width="3" />
  <text x="{lx:.1f}" y="{ly:.1f}"
    text-anchor="{anchor}" fill="{INK}"
    font-size="36" font-family="sans-serif" font-weight="bold"
    stroke="{PAGE_BG}" stroke-width="8" paint-order="stroke">{pct_val:.0f}%</text>
'''

cumulative_svg += "</g>"

# Secondary y-axis on the right for cumulative percentage
right_edge = plot_width
sec_axis_svg = '<g id="secondary-y-axis">'

for pct in [0, 20, 40, 60, 80, 100]:
    y_pos = y_base - (pct / 100.0) * plot_height
    sec_axis_svg += f'''
  <line x1="{right_edge:.1f}" y1="{y_pos:.1f}"
    x2="{right_edge + 12:.1f}" y2="{y_pos:.1f}"
    stroke="{COLOR_LINE}" stroke-width="2" />
  <text x="{right_edge + 22:.1f}" y="{y_pos + 16:.1f}"
    fill="{COLOR_LINE}" font-size="48" font-family="sans-serif"
    text-anchor="start">{pct}%</text>
'''

sec_axis_svg += f'''
  <line x1="{right_edge:.1f}" y1="{y_base:.1f}"
    x2="{right_edge:.1f}" y2="{y_plot_top:.1f}"
    stroke="{COLOR_LINE}" stroke-width="2" />
'''

mid_y = (y_base + y_plot_top) / 2
title_x = right_edge + 230
sec_axis_svg += f'''
  <text x="{title_x:.1f}" y="{mid_y:.1f}"
    fill="{COLOR_LINE}" font-size="66" font-family="sans-serif"
    text-anchor="middle"
    transform="rotate(-90, {title_x:.1f}, {mid_y:.1f})">Cumulative %</text>
'''
sec_axis_svg += "</g>"

# Bottom legend centred below the bars
legend_cx = plot_dx + (bar_centers_x[0] + bar_centers_x[-1]) / 2
legend_y = 1730

legend_x0 = legend_cx - 760

legend_svg = f'''
<g id="pareto-legend">
  <rect x="{legend_x0:.1f}" y="{legend_y - 16:.1f}"
    width="32" height="32" rx="4" fill="{COLOR_VITAL}" />
  <text x="{legend_x0 + 46:.1f}" y="{legend_y + 15:.1f}"
    fill="{INK}" font-size="44" font-family="sans-serif">Vital Few</text>

  <rect x="{legend_x0 + 320:.1f}" y="{legend_y - 16:.1f}"
    width="32" height="32" rx="4" fill="{COLOR_TRIVIAL}" />
  <text x="{legend_x0 + 366:.1f}" y="{legend_y + 15:.1f}"
    fill="{INK}" font-size="44" font-family="sans-serif">Trivial Many</text>

  <line x1="{legend_x0 + 720:.1f}" y1="{legend_y:.1f}"
    x2="{legend_x0 + 776:.1f}" y2="{legend_y:.1f}"
    stroke="{COLOR_LINE}" stroke-width="4" />
  <circle cx="{legend_x0 + 748:.1f}" cy="{legend_y:.1f}" r="8"
    fill="{COLOR_LINE}" stroke="{PAGE_BG}" stroke-width="2" />
  <text x="{legend_x0 + 792:.1f}" y="{legend_y + 15:.1f}"
    fill="{INK}" font-size="44" font-family="sans-serif">Cumulative %</text>

  <line x1="{legend_x0 + 1150:.1f}" y1="{legend_y:.1f}"
    x2="{legend_x0 + 1206:.1f}" y2="{legend_y:.1f}"
    stroke="{COLOR_THRESHOLD}" stroke-width="7" stroke-dasharray="14,8" />
  <text x="{legend_x0 + 1222:.1f}" y="{legend_y + 15:.1f}"
    fill="{INK}" font-size="44" font-family="sans-serif">80% Threshold</text>
</g>
'''

# Inject all overlays before the closing </svg> tag
injection = (
    f'<g transform="translate({plot_dx}, {plot_dy})">'
    + ref_line_svg
    + cumulative_svg
    + sec_axis_svg
    + "</g>"
    + legend_svg
)
svg_str = svg_str.replace("</svg>", injection + "\n</svg>")

# Save
cairosvg.svg2png(
    bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800
)
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_str.encode("utf-8"))
