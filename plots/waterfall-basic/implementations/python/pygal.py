"""anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (Imprint palette — see default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (full list; the waterfall uses the semantic picks below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic exception (default-style-guide.md "Color Philosophy"): sentiment/polarity
# categories map to their expected colors rather than plain ordinal position.
BRAND_GREEN = IMPRINT_PALETTE[0]  # Imprint position 1 — gain / increase
SEMANTIC_RED = IMPRINT_PALETTE[4]  # Imprint position 5 — deferred loss/error anchor — decrease
NEUTRAL = INK  # theme-adaptive semantic anchor — totals / baseline

# Columns: set these to your table's column names
STEP = "Category"  # role: category
AMOUNT = "Amount ($K)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("bridge.csv").
# First row = opening balance, last row = closing balance (recomputed from the changes), rows between = changes.
df = pd.DataFrame(
    {
        STEP: [
            "Opening Balance",
            "Product Sales",
            "Services",
            "COGS",
            "Operating Exp",
            "Other Income",
            "Taxes",
            "Closing Balance",
        ],
        AMOUNT: [500, 150, 80, -180, -120, 25, -68, 387],
    }
)

# Plot: per-bar geometry derived from df
names = df[STEP].tolist()
n_bars = len(names)
changes = df[AMOUNT].iloc[1:-1].tolist()
running_totals = [df[AMOUNT].iloc[0]]
for val in changes:
    running_totals.append(running_totals[-1] + val)
running_totals.append(running_totals[-1])  # the closing balance equals the running total after the last change
# Bar kind per step: 0 = balance (opening / closing), 1 = increase, 2 = decrease
bar_kinds = [0] + [1 if val >= 0 else 2 for val in changes] + [0]
bar_bottoms = [0] + [min(running_totals[i - 1], running_totals[i]) for i in range(1, n_bars - 1)] + [0]
bar_tops = [running_totals[0]] + [max(running_totals[i - 1], running_totals[i]) for i in range(1, n_bars - 1)]
bar_tops.append(running_totals[-1])
# Two label lines per bar: the change (or nothing for a balance) over the running total / amount
line_upper = [" "] + [f"{'+' if val >= 0 else '-'}${abs(val)}K" for val in changes] + [" "]
line_lower = [f"${running_totals[0]}K"] + [f"= ${t}K" for t in running_totals[1:-1]] + [f"${running_totals[-1]}K"]
tooltips = [f"{names[0]}: ${running_totals[0]}K"]
for i in range(1, n_bars - 1):
    tooltips.append(f"{names[i]}: {line_upper[i]}, running total ${running_totals[i]}K")
tooltips.append(f"{names[-1]}: ${running_totals[-1]}K")

HALF_BAR = 0.34  # half the bar width, in category units
polygons = [[], [], []]  # one closed outline per bar, collected per kind (interrupted by None)
for i in range(n_bars):
    x0, x1 = i + 1 - HALF_BAR, i + 1 + HALF_BAR
    y0, y1 = bar_bottoms[i], bar_tops[i]
    polygons[bar_kinds[i]] += [(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0), None]

# Dashed connectors from the end of each bar to the start of the next one, at the running total
connectors = []
for i in range(n_bars - 1):
    connectors += [(i + 1 + HALF_BAR, running_totals[i]), (i + 2 - HALF_BAR, running_totals[i]), None]

# Invisible dots along each bar's center line carry the hover text, so only the bars answer a hover
hover_offsets = [-0.27, -0.18, -0.09, 0, 0.09, 0.18, 0.27]
hover_points = [
    {
        "value": (i + 1 + dx, (bar_bottoms[i] + bar_tops[i]) / 2),
        "formatter": lambda _, text=tooltips[i]: text,
        "node": {"r": 20, "opacity": 0},
    }
    for i in range(n_bars)
    for dx in hover_offsets
]

# Label anchors sit on each bar's top; the text is printed above them in the page's text color
label_points = [
    {
        "value": (i + 1, bar_tops[i]),
        "label": line_upper[i],
        "formatter": lambda _, text=line_lower[i]: text,
        "node": {"r": 0},
    }
    for i in range(n_bars)
]

# Theme-adaptive Style — series order fixes the colors: the three bar kinds, then the helper series
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(NEUTRAL, BRAND_GREEN, SEMANTIC_RED, INK_MUTED, INK, INK),
    value_colors=(INK, INK, INK, INK, INK, INK),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    value_label_font_size=40,  # the upper label line; the lower line uses value_font_size
    stroke_width=2.5,
    opacity="1",  # pygal defaults to 0.7, which blends fills toward the page color
    opacity_hover="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="waterfall-basic · python · pygal · anyplot.ai",
    x_title=STEP,
    y_title=AMOUNT,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=40,
    show_y_guides=True,
    show_x_guides=False,
    print_values=True,
    print_labels=True,
    allow_interruptions=True,
    x_labels=list(range(1, n_bars + 1)),
    x_value_formatter=lambda x: names[int(round(x)) - 1] if 1 <= round(x) <= n_bars else "",
    xrange=(0.4, n_bars + 0.6),
    range=(0, max(bar_tops) * 1.2),
    truncate_legend=-1,
    truncate_label=-1,
    x_label_rotation=25,
    margin=60,
    margin_bottom=120,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        # labels: centered on the bar and lifted above its top; axis labels moved off the axis lines
        "inline:.text-overlay text { text-anchor: middle; transform: translate(-40px, -108px); }",
        # the hover series (color-4) and the polygon / connector series print no text
        "inline:.text-overlay .color-0 text, .text-overlay .color-1 text, .text-overlay .color-2 text, "
        ".text-overlay .color-3 text, .text-overlay .color-4 text { display: none; }",
    ],
)
chart._fill = lambda values: values  # close the bar outlines instead of dropping them to the axis

chart.add("Balance", polygons[0], fill=True, show_dots=False, stroke_style={"width": 0})
chart.add("Increase", polygons[1], fill=True, show_dots=False, stroke_style={"width": 0})
chart.add("Decrease", polygons[2], fill=True, show_dots=False, stroke_style={"width": 0})
chart.add(None, connectors, show_dots=False, stroke_style={"width": 3, "dasharray": "14,10"})
chart.add(None, hover_points, stroke=False)
chart.add(None, label_points, stroke=False)

# Save outputs
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
