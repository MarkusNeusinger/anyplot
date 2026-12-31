"""anyplot.ai
timeline-basic: Event Timeline
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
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
    geom_hline,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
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
                "2019-09-03",
                "2020-05-14",
                "2020-07-02",
                "2020-09-09",
                "2021-06-21",
                "2021-11-08",
                "2023-03-15",
                "2023-10-04",
                "2024-05-18",
            ]
        ),
        EVENT: [
            "Mosaic Found",
            "Trench Opened",
            "Bath Dug",
            "Coin Hoard",
            "Wood Dated",
            "Fresco Found",
            "Pottery Studied",
            "Site Surveyed",
            "Bones Analysed",
            "Exhibition Opens",
        ],
        KIND: [
            "Find",
            "Fieldwork",
            "Fieldwork",
            "Find",
            "Laboratory",
            "Find",
            "Laboratory",
            "Fieldwork",
            "Laboratory",
            "Museum",
        ],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(DATE).reset_index(drop=True)
first_year, last_year = df[DATE].dt.year.min(), df[DATE].dt.year.max()
origin = pd.Timestamp(year=first_year, month=1, day=1)
df["days"] = (df[DATE] - origin).dt.days
df["date_full"] = df[DATE].dt.strftime("%d %b %Y")
df["month_year"] = df[DATE].dt.strftime("%b %Y")
df["name"] = df[EVENT] + "\n" + df["month_year"]
df["side"] = [1.0 if i % 2 == 0 else -1.0 for i in range(len(df))]  # alternate above / below the line

# A name whose neighbour on the same side is close stands farther out, so the two names are staggered
CROWDED_DAYS = 200
NEAR, FAR = 0.9, 1.8
same_side_gap = df.groupby("side")["days"].diff()
df["marker_y"] = df["side"] * [FAR if gap < CROWDED_DAYS else NEAR for gap in same_side_gap]

# One tick per year, from the first event's year
year_starts = pd.date_range(origin, periods=last_year - first_year + 1, freq="YS")
year_breaks = [(y - origin).days for y in year_starts]
year_labels = [str(y.year) for y in year_starts]
pad = 0.04 * df["days"].max()
y_low, y_high = df["marker_y"].min() - 0.7, df["marker_y"].max() + 0.7

hover = layer_tooltips().title(f"@{{{EVENT}}}").line("@date_full").line(f"@{{{KIND}}}")
above, below = df[df["side"] > 0], df[df["side"] < 0]

plot = (
    ggplot(df)
    # Timeline (horizontal line at y=0)
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.75, tooltips="none")
    # Connectors from the line to the event markers
    + geom_segment(aes(x="days", xend="days", yend="marker_y", color=KIND), y=0, size=0.6, tooltips="none")
    # Opaque event markers
    + geom_point(aes(x="days", y="marker_y", color=KIND), size=4, tooltips=hover)
    # Names with their month, right beyond each marker
    + geom_text(aes(x="days", y="marker_y", label="name"), data=above, size=5, color=INK, vjust=0, nudge_y=0.12)
    + geom_text(aes(x="days", y="marker_y", label="name"), data=below, size=5, color=INK, vjust=1, nudge_y=-0.12)
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(name="Year", breaks=year_breaks, labels=year_labels, limits=[-pad, df["days"].max() + 3 * pad])
    + scale_y_continuous(limits=[y_low, y_high], expand=[0, 0])
    + labs(title="Villa Excavation · timeline-basic · python · letsplot · anyplot.ai", y="")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_margin=[10, 10, 10, 10],
        plot_title=element_text(size=16, color=INK),
        axis_title_x=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_ticks_y=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.25),
        axis_line_y=element_blank(),
        axis_tooltip=element_blank(),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_blank(),
        axis_ticks_x=element_line(color=INK_SOFT, size=0.5),
        panel_grid_minor=element_blank(),
    )
    + ggsize(800, 450)
)

# Save as PNG (scale 4x for 3200x1800 px) and HTML
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
