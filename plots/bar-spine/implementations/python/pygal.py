""" anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

PASSENGER_CLASS = "Passenger class"  # role: x_category
OUTCOME = "Outcome"  # role: fill_category
PASSENGERS = "Passengers"  # role: count
Y_TITLE = "Share of passengers (%)"

# Data: Titanic passenger survival by passenger class (replace with your own table, e.g. pd.read_csv("counts.csv"))
df = pd.DataFrame(
    {
        PASSENGER_CLASS: ["1st Class"] * 2 + ["2nd Class"] * 2 + ["3rd Class"] * 2,
        OUTCOME: ["Survived", "Not Survived"] * 3,
        PASSENGERS: [200, 123, 119, 158, 181, 528],
    }
)

# Plot
table = df.pivot_table(index=PASSENGER_CLASS, columns=OUTCOME, values=PASSENGERS, aggfunc="sum", sort=False)
classes = table.index.tolist()
outcomes = table.columns.tolist()

# Bar widths proportional to the marginal (class) frequencies, adjacent without gaps
totals = table.sum(axis=1)
widths = (totals / totals.sum()).tolist()
edges = [0.0]
for w in widths:
    edges.append(edges[-1] + w)
x_ranges = list(zip(edges[:-1], edges[1:], strict=True))

# Conditional proportions within each bar (spine plot segments)
props = table.div(totals, axis=0)

TITLE = "Titanic Survival by Passenger Class · bar-spine · python · pygal · anyplot.ai"
# Title fontsize scales with title length off the 67-char mandated baseline
title_font_size = round(66 * min(1.0, 67 / len(TITLE)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity=1,
    stroke_opacity=1,
    stroke_width=1.5,
    # Serif title distinguishes the headline from the monospace data labels
    title_font_family='Georgia, "Times New Roman", serif',
    title_font_size=title_font_size,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=44,
    # Every label sits on a colored fill, so dark ink holds in both themes.
    value_colors=("#1A1A17",) * (2 * len(outcomes)),
)

chart = pygal.Histogram(
    style=custom_style,
    width=3200,
    height=1800,
    title=TITLE,
    y_title=Y_TITLE,
    show_legend=True,
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(outcomes),
    print_values=True,
    print_values_position="center",
    truncate_label=-1,
    range=(0, 1),
    # Default stylesheets plus one rule so axis labels stay silent on hover and only the data answers
    css=["file://style.css", "file://graph.css", "inline:.axis { pointer-events: none; }"],
)

# Spine plot from overlapping full-width Histogram bars: the first outcome is a
# full-height bar (value=1.0); each later one is drawn over it from 0 up to the
# share of the outcomes not yet drawn, so each colour stays visible as its own
# segment. opacity=1 keeps the overlay solid.
remaining = props.iloc[:, ::-1].cumsum(axis=1).iloc[:, ::-1]
for outcome in outcomes:
    series = [
        {
            "value": (float(remaining[outcome][cls]), x_min, x_max),
            "label": f"{cls} — {props[outcome][cls]:.1%} {outcome.lower()}",
        }
        for cls, (x_min, x_max) in zip(classes, x_ranges, strict=True)
    ]
    chart.add(outcome, series, formatter=lambda _v, **_kw: "")

# Label carriers: transparent, untitled (no legend entry) bars from 0 to twice the
# segment's midpoint, so the centered label lands in the middle of its own segment.
bottoms = remaining.shift(-1, axis=1).fillna(0.0)
for outcome in outcomes:
    mids = ((remaining[outcome] + bottoms[outcome]) / 2).tolist()
    shares = props[outcome].tolist()
    chart.add(
        None,
        [
            {
                "value": (2 * mid, x_min, x_max),
                "color": "transparent",
                "label": f"{cls} — {share:.1%} {outcome.lower()}",
            }
            for cls, mid, share, (x_min, x_max) in zip(classes, mids, shares, x_ranges, strict=True)
        ],
        formatter=lambda _v, index=None, shares=shares, name=outcome.lower(), **_kw: f"{shares[index]:.0%} {name}",
    )

# Y-axis in percentage format
chart.y_labels = [{"label": f"{p}%", "value": p / 100} for p in (0, 25, 50, 75, 100)]

# X-axis labels centered under each variable-width bar
chart.x_labels = [
    {"label": f"{cls} ({w:.1%})", "value": (x_min + x_max) / 2}
    for cls, w, (x_min, x_max) in zip(classes, widths, x_ranges, strict=True)
]

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
