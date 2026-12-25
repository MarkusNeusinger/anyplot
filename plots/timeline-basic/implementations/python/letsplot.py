"""anyplot.ai
timeline-basic: Event Timeline
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
EVENT = "Event"  # role: event
KIND = "Kind of event"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv", parse_dates=[DATE])
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "2019-04-12",
                "2019-12-02",
                "2020-05-14",
                "2020-07-08",
                "2020-09-16",
                "2021-03-05",
                "2021-10-11",
                "2023-02-02",
                "2023-11-20",
                "2024-05-18",
            ]
        ),
        EVENT: [
            "Mosaic found",
            "Dig opens",
            "Coin hoard found",
            "Bath wing dug",
            "Samples to lab",
            "Radiocarbon dated",
            "Fresco found",
            "Finds catalogued",
            "Mosaic restored",
            "Exhibition opens",
        ],
        KIND: [
            "Find",
            "Fieldwork",
            "Find",
            "Fieldwork",
            "Laboratory",
            "Laboratory",
            "Find",
            "Laboratory",
            "Museum",
            "Museum",
        ],
    }
)

# Plot: reads only df and the constants above
TITLE = "Villa Excavation · timeline-basic · python · letsplot · anyplot.ai"
df = df.sort_values(DATE).reset_index(drop=True)
first, last = df[DATE].min(), df[DATE].max()
day_span = (last - first).days

# A name stands right beyond its marker, so its width in days decides which events it could meet
# (about 0.95 % of the time range per character at this text size)
name_days = [max(len(str(name)), 8) * 0.0095 * day_span * 1.15 for name in df[EVENT]]
reach = df[DATE] + pd.to_timedelta([d + 0.02 * day_span for d in name_days], unit="D")

# Stagger from the right: an event whose name runs past a later marker stands higher than it,
# so no connector crosses a name and markers stay at their dates
levels = [1] * len(df)
for i in range(len(df) - 1, -1, -1):
    hidden = [levels[j] for j in range(i + 1, len(df)) if df[DATE][j] < reach[i]]
    levels[i] = 1 + max(hidden, default=0)
LEVEL_STEP = 0.45  # a name with its month needs a little less than half a unit
df["level"] = [0.3 + LEVEL_STEP * (n - 1) for n in levels]
df["month"] = df[DATE].dt.strftime("%b %Y")

top = df["level"].max()
x_lo = pd.Timestamp(year=first.year, month=1, day=1) - pd.Timedelta(days=0.04 * day_span)
x_hi = reach.max() + pd.Timedelta(days=0.01 * day_span)
year_ticks = [pd.Timestamp(year=y, month=1, day=1) for y in range(first.year, x_hi.year + 1)]
year_ticks = [t for t in year_ticks if t <= x_hi]

to_ms = lambda stamp: stamp.value // 1_000_000  # noqa: E731
nudge = pd.Timedelta(days=0.018 * day_span)
df["name_x"] = df[DATE] + nudge

df["full_date"] = df[DATE].dt.strftime("%b %d, %Y")
hover = layer_tooltips().title(f"@{{{EVENT}}}").line("@full_date").line(f"@{{{KIND}}}")

plot = (
    ggplot(df)
    # Connectors from the time axis up to each marker
    + geom_segment(aes(x=DATE, xend=DATE, yend="level", color=KIND), y=0, size=0.5, tooltips="none", show_legend=False)
    # Opaque event markers at their dates
    + geom_point(aes(x=DATE, y="level", color=KIND), size=4, alpha=1, tooltips=hover)
    # Name right beyond the marker, month under it
    + geom_text(aes(x="name_x", y="level", label=EVENT), size=5.5, color=INK, hjust=0, vjust=0.3)
    + geom_text(aes(x="name_x", y="level", label="month"), size=4.5, color=INK_SOFT, hjust=0, vjust=1.7)
    + scale_color_manual(values=IMPRINT_PALETTE, name=KIND)
    + scale_x_datetime(
        name="Year",
        breaks=[to_ms(t) for t in year_ticks],
        format="%Y",
        limits=[to_ms(x_lo), to_ms(x_hi)],
        expand=[0, 0],
    )
    + scale_y_continuous(limits=[0, top + 0.35], expand=[0, 0])
    + labs(title=TITLE, y="")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK),
        plot_margin=[14, 14, 14, 14],
        axis_title_x=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_ticks_y=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_blank(),
        axis_ticks_x=element_line(color=INK_SOFT, size=0.5),
        axis_tooltip=element_blank(),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        panel_grid=element_blank(),
    )
    + ggsize(800, 450)
)

# Save as PNG (scale 4x for 3200x1800 px) and HTML
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
