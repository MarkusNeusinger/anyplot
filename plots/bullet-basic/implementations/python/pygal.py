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
MARKER_HALF = 0.5  # half-width of the target marker, in % of the scale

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

# Each bullet is a stack of thin bar rows: band | marker | bar x3 | marker | band.
# The outer rows hold the bands alone, the inner rows split the bands where the
# measure bar ends and the target marker sits, so every mark is a pygal bar segment.
ROW_KINDS = ["band", "marker", "bar", "bar", "bar", "marker", "band"]
CENTER = len(ROW_KINDS) // 2


def row_pieces(kind, i):
    """Colored (width, color, label) pieces of one row of bullet i, left to right."""
    actual, target = actual_pcts[i], target_pcts[i]
    lo, hi = target - MARKER_HALF, target + MARKER_HALF
    cuts = {0.0, *edges.iloc[i].tolist(), min(max(lo, 0.0), 100.0), min(hi, 100.0)}
    if kind == "bar":
        cuts.add(actual)
    cuts = sorted(cuts)
    pieces = []
    for a, b in zip(cuts[:-1], cuts[1:], strict=True):
        mid = (a + b) / 2
        if kind != "band" and lo <= mid <= hi:
            pieces.append((b - a, COLOR_TARGET, f"Target {target:g}%"))
        elif kind == "bar" and mid < actual:
            pieces.append((b - a, COLOR_MEASURE, f"Actual {actual:g}%"))
        else:
            band = sum(mid > e for e in edges.iloc[i].tolist()[:-1])
            pieces.append((b - a, BAND_COLORS[band], band_labels[band]))
    return pieces


# One chart row per bar row, with an empty gutter row between the bullets
x_labels, rows = [], []
for i, name in enumerate(labels):
    if i:
        x_labels.append("")
        rows.append(None)
    for r, kind in enumerate(ROW_KINDS):
        x_labels.append(name if r == CENTER else "")
        rows.append((kind, i))
slots = max(len(row_pieces(kind, i)) for kind, i in (row for row in rows if row))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    colors=(*BAND_COLORS, *[PAGE_BG] * slots),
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
    show_y_guides=True,
    show_x_guides=False,
    margin=40,
    spacing=24,
    truncate_label=-1,
    x_title="Performance (% of Maximum) · tick = target",
    range=(0, 100),
)
chart.x_labels = x_labels

# Bands behind every bullet: the outer rows, one named series per qualitative range
for b, name in enumerate(band_labels):
    chart.add(
        name,
        [{"value": band_widths.iloc[row[1], b], "label": name} if row and row[0] == "band" else None for row in rows],
    )

# Inner rows: slot k holds the k-th piece (band, measure bar or target marker); no legend entry
for k in range(slots):
    values = []
    for row in rows:
        pieces = row_pieces(*row) if row and row[0] != "band" else []
        if k < len(pieces):
            width, color, label = pieces[k]
            values.append({"value": width, "color": color, "label": label})
        else:
            values.append(None)
    chart.add(None, values)

# Save PNG at canonical 3200x1800 and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
