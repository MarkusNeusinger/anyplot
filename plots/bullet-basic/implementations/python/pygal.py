"""anyplot.ai
bullet-basic: Basic Bullet Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import importlib.util
import os
import sys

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
edges = df[RANGES].mul(scale, axis=0).round(1).to_numpy().tolist()
labels = [f"{m} ({a}{u})" for m, a, u in zip(df[METRIC], df[ACTUAL], df[UNIT], strict=True)]
first_row_edges = edges[0]
band_labels = [
    f"{name} ({lo:g}–{hi:g}%)"
    for name, lo, hi in zip(BAND_NAMES, [0.0, *first_row_edges[:-1]], first_row_edges, strict=True)
]

# Every bullet is a block of ROWS thin bars; the label sits on the middle one. The page-colored
# first and last row are the gutter, the bands fill the rest, the target marker spans most of them
# and the measure bar the middle ones. The labels carry a growing run of zero-width spaces so that
# every row has its own label text, and x_labels_major shows only the middle one.
ROWS = 13
MID = ROWS // 2
BAND_ROWS = range(1, ROWS - 1)
MARKER_ROWS = range(2, ROWS - 2)
BAR_ROWS = range(MID - 2, MID + 3)
MARKER_HALF = 0.3  # half the target marker's width, in % of the maximum
ZWSP = "\u200b"

row_labels = []
for label in labels:
    row_labels += [label + ZWSP * r for r in range(ROWS)]
major_labels = [label + ZWSP * MID for label in labels]

# One entry per bar segment, left to right: (width, color, hover text or None)
rows = []
for i in range(len(labels)):
    for r in range(ROWS):
        cuts = {0.0, *edges[i]}
        if r in MARKER_ROWS:
            cuts |= {target_pcts[i] - MARKER_HALF, target_pcts[i] + MARKER_HALF}
        if r in BAR_ROWS:
            cuts.add(actual_pcts[i])
        cuts = sorted(c for c in cuts if 0 <= c <= edges[i][-1])
        segments = []
        for lo, hi in zip(cuts[:-1], cuts[1:], strict=True):
            mid = (lo + hi) / 2
            if r in MARKER_ROWS and abs(mid - target_pcts[i]) < MARKER_HALF:
                hover = f"{TARGET} {df[TARGET][i]}{df[UNIT][i]}"
                segments.append((hi - lo, COLOR_TARGET, hover))
            elif r in BAR_ROWS and mid < actual_pcts[i]:
                hover = f"{ACTUAL} {df[ACTUAL][i]}{df[UNIT][i]}"
                segments.append((hi - lo, COLOR_MEASURE, hover))
            else:
                band = next(k for k, edge in enumerate(edges[i]) if mid < edge)
                segments.append((hi - lo, BAND_COLORS[band], None))
        rows.append(segments if r in BAND_ROWS else [])
n_series = max(len(segments) for segments in rows)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    colors=(*[BAND_COLORS[0]] * n_series, COLOR_MEASURE, COLOR_TARGET, *BAND_COLORS),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=48,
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
    show_y_guides=False,
    show_x_guides=True,
    show_minor_y_labels=False,
    tooltip_fancy_mode=False,
    margin=40,
    # pygal reserves label room for the zero-width spaces too, so take it back
    margin_left=40 - round(0.6 * 48 * (ROWS - 1)),
    spacing=0,
    truncate_label=-1,
    x_title="Performance (% of Maximum)",
    range=(0, 100),
    css=[
        "file://style.css",
        "file://graph.css",
        # no guide through the row labels, and a clear gap between the axis title and the legend
        "inline:.axis.y .guide.line { stroke: none !important; }",
        "inline:.legends .legend { transform: translate(0, 40px); }",
    ],
)
chart.x_labels = row_labels
chart.x_labels_major = major_labels

# Segment k of every row is series k; each segment carries its own color, the hover box
# appears for the measure bar and the target marker only, and the bands ignore the pointer
for k in range(n_series):
    points = []
    for i, segments in enumerate(rows):
        if k >= len(segments):
            points.append(None)
            continue
        width, color, hover = segments[k]
        style = f"fill: {color}; stroke: {color}; stroke-width: 4"
        point = {"value": width, "style": style + ("" if hover else "; pointer-events: none")}
        if hover:
            point |= {"label": labels[i // ROWS], "formatter": lambda _, text=hover: text}
        points.append(point)
    chart.add(None, points)

# Legend entries: the swatches of the measure bar, the target marker and the three bands
for name in (ACTUAL, TARGET, *band_labels):
    chart.add(name, [None] * len(rows))

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
