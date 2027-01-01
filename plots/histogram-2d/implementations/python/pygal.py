""" anyplot.ai
histogram-2d: 2D Histogram Heatmap
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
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

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells that fill the plot, per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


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


# Constants
N_BINS = 20  # bins per axis: fine enough for the tilt, coarse enough for a smooth gradient
N_SEG = 64  # segments of the colorbar
CANVAS_W, CANVAS_H = 3200, 1800
MAIN_W, MAIN_H = 2100, 1250
MARG_T = 330  # height of the top marginal
MARG_R = 330  # width of the right marginal
BAR_W, BAR_H = 360, 1000

# Columns: set these to your table's column names
STOCK = "Stock market daily return (%)"  # role: x
BOND = "Bond market daily return (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("returns.csv")
rng = np.random.default_rng(42)
sd_stock, sd_bond, rho = 1.2, 0.4, 0.5  # stocks and bonds move together moderately
cov = [[sd_stock**2, rho * sd_stock * sd_bond], [rho * sd_stock * sd_bond, sd_bond**2]]
draws = rng.multivariate_normal([0.08, 0.02], cov, 2000)
df = pd.DataFrame({STOCK: np.clip(draws[:, 0], -5, 5), BOND: np.clip(draws[:, 1], -2, 2)})

# Plot: reads only df and the constants above
valid = df[[STOCK, BOND]].dropna()
counts, x_edges, y_edges = np.histogram2d(valid[STOCK], valid[BOND], bins=N_BINS)
counts = counts.T  # rows = bond bins (bottom to top), columns = stock bins
x_marginal = counts.sum(axis=0)
y_marginal = counts.sum(axis=1)
top_count = counts.max()

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    opacity=1,
    opacity_hover=1,
    font_family="sans-serif",
    label_font_size=40,
    major_label_font_size=40,
    value_font_size=30,
    title_font_size=44,
    stroke_width=2,
)
# pygal's own stylesheets plus one rule: axis labels stay silent on hover, only the data answers
CSS = ["file://style.css", "file://graph.css", "inline:.axis { pointer-events: none; }"]


# Round tick values (with 0 where the range spans it), placed at their true positions
def round_ticks(lo, hi):
    """Multiples of a 1, 2 or 5 step that give about five ticks inside [lo, hi]."""
    raw = (hi - lo) / 5
    base = 10 ** math.floor(math.log10(raw))
    step = next(m * base for m in (1, 2, 5, 10) if m * base >= raw)
    return [round(k * step, 10) for k in range(math.ceil(lo / step), math.floor(hi / step) + 1)]


def tick_text(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if v else "0"


x_ticks = round_ticks(x_edges[0], x_edges[-1])
y_ticks = round_ticks(y_edges[0], y_edges[-1])
c_ticks = round_ticks(0, top_count)

# Heatmap: one stacked-bar row per bond bin, one unit-wide segment per stock bin
heatmap = pygal.HorizontalStackedBar(
    width=MAIN_W,
    height=MAIN_H,
    style=style,
    css=CSS,
    show_legend=False,
    x_labels=[""] * N_BINS,  # the bond ticks are set below at their true positions
    x_title=STOCK,
    y_title=BOND,
    range=(0, N_BINS),
    y_labels=[
        {"value": (v - x_edges[0]) / (x_edges[-1] - x_edges[0]) * N_BINS, "label": tick_text(v)} for v in x_ticks
    ],
    show_y_guides=False,
    show_x_guides=False,
    margin_left=250,
    margin_right=10,
    margin_top=10,
    margin_bottom=20,
    print_values=False,
    tooltip_border_radius=0,
)
heatmap._series_margin = 0  # no gaps between bars, so the bins tile the plot
heatmap._serie_margin = 0
for j in range(N_BINS):
    cells = []
    for i in range(N_BINS):
        if counts[i, j] == 0:  # empty bins stay plain page: no fill, no outline
            cell = f"fill:{PAGE_BG};fill-opacity:0;stroke:none"
        else:  # the outline takes the bin's own color, so neighbors meet without a seam
            color = ramp_color(SEQ_FIELDS, counts[i, j] / top_count)
            cell = f"fill:{color};stroke:{color};stroke-width:1"
        cells.append(
            {
                "value": 1,
                "style": cell,
                "label": f"Days: {int(counts[i, j])}, stocks {x_edges[j]:.2f} to {x_edges[j + 1]:.2f} %, "
                f"bonds {y_edges[i]:.2f} to {y_edges[i + 1]:.2f} %",
            }
        )
    heatmap.add(None, cells, formatter=lambda _: "")  # the hover box shows the label only


def svg_of(chart):
    """Chart SVG without the XML prolog, sized explicitly so it nests in the composite."""
    svg = re.sub(r"^<\?xml[^>]*\?>", "", chart.render(is_unicode=True))
    return svg.replace("<svg ", f'<svg width="{chart.config.width}" height="{chart.config.height}" ', 1)


# The heatmap's plot box, so the marginals and the bond ticks line up with its bins
heat_svg = svg_of(heatmap)
plot_x, plot_y = map(float, re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', heat_svg).groups())
plot_w, plot_h = map(
    float, re.findall(r'<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)" class="background"', heat_svg)[1]
)

# Top marginal: stock-return histogram over the same bins
top_marginal = pygal.Bar(
    width=MAIN_W,
    height=MARG_T,
    style=style,
    css=CSS,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_y_guides=False,
    margin_left=plot_x,
    margin_right=MAIN_W - plot_x - plot_w,
    margin_top=10,
    margin_bottom=10,
    spacing=0,
)
top_marginal.add("Days", [int(v) for v in x_marginal])

# Right marginal: bond-return histogram over the same bins
right_marginal = pygal.HorizontalBar(
    width=MARG_R,
    height=MAIN_H,
    style=style,
    css=CSS,
    show_legend=False,
    show_y_labels=False,
    show_x_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    margin_left=10,
    margin_right=10,
    margin_top=plot_y,
    margin_bottom=MAIN_H - plot_y - plot_h,
)
right_marginal.add("Days", [int(v) for v in y_marginal])

# Colorbar: a single stacked column of thin ramp segments
colorbar = pygal.StackedBar(
    width=BAR_W,
    height=BAR_H,
    style=style,
    css=CSS,
    show_legend=False,
    show_x_labels=False,
    range=(0, N_SEG),
    y_labels=[{"value": v / top_count * N_SEG, "label": tick_text(v)} for v in c_ticks],
    show_y_guides=False,
    margin_left=10,
    margin_right=150,
    margin_top=10,
    margin_bottom=10,
)
for k in range(N_SEG):
    colorbar.add(
        None,
        [
            {
                "value": 1,
                "style": f"fill:{ramp_color(SEQ_FIELDS, (k + 1) / N_SEG)};stroke:none",
                "label": f"about {round((k + 1) / N_SEG * top_count)} days",
            }
        ],
        formatter=lambda _: "",
    )


# Composite: pygal charts placed on one 3200 x 1800 canvas
heat_x, heat_y = 150, CANVAS_H - MAIN_H - 40
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" height="{CANVAS_H}" viewBox="0 0 {CANVAS_W} {CANVAS_H}">',
    f'<rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{PAGE_BG}"/>',
    f'<text x="{CANVAS_W / 2}" y="95" text-anchor="middle" fill="{INK}" '
    f'style="font-size:64px;font-weight:600;font-family:sans-serif">'
    f"histogram-2d · python · pygal · anyplot.ai</text>",
    f'<g transform="translate({heat_x},{heat_y - MARG_T})">{svg_of(top_marginal)}</g>',
    f'<g transform="translate({heat_x},{heat_y})">{heat_svg}</g>',
    f'<g transform="translate({heat_x + MAIN_W},{heat_y})">{svg_of(right_marginal)}</g>',
    f'<g transform="translate({heat_x + MAIN_W + MARG_R + 30},{heat_y + 120})">{svg_of(colorbar)}</g>',
    f'<text x="{heat_x + MAIN_W + MARG_R + 120}" y="{heat_y + 90}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:40px;font-weight:600;font-family:sans-serif">Days</text>',
    *(
        f'<text x="{heat_x + plot_x - 15}" y="{heat_y + plot_y + plot_h - (v - y_edges[0]) / (y_edges[-1] - y_edges[0]) * plot_h + 14}" '
        f'text-anchor="end" fill="{INK_SOFT}" style="font-size:40px;font-family:sans-serif">{tick_text(v)}</text>'
        for v in y_ticks
    ),
    "</svg>",
]
svg_content = "\n".join(parts)

# Save
with open(f"plot-{THEME}.svg", "w", encoding="utf-8") as f:
    f.write(svg_content)
cairosvg.svg2png(bytestring=svg_content.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>histogram-2d - pygal</title>'
        f"<style>body{{margin:0;background:{PAGE_BG}}}svg{{max-width:100%;height:auto}}</style></head>"
        f"<body>{svg_content}</body></html>"
    )
