"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import pandas as pd
from lets_plot import *
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome — Imprint palette tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BAND = "#EDECEA" if THEME == "light" else "#2C2C27"  # every second phase band

# Imprint categorical palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Dependency types of the plot type: code -> (legend label, Imprint palette position of its arrow,
# arrow leaves the predecessor's start, arrow lands on the successor's end)
DEPENDENCY_TYPES = {
    "FS": ("Finish-to-Start", 4, False, False),
    "SS": ("Start-to-Start", 5, True, False),
    "FF": ("Finish-to-Finish", 6, False, True),
}
LEGEND_ROW_GAP = 0.7  # rows between legend lines
LEGEND_SPAN_DAYS = 5  # length of a legend sample arrow
SIDE_PAD_DAYS = 22  # room for the task labels left of the first bar
END_PAD_DAYS = 12  # room right of the last bar

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on
DEPENDENCY_TYPE = "Dependency type"  # role: dependency_types

# Data: replace this block with your own table, for example df = pd.read_csv("schedule.csv")
# (DEPENDS_ON holds predecessor names and DEPENDENCY_TYPE their types, FS / SS / FF, separated by ";")
df = pd.DataFrame(
    {
        TASK: [
            "Gather Requirements",
            "Stakeholder Interviews",
            "Document Specs",
            "Architecture Design",
            "UI/UX Mockups",
            "Database Schema",
            "Backend API",
            "Frontend Components",
            "Integration",
            "Unit Testing",
            "Integration Testing",
            "User Acceptance",
        ],
        START: pd.to_datetime(
            [
                "2024-01-01",
                "2024-01-03",
                "2024-01-10",
                "2024-01-17",
                "2024-01-20",
                "2024-01-22",
                "2024-01-31",
                "2024-01-30",
                "2024-02-18",
                "2024-02-10",
                "2024-02-28",
                "2024-03-08",
            ]
        ),
        END: pd.to_datetime(
            [
                "2024-01-08",
                "2024-01-10",
                "2024-01-17",
                "2024-01-27",
                "2024-01-30",
                "2024-01-31",
                "2024-02-21",
                "2024-02-18",
                "2024-02-28",
                "2024-02-24",
                "2024-03-08",
                "2024-03-15",
            ]
        ),
        GROUP: ["Requirements"] * 3 + ["Design"] * 3 + ["Development"] * 3 + ["Testing"] * 3,
        DEPENDS_ON: [
            "",
            "Gather Requirements",
            "Stakeholder Interviews",
            "Document Specs",
            "Document Specs",
            "Architecture Design",
            "Database Schema; Architecture Design",
            "UI/UX Mockups",
            "Backend API; Frontend Components",
            "Backend API",
            "Integration",
            "Integration Testing",
        ],
        DEPENDENCY_TYPE: ["", "SS", "FS", "FS", "FS", "SS", "FS; FS", "FS", "FF; FS", "SS", "FS", "FS"],
    }
)

# Plot: reads only df and the constants above
groups = list(dict.fromkeys(df[GROUP]))
group_color = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}

# One header row per phase, followed by its tasks (reading order, top to bottom)
rows = []
for group in groups:
    members = df[df[GROUP] == group].sort_values(START)
    rows.append(
        {"name": group, "start": members[START].min(), "end": members[END].max(), "group": group, "header": True}
    )
    for _, task in members.iterrows():
        rows.append({"name": task[TASK], "start": task[START], "end": task[END], "group": group, "header": False})
rows_df = pd.DataFrame(rows)
rows_df["y"] = len(rows_df) - 1 - rows_df.index
rows_df["duration"] = (rows_df["end"] - rows_df["start"]).dt.days
groups_df = rows_df[rows_df["header"]]
tasks_df = rows_df[~rows_df["header"]]
row_y = dict(zip(rows_df["name"], rows_df["y"], strict=True))
bounds = rows_df.set_index("name")[["start", "end"]]

# Dependency arrows: from the predecessor's bar edge to the successor's bar edge the type names
arrows = []
for _, task in df.iterrows():
    preds = [p.strip() for p in str(task[DEPENDS_ON]).split(";") if p.strip()]
    codes = [c.strip() for c in str(task[DEPENDENCY_TYPE]).split(";") if c.strip()]
    for pred, code in zip(preds, codes, strict=False):
        if pred not in row_y or code not in DEPENDENCY_TYPES:
            continue
        _, _, from_start, to_end = DEPENDENCY_TYPES[code]
        x_from = bounds.loc[pred, "start" if from_start else "end"]
        x_to = bounds.loc[task[TASK], "end" if to_end else "start"]
        arrows.append(
            {
                "x": x_from,
                "y": row_y[pred],
                "xend": x_to,
                "yend": row_y[task[TASK]],
                "code": code,
                "link": f"{pred} → {task[TASK]}",
                "kind": DEPENDENCY_TYPES[code][0],
            }
        )
arrows_df = pd.DataFrame(arrows, columns=["x", "y", "xend", "yend", "code", "link", "kind"])

