""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys
import time
from pathlib import Path


# Prevent this file from shadowing the installed bokeh package
_this = str(Path(__file__).parent.resolve())
sys.path = [p for p in sys.path if p not in ("", _this)]

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, LabelSet, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette + theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — positions 1-4 for 4 project phases
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "task"  # role: task
START = "start"  # role: start
END = "end"  # role: end
GROUP = "group"  # role: group
DEPENDS_ON = "depends_on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
df = pd.DataFrame(
    [
        # Requirements phase
        ("Requirements Gathering", "2026-01-06", "2026-01-10", "Requirements", ""),
        ("Stakeholder Review", "2026-01-13", "2026-01-15", "Requirements", "Requirements Gathering"),
        ("Requirements Sign-off", "2026-01-16", "2026-01-17", "Requirements", "Stakeholder Review"),
        # Design phase
        ("System Architecture", "2026-01-20", "2026-01-24", "Design", "Requirements Sign-off"),
        ("Database Design", "2026-01-27", "2026-01-30", "Design", "System Architecture"),
        ("UI/UX Design", "2026-01-27", "2026-01-31", "Design", "System Architecture"),
        # Development phase
        ("Backend Core", "2026-02-03", "2026-02-14", "Development", "Database Design"),
        ("Frontend Core", "2026-02-03", "2026-02-12", "Development", "UI/UX Design"),
        ("API Integration", "2026-02-17", "2026-02-21", "Development", "Backend Core; Frontend Core"),
        # Testing phase
        ("Unit Testing", "2026-02-17", "2026-02-21", "Testing", "Backend Core"),
        ("Integration Testing", "2026-02-24", "2026-02-28", "Testing", "API Integration; Unit Testing"),
        ("User Acceptance", "2026-03-03", "2026-03-07", "Testing", "Integration Testing"),
    ],
    columns=[TASK, START, END, GROUP, DEPENDS_ON],
)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
df["duration"] = (df[END] - df[START]).dt.days
row_of = {name: idx for idx, name in enumerate(df[TASK])}

# Predecessors per task: the depends_on cell's task names, split at ";"; an empty or missing cell names none
deps_of = {
    task: [name.strip() for name in cell.split(";") if name.strip()] if isinstance(cell, str) else []
    for task, cell in zip(df[TASK], df[DEPENDS_ON], strict=True)
}

# Critical path — forward/backward pass through the dependency graph
successors = {name: [] for name in df[TASK]}
for _, row in df.iterrows():
    for dep in deps_of[row[TASK]]:
        if dep in successors:
            successors[dep].append(row[TASK])

lp_to = {}
for _, row in df.iterrows():
    known = [lp_to[dep] for dep in deps_of[row[TASK]] if dep in lp_to]
    lp_to[row[TASK]] = (max(known) if known else 0) + row["duration"]

lp_from = {}
for _, row in df.sort_values(END, ascending=False).iterrows():
    nxt = [lp_from[s] for s in successors[row[TASK]] if s in lp_from]
    lp_from[row[TASK]] = row["duration"] + (max(nxt) if nxt else 0)

max_lp = max(lp_to.values())
critical_tasks = {t for t in lp_to if lp_to[t] + lp_from[t] - df.loc[row_of[t], "duration"] == max_lp}

# Imprint palette positions in order, one per project phase
groups = list(df[GROUP].unique())
group_colors = dict(zip(groups, IMPRINT_PALETTE, strict=False))

# Group aggregate span bars
group_spans = {
    g: {"first": df.loc[df[GROUP] == g, START].min(), "last": df.loc[df[GROUP] == g, END].max()} for g in groups
}

# Y-positions: group header row then indented task rows
y_positions = {}
group_y = {}
y_labels = []
y_is_group = []
current_y = 0

for group in groups:
    group_y[group] = current_y
    y_labels.append((current_y, group))
    y_is_group.append(True)
    current_y += 1
    for task in df.loc[df[GROUP] == group, TASK]:
        y_positions[task] = current_y
        y_labels.append((current_y, f"   {task}"))
        y_is_group.append(False)
        current_y += 1

max_y = current_y

# Title — 48 chars < 67 char baseline, no scaling needed → 50pt
title_text = "gantt-dependencies · python · bokeh · anyplot.ai"
n_title = len(title_text)
title_fs = f"{max(34, round(50 * 67 / n_title))}pt" if n_title > 67 else "50pt"

