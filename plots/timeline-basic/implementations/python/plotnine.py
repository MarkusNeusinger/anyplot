""" anyplot.ai
timeline-basic: Event Timeline
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 83/100 | Updated: 2026-12-25
"""

import os
import sys
from pathlib import Path


# Remove current directory from path to avoid importing local plotnine.py
current_dir = str(Path(__file__).parent)
sys.path = [p for p in sys.path if p != current_dir and p != ""]

import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (first series is always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
DATE = "Date"  # role: date
EVENT = "Event"  # role: event
KIND = "Kind"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "2026-02-03",
                "2026-03-06",
                "2026-04-09",
                "2026-04-17",
                "2026-04-24",
                "2026-05-07",
                "2026-06-02",
                "2026-06-24",
                "2026-08-22",
                "2026-09-08",
                "2026-09-29",
                "2026-10-26",
            ]
        ),
        EVENT: [
            "First snowdrop",
            "Frogspawn",
            "First tulip",
            "Rhubarb pulled",
            "Hedgehog seen",
            "Late frost",
            "First strawberries",
            "Roses at peak",
            "Summer storm",
            "Apple harvest",
            "Swallows leave",
            "First frost",
        ],
        KIND: [
            "Flowers",
            "Animals",
            "Flowers",
            "Harvest",
            "Animals",
            "Weather",
            "Harvest",
            "Flowers",
            "Weather",
            "Harvest",
            "Animals",
            "Weather",
        ],
    }
)

# Plot
groups = df[KIND].unique().tolist()

# Alternate label positions above and below the axis, stagger the stem length per side
order = pd.Series(range(len(df)), index=df.index)
side = (1 - 2 * (order % 2)).astype(float)
tier = (order // 2 + 1) % 2
STEM, LABEL_GAP, TIER_STEP = 0.25, 0.1, 0.5
df["y_point"] = side * (STEM + TIER_STEP * tier)
df["y_label"] = side * (STEM + LABEL_GAP + TIER_STEP * tier)
df["label"] = df[EVENT] + "\n" + df[DATE].dt.strftime("%b ") + df[DATE].dt.day.astype(str)
df_above = df[side > 0]
df_below = df[side < 0]

# Month ticks sit right below the lowest names; the panel ends there
LABEL_HEIGHT = 0.42
y_low = df["y_label"].min() - LABEL_HEIGHT
y_high = df["y_label"].max() + LABEL_HEIGHT
first_month = df[DATE].min().to_period("M").start_time
month_ticks = pd.date_range(first_month, df[DATE].max() + pd.offsets.MonthBegin(1), freq="MS")

pad = pd.Timedelta(days=25)
axis_line = pd.DataFrame({"x0": [df[DATE].min() - pad], "x1": [df[DATE].max() + pad]})

plot = (
    ggplot(df, aes(x=DATE, y=0))
    # Vertical connector lines from axis to points
    + geom_segment(aes(x=DATE, xend=DATE, y=0, yend="y_point"), color=INK_SOFT, size=0.5, alpha=0.6)
    # Timeline axis line
    + geom_segment(aes(x="x0", xend="x1", y=0, yend=0), data=axis_line, color=INK_SOFT, size=1.0, inherit_aes=False)
    # Event points beyond the connectors
    + geom_point(aes(x=DATE, y="y_point", color=KIND), size=4)
    # Event names with their dates, right beyond the markers
    + geom_text(data=df_above, mapping=aes(x=DATE, y="y_label", label="label"), size=8, color=INK, va="bottom")
    + geom_text(data=df_below, mapping=aes(x=DATE, y="y_label", label="label"), size=8, color=INK, va="top")
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_x_datetime(
        breaks=list(month_ticks),
        labels=lambda ticks: [t.strftime("%b") for t in ticks],
        limits=(df[DATE].min() - pad, df[DATE].max() + pad),
        expand=(0, 0),
    )
    + scale_y_continuous(limits=(y_low, y_high), expand=(0, 0))
    + labs(title="Garden Year · timeline-basic · python · plotnine · anyplot.ai", x="Date (2026)", y="")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, ha="center", color=INK),
        axis_title_x=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_ticks_major_x=element_line(color=INK_SOFT, size=0.6),
        axis_ticks_length_major_x=4,
        axis_text_y=element_blank(),
        axis_ticks_major_y=element_blank(),
        axis_line_y=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="bottom",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
