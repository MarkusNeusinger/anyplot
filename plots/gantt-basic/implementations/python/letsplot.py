""" anyplot.ai
gantt-basic: Basic Gantt Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 82/100 | Updated: 2026-12-25
"""

import os
from datetime import datetime

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "Task"  # role: task
CATEGORY = "Phase"  # role: category
START = "Start"  # role: start
END = "End"  # role: end

# Constants
TODAY = datetime(2027, 3, 25)  # fixed date of the current-date line
TICK_EVERY_DAYS = 14

# Data: replace this block with your own table, for example df = pd.read_csv("tasks.csv", parse_dates=[START, END])
# Invented plan of a small museum's pottery exhibition from its own store
plan = [
    ("Exhibition concept", "Concept", datetime(2027, 1, 11), datetime(2027, 1, 29)),
    ("Budget and visitor goals", "Concept", datetime(2027, 1, 25), datetime(2027, 2, 12)),
    ("Object selection", "Objects", datetime(2027, 2, 1), datetime(2027, 2, 19)),
    ("Conservation of objects", "Objects", datetime(2027, 2, 15), datetime(2027, 4, 5)),
    ("Object photography", "Objects", datetime(2027, 3, 1), datetime(2027, 3, 19)),
    ("Label texts", "Objects", datetime(2027, 3, 8), datetime(2027, 4, 9)),
    ("Display design", "Design", datetime(2027, 2, 22), datetime(2027, 3, 26)),
    ("Case construction", "Design", datetime(2027, 3, 22), datetime(2027, 4, 30)),
    ("Lighting plan", "Design", datetime(2027, 4, 5), datetime(2027, 4, 23)),
    ("Label printing", "Design", datetime(2027, 4, 12), datetime(2027, 5, 7)),
    ("Object placement", "Installation", datetime(2027, 5, 3), datetime(2027, 5, 21)),
    ("Lighting and safety check", "Installation", datetime(2027, 5, 17), datetime(2027, 5, 28)),
    ("Opening", "Opening", datetime(2027, 5, 31), datetime(2027, 6, 5)),
]
df = pd.DataFrame(plan, columns=[TASK, CATEGORY, START, END])

# Plot: reads only df and the constants above
# lets-plot draws on a numeric axis: days since the first start, labelled with calendar dates
origin = df[START].min()
df = df.sort_values(START, ascending=False, kind="stable").reset_index(drop=True)
df["start_day"] = (df[START] - origin).dt.days
df["end_day"] = (df[END] - origin).dt.days
df["row"] = range(len(df))
today_day = (TODAY - origin).days
top = len(df)  # headroom above the first row holds the "Today" label

tick_days = list(range(0, int(df["end_day"].max()) + 1, TICK_EVERY_DAYS))
tick_labels = [(origin + pd.Timedelta(days=d)).strftime("%b %d") for d in tick_days]
categories = list(dict.fromkeys(df.sort_values(START)[CATEGORY]))
today_text = f"Today: {TODAY.strftime('%b %d, %Y')}"
label_row = pd.DataFrame({"x": [today_day + 1.5], "y": [top - 0.45], "label": ["Today"]})

plot = (
    ggplot(df, aes(x="start_day", y="row"))
    + geom_segment(aes(xend="end_day", yend="row", color=CATEGORY), size=5.5, alpha=0.9, tooltips="none")
    + geom_vline(
        xintercept=today_day, color=INK_SOFT, size=0.8, linetype="dashed", tooltips=layer_tooltips().line(today_text)
    )
    + geom_text(
        aes(x="x", y="y", label="label"), data=label_row, color=INK, size=5.5, hjust=0, vjust=0.5, tooltips="none"
    )
    + scale_y_continuous(breaks=list(df["row"]), labels=list(df[TASK]), limits=[-0.6, top], expand=[0, 0])
    + scale_x_continuous(name=f"Date ({origin.year})", breaks=tick_days, labels=tick_labels)
    + scale_color_manual(values=IMPRINT_PALETTE[: len(categories)], limits=categories, name=CATEGORY)
    + labs(title="gantt-basic · python · letsplot · anyplot.ai", y=TASK)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        plot_margin=[12, 12, 12, 12],
        plot_title=element_text(size=16, color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
        panel_grid_major_x=element_line(color=RULE, size=0.3),
        panel_grid_major_y=element_line(color=RULE, size=0.2),
        panel_grid_minor=element_blank(),
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