x_min = rows_df["start"].min()
x_max = rows_df["end"].max()
x_lo = x_min - pd.Timedelta(days=SIDE_PAD_DAYS)
x_hi = x_max + pd.Timedelta(days=END_PAD_DAYS)

# Dependency legend sits under the last row, one line per type
legend_y = {code: -2.2 - LEGEND_ROW_GAP * k for k, code in enumerate(DEPENDENCY_TYPES)}
legend_x = x_max - pd.Timedelta(days=12)
legend_xend = legend_x + pd.Timedelta(days=LEGEND_SPAN_DAYS)

plot = ggplot()

# Alternating phase bands
for i, group in enumerate(groups):
    ys = rows_df.loc[rows_df["group"] == group, "y"]
    band_df = pd.DataFrame([{"xmin": x_lo, "xmax": x_hi, "ymin": ys.min() - 0.45, "ymax": ys.max() + 0.45}])
    plot += geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=band_df,
        fill=BAND if i % 2 == 0 else PAGE_BG,
        size=0,
        alpha=0.8,
    )

# Phase header bars: the span from the earliest start to the latest end
plot += geom_segment(
    aes(x="start", xend="end", y="y", yend="y"),
    data=groups_df,
    size=11,
    color=INK,
    alpha=0.92,
    tooltips=layer_tooltips().title("@name").line("@start — @end").line("Duration: @duration days"),
)

# Task bars, colored by phase
plot += geom_segment(
    aes(x="start", xend="end", y="y", yend="y", color="group"),
    data=tasks_df,
    size=7,
    alpha=0.85,
    tooltips=layer_tooltips()
    .title("@name")
    .line("@start — @end")
    .line("Phase: @group")
    .line("Duration: @duration days"),
    show_legend=False,
)
plot += scale_color_manual(values=[group_color[g] for g in groups], breaks=groups)

# Dependency arrows, one layer per type
for code, (_, palette_position, *_) in DEPENDENCY_TYPES.items():
    of_type = arrows_df[arrows_df["code"] == code]
    if of_type.empty:
        continue
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="yend"),
        data=of_type,
        size=1.5,
        color=IMPRINT_PALETTE[palette_position],
        alpha=0.88,
        arrow=arrow(angle=25, length=6, type="closed"),
        tooltips=layer_tooltips().line("@link").line("Type: @kind"),
    )

# Labels: phase names right of the header bars, task names left of the task bars
label_gap = pd.Timedelta(days=1)
plot += geom_text(
    aes(x="label_x", y="y", label="name"),
    data=groups_df.assign(label_x=groups_df["end"] + label_gap),
    hjust=0,
    size=5,
    fontface="bold",
    color=INK,
)
plot += geom_text(
    aes(x="label_x", y="y", label="name"),
    data=tasks_df.assign(label_x=tasks_df["start"] - label_gap),
    hjust=1,
    size=4.5,
    color=INK_SOFT,
)

# Legend for the dependency types
plot += geom_text(
    aes(x="x", y="y", label="label"),
    data=pd.DataFrame([{"x": legend_x, "y": -1.5, "label": "Dependencies:"}]),
    hjust=0,
    size=4.5,
    fontface="bold",
    color=INK,
)
for code, (label, palette_position, *_) in DEPENDENCY_TYPES.items():
    sample = pd.DataFrame([{"x": legend_x, "xend": legend_xend, "y": legend_y[code], "label": label}])
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="y"),
        data=sample,
        size=1.5,
        color=IMPRINT_PALETTE[palette_position],
        arrow=arrow(angle=25, length=6, type="closed"),
    )
    plot += geom_text(
        aes(x="xend", y="y", label="label"),
        data=sample.assign(xend=legend_xend + label_gap),
        hjust=0,
        size=4.5,
        color=INK_SOFT,
    )

# Scales and labels
plot += scale_x_datetime(
    format="%b %d", limits=[x_lo, x_hi], breaks=pd.date_range(start=x_min, end=x_hi, freq="W-MON").tolist()
)
plot += scale_y_continuous(breaks=[], labels=[], limits=[min(legend_y.values()) - 0.9, len(rows_df) + 0.5])
plot += labs(
    x="Project timeline (2024)",
    y="",
    title="gantt-dependencies · python · letsplot · anyplot.ai",
    subtitle="Software development lifecycle — task dependencies and critical path across phases",
)

# Theme — canvas 800×450, saved at scale=4 → 3200×1800 px
plot += theme_minimal()
plot += theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    axis_title_x=element_text(size=12, color=INK_SOFT),
    axis_title_y=element_blank(),
    axis_text_x=element_text(size=10, angle=45, color=INK_SOFT),
    axis_text_y=element_blank(),
    plot_title=element_text(size=16, face="bold", color=INK),
    plot_subtitle=element_text(size=13, color=INK_SOFT),
    panel_grid_major_y=element_blank(),
    panel_grid_minor=element_blank(),
    panel_grid_major_x=element_line(color=INK_SOFT, size=0.3),
    panel_border=element_blank(),
    plot_margin=[20, 15, 15, 80],
)
plot += ggsize(800, 450)

# Save — PNG at scale=4 (3200×1800) + interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
