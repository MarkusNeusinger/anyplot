"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome — Imprint palette tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: dependency types of the plot type, each with its label, Imprint color and line style
DEPENDENCY_STYLES = {
    "FS": ("Finish-to-Start", IMPRINT_PALETTE[4], "solid"),
    "SS": ("Start-to-Start", IMPRINT_PALETTE[5], "dashed"),
    "FF": ("Finish-to-Finish", IMPRINT_PALETTE[6], "dotted"),
}

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on
DEP_TYPES = "Dependency types"  # role: dependency_types

# Data: replace this block with your own table (links as ";"-separated lists), for example df = pd.read_csv("project.csv")
df = pd.DataFrame(
    [
        ("Gather Requirements", "2024-01-01", "2024-01-08", "Requirements", "", ""),
        ("Stakeholder Interviews", "2024-01-03", "2024-01-10", "Requirements", "Gather Requirements", "SS"),
        ("Document Specs", "2024-01-10", "2024-01-17", "Requirements", "Stakeholder Interviews", "FS"),
        ("Architecture Design", "2024-01-17", "2024-01-27", "Design", "Document Specs", "FS"),
        ("UI/UX Mockups", "2024-01-20", "2024-01-30", "Design", "Document Specs", "FS"),
        ("Database Schema", "2024-01-22", "2024-01-31", "Design", "Architecture Design", "SS"),
        ("Backend API", "2024-01-31", "2024-02-21", "Development", "Database Schema;Architecture Design", "FS;FS"),
        ("Frontend Components", "2024-01-30", "2024-02-18", "Development", "UI/UX Mockups", "FS"),
        ("Integration", "2024-02-18", "2024-02-28", "Development", "Backend API;Frontend Components", "FF;FS"),
        ("Unit Testing", "2024-02-10", "2024-02-24", "Testing", "Backend API", "SS"),
        ("Integration Testing", "2024-02-28", "2024-03-08", "Testing", "Integration", "FS"),
        ("User Acceptance", "2024-03-08", "2024-03-15", "Testing", "Integration Testing", "FS"),
    ],
    columns=[TASK, START, END, GROUP, DEPENDS_ON, DEP_TYPES],
)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
groups = list(df[GROUP].unique())
group_colors = dict(zip(groups, IMPRINT_PALETTE))

# One header row per group (aggregate span) above its tasks, listed top to bottom
rows = []
for group in groups:
    members = df[df[GROUP] == group].sort_values(START, kind="stable")
    rows.append({TASK: group, START: members[START].min(), END: members[END].max(), GROUP: group, "header": True})
    rows.extend({**m, "header": False} for m in members[[TASK, START, END, GROUP]].to_dict("records"))
rows = pd.DataFrame(rows)
n_rows = len(rows)
rows["y"] = n_rows - 1 - rows.index
rows["duration"] = (rows[END] - rows[START]).dt.days
headers = rows[rows["header"]]
tasks = rows[~rows["header"]]
by_task = rows[~rows[TASK].duplicated()].set_index(TASK)
y_of = by_task["y"]
start_of = by_task[START]
end_of = by_task[END]

x_min = rows[START].min()
x_max = rows[END].max()
pad_left = pd.Timedelta(days=22)
label_gap = pd.Timedelta(days=3)

# Occupied spans per row in days from x_min: bars plus the text beside them
rows["s"] = (rows[START] - x_min).dt.total_seconds() / 86400
rows["e"] = (rows[END] - x_min).dt.total_seconds() / 86400
occupied = {}
for _, r in rows.iterrows():
    gap_days = label_gap.days
    if r["header"]:
        occupied[r["y"]] = [(r["s"], r["e"]), (r["e"] + gap_days, r["e"] + gap_days + 1.4 * len(str(r[TASK])))]
    else:
        occupied[r["y"]] = [(r["s"], r["e"]), (r["s"] - gap_days - 1.0 * len(str(r[TASK])), r["s"] - gap_days)]
by_task = rows[~rows[TASK].duplicated()].set_index(TASK)
start_d = by_task["s"]
end_d = by_task["e"]

