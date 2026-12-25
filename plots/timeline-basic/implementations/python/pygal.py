"""anyplot.ai
timeline-basic: Event Timeline
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-25
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per kind of event in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
TICK_YEARS = 20  # distance between the date ticks
CHAR_PX = 28  # rough width of one character of a 44 px label, to find the labels a connector could cross
GAP_YEARS = 3  # clear space kept between two labels in years
ROW_GAP = 0.8  # distance between two label rows in layout units; the vertical offset carries no data

# Columns: set these to your table's column names
DATE = "Date"  # role: date
EVENT = "Event"  # role: event
KIND = "Kind"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [f"{year}-01-01" for year in (1887, 1893, 1896, 1899, 1924, 1927, 1931, 1958, 1963, 1991, 1994, 2025)]
        ),
        EVENT: [
            "First line opens",
            "Electric trams",
            "Harbour line opens",
            "Park line opens",
            "Double-deck trams",
            "Harbour line closes",
            "Hill line opens",
            "Park line closes",
            "Hill line closes",
            "Light-rail trams",
            "Airport line opens",
            "Battery trams",
        ],
        KIND: [
            "Line opened",
            "New trams",
            "Line opened",
            "Line opened",
            "New trams",
            "Line closed",
            "Line opened",
            "Line closed",
            "Line closed",
            "New trams",
            "Line opened",
            "New trams",
        ],
    }
)

# Plot: reads only df and the constants above
events = df.dropna(subset=[DATE]).sort_values(DATE).copy()
events[DATE] = events[DATE].dt.date
events[EVENT] = events[EVENT].fillna("").astype(str)
kinds = events[KIND].dropna().unique().tolist()
years = [d.year for d in events[DATE]]

first_tick = years[0] // TICK_YEARS * TICK_YEARS
last_tick = (years[-1] + TICK_YEARS) // TICK_YEARS * TICK_YEARS
tick_dates = [pd.Timestamp(year=y, month=1, day=1).date() for y in range(first_tick, last_tick + 1, TICK_YEARS)]

# Labels start at their connector and run to the right. Sides alternate; on one side a later connector that
# stands under an earlier label gets a lower row, so no connector crosses a label
n_years = last_tick - first_tick
side = [1 if i % 2 == 0 else -1 for i in range(len(events))]
width_years = [len(f"{name}") * CHAR_PX / 2900 * n_years for name in events[EVENT]]
row = [1] * len(events)
for i in reversed(range(len(events))):
    under = [
        row[j]
        for j in range(i + 1, len(events))
        if side[j] == side[i] and years[j] <= years[i] + width_years[i] + GAP_YEARS
    ]
    row[i] = 1 + max(under, default=0)
stem = [s * r * ROW_GAP for s, r in zip(side, row, strict=True)]
span_up = max((r for r, s in zip(row, side, strict=True) if s > 0), default=1) * ROW_GAP + 0.8
span_down = max((r for r, s in zip(row, side, strict=True) if s < 0), default=1) * ROW_GAP + 0.8

title = "City Tram History · timeline-basic · python · pygal · anyplot.ai"
title_size = max(44, round(66 * min(1.0, 67 / len(title))))

# Series order: axis line, connectors, ticks, one series per kind, event names, years; colors follow it
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(INK_SOFT, INK_MUTED, INK_MUTED, *(IMPRINT_PALETTE[i] for i in range(len(kinds))), INK, INK_SOFT),
    value_colors=(None, None, None, *(None for _ in kinds), INK, INK_SOFT),
    opacity="1",  # legend swatches match the solid markers they explain
    stroke_opacity="1",  # the time line and connectors draw at full strength
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=0,
    value_label_font_size=44,
    tooltip_font_size=40,
)

chart = pygal.DateLine(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    range=(-span_down, span_up),
    xrange=(tick_dates[0], tick_dates[-1]),
    x_value_formatter=lambda d: str(d.year),
    x_label_rotation=0,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(kinds),
    legend_box_size=36,
    truncate_legend=-1,
    print_labels=True,
    allow_interruptions=True,
    dots_size=24,
    margin=60,
    margin_bottom=100,
    css=[
        "file://style.css",
        "file://graph.css",
        # Labels start at their connector end; the frame line at the plot's left edge carries no data, so it is hidden
        "inline:.axis.x text{transform:translate(0,-24px)}",
        "inline:.text-overlay text.label{text-anchor:start}.axis > .line{stroke-opacity:0}",
        # pygal's generic .reactive rule sets stroke-width 1 on every path and beats the series width, so repeat it
        "inline:.series.serie-0 .line{stroke-width:10px !important}.series.serie-1 .line,.series.serie-2 .line{stroke-width:6px !important}",
    ],
)
chart.x_labels = tick_dates

chart.add(
    None,
    [(events[DATE].iloc[0], 0), (events[DATE].iloc[-1], 0)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 10},
)

connectors = []
for d, h in zip(events[DATE], stem, strict=True):
    connectors += [(d, 0), (d, h), None]
chart.add(None, connectors, stroke=True, show_dots=False, stroke_style={"width": 6})

ticks = []
for d in tick_dates:
    ticks += [(d, -span_down), (d, -span_down + 0.15), None]
chart.add(None, ticks, stroke=True, show_dots=False, stroke_style={"width": 6})

for kind in kinds:
    chosen = events[events[KIND] == kind]
    chart.add(
        kind,
        [
            {"value": (d, 0), "formatter": lambda _, text=f"{name}, {d.year}": text}
            for d, name in zip(chosen[DATE], chosen[EVENT], strict=True)
        ],
        stroke=False,
    )

chart.add(
    None,
    [
        {"value": (d, h + 0.6 * s), "label": name}
        for d, name, h, s in zip(events[DATE], events[EVENT], stem, side, strict=True)
    ],
    stroke=False,
    dots_size=0,
)
chart.add(
    None,
    [{"value": (d, h + 0.25 * s), "label": str(d.year)} for d, h, s in zip(events[DATE], stem, side, strict=True)],
    stroke=False,
    dots_size=0,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
