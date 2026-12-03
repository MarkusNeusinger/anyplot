"""anyplot.ai
bullet-basic: Basic Bullet Chart
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import importlib.util
import os
import re
import sys

import cairosvg
import pandas as pd


# Guard against self-import: this file is named pygal.py, so a plain
# `import pygal` picks up itself instead of the installed package.
pygal_spec = importlib.util.find_spec("pygal")
if pygal_spec and pygal_spec.origin != __file__:
    import pygal
    from pygal.style import Style
else:
    _cwd = os.getcwd()
    sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.abspath(_cwd)]
    try:
        import pygal
        from pygal.style import Style
    finally:
        sys.path.insert(0, _cwd)

THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome — Imprint palette
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Qualitative range bands: warm-neutral grays in a steady light-to-dark progression
BAND_COLORS = ["#E4E3DC", "#C0BFB8", "#8E8D87"] if THEME == "light" else ["#3A3A30", "#4C4C46", "#64645E"]
BAND_NAMES = ["Poor", "Satisfactory", "Good"]
COLOR_MEASURE = IMPRINT_PALETTE[0]  # one measure-bar color throughout
COLOR_TARGET = INK  # theme-adaptive neutral for the target marker

# Columns: set these to your table's column names
METRIC = "Metric"  # role: label
UNIT = "Unit"  # role: extra
ACTUAL = "Actual"  # role: actual
TARGET = "Target"  # role: target
RANGES = ["Poor up to", "Satisfactory up to", "Good up to"]  # role: range_

# Data: replace this block with your own table, for example df = pd.read_csv("kpis.csv")
df = pd.DataFrame(
    {
        METRIC: [
            "On-Time Delivery",
            "First Pass Yield",
            "OEE",
            "Inventory Turnover",
            "Supplier On-Time",
            "Capacity Utilization",
            "Quality Score",
        ],
        UNIT: ["%", "%", "%", "x", "%", "%", "/100"],
        ACTUAL: [91, 88, 72, 8, 87, 82, 94],
        TARGET: [95, 90, 85, 10, 90, 80, 92],
        RANGES[0]: [50, 50, 50, 6, 50, 50, 50],
        RANGES[1]: [75, 75, 75, 9, 75, 75, 75],
        RANGES[2]: [100, 100, 100, 12, 100, 100, 100],
    }
)

# Plot: every metric is put on one 0-100 scale of its own maximum (the last band edge)
scale = 100 / df[RANGES[-1]]
actual_pcts = (df[ACTUAL] * scale).round(1).tolist()
target_pcts = (df[TARGET] * scale).round(1).tolist()
edges = df[RANGES].mul(scale, axis=0).round(1)
band_widths = edges.diff(axis=1).fillna(edges).round(1)
labels = [f"{m} ({a}{u})" for m, a, u in zip(df[METRIC], df[ACTUAL], df[UNIT], strict=True)]
first_row_edges = edges.iloc[0].tolist()
band_labels = [
    f"{name} ({lo:g}–{hi:g}%)"
    for name, lo, hi in zip(BAND_NAMES, [0.0, *first_row_edges[:-1]], first_row_edges, strict=True)
]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    colors=(COLOR_MEASURE, COLOR_TARGET, *BAND_COLORS),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    title="bullet-basic · python · pygal · anyplot.ai",
    style=custom_style,
    show_legend=True,
    legend_at_bottom=True,
    truncate_legend=-1,
    legend_box_size=26,
    print_values=False,
    print_zeroes=False,
    show_y_guides=False,
    show_x_guides=True,
    margin=40,
    spacing=0,
    rounded_bars=2,
    truncate_label=-1,
    x_title="Performance (% of Maximum)",
    range=(0, 100),
)
chart.x_labels = labels

# Legend-only placeholders for the injected measure bar and target marker (serie-0/1)
chart.add(ACTUAL, [None] * len(df))
chart.add(TARGET, [None] * len(df))

# Background bands: one stacked segment per qualitative range (serie-2/3/4)
for name, widths in zip(band_labels, band_widths.to_numpy().T.tolist(), strict=True):
    chart.add(name, [{"value": w, "label": lbl} for w, lbl in zip(widths, labels, strict=True)])

# Inject the measure bars and target markers in the SVG's own coordinates
svg = chart.render().decode("utf-8")

# Leave a clear gap between the x-axis title and the bottom legend
svg = re.sub(
    r'<g transform="translate\(([\d.]+), ([\d.]+)\)"( class="legends")',
    lambda m: f'<g transform="translate({m[1]}, {float(m[2]) + 40})"{m[3]}',
    svg,
)

# The first band's rects are the coordinate reference (serie-2, up to serie-3)
band_svg = svg[svg.index('class="series serie-2') : svg.index('class="series serie-3')]
band_bars = [
    tuple(float(v) for v in m.groups())
    for m in re.finditer(
        r'<rect x="([\d.]+)" y="([\d.]+)" rx="[\d.]+" ry="[\d.]+" width="([\d.]+)" height="([\d.]+)"', band_svg
    )
]

marks = []
for i, (bx, by, bw, bh) in enumerate(band_bars):
    px_per_pct = bw / band_widths.iloc[i, 0]
    cy = by + bh / 2

    # Measure bar at 42% of band height (classic bullet chart layering)
    bar_h = bh * 0.42
    marks.append(
        f'<rect x="{bx:.1f}" y="{cy - bar_h / 2:.1f}" width="{actual_pcts[i] * px_per_pct:.1f}" '
        f'height="{bar_h:.1f}" rx="2" fill="{COLOR_MEASURE}" />'
    )

    # Target marker: thin vertical rectangle at the target percentage
    tx = bx + target_pcts[i] * px_per_pct
    marker_h = bh * 0.75
    marks.append(
        f'<rect x="{tx - 6:.1f}" y="{cy - marker_h / 2:.1f}" width="12" height="{marker_h:.1f}" fill="{COLOR_TARGET}" />'
    )

# Append the marks to the plot group, after the last band so they draw on top
plot_end = svg.rfind("<g", 0, svg.index('class="plot text-overlay"'))
svg_modified = (svg[: plot_end - len("</g>")] + "".join(marks) + svg[plot_end - len("</g>") :]).encode("utf-8")

# Save PNG at canonical 3200x1800 and interactive HTML
cairosvg.svg2png(bytestring=svg_modified, write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_modified)
