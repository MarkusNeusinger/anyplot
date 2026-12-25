""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1: every bar takes it

# Constants
GAP_SHARE = 0.1  # height of the visible gap, as a share of the lower part
SLASH_RISE = 10  # vertical rise of a break slash across its width, in pixels
LABEL_CLEARANCE = 14  # space between a value label's baseline and its bar top, in pixels


# Columns: set these to your table's column names
ATTRACTION = "Attraction"  # role: category
VISITORS = "Average daily visitors"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("visitors.csv")
df = pd.DataFrame(
    {
        ATTRACTION: [
            "Lighthouse",
            "Old Harbour",
            "Seal Tours",
            "Dune Trail",
            "Aquarium",
            "Old Town",
            "Salt Works",
            "Windmill",
        ],
        VISITORS: [140, 260, 0, 380, 2860, 190, 310, 95],
    }
)


# Plot: the gap sits in the widest jump between the sorted values
values = df[VISITORS].to_numpy(dtype=float)
ordered = np.sort(values[np.isfinite(values)])
jump = int(np.argmax(np.diff(ordered)))
low_max, high_min, high_max = ordered[jump], ordered[jump + 1], ordered[-1]

raw_step = low_max * 1.15 / 5
magnitude = 10 ** math.floor(math.log10(raw_step))
step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
low_limit = math.ceil(low_max * 1.15 / step) * step
high_limit = math.floor((high_min - step / 2) / step) * step
top = math.ceil((high_max + 0.4 * step) / step) * step
gap = GAP_SHARE * low_limit

# Each bar is a stack: the lower piece, a transparent gap, the upper piece
cut = values > low_limit
lower_piece = [
    {"value": float(min(v, low_limit)), "formatter": lambda _, v=v: f"{v:,.0f}"} if np.isfinite(v) else None
    for v, c in zip(values, cut, strict=True)
]
gap_piece = [{"value": gap if c else 0.0, "color": "transparent", "formatter": lambda _: ""} for c in cut]
upper_piece = [
    {"value": float(v - high_limit), "formatter": lambda _, v=v: f"{v:,.0f}"}
    if c
    else {"value": 0.0, "formatter": lambda _: ""}
    for v, c in zip(values, cut, strict=True)
]

lower_ticks = np.arange(0, low_limit + step / 2, step)
upper_ticks = np.arange(high_limit, top + step / 2, step)
y_labels = [{"value": float(t), "label": f"{t:,.0f}"} for t in lower_ticks] + [
    {"value": float(low_limit + gap + t - high_limit), "label": f"{t:,.0f}"} for t in upper_ticks
]

title = "October Visitor Counts · bar-broken-axis · python · pygal · anyplot.ai"
title_size = round(66 * min(1.0, 67 / len(title)))
skip_note = f"Axis skips {low_limit:,.0f} to {high_limit:,.0f} visitors"

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=RULE,
    major_guide_stroke_color=RULE,
    colors=(BRAND, PAGE_BG, BRAND),
    value_colors=(INK, INK, INK),
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=44,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="0.85",
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=style,
    title=title,
    x_title=ATTRACTION,
    y_title=VISITORS,
    show_legend=False,
    print_values=True,
    print_values_position="top",
    print_zeroes=True,
    range=(0, low_limit + gap + top - high_limit),
    y_labels=y_labels,
    show_minor_y_labels=True,
    show_x_guides=False,
    show_y_guides=True,
    margin_top=150,
    margin_left=40,
    margin_right=60,
    margin_bottom=40,
    spacing=40,
    truncate_label=-1,
)
chart.x_labels = df[ATTRACTION].astype(str).tolist()
# Unnamed series: a hover text carries the attraction and its full value, never a piece name
chart.add("", lower_piece)
chart.add("", gap_piece)
chart.add("", upper_piece)


# Break marks: two parallel slashes on the axis and on every cut bar, plus the skip note
def add_breaks(root):
    """Interrupt the value axis and each cut bar with the same pair of slashes."""
    plot = next(g for g in root.iter("g") if "plot" in g.get("class", "").split())
    for value_label in root.iter("text"):
        if "value" in value_label.get("class", "").split():
            value_label.set("y", str(float(value_label.get("y")) - LABEL_CLEARANCE))
    # The cut bar's full value is printed once, above its upper piece: drop the lower piece's printed copy
    series = {n: g for g in plot.iter("g") for n in range(3) if f"serie-{n}" in g.get("class", "").split()}
    cut_centres = {
        round(float(r.get("x")) + float(r.get("width")) / 2)
        for r in series[2].iter("rect")
        if float(r.get("height")) > 1
    }
    overlay = next(g for g in root.iter("g") if "text-overlay" in g.get("class", "").split())
    for g in overlay.iter("g"):
        if "serie-0" in g.get("class", "").split():
            for t in g.iter("text"):
                if round(float(t.get("x"))) in cut_centres:
                    t.text = ""
    # The gap answers no hover; the tick hover text repeats the tick's printed number
    for g in plot.iter("g"):
        if "serie-1" in g.get("class", "").split():
            for r in g.iter("rect"):
                r.set("class", "rect")
    for g in root.iter("g"):
        if "guides" in g.get("class", "").split():
            label, title = g.find("text"), g.find("title")
            if label is not None and title is not None:
                title.text = label.text
    gap_bars = [r for g in plot.iter("g") if "serie-1" in g.get("class", "").split() for r in g.iter("rect")]
    tall = [r for r in gap_bars if float(r.get("height")) > 1]
    y_axis = next(g for g in plot.iter("g") if "y" in g.get("class", "").split())
    guide_ys = [float(p.get("d").split()[1]) for p in y_axis.iter("path")]
    for label in y_axis.iter("text"):
        label.set("x", "-36")  # keep tick labels clear of the axis slashes
        label.set("class", "")  # one tone for all ticks, no brighter "major" ones
    for g in plot.iter("g"):
        if "x" in g.get("class", "").split():
            for edge in g.findall("path"):
                edge.set("visibility", "hidden")  # pygal's unbroken axis edge; drawn in two parts below
    layer = plot.makeelement("g", {"class": "breaks"})
    plot.append(layer)
    y_high = float(tall[0].get("y")) if tall else min(guide_ys)
    y_low = y_high + float(tall[0].get("height")) if tall else min(guide_ys)
    for y1, y2 in ((max(guide_ys), y_low), (y_high, min(guide_ys))):
        layer.append(
            layer.makeelement(
                "line", {"x1": "0", "x2": "0", "y1": str(y1), "y2": str(y2), "stroke": INK_SOFT, "stroke-width": "4"}
            )
        )
    if not tall:
        return root
    spans = [(-24.0, 48.0)] + [(float(r.get("x")) - 8, float(r.get("width")) + 16) for r in tall]
    for x, w in spans:
        for y in (y_low, y_high):
            slash = layer.makeelement(
                "line",
                {
                    "x1": str(x),
                    "y1": str(y + SLASH_RISE / 2),
                    "x2": str(x + w),
                    "y2": str(y - SLASH_RISE / 2),
                    "stroke": INK,
                    "stroke-width": "6",
                    "stroke-linecap": "round",
                },
            )
            layer.append(slash)
    note = root.makeelement(
        "text", {"x": "1600", "y": "178", "text-anchor": "middle", "fill": INK_MUTED, "font-size": "44"}
    )
    note.text = skip_note
    root.append(note)
    return root


chart.add_xml_filter(add_breaks)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
