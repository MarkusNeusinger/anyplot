"""anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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

# Stacked bar: a transparent offset lifts each bar to its start, then one series per bar kind
offset_points = [{"value": bar_bottoms[i], "color": "transparent", "formatter": lambda _: ""} for i in range(n_bars)]
kind_points = [[{"value": 0, "formatter": lambda _: ""} for _ in range(n_bars)] for _ in range(3)]
for i in range(n_bars):
    kind_points[bar_kinds[i]][i] = {
        "value": bar_tops[i] - bar_bottoms[i],
        "formatter": lambda _, text=tooltips[i]: text,
    }
# A transparent cap above each bar carries the two printed label lines, centered in it
LABEL_SPACE = max(bar_tops) * 0.14
cap_points = [
    {"value": LABEL_SPACE, "color": "transparent", "label": line_upper[i], "formatter": lambda _, t=line_lower[i]: t}
    for i in range(n_bars)
]

# Theme-adaptive Style — series order fixes the colors: the transparent offset, then the three bar kinds
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(PAGE_BG, NEUTRAL, BRAND_GREEN, SEMANTIC_RED, PAGE_BG),
    value_colors=(INK, INK, INK, INK, INK),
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

chart = pygal.StackedBar(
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
    print_values_position="center",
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
        # the printed labels are centered on their bar; the transparent offset answers no hover
        "inline:.text-overlay text { text-anchor: middle; }",
        "inline:.series.serie-0 .rect, .series.serie-4 .rect { pointer-events: none; }",
        # only the cap series prints text; the bars answer the hover
        "inline:.text-overlay .serie-0 text, .text-overlay .serie-1 text, .text-overlay .serie-2 text, "
        ".text-overlay .serie-3 text { display: none; }",
    ],
)
chart.x_labels = names
chart._series_margin = 0.2  # narrower bars leave room between them for the connectors

chart.add(None, offset_points)
chart.add("Balance", kind_points[0])
chart.add("Increase", kind_points[1])
chart.add("Decrease", kind_points[2])
chart.add(None, cap_points)


def draw_connectors(root):
    """Dashed connector from the end of each bar to the start of the next, at the running total."""
    plot = next(g for g in root.iter("g") if g.get("class") == "plot")
    bars = [
        [b.find(".//rect") for b in s.iter("g") if b.get("class") == "bar"]
        for s in plot
        if "serie-" in s.get("class", "")
    ]
    # one visible rect per category: the series-1..3 rect with height; the opening balance fixes the value scale
    rects = [next(r for r in col if float(r.get("height")) > 0) for col in zip(*bars[1:4], strict=True)]
    bottom = float(rects[0].get("y")) + float(rects[0].get("height"))
    per_unit = float(rects[0].get("height")) / running_totals[0]
    for i in range(n_bars - 1):
        x1 = float(rects[i].get("x")) + float(rects[i].get("width"))
        x2 = float(rects[i + 1].get("x"))
        line = plot.makeelement("line", {})
        level = bottom - running_totals[i] * per_unit
        line.attrib.update({"x1": str(x1), "x2": str(x2), "y1": str(level), "y2": str(level)})
        line.set("style", f"stroke:{INK_MUTED};stroke-width:3;stroke-dasharray:14,10;pointer-events:none")
        plot.append(line)
    return root


chart.add_xml_filter(draw_connectors)

# Save outputs
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