# Dependency arrows: elbow routes that leave the predecessor's bar end their type names, drop through a
# vertical lane chosen to miss other rows' bars and labels, run along the gap above the successor and enter its bar
path_rows = []
link_id = 0
for _, item in df[df[DEPENDS_ON].notna() & (df[DEPENDS_ON] != "")].iterrows():
    preds = str(item[DEPENDS_ON]).split(";")
    kinds = (str(item[DEP_TYPES]).split(";") if pd.notna(item[DEP_TYPES]) else []) + [
        next(iter(DEPENDENCY_STYLES))
    ] * len(preds)
    for pred, kind in zip(preds, kinds):
        if pred not in y_of.index or item[TASK] not in y_of.index:
            continue  # a link to a task that is not in the table is not drawn
        y_p, y_s = y_of[pred], y_of[item[TASK]]
        x_from = start_d[pred] if kind.startswith("S") else end_d[pred]
        x_to = end_d[item[TASK]] if kind.endswith("F") else start_d[item[TASK]]
        x_b = x_to + 2 if kind.endswith("F") else x_to - 2
        y_gap = y_s + 0.5 if y_s < y_p else y_s - 0.5
        between = [y for y in occupied if min(y_p, y_s) < y < max(y_p, y_s)]
        best_cost, x_a = None, x_from + 2
        for x_try in np.arange(x_from - 14, x_from + 14.01, 0.5):
            cost = 0.05 * abs(x_try - x_from)
            cost += 10 * sum(any(lo - 0.8 < x_try < hi + 0.8 for lo, hi in occupied[y]) for y in between)
            cost += 10 * any(lo - 0.8 < x_try < hi + 0.8 for lo, hi in occupied[y_p][1:])
            if x_try < -pad_left.days + 2:
                cost += 100
            if best_cost is None or cost < best_cost:
                best_cost, x_a = cost, x_try
        inside = start_d[pred] <= x_a <= end_d[pred]
        points = ([] if inside else [(x_from, y_p)]) + [(x_a, y_p), (x_a, y_gap), (x_b, y_gap), (x_b, y_s), (x_to, y_s)]
        for x_day, y_val in points:
            path_rows.append(
                {
                    "x": x_min + pd.Timedelta(days=float(x_day)),
                    "y": y_val,
                    "link_id": link_id,
                    "kind": kind,
                    "link": f"{pred} → {item[TASK]}",
                }
            )
        link_id += 1
arrows = pd.DataFrame(path_rows, columns=["x", "y", "link_id", "kind", "link"])
arrows["xend"] = arrows.groupby("link_id")["x"].shift(-1)
arrows["yend"] = arrows.groupby("link_id")["y"].shift(-1)
arrows["final"] = arrows.groupby("link_id")["x"].transform(
    lambda col: pd.Series(col.index == col.index[-2], index=col.index)
)
arrows = arrows.dropna(subset=["xend"])

plot = ggplot()

# Alternating phase bands without outlines
for i, group in enumerate(groups):
    ys = rows.loc[rows[GROUP] == group, "y"]
    band = pd.DataFrame(
        [
            {
                "xmin": x_min - pad_left,
                "xmax": x_max + pd.Timedelta(days=12),
                "ymin": ys.min() - 0.5,
                "ymax": ys.max() + 0.5,
            }
        ]
    )
    band_fill = ("#EDECEA" if THEME == "light" else ELEVATED_BG) if i % 2 == 0 else PAGE_BG
    plot += geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=band,
        fill=band_fill,
        alpha=0.8,
        size=0,
        color=band_fill,
    )

# Group header bars (aggregate span) and task bars, thinner than the row pitch so rows keep a gap
plot += geom_segment(
    aes(x=START, xend=END, y="y", yend="y"),
    data=headers,
    size=6,
    color=INK,
    alpha=0.92,
    tooltips=layer_tooltips().title(f"@{TASK}").line(f"@{START} — @{END}").line("Duration: @duration days"),
)
plot += geom_segment(
    aes(x=START, xend=END, y="y", yend="y", color=GROUP),
    data=tasks,
    size=5,
    alpha=0.9,
    tooltips=layer_tooltips()
    .title(f"@{TASK}")
    .line(f"@{START} — @{END}")
    .line(f"{GROUP}: @{GROUP}")
    .line("Duration: @duration days"),
    show_legend=False,
)
plot += scale_color_manual(values=list(group_colors.values()), breaks=groups)