# Figure — 3200×1800 landscape canvas (hard rule)
p = figure(
    width=3200,
    height=1800,
    x_axis_type="datetime",
    y_range=(max_y + 0.5, -0.5),
    title=title_text,
    x_axis_label="Date (2026)",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=60,
    min_border_top=110,
    min_border_right=60,
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = title_fs
p.title.text_color = INK
p.title.text_font_style = "bold"

p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.visible = False

p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.xgrid.grid_line_dash = [6, 4]
p.ygrid.grid_line_alpha = 0.0

# Alternating row bands (theme-adaptive subtle tint)
for i in range(max_y):
    if i % 2 == 0:
        p.add_layout(
            BoxAnnotation(
                bottom=i - 0.5, top=i + 0.5, fill_color=INK, fill_alpha=0.04, level="underlay", line_color=None
            )
        )

# Group aggregate span bars (semi-transparent)
group_renderers = {}
for group in groups:
    span = group_spans[group]
    y = group_y[group]
    src = ColumnDataSource(data={"y": [y], "left": [span["first"]], "right": [span["last"]]})
    r = p.hbar(y="y", left="left", right="right", height=0.7, color=group_colors[group], alpha=0.2, source=src)
    group_renderers[group] = r

# Task bars — per-group renderers so legend swatches show full-saturation phase colors
group_task_renderers = {}
for group in groups:
    gdf = df[df[GROUP] == group]
    gys, glefts, grights = [], [], []
    gnames, ggroups, gstarts, gends, gdurations, gdeps, gcrit = [], [], [], [], [], [], []
    for _, row in gdf.iterrows():
        gys.append(y_positions[row[TASK]])
        glefts.append(row[START])
        grights.append(row[END])
        gnames.append(row[TASK])
        ggroups.append(row[GROUP])
        gstarts.append(row[START].strftime("%b %d, %Y"))
        gends.append(row[END].strftime("%b %d, %Y"))
        gdurations.append(f"{row['duration']} days")
        deps = deps_of[row[TASK]]
        gdeps.append(", ".join(deps) if deps else "None")
        gcrit.append("★ Critical Path" if row[TASK] in critical_tasks else "")
    gsrc = ColumnDataSource(
        data={
            "y": gys,
            "left": glefts,
            "right": grights,
            "task_name": gnames,
            "group_name": ggroups,
            "start_str": gstarts,
            "end_str": gends,
            "duration": gdurations,
            "dependencies": gdeps,
            "critical": gcrit,
        }
    )
    gr = p.hbar(
        y="y",
        left="left",
        right="right",
        height=0.5,
        fill_color=group_colors[group],
        fill_alpha=0.9,
        line_color=PAGE_BG,
        line_width=1,
        source=gsrc,
    )
    group_task_renderers[group] = gr

# Critical path border overlay (dark outline on critical tasks)
for _, row in df.iterrows():
    if row[TASK] in critical_tasks:
        y = y_positions[row[TASK]]
        src = ColumnDataSource(data={"y": [y], "left": [row[START]], "right": [row[END]]})
        p.hbar(y="y", left="left", right="right", height=0.54, fill_alpha=0, line_color=INK, line_width=5, source=src)

# Dependency arrows — improved visibility for non-critical (theme-adaptive INK_SOFT)
crit_arrow_xs, crit_arrow_ys = [], []
norm_arrow_xs, norm_arrow_ys = [], []
crit_head_xs, crit_head_ys = [], []
norm_head_xs, norm_head_ys = [], []

for _, row in df.iterrows():
    task_name = row[TASK]
    task_y = y_positions[task_name]
    task_start_ms = row[START].value / 1e6
    is_task_critical = task_name in critical_tasks

    for dep_name in deps_of[task_name]:
        if dep_name in row_of:
            dep_row = df.iloc[row_of[dep_name]]
            dep_end_ms = dep_row[END].value / 1e6
            dep_y = y_positions[dep_name]
            is_crit_dep = is_task_critical and dep_name in critical_tasks

            h_offset = 1.0 * 24 * 60 * 60 * 1000
            if task_y != dep_y:
                mid_x = dep_end_ms + h_offset
                xs = [dep_end_ms, mid_x, mid_x, task_start_ms]
                ys = [dep_y, dep_y, task_y, task_y]
            else:
                xs = [dep_end_ms, task_start_ms]
                ys = [dep_y, task_y]

            arrow_size = 3.5 * 24 * 60 * 60 * 1000
            hxs = [task_start_ms - arrow_size, task_start_ms, task_start_ms - arrow_size]
            hys = [task_y - 0.18, task_y, task_y + 0.18]

            if is_crit_dep:
                crit_arrow_xs.append(xs)
                crit_arrow_ys.append(ys)
                crit_head_xs.append(hxs)
                crit_head_ys.append(hys)
            else:
                norm_arrow_xs.append(xs)
                norm_arrow_ys.append(ys)
                norm_head_xs.append(hxs)
                norm_head_ys.append(hys)

dep_renderer = None
if norm_arrow_xs:
    dep_renderer = p.multi_line(xs=norm_arrow_xs, ys=norm_arrow_ys, line_color=INK_SOFT, line_width=3, line_alpha=0.8)
    p.patches(xs=norm_head_xs, ys=norm_head_ys, fill_color=INK_SOFT, fill_alpha=0.8, line_color=INK_SOFT, line_width=1)

crit_dep_renderer = None
if crit_arrow_xs:
    crit_dep_renderer = p.multi_line(xs=crit_arrow_xs, ys=crit_arrow_ys, line_color=INK, line_width=4, line_alpha=0.9)
    p.patches(xs=crit_head_xs, ys=crit_head_ys, fill_color=INK, fill_alpha=0.9, line_color=INK, line_width=1)

# Custom y-axis labels via LabelSet (reduced left padding: 12 days vs previous 14)
group_label_ys, group_label_texts = [], []
task_label_ys, task_label_texts = [], []

for (y, label), is_group in zip(y_labels, y_is_group, strict=True):
    if is_group:
        group_label_ys.append(y)
        group_label_texts.append(label)
    else:
        task_label_ys.append(y)
        task_label_texts.append(label)

label_x = df[START].min() - pd.Timedelta(days=1)

p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource(
            data={"y": group_label_ys, "text": group_label_texts, "x": [label_x] * len(group_label_ys)}
        ),
        text_font_size="34pt",
        text_font_style="bold",
        text_align="right",
        x_offset=-10,
        text_baseline="middle",
        text_color=INK,
    )
)

