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

# Plot: every metric is put on one 0-100 scale of its own maximum (the last band edge).
# pygal has no bullet type, so each metric is a block of stacked-bar rows: the bands fill the
# middle rows, the measure bar only the narrower middle rows, the target marker a taller run of rows.
ROWS = 13  # rows per metric: one gutter row, 11 band rows, one gutter row
MEASURE_ROWS = range(4, 9)  # narrower than the bands
MARKER_ROWS = range(2, 11)  # taller than the measure bar
MARKER_WIDTH = 0.6  # in percent of the scale
LABEL_ROW = ROWS // 2  # the row that carries the metric label

scale = 100 / df[RANGES[-1]]
actual_pcts = (df[ACTUAL] * scale).round(1)
target_pcts = (df[TARGET] * scale).round(1)
edges = df[RANGES].mul(scale, axis=0).round(1)
labels = [f"{m} ({a}{u})" for m, a, u in zip(df[METRIC], df[ACTUAL], df[UNIT], strict=True)]
first_row_edges = edges.iloc[0].tolist()
band_labels = [
    f"{name} ({lo:g}–{hi:g}%)"
    for name, lo, hi in zip(BAND_NAMES, [0.0, *first_row_edges[:-1]], first_row_edges, strict=True)
]

# Series slots, left to right: measure, bands before the marker, marker, measure, bands after the marker
SLOT_TITLES = [ACTUAL, *band_labels, TARGET, ACTUAL, *band_labels]
SLOT_COLORS = [COLOR_MEASURE, *BAND_COLORS, COLOR_TARGET, COLOR_MEASURE, *BAND_COLORS]
slots = [[] for _ in SLOT_TITLES]
x_labels = []
for i in range(len(df)):
    lows = [0.0, *edges.iloc[i].tolist()[:-1]]
    highs = edges.iloc[i].tolist()
    tip = {
        "label": f"{TARGET} {df[TARGET][i]}{df[UNIT][i]}",
        "formatter": lambda _, s=f"{ACTUAL} {df[ACTUAL][i]}{df[UNIT][i]}": s,
    }
    for r in range(ROWS):
        x_labels.append(labels[i] + "\u200b" * r)  # unique names; only the middle one is shown
        if r in (0, ROWS - 1):
            values = [0.0] * len(SLOT_TITLES)
        else:
            a = actual_pcts[i] if r in MEASURE_ROWS else 0.0
            t = target_pcts[i] if r in MARKER_ROWS else 0.0
            w = MARKER_WIDTH if r in MARKER_ROWS else 0.0
            m0, m1 = max(t - w / 2, 0.0), t + w / 2
            measure_before = min(a, m0)
            measure_after = max(a - m1, 0.0)
            before = [max(min(hi, m0) - max(lo, measure_before), 0.0) for lo, hi in zip(lows, highs, strict=True)]
            after = [max(hi - max(lo, m1 + measure_after), 0.0) for lo, hi in zip(lows, highs, strict=True)]
            values = [measure_before, *before, w, measure_after, *after]
        for k, v in enumerate(values):
            hover = (r in MEASURE_ROWS or r in MARKER_ROWS) and SLOT_TITLES[k] in (ACTUAL, TARGET)
            slots[k].append({"value": round(v, 3), **tip} if hover else round(v, 3))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    colors=tuple(SLOT_COLORS),
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=48,
    stroke_width=4,  # closes the hairline between neighboring rows
)

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    title="bullet-basic · python · pygal · anyplot.ai",
    style=custom_style,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    truncate_legend=-1,
    legend_box_size=26,
    print_values=False,
    show_y_guides=False,
    show_x_guides=True,
    margin=40,
    spacing=20,
    truncate_label=-1,
    x_title="Performance (% of Maximum)",
    range=(0, 100),
    show_minor_y_labels=False,
    x_labels_major=[labels[i] + "\u200b" * LABEL_ROW for i in range(len(df))],
    css=[
        "file://style.css",
        "file://graph.css",
        # the second row of legend entries repeats the band names; keep the first five
        "inline:.legends .legend:nth-child(n+6) { display: none; }",
        # only the measure bar and the target marker open a hover box; the bands stay inert
        "inline:.serie-1, .serie-2, .serie-3, .serie-6, .serie-7, .serie-8 { pointer-events: none; }",
    ],
)
chart.x_labels = x_labels
for title, values in zip(SLOT_TITLES, slots, strict=True):
    chart.add(title, values)

# Save PNG at canonical 3200x1800 and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
