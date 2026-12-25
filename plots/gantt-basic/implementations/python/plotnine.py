"""anyplot.ai
gantt-basic: Basic Gantt Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os

import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_segment,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_datetime,
    scale_y_discrete,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
CATEGORY = "Work"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("schedule.csv")
df = pd.DataFrame(
    {
        TASK: [
            "Dig and loosen beds",
            "Spread compost",
            "Raise tomato seedlings",
            "Sow carrots and beans",
            "Plant out tomatoes",
            "Plant out squash",
            "Mulch and weed",
            "Summer watering",
            "Harvest beans and carrots",
            "Harvest tomatoes",
            "Harvest squash",
            "Clear the beds",
        ],
        START: pd.to_datetime(
            [
                "2026-03-02",
                "2026-03-16",
                "2026-03-23",
                "2026-04-20",
                "2026-05-18",
                "2026-05-25",
                "2026-06-01",
                "2026-06-15",
                "2026-07-06",
                "2026-08-03",
                "2026-09-14",
                "2026-10-05",
            ]
        ),
        END: pd.to_datetime(
            [
                "2026-03-20",
                "2026-04-03",
                "2026-05-15",
                "2026-05-08",
                "2026-05-29",
                "2026-06-05",
                "2026-07-03",
                "2026-08-31",
                "2026-08-14",
                "2026-10-02",
                "2026-10-09",
                "2026-10-17",
            ]
        ),
        CATEGORY: [
            "Soil",
            "Soil",
            "Sowing",
            "Sowing",
            "Planting",
            "Planting",
            "Care",
            "Care",
            "Harvest",
            "Harvest",
            "Harvest",
            "Soil",
        ],
    }
)

# Plot: reads only df and the constants above
# Order tasks by start date, first task at the top
df = df.sort_values(START, kind="stable")
tasks = df[TASK].dropna().unique().tolist()
df[TASK] = pd.Categorical(df[TASK], categories=tasks, ordered=True)

# Fixed reference date, an assumed one inside the season
today = pd.Timestamp("2026-06-09")

# One tick per month, from the month of the first start
month_starts = pd.date_range(df[START].min().to_period("M").to_timestamp(), df[END].max(), freq="MS")

plot = (
    ggplot(df, aes(x=START, xend=END, y=TASK, yend=TASK, color=CATEGORY))
    + geom_segment(size=6)
    + geom_vline(xintercept=today, linetype="dashed", color=INK, size=0.75, alpha=0.5)
    + annotate("text", x=today + pd.Timedelta(days=2), y=tasks[0], label="Today", ha="left", size=9, color=INK)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=df[CATEGORY].unique().tolist())
    + scale_x_datetime(breaks=list(month_starts), labels=[d.strftime("%b %Y") for d in month_starts])
    + scale_y_discrete(limits=tasks[::-1])
    + labs(title="gantt-basic · python · plotnine · anyplot.ai", x="Date")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, face="bold", color=INK),
        axis_title_x=element_text(size=10, color=INK),
        axis_title_y=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.25),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_margin=9,
        legend_position="right",
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.15, alpha=0.10),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
