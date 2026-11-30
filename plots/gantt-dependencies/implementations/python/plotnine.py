"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os
from datetime import datetime, timedelta

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_rect,
    geom_segment,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — one position per project phase, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Project Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on
CRITICAL = "Critical path"  # role: extra
MILESTONE = "Milestone"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
# (Depends on holds the predecessor task names, finish-to-start)
rows = [
    ("Gather Requirements", (2024, 1, 1), (2024, 1, 10), "Requirements", [], True, False),
    ("Document Specs", (2024, 1, 10), (2024, 1, 17), "Requirements", ["Gather Requirements"], True, False),
    ("Review & Approve", (2024, 1, 17), (2024, 1, 20), "Requirements", ["Document Specs"], True, True),
    ("System Architecture", (2024, 1, 20), (2024, 1, 30), "Design", ["Review & Approve"], True, False),
    ("Database Design", (2024, 1, 30), (2024, 2, 7), "Design", ["System Architecture"], True, True),
    ("UI/UX Mockups", (2024, 1, 20), (2024, 2, 3), "Design", ["Review & Approve"], False, False),
    ("Backend API", (2024, 2, 7), (2024, 2, 28), "Development", ["Database Design"], True, True),
    ("Frontend Components", (2024, 2, 3), (2024, 2, 25), "Development", ["UI/UX Mockups"], False, False),
    ("Integration", (2024, 2, 28), (2024, 3, 8), "Development", ["Backend API", "Frontend Components"], True, False),
    ("Unit Testing", (2024, 2, 28), (2024, 3, 8), "Testing", ["Backend API"], False, False),
    ("Integration Testing", (2024, 3, 8), (2024, 3, 15), "Testing", ["Integration"], True, False),
    ("User Acceptance", (2024, 3, 15), (2024, 3, 21), "Testing", ["Integration Testing"], True, True),
]
df = pd.DataFrame(
    {
        TASK: [r[0] for r in rows],
        START: [datetime(*r[1]) for r in rows],
        END: [datetime(*r[2]) for r in rows],
        GROUP: [r[3] for r in rows],
        DEPENDS_ON: [tuple(r[4]) for r in rows],
        CRITICAL: [r[5] for r in rows],
        MILESTONE: [r[6] for r in rows],
    }
)

# Plot: reads only df and the constants above
group_order = df[GROUP].unique().tolist()
critical_path_tasks = set(df.loc[df[CRITICAL], TASK])

# Y-axis positions — a group header row above each group's tasks
task_labels = {}
y_pos = 0
group_positions = {}
task_positions = {}
for grp in group_order:
    group_positions[grp] = y_pos
    task_labels[y_pos] = f"▸ {grp}"
    y_pos += 1
    for _, row in df[df[GROUP] == grp].iterrows():
        task_positions[row[TASK]] = y_pos
        task_labels[y_pos] = f"   {row[TASK]}"
        y_pos += 1

# Group aggregate bars spanning each group's full date range
group_data = [
    {
        "y": group_positions[grp],
        "start": df[df[GROUP] == grp][START].min(),
        "end": df[df[GROUP] == grp][END].max(),
        "group": grp,
        "ymin": group_positions[grp] - 0.42,
        "ymax": group_positions[grp] + 0.42,
    }
    for grp in group_order
]

# Task bars split by critical path membership (geom_rect requires ymin/ymax)
critical_task_data = []
normal_task_data = []
for _, row in df.iterrows():
    y = task_positions[row[TASK]]
    is_crit = bool(row[CRITICAL])
    hw = 0.34 if is_crit else 0.26
    entry = {"y": y, "start": row[START], "end": row[END], "group": row[GROUP], "ymin": y - hw, "ymax": y + hw}
    (critical_task_data if is_crit else normal_task_data).append(entry)

BAR_COLS = ["y", "start", "end", "group", "ymin", "ymax"]
SEG_COLS = ["x_start", "x_end", "y_start", "y_end", "critical"]
phase_order = pd.CategoricalDtype(categories=group_order, ordered=True)
groups_df = pd.DataFrame(group_data)
groups_df["group"] = groups_df["group"].astype(phase_order)
critical_df = pd.DataFrame(critical_task_data, columns=BAR_COLS)
critical_df["group"] = critical_df["group"].astype(phase_order)
normal_df = pd.DataFrame(normal_task_data, columns=BAR_COLS)
normal_df["group"] = normal_df["group"].astype(phase_order)

# L-shaped dependency connectors: vertical leg + horizontal leg + V-arrowhead
arrow_size_days = 1.8
arrow_wing = 0.22

vert_segs = []
horiz_segs = []
arrowhead_segs = []

for _, row in df.iterrows():
    for dep_name in row[DEPENDS_ON]:
        if dep_name not in task_positions:
            continue
        dep_row = df[df[TASK] == dep_name].iloc[0]
        x_bend = dep_row[END]
        x_target = row[START]
        y_dep = task_positions[dep_name]
        y_task = task_positions[row[TASK]]
        is_crit = dep_name in critical_path_tasks and row[TASK] in critical_path_tasks

        vert_segs.append({"x_start": x_bend, "x_end": x_bend, "y_start": y_dep, "y_end": y_task, "critical": is_crit})
        horiz_segs.append(
            {
                "x_start": x_bend,
                "x_end": x_target - timedelta(days=arrow_size_days * 0.3),
                "y_start": y_task,
                "y_end": y_task,
                "critical": is_crit,
            }
        )
        # V-arrowhead: two lines converging at x_target
        for wing in (-arrow_wing, arrow_wing):
            arrowhead_segs.append(
                {
                    "x_start": x_target - timedelta(days=arrow_size_days),
                    "x_end": x_target,
                    "y_start": y_task + wing,
                    "y_end": y_task,
                    "critical": is_crit,
                }
            )

