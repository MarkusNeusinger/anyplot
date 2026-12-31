""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 89/100 | Updated: 2026-12-31
"""

import os
from datetime import timedelta

import pandas as pd
from plotnine import (
    aes,
    arrow,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_rect,
    ggplot,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_size_manual,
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

# Imprint palette: all eight positions, one per phase in the data's order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MILESTONE_RED = IMPRINT_PALETTE[4]

# Constants
DEPENDS_SEP = ";"  # separator between predecessor names in the depends_on column
BEND_GAP_DAYS = 1.5  # a link's preferred vertical leg runs this many days before the successor starts
LEG_CLEARANCE_DAYS = 0.5  # a leg keeps this far from the predecessor's end and the successor's start
LANE_STEP_DAYS = 0.25  # resolution of the lane search
MIN_LANE_PX = 17  # least distance between two legs on the finished picture
CANVAS_PX = 3200  # width of the saved picture
PANEL_SHARE = 0.6  # lower bound of the plot panel's share of the canvas width

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Project phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
# Software project; every finish-to-start successor starts three days after its predecessor ends.
df = pd.DataFrame(
    {
        TASK: [
            "Gather Requirements",
            "Document Specs",
            "Review & Approve",
            "System Architecture",
            "Database Design",
            "UI/UX Mockups",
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
                "2024-01-13",
                "2024-01-23",
                "2024-01-29",
                "2024-02-11",
                "2024-01-29",
                "2024-02-22",
                "2024-02-15",
                "2024-03-17",
                "2024-03-17",
                "2024-03-29",
                "2024-04-08",
            ]
        ),
        END: pd.to_datetime(
            [
                "2024-01-10",
                "2024-01-20",
                "2024-01-26",
                "2024-02-08",
                "2024-02-19",
                "2024-02-12",
                "2024-03-14",
                "2024-03-08",
                "2024-03-26",
                "2024-03-26",
                "2024-04-05",
                "2024-04-14",
            ]
        ),
        GROUP: ["Requirements"] * 3 + ["Design"] * 3 + ["Development"] * 3 + ["Testing"] * 3,
        DEPENDS_ON: [
            "",
            "Gather Requirements",
            "Document Specs",
            "Review & Approve",
            "System Architecture",
            "Review & Approve",
            "Database Design",
            "UI/UX Mockups",
            "Backend API;Frontend Components",
            "Backend API",
            "Integration",
            "Integration Testing",
        ],
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[TASK, START, END])
phases = df[GROUP].dropna().unique().tolist()
phase_type = pd.CategoricalDtype(categories=phases, ordered=True)

# Critical path: walk back from the last-finishing task through the latest-finishing predecessor
end_of = dict(zip(df[TASK], df[END], strict=True))
preds_of = {
    task: [p for p in str(deps).split(DEPENDS_SEP) if p in end_of]
    for task, deps in zip(df[TASK], df[DEPENDS_ON], strict=True)
}
critical = set()
current = df.loc[df[END].idxmax(), TASK]
while current and current not in critical:
    critical.add(current)
    current = max(preds_of[current], key=end_of.get) if preds_of[current] else None

# Rows: a header row above each phase's tasks, tasks indented below it
rows = []
for phase in phases:
    members = df[df[GROUP] == phase]
    rows.append(
        {
            "label": f"▸ {phase}",
            "y": len(rows),
            "start": members[START].min(),
            "end": members[END].max(),
            "phase": phase,
            "kind": "group",
            "half": 0.42,
        }
    )
    for _, task in members.iterrows():
        is_critical = task[TASK] in critical
        rows.append(
            {
                "label": f"   {task[TASK]}",
                "y": len(rows),
                "start": task[START],
                "end": task[END],
                "phase": phase,
                "kind": "critical" if is_critical else "other",
                "half": 0.34 if is_critical else 0.26,
                "task": task[TASK],
            }
        )
rows = pd.DataFrame(rows)
rows["phase"] = rows["phase"].astype(phase_type)
rows["ymin"] = rows["y"] - rows["half"]
rows["ymax"] = rows["y"] + rows["half"]
task_rows = rows[rows["kind"] != "group"]
y_of = dict(zip(task_rows["task"], task_rows["y"], strict=True))

links = []
# Dependency links: leave the predecessor's end, drop through the gap before the successor, enter its start.
# Each vertical leg takes the free lane nearest its preferred spot: links that share neither a predecessor nor a
# successor and pass the same rows stay MIN_LANE_DAYS apart, and a leg crosses no bar its preferred spot clears.
span_days = (rows["end"].max() - rows["start"].min()).days + 6
min_lane_days = MIN_LANE_PX * span_days / (PANEL_SHARE * CANVAS_PX)
bars = [(b.start, b.end, b.y) for b in rows.itertuples()]
planned = []
lane_of_succ = {}
for _, task in df.iterrows():
    for pred in preds_of[task[TASK]]:
        y_pred, y_succ = y_of[pred], y_of[task[TASK]]
        y_lo, y_hi = min(y_pred, y_succ), max(y_pred, y_succ)
        room_lo, room_hi = (
            end_of[pred] + timedelta(days=LEG_CLEARANCE_DAYS),
            task[START] - timedelta(days=LEG_CLEARANCE_DAYS),
        )
        preferred = task[START] - timedelta(days=BEND_GAP_DAYS)
        clear_of = {(s, e, y) for s, e, y in bars if y_lo < y < y_hi and not s < preferred < e}
        steps = int((room_hi - room_lo) / timedelta(days=LANE_STEP_DAYS)) + 1
        candidates = [room_lo + timedelta(days=LANE_STEP_DAYS * i) for i in range(steps)]
        candidates = [x for x in candidates if x <= room_hi and not any(s < x < e for s, e, y in clear_of)]
        candidates.sort(key=lambda x: abs(x - preferred))
        if task[TASK] in lane_of_succ and lane_of_succ[task[TASK]] in candidates:
            candidates.insert(0, lane_of_succ[task[TASK]])
        neighbours = [
            (o_pred, o_succ, o_x, o_lo, o_hi)
            for o_pred, o_succ, o_x, o_lo, o_hi in planned
            if o_pred != pred and o_succ != task[TASK] and o_lo < y_hi and y_lo < o_hi
        ]
        free = [
            x for x in candidates if all(abs(x - o_x) >= timedelta(days=min_lane_days) for *_, o_x, _, _ in neighbours)
        ]
        x_bend = (free or candidates or [preferred])[0]
        lane_of_succ.setdefault(task[TASK], x_bend)
        planned.append((pred, task[TASK], x_bend, y_lo, y_hi))
        is_critical = pred in critical and task[TASK] in critical
        path = [(end_of[pred], y_pred), (x_bend, y_pred), (x_bend, y_succ), (task[START], y_succ)]
        for x, y in path:
            links.append(
                {
                    "x": x,
                    "y": y,
                    "link": f"{pred}>{task[TASK]}",
                    "dependency": "Critical path" if is_critical else "Other link",
                }
            )
links = pd.DataFrame(links, columns=["x", "y", "link", "dependency"])

# Milestones: the end of each phase's last critical task
milestones = pd.DataFrame(
    [
        {"x": last["end"], "y": last["y"], "marker": "Phase milestone"}
        for last in (
            task_rows[(task_rows["phase"] == phase) & (task_rows["kind"] == "critical")].sort_values("end").iloc[-1]
            for phase in phases
            if ((task_rows["phase"] == phase) & (task_rows["kind"] == "critical")).any()
        )
    ]
)

title = "gantt-dependencies · python · plotnine · anyplot.ai"
n = len(title)
title_fontsize = max(round(12 * 67 / n) if n > 67 else 12, 8)

plot = (
    ggplot()
    # Task bars and group aggregate bars: the critical path is opaque and taller
    + geom_rect(
        data=rows,
        mapping=aes(xmin="start", xmax="end", ymin="ymin", ymax="ymax", fill="phase", alpha="kind"),
        color=None,
    )
    # Dependency connectors: one path per link, the arrowhead at the successor's start
    + geom_path(
        data=links,
        mapping=aes(x="x", y="y", group="link", color="dependency", size="dependency"),
        arrow=arrow(angle=25, length=0.06, type="open"),
        lineend="butt",
    )
    + geom_point(
        data=milestones, mapping=aes(x="x", y="y", shape="marker"), size=2, color=MILESTONE_RED, fill=MILESTONE_RED
    )
    # Scales
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=phases, name=GROUP)
    + scale_alpha_manual(values={"group": 0.85, "critical": 1.0, "other": 0.5}, guide=None)
    + scale_color_manual(values={"Critical path": INK, "Other link": INK_SOFT}, name="Dependency")
    + scale_size_manual(values={"Critical path": 0.7, "Other link": 0.4}, name="Dependency")
    + scale_shape_manual(values={"Phase milestone": "D"}, name="Marker")
    + scale_y_continuous(breaks=rows["y"].tolist(), labels=rows["label"].tolist(), trans="reverse")
    + scale_x_datetime(
        date_breaks="1 week",
        date_labels="%b %d",
        limits=(rows["start"].min() - timedelta(days=3), rows["end"].max() + timedelta(days=3)),
    )
    # Labels
    + labs(
        title=title,
        subtitle="Opaque, taller bars and bold arrows = critical path  |  faded bars and thin arrows = other tasks",
        x=f"Date ({df[START].min().year})",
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
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.2, alpha=0.15),
        axis_line=element_line(color=INK_SOFT),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
