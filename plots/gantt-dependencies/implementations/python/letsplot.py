"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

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
by_task = rows.drop_duplicates(TASK).set_index(TASK)
y_of = by_task["y"]
start_of = by_task[START]
end_of = by_task[END]

# Dependency arrows, attached to the bar ends their type names
stub = pd.Timedelta(days=1.5)
arrow_rows = []
head_rows = []
for _, item in df[df[DEPENDS_ON].notna() & (df[DEPENDS_ON] != "")].iterrows():
    preds = str(item[DEPENDS_ON]).split(";")
    kinds = (str(item[DEP_TYPES]).split(";") if pd.notna(item[DEP_TYPES]) else []) + [
        next(iter(DEPENDENCY_STYLES))
    ] * len(preds)
    for pred, kind in zip(preds, kinds):
        if pred not in y_of.index or item[TASK] not in y_of.index:
            continue  # a link to a task that is not in the table is not drawn
        x_from = start_of[pred] if kind.startswith("S") else end_of[pred]
        x_to = end_of[item[TASK]] if kind.endswith("F") else start_of[item[TASK]]
        y_from, y_to = y_of[pred], y_of[item[TASK]]
        # Elbow route: stub off the bar end, along the row gap, down beside the target bar, into its edge
        gap_y = y_from + (0.5 if y_to > y_from else -0.5)
        x_out = x_from - stub if kind.startswith("S") else x_from + stub
        x_in = x_to + stub if kind.endswith("F") else x_to - stub
        link = f"{pred} → {item[TASK]}"
        route = [(x_from, y_from), (x_out, y_from), (x_out, gap_y), (x_in, gap_y), (x_in, y_to)]
        arrow_rows.extend({"x": px, "y": py, "kind": kind, "link": link} for px, py in route)
        head_rows.append({"x": x_in, "xend": x_to, "y": y_to, "kind": kind, "link": link})
arrows = pd.DataFrame(arrow_rows, columns=["x", "y", "kind", "link"])
heads = pd.DataFrame(head_rows, columns=["x", "xend", "y", "kind", "link"])

x_min = rows[START].min()
x_max = rows[END].max()
pad_left = pd.Timedelta(days=22)
label_gap = pd.Timedelta(days=3.5)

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
    plot += geom_path(
        aes(x="x", y="y", group="link"),
        data=of_kind,
        size=0.8,
        color=color,
        linetype=line_style,
        alpha=0.9,
        tooltips=layer_tooltips().line("@link").line(f"Type: {label}"),
    )
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="y"),
        data=heads[heads["kind"] == kind],
        size=0.8,
        color=color,
        alpha=0.9,
        arrow=arrow(angle=25, length=8, type="closed"),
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
        size=0.8,
        color=color,
        linetype=line_style,
        arrow=arrow(angle=25, length=8, type="closed"),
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
