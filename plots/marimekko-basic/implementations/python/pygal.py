""" anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_TEXT = "#1A1A17"
LIGHT_TEXT = "#FFFFFF"

# Imprint palette, all eight positions in canonical order
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Bars sit on a 0-100 scale in both directions; the gap between bars is not part of any width
GAP = 1.0
INSET = 0.25
LABEL_SIZE = 44
SEGMENT_SIZE = 40
DARK_FILL_LUMINANCE = 0.18  # fills below this take white text

REGION = "Region"  # role: x_category
PRODUCT = "Product line"  # role: y_category
REVENUE = "Revenue (USD M)"  # role: value

# Data
regions = ["North America", "Europe", "Asia Pacific", "Latin America", "MEA"]
revenue = {
    "Enterprise": [180, 140, 200, 60, 40],
    "Consumer": [120, 130, 180, 70, 45],
    "SMB": [90, 70, 90, 35, 25],
    "Government": [60, 40, 50, 15, 10],
}
df = pd.DataFrame(
    [(region, product, v) for product, vals in revenue.items() for region, v in zip(regions, vals, strict=True)],
    columns=[REGION, PRODUCT, REVENUE],
)

# Plot
table = df.pivot_table(index=REGION, columns=PRODUCT, values=REVENUE, sort=False, aggfunc="sum")
totals = table.sum(axis=1)
usable = 100 - GAP * (len(table) - 1)
widths = totals / totals.sum() * usable
lefts = widths.cumsum() - widths + GAP * pd.Series(range(len(table)), index=table.index)
shares = totals / totals.sum() * 100
centers = lefts + widths / 2

# One closed rectangle per segment; a dot at its center carries the hover text
series = {product: [] for product in table.columns}
segments = []
for region in table.index:
    x0, x1 = lefts[region], lefts[region] + widths[region]
    y_base = 0.0
    for product in table.columns:
        value = table.loc[region, product]
        height = value / totals[region] * 100
        ya, yb = y_base + INSET, y_base + height - INSET
        center = ((x0 + x1) / 2, (ya + yb) / 2)
        tip = f"{region} · {product}: ${value:,.0f}M ({height:.0f}% of the region)"
        corners = [(x0, ya), (x1, ya), (x1, yb), (x0, yb), (x0, ya)]
        series[product] += [{"value": c, "formatter": lambda _, t=tip: t, "node": {"r": 0}} for c in corners]
        series[product] += [{"value": center, "formatter": lambda _, t=tip: t, "node": {"r": 30, "opacity": 0}}, None]
        segments.append((region, product, x0, x1, y_base, y_base + height))
        y_base += height

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT,
    opacity="1",
    stroke_width=0,
    title_font_size=66,
    label_font_size=LABEL_SIZE,
    major_label_font_size=LABEL_SIZE,
    legend_font_size=LABEL_SIZE,
    value_font_size=36,
    tooltip_font_size=36,
    font_family="sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    fill=True,
    allow_interruptions=True,
    show_dots=True,
    style=custom_style,
    title="marimekko-basic · python · pygal · anyplot.ai",
    x_title=f"{REGION} (bar width = share of total revenue)",
    y_title="Share within region (%)",
    xrange=(0, 100),
    range=(0, 100),
    x_labels=[{"label": region, "value": lefts[region] + widths[region] / 2} for region in table.index],
    y_labels=[{"label": f"{tick}%", "value": tick} for tick in (0, 25, 50, 75, 100)],
    x_value_formatter=lambda v: min(centers.index, key=lambda r: abs(centers[r] - v)),
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=36,
    margin=40,
    margin_top=90,
    margin_bottom=90,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
    ],
)
chart._fill = lambda values: values
for product in table.columns:
    chart.add(str(product), series[product])

svg = chart.render().decode()

# Data to pixel mapping, fitted on the dots pygal placed (their desc tags hold the plot coordinates)
plot_dx, plot_dy = re.search(r'<g transform="translate\((\d+), (\d+)\)" class="plot">', svg).groups()
points = [p["value"] if isinstance(p, dict) else p for product in table.columns for p in series[product] if p]
px = np.array([float(v) for v in re.findall(r'<desc class="x[^"]*">([-\d.]+)</desc>', svg)])
py = np.array([float(v) for v in re.findall(r'<desc class="y[^"]*">([-\d.]+)</desc>', svg)])
x_fit = np.polyfit([p[0] for p in points], px, 1)
y_fit = np.polyfit([p[1] for p in points], py, 1)


def text_color(fill):
    """Dark text on light fills, white on dark ones (relative luminance of the fill)."""
    r, g, b = (int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return LIGHT_TEXT if 0.2126 * r**2.2 + 0.7152 * g**2.2 + 0.0722 * b**2.2 < DARK_FILL_LUMINANCE else DARK_TEXT


# Texts pygal cannot place: region shares above the bars and percentages inside the segments
texts = []
for region in table.index:
    cx = np.polyval(x_fit, lefts[region] + widths[region] / 2)
    texts.append(
        f'<text x="{cx:.1f}" y="{np.polyval(y_fit, 100) - 24:.1f}" text-anchor="middle" font-size="{LABEL_SIZE}" '
        f'font-weight="bold" fill="{INK}">{shares[region]:.0f}%</text>'
    )
for _region, product, x0, x1, y_a, y_b in segments:
    width_px, height_px = (x1 - x0) * x_fit[0], (y_a - y_b) * y_fit[0]
    if height_px < 1.4 * SEGMENT_SIZE or width_px < 2.2 * SEGMENT_SIZE:
        continue
    fill = IMPRINT[list(table.columns).index(product)]
    texts.append(
        f'<text x="{np.polyval(x_fit, (x0 + x1) / 2):.1f}" '
        f'y="{np.polyval(y_fit, (y_a + y_b) / 2) + SEGMENT_SIZE * 0.35:.1f}" '
        f'text-anchor="middle" font-size="{SEGMENT_SIZE}" font-weight="bold" fill="{text_color(fill)}">'
        f"{(y_b - y_a):.0f}%</text>"
    )
extra = f'<g transform="translate({plot_dx}, {plot_dy})" pointer-events="none">{"".join(texts)}</g>'
svg = svg.replace('<g class="titles"', extra + '<g class="titles"', 1)

# Save
cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png")

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>marimekko-basic · python · pygal · anyplot.ai</title>
    <style>
        body {{ margin: 0; padding: 20px; background: {PAGE_BG}; }}
        .container {{ width: 100%; margin: 0 auto; }}
    </style>
</head>
<body>
    <div class="container">
        {svg}
    </div>
</body>
</html>"""

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)