vert_df = pd.DataFrame(vert_segs, columns=SEG_COLS)
horiz_df = pd.DataFrame(horiz_segs, columns=SEG_COLS)
arrowhead_df = pd.DataFrame(arrowhead_segs, columns=SEG_COLS)

crit_vert = vert_df[vert_df["critical"]]
norm_vert = vert_df[~vert_df["critical"]]
crit_horiz = horiz_df[horiz_df["critical"]]
norm_horiz = horiz_df[~horiz_df["critical"]]
crit_heads = arrowhead_df[arrowhead_df["critical"]]
norm_heads = arrowhead_df[~arrowhead_df["critical"]]

# Milestone diamonds at the end of each flagged task
milestones = pd.DataFrame(
    {"x": df.loc[df[MILESTONE], END].to_list(), "y": [task_positions[t] for t in df.loc[df[MILESTONE], TASK]]}
)

y_breaks = list(task_labels.keys())
y_labels_list = [task_labels[y] for y in y_breaks]
x_limits = (df[START].min() - timedelta(days=3), df[END].max() + timedelta(days=1))

title = "gantt-dependencies · python · plotnine · anyplot.ai"
n = len(title)
title_fontsize = max(round(12 * 67 / n) if n > 67 else 12, 8)

plot = (
    ggplot()
    # Non-critical task bars (subdued)
    + geom_rect(
        data=normal_df,
        mapping=aes(xmin="start", xmax="end", ymin="ymin", ymax="ymax", fill="group"),
        color=None,
        alpha=0.5,
    )
    # Critical path task bars (prominent, slightly taller)
    + geom_rect(
        data=critical_df,
        mapping=aes(xmin="start", xmax="end", ymin="ymin", ymax="ymax", fill="group"),
        color=None,
        alpha=1.0,
    )
    # Group aggregate bars (tallest — span each phase)
    + geom_rect(
        data=groups_df,
        mapping=aes(xmin="start", xmax="end", ymin="ymin", ymax="ymax", fill="group"),
        color=None,
        alpha=0.85,
    )
    # Non-critical connectors
    + geom_segment(
        data=norm_vert,
        mapping=aes(x="x_start", xend="x_end", y="y_start", yend="y_end"),
        color=INK_SOFT,
        size=0.4,
        alpha=0.7,
    )
    + geom_segment(
        data=norm_horiz,
        mapping=aes(x="x_start", xend="x_end", y="y_start", yend="y_end"),
        color=INK_SOFT,
        size=0.4,
        alpha=0.7,
    )
    + geom_segment(
        data=norm_heads,
        mapping=aes(x="x_start", xend="x_end", y="y_start", yend="y_end"),
        color=INK_SOFT,
        size=0.6,
        alpha=0.75,
    )
    # Critical path connectors (bolder, theme-ink color)
    + geom_segment(
        data=crit_vert,
        mapping=aes(x="x_start", xend="x_end", y="y_start", yend="y_end"),
        color=INK,
        size=0.6,
        alpha=0.9,
    )
    + geom_segment(
        data=crit_horiz,
        mapping=aes(x="x_start", xend="x_end", y="y_start", yend="y_end"),
        color=INK,
        size=0.6,
        alpha=0.9,
    )
    + geom_segment(
        data=crit_heads,
        mapping=aes(x="x_start", xend="x_end", y="y_start", yend="y_end"),
        color=INK,
        size=0.9,
        alpha=0.95,
    )
    # Milestone diamonds at phase-handoff points
    + geom_point(
        data=milestones, mapping=aes(x="x", y="y"), shape="D", size=2, color="#AE3030", fill="#AE3030", alpha=0.9
    )
    # Scales
    + scale_fill_manual(values=IMPRINT_PALETTE, name=GROUP, limits=group_order)
    + scale_y_continuous(breaks=y_breaks, labels=y_labels_list, trans="reverse")
    + scale_x_datetime(date_breaks="1 week", date_labels="%b %d", limits=x_limits)
    # Labels
    + labs(
        title=title,
        subtitle="Bold bars & dark arrows = Critical Path  |  Subdued bars & muted arrows = Non-critical",
        x="Date (2024)",
        y="",
    )
    # Theme — Imprint palette chrome, theme-adaptive backgrounds and text
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=title_fontsize, weight="bold", color=INK, margin={"b": 3}),
        plot_subtitle=element_text(size=8, color=INK_SOFT, margin={"b": 5}),
        axis_title_x=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT, rotation=45, ha="right"),
        axis_text_y=element_text(size=8, color=INK_SOFT, ha="right"),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key_size=8,
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.2, alpha=0.15),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        axis_line=element_line(color=INK_SOFT),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