# Dependency arrows: one color and one line style per type
for kind, (label, color, line_style) in DEPENDENCY_STYLES.items():
    of_kind = arrows[arrows["kind"] == kind]
    if of_kind.empty:
        continue
    for is_final in (False, True):
        plot += geom_segment(
            aes(x="x", xend="xend", y="y", yend="yend"),
            data=of_kind[of_kind["final"] == is_final],
            size=1.1,
            color=color,
            linetype=line_style,
            alpha=0.9,
            arrow=arrow(angle=25, length=6, type="closed") if is_final else None,
            tooltips=layer_tooltips().line("@link").line(f"Type: {label}"),
        )

# Labels: phase names right of the header bars, task names left of the task bars
plot += geom_text(
    aes(x="label_x", y="y", label=TASK),
    data=headers.assign(label_x=headers[END] + label_gap),
    hjust=0,
    size=5,
    fontface="bold",
    color=INK,
)
plot += geom_text(
    aes(x="label_x", y="y", label=TASK),
    data=tasks.assign(label_x=tasks[START] - label_gap),
    hjust=1,
    size=4,
    color=INK_SOFT,
)

# Dependency legend below the last row: color and line style per type
legend_x = x_max - pd.Timedelta(days=12)
legend_xend = legend_x + pd.Timedelta(days=5)
legend_text_x = legend_xend + pd.Timedelta(days=1)
used_kinds = [kind for kind in DEPENDENCY_STYLES if kind in set(arrows["kind"])]
legend_ys = [-1.4 - 0.7 * i for i in range(len(used_kinds))]
plot += geom_text(
    aes(x="x", y="y", label="label"),
    data=pd.DataFrame([{"x": legend_x, "y": -0.7, "label": "Dependencies:"}]),
    hjust=0,
    size=4,
    fontface="bold",
    color=INK,
)
for kind, legend_y in zip(used_kinds, legend_ys):
    label, color, line_style = DEPENDENCY_STYLES[kind]
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="y"),
        data=pd.DataFrame([{"x": legend_x, "xend": legend_xend, "y": legend_y}]),
        size=1.5,
        color=color,
        linetype=line_style,
        arrow=arrow(angle=25, length=6, type="closed"),
    )
    plot += geom_text(
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame([{"x": legend_text_x, "y": legend_y, "label": label}]),
        hjust=0,
        size=4,
        color=INK_SOFT,
    )

# Scales and labels
x_breaks = pd.date_range(start=x_min, end=x_max + pd.Timedelta(days=10), freq="W-MON").tolist()
plot += scale_x_datetime(format="%b %d", limits=[x_min - pad_left, x_max + pd.Timedelta(days=12)], breaks=x_breaks)
plot += scale_y_continuous(
    breaks=[], labels=[], expand=[0, 0], limits=[min(legend_ys, default=-0.7) - 0.6, n_rows - 0.5]
)
plot += labs(
    x=f"Project timeline ({x_min.year})",
    y="",
    title="gantt-dependencies · python · letsplot · anyplot.ai",
    subtitle="Software development lifecycle — task dependencies across phases",
)

# Theme — canvas 800×450, saved at scale=4 → 3200×1800 px
plot += theme_minimal()
plot += theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    axis_title_x=element_text(size=12, color=INK_SOFT),
    axis_title_y=element_blank(),
    axis_text_x=element_text(size=10, angle=45, color=INK_SOFT),
    axis_text_y=element_blank(),
    plot_title=element_text(size=16, face="bold", color=INK),
    plot_subtitle=element_text(size=13, color=INK_SOFT),
    panel_grid_major_y=element_blank(),
    panel_grid_minor=element_blank(),
    panel_grid_major_x=element_line(color=GRID, size=0.3),
    panel_border=element_blank(),
    plot_margin=[20, 15, 15, 80],
)
plot += ggsize(800, 450)

# Save — PNG at scale=4 (3200×1800) + interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
