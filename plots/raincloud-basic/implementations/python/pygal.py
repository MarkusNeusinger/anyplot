""" anyplot.ai
raincloud-basic: Basic Raincloud Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os
import re
from itertools import pairwise

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.stats import gaussian_kde


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Box interior: the page color on light; on dark a lifted tone, so the box stays distinct from the page
BOX_FILL = "#FAF8F1" if THEME == "light" else "#2E2E29"

# Imprint marks ramp: ordered categories take even steps along it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Column constants
ARRIVAL = "Time of arrival"  # role: category
WAIT = "Waiting time (minutes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("clinic_waits.csv")
rng = np.random.default_rng(42)
early = 2 + rng.gamma(2.5, 4.5, 60)
late = 2 + rng.gamma(1.9, 15.0, 190)
late = np.minimum(late, 110.0)
late[np.argmax(late)] = 110.0
afternoon = np.where(rng.random(125) < 0.55, rng.normal(12, 3.5, 125), rng.normal(50, 9, 125))
evening = 2 + rng.gamma(2.2, 6.0, 45)
df = pd.DataFrame(
    {
        ARRIVAL: np.repeat(["Early morning", "Late morning", "Afternoon", "Evening"], [60, 190, 125, 45]),
        WAIT: np.round(np.maximum(np.concatenate([early, late, afternoon, evening]), 2.0), 1),
    }
)

# Plot
groups = list(dict.fromkeys(df[ARRIVAL]))
n_groups = len(groups)
data = {g: df.loc[df[ARRIVAL] == g, WAIT].dropna().to_numpy() for g in groups}
group_colors = [ramp_color(SEQ_MARKS, i / max(n_groups - 1, 1)) for i in range(n_groups)]

# Row layout, in units of one row: rain below the baseline, a flat box on it, the cloud above the box
rain_offset = -0.22
rain_spread = 0.08
box_hw = 0.07
cloud_base = box_hw + 0.05
cloud_height = 0.46
cap_hw = 0.05
y_lo = 1 + rain_offset - rain_spread - 0.08
y_hi = n_groups + cloud_base + cloud_height + 0.06

x_hi = float(np.ceil(df[WAIT].max() / 20) * 20)

# Series order per group: rain, whisker
series_colors = [c for gc in group_colors for c in (gc, INK)]

TICK_SIZE = 44

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(series_colors),
    title_font_size=66,
    label_font_size=TICK_SIZE,
    major_label_font_size=TICK_SIZE,
    legend_font_size=TICK_SIZE,
    value_font_size=36,
    tooltip_font_size=TICK_SIZE,
    stroke_width=4,
    stroke_opacity="1",
)

CANVAS_W, CANVAS_H = 3200, 1800

chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    title="raincloud-basic · python · pygal · anyplot.ai",
    x_title=WAIT,
    y_title=ARRIVAL,
    show_legend=False,
    stroke=True,
    fill=False,
    dots_size=0,
    show_x_guides=True,
    show_y_guides=False,
    xrange=(0.0, x_hi),
    range=(y_lo, y_hi),
    x_labels=[float(v) for v in range(0, int(x_hi) + 1, 20)],
    x_value_formatter=lambda v: f"{v:.0f}",
    margin=40,
    margin_left=60,
    margin_right=90,
    margin_top=150,
    margin_bottom=160,
    spacing=40,
    explicit_size=True,
    disable_xml_declaration=True,
    css=(
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
        "inline:.dot { fill-opacity: 0.6 !important; stroke-opacity: 0.6 !important; }",
    ),
)

cloud_polygons = []
box_specs = []
rain_xy = []

for i, (category, values) in enumerate(data.items()):
    center_y = n_groups - i

    # Half-violin: Gaussian KDE over the observed range, so the cloud ends at the outermost points
    bandwidth = (
        0.7 * min(values.std(ddof=1), np.subtract(*np.percentile(values, [75, 25])) / 1.34) * len(values) ** -0.2
    )
    x_kde = np.linspace(values.min(), values.max(), 120)
    density = gaussian_kde(values, bw_method=bandwidth / values.std(ddof=1))(x_kde)
    cloud_polygons.append((group_colors[i], center_y + cloud_base, x_kde, density / density.max() * cloud_height))

    # Rain: jittered points below the box, hovering shows the category and the value
    jitter = np.random.default_rng(42 + i).uniform(-rain_spread, rain_spread, len(values))
    rain_points = [
        {"value": (float(v), center_y + rain_offset + float(j)), "label": str(category)}
        for j, v in zip(jitter, values, strict=True)
    ]
    rain_xy.extend(p["value"] for p in rain_points)
    chart.add("", rain_points, stroke=False, fill=False, dots_size=12, formatter=lambda p: f"{p[0]:.0f} min")

    # Box statistics; each whisker ends at the last observation within 1.5 box lengths
    q1, median, q3 = (float(q) for q in np.percentile(values, [25, 50, 75]))
    w_lo = float(values[values >= q1 - 1.5 * (q3 - q1)].min())
    w_hi = float(values[values <= q3 + 1.5 * (q3 - q1)].max())
    box_specs.append((center_y, q1, q3, median))
    chart.add(
        "",
        [
            (w_lo, center_y - cap_hw),
            (w_lo, center_y + cap_hw),
            (w_lo, center_y),
            (w_hi, center_y),
            (w_hi, center_y + cap_hw),
            (w_hi, center_y - cap_hw),
        ],
        stroke=True,
        fill=False,
        show_dots=False,
    )

chart.y_labels = [{"value": float(n_groups - i), "label": str(g)} for i, g in enumerate(groups)]

base_svg = chart.render(is_unicode=True)

# pygal's own mapping, read back from the rain circles it drew (data -> plot-local pixels)
circles = np.array(re.findall(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="12"', base_svg), dtype=float)
rain_xy = np.array(rain_xy)
x_fit = np.polyfit(rain_xy[:, 0], circles[:, 0], 1)
y_fit = np.polyfit(rain_xy[:, 1], circles[:, 1], 1)
plot_g = re.search(r'<g\s+transform="translate\(([0-9.]+)[,\s]+([0-9.]+)\)"\s+class="plot">', base_svg)
plot_tx, plot_ty = float(plot_g.group(1)), float(plot_g.group(2))

# Clouds: filled polygon, stroked along the curved top
clouds_svg = '<g class="raincloud-clouds">'
for color, base_y, xs, ds in cloud_polygons:
    px = np.polyval(x_fit, xs)
    py = np.polyval(y_fit, base_y + ds)
    base = np.polyval(y_fit, base_y)
    curve = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(px, py, strict=True))
    pts = f"{px[0]:.1f},{base:.1f} {curve} {px[-1]:.1f},{base:.1f}"
    clouds_svg += (
        f'<polygon points="{pts}" fill="{color}" fill-opacity="0.55" stroke="none"/>'
        f'<polyline points="{curve}" fill="none" stroke="{color}" stroke-width="3" stroke-opacity="0.95"/>'
    )
clouds_svg += "</g>"

bg_marker = 'class="background"'
first_bg = base_svg.find(bg_marker)
second_bg = base_svg.find(bg_marker, first_bg + 1)
bg_end = base_svg.find("/>", second_bg) + 2
base_svg = base_svg[:bg_end] + clouds_svg + base_svg[bg_end:]

# Flat boxes with quartile edges and a thick median
boxes_svg = '<g class="raincloud-boxes">'
for cy, q1, q3, median in box_specs:
    bx, bx2 = np.polyval(x_fit, q1) + plot_tx, np.polyval(x_fit, q3) + plot_tx
    by, by2 = np.polyval(y_fit, cy + box_hw) + plot_ty, np.polyval(y_fit, cy - box_hw) + plot_ty
    mx = np.polyval(x_fit, median) + plot_tx
    boxes_svg += (
        f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bx2 - bx:.1f}" height="{by2 - by:.1f}" '
        f'fill="{BOX_FILL}" stroke="{INK}" stroke-width="4"/>'
        f'<line x1="{mx:.1f}" y1="{by:.1f}" x2="{mx:.1f}" y2="{by2:.1f}" '
        f'stroke="{INK}" stroke-width="9" stroke-linecap="butt"/>'
    )
boxes_svg += "</g>"

svg_out = base_svg.replace("</svg>", f"{boxes_svg}\n</svg>")

# Save outputs
cairosvg.svg2png(
    bytestring=svg_out.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=CANVAS_W, output_height=CANVAS_H
)

# The page opened alone shows the plot: the SVG scales to the window width
html = (
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>raincloud-basic</title>'
    f"<style>html,body{{margin:0;background:{PAGE_BG}}}svg{{display:block;width:100%;height:auto}}</style>"
    f"</head><body>{svg_out}</body></html>"
)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html)