p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=ColumnDataSource(
            data={"y": task_label_ys, "text": task_label_texts, "x": [label_x] * len(task_label_ys)}
        ),
        text_font_size="32pt",
        text_align="right",
        x_offset=-10,
        text_baseline="middle",
        text_color=INK_SOFT,
    )
)

# X range — 12-day left padding (reduced from 14) to minimise unused canvas space
x_min = df[START].min() - pd.Timedelta(days=18)
x_max = df[END].max() + pd.Timedelta(days=2)
p.x_range.start = x_min
p.x_range.end = x_max

# Legend — use full-opacity task-bar renderers so swatches show full-saturation phase colors
legend_items = []
for group in groups:
    legend_items.append(LegendItem(label=group, renderers=[group_task_renderers[group]]))
if dep_renderer:
    legend_items.append(LegendItem(label="Dependency", renderers=[dep_renderer]))
if crit_dep_renderer:
    legend_items.append(LegendItem(label="Critical Path", renderers=[crit_dep_renderer]))

legend = Legend(
    items=legend_items,
    location="top_right",
    label_text_font_size="32pt",
    label_text_color=INK_SOFT,
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    spacing=12,
    padding=20,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
    border_line_color=INK_SOFT,
    border_line_width=1,
)
p.add_layout(legend)

# Hover tool for interactive HTML
hover = HoverTool(
    renderers=list(group_task_renderers.values()),
    tooltips=[
        (TASK, "@task_name"),
        (GROUP, "@group_name"),
        ("Start", "@start_str"),
        ("End", "@end_str"),
        ("Duration", "@duration"),
        ("Dependencies", "@dependencies"),
        ("Status", "@critical"),
    ],
)
p.add_tools(hover)

# Save interactive HTML
output_file(f"plot-{THEME}.html", title=title_text)
save(p)

# Save PNG via headless Chrome (Selenium + CDP for exact 3200×1800 viewport)
W, H = 3200, 1800
opts = Options()
for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--hide-scrollbars"):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
