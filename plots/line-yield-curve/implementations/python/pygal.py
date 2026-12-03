"""anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: pygal 3.1.3 | Python 3.13.16
Quality: pending | Updated: 2026-10-09
"""

import os
import re

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
INVERSION_COLOR = IMPRINT_PALETTE[3]

# Constants
SHORT_TENOR = 2  # years: the short end of the 2s10s spread that marks an inversion
LONG_TENOR = 10  # years: the long end of the 2s10s spread
LABELLED_TENORS = (1, 2, 5, 10, 20, 30)  # years: benchmark maturities that carry a tick label
ANCHOR_DOT_SIZE = 18  # px: radius of the dots that anchor the inversion box

# Columns: set these to your table's column names
MATURITY = "Maturity"  # role: maturity
MATURITY_YEARS = "Maturity (Years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct
DATE = "Curve date"  # role: date

# Data: replace this block with your own table, for example df = pd.read_csv("yield_curves.csv")
maturity_labels = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
maturity_years = [0.083, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
curves = {
    "Jan 2021 (Normal)": [0.04, 0.06, 0.07, 0.10, 0.13, 0.24, 0.44, 0.74, 1.09, 1.65, 1.87],
    "Dec 2018 (Flat)": [2.36, 2.40, 2.56, 2.63, 2.49, 2.46, 2.51, 2.59, 2.69, 2.87, 3.02],
    "Mar 2023 (Inverted)": [4.73, 4.90, 5.09, 4.95, 4.60, 4.27, 3.85, 3.76, 3.58, 3.89, 3.70],
}
df = pd.DataFrame(
    {
        MATURITY: maturity_labels * len(curves),
        MATURITY_YEARS: maturity_years * len(curves),
        YIELD: [y for values in curves.values() for y in values],
        DATE: [date for date in curves for _ in maturity_years],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=MATURITY_YEARS, columns=DATE, values=YIELD, sort=False)
tenors = table.index.tolist()
tenor_label = dict(zip(df[MATURITY_YEARS], df[MATURITY], strict=True))
major_tenors = [tenors[0]] + [t for t in tenors if t in LABELLED_TENORS]
y_top = df[YIELD].max() * 1.08

# The inversion to highlight: the curve with the widest positive short-over-long spread
short_t = min(tenors, key=lambda t: abs(t - SHORT_TENOR))
long_t = min(tenors, key=lambda t: abs(t - LONG_TENOR))
spread = table.loc[short_t] - table.loc[long_t]
inverted_date = spread.idxmax() if spread.notna().any() else None
inverted = inverted_date is not None and short_t < long_t and spread[inverted_date] > 0

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=56,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=32,
    tooltip_font_size=28,
    stroke_width=2.5,
    opacity=0.92,
    opacity_hover=1.0,
    title_font_family="sans-serif",
    label_font_family="sans-serif",
    major_label_font_family="sans-serif",
    legend_font_family="sans-serif",
    value_font_family="sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title="U.S. Treasury Yield Curves · line-yield-curve · python · pygal · anyplot.ai",
    x_title=MATURITY_YEARS,
    y_title=YIELD,
    style=custom_style,
    show_dots=True,
    dots_size=12,
    stroke_style={"width": 6},
    show_y_guides=True,
    show_x_guides=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=36,
    truncate_legend=-1,
    x_value_formatter=lambda x: tenor_label.get(x, f"{x:g}Y"),
    y_value_formatter=lambda y: f"{y:.2f}%",
    margin=80,
    margin_top=120,
    margin_bottom=140,
    xrange=(0, max(tenors) * 1.03),
    range=(0, y_top),
    x_labels=tenors,
    x_labels_major=major_tenors,
    show_minor_x_labels=False,
)

for date in table.columns:
    chart.add(str(date), list(table[date].dropna().items()))

# Inversion highlight: ochre anchor dots at the short and long tenor, joined by a line
if inverted:
    chart.add(
        f"{tenor_label[short_t]}–{tenor_label[long_t]} Inversion (−{spread[inverted_date] * 100:.0f} bps)",
        [(t, table.loc[t, inverted_date]) for t in (short_t, long_t)],
        dots_size=ANCHOR_DOT_SIZE,
        show_dots=True,
    )

svg_str = chart.render(is_unicode=True)

# Drop pygal's default chart frame
svg_str = svg_str.replace("</style>", "  rect.background { stroke: none !important; }\n  </style>")

# Shade the inversion region between the two anchor dots, read back from the rendered SVG
if inverted:
    (x_a, y_a), (x_b, y_b) = (
        (float(cx), float(cy))
        for cx, cy in re.findall(rf'<circle cx="([\d.]+)" cy="([\d.]+)" r="{ANCHOR_DOT_SIZE}"', svg_str)
    )
    inversion_zone = (
        f'<rect x="{x_a:.1f}" y="{y_a:.1f}" width="{x_b - x_a:.1f}" height="{y_b - y_a:.1f}" '
        f'fill="{INVERSION_COLOR}" fill-opacity="0.13" stroke="{INVERSION_COLOR}" stroke-opacity="0.45" '
        'stroke-width="3" stroke-dasharray="12,8" />'
    )
    svg_str = re.sub(
        r'(<rect x="0" y="0" width="\d+" height="\d+(?:\.\d+)?" class="background" />)(?!.*class="background")',
        r"\1\n" + inversion_zone,
        svg_str,
        flags=re.DOTALL,
    )

cairosvg.svg2png(
    bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800
)

with open(f"plot-{THEME}.html", "w") as f:
    f.write(
        f"""<!DOCTYPE html>
<html>
<head>
    <title>Yield Curve - pygal</title>
    <style>
        body {{ margin: 0; padding: 20px; background: {PAGE_BG}; color: {INK}; }}
        svg {{ max-width: 100%; height: auto; }}
    </style>
</head>
<body>
    {svg_str}
</body>
</html>"""
    )
