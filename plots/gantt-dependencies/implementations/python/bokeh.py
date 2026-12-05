""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 91/100 | Updated: 2026-12-05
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
from bokeh.models import Arrow, BoxAnnotation, ColumnDataSource, HoverTool, LabelSet, Legend, LegendItem, NormalHead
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

# Constants
DEPENDENCY_NAMES = {"FS": "Finish-to-start", "SS": "Start-to-start", "FF": "Finish-to-finish", "SF": "Start-to-finish"}
DEPENDENCY_DASH = {"FS": "solid", "SS": "dashed", "FF": "dotted", "SF": "dashdot"}
# Per type: (link leaves the predecessor's start, link enters the successor's start)
DEPENDENCY_ENDS = {"FS": (False, True), "SS": (True, True), "FF": (False, False), "SF": (True, False)}
DEFAULT_DEPENDENCY = "FS"  # the spec's default when a type is not given

# Columns: set these to your table's column names
TASK = "task"  # role: task
START = "start"  # role: start
END = "end"  # role: end
GROUP = "group"  # role: group
DEPENDS_ON = "depends_on"  # role: depends_on
DEPENDENCY_TYPES = "dependency_types"  # role: dependency_types

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
df = pd.DataFrame(
    [
        # Requirements phase
        ("Requirements Gathering", "2026-01-06", "2026-01-10", "Requirements", "", ""),
        ("Stakeholder Review", "2026-01-13", "2026-01-15", "Requirements", "Requirements Gathering", "FS"),
        ("Requirements Sign-off", "2026-01-16", "2026-01-17", "Requirements", "Stakeholder Review", "FS"),
        # Design phase
        ("System Architecture", "2026-01-20", "2026-01-24", "Design", "Requirements Sign-off", "FS"),
        ("Database Design", "2026-01-27", "2026-01-30", "Design", "System Architecture", "FS"),
        ("UI/UX Design", "2026-01-28", "2026-01-31", "Design", "Database Design", "SS"),
        # Development phase
        ("Backend Core", "2026-02-03", "2026-02-14", "Development", "Database Design", "FS"),
        ("Frontend Core", "2026-02-03", "2026-02-12", "Development", "UI/UX Design", "FS"),
        ("API Integration", "2026-02-17", "2026-02-21", "Development", "Backend Core; Frontend Core", "FS; FS"),
        # Testing phase
        ("Unit Testing", "2026-02-17", "2026-02-21", "Testing", "Backend Core", "FS"),
        ("Integration Testing", "2026-02-24", "2026-02-28", "Testing", "API Integration; Unit Testing", "FS; FS"),
        ("User Acceptance", "2026-03-03", "2026-03-07", "Testing", "Integration Testing", "FS"),
    ],
    columns=[TASK, START, END, GROUP, DEPENDS_ON, DEPENDENCY_TYPES],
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

# Dependency type per predecessor, in the same order; a missing column, cell or entry means finish-to-start
type_cells = df[DEPENDENCY_TYPES] if DEPENDENCY_TYPES in df.columns else [None] * len(df)
types_of = {}
for task, cell in zip(df[TASK], type_cells, strict=True):
    raw = [kind.strip().upper() for kind in cell.split(";")] if isinstance(cell, str) else []
    types_of[task] = [
        raw[i] if i < len(raw) and raw[i] in DEPENDENCY_NAMES else DEFAULT_DEPENDENCY for i in range(len(deps_of[task]))
    ]
fs_deps_of = {
    task: [dep for dep, kind in zip(deps_of[task], types_of[task], strict=True) if kind == DEFAULT_DEPENDENCY]
    for task in deps_of
}

# Critical path — forward/backward pass through the finish-to-start chain
successors = {name: [] for name in df[TASK]}
for _, row in df.iterrows():
    for dep in fs_deps_of[row[TASK]]:
        if dep in successors:
            successors[dep].append(row[TASK])

lp_to = {}
for _, row in df.iterrows():
    known = [lp_to[dep] for dep in fs_deps_of[row[TASK]] if dep in lp_to]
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
        deps = [f"{dep} ({kind})" for dep, kind in zip(deps_of[row[TASK]], types_of[row[TASK]], strict=True)]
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

# X range — the left padding holds the row labels
x_min = df[START].min() - pd.Timedelta(days=18)
x_max = df[END].max() + pd.Timedelta(days=2)
p.x_range.start = x_min
p.x_range.end = x_max

# Dependency connectors — elbow routes whose vertical leg avoids other bars, arrowheads and legs
DAY_MS = 24 * 60 * 60 * 1000
HEAD_PX = 26
px_per_ms = (3200 - 120) / ((x_max - x_min).value / 1e6)
head_ms = HEAD_PX / px_per_ms
STUB_MS = 0.4 * DAY_MS  # first leg leaving a bar edge
APPROACH_MS = 1.7 * head_ms  # last leg into a bar edge, longer than its arrowhead
CLEAR_MS = 0.2 * DAY_MS  # distance a vertical leg keeps from bars and arrowheads
EDGE_DY = 0.14  # non-FS links attach off the row centre, so they never share a segment with an FS link

start_ms = {t: s.value / 1e6 for t, s in zip(df[TASK], df[START], strict=True)}
end_ms = {t: e.value / 1e6 for t, e in zip(df[TASK], df[END], strict=True)}
bar_span = {y_positions[t]: (start_ms[t], end_ms[t]) for t in df[TASK]}
bar_span.update({group_y[g]: (s["first"].value / 1e6, s["last"].value / 1e6) for g, s in group_spans.items()})

links = []
for succ in df[TASK]:
    for pred, kind in zip(deps_of[succ], types_of[succ], strict=True):
        if pred not in row_of:
            continue
        yp, ys = y_positions[pred], y_positions[succ]
        side = 1 if ys >= yp else -1
        is_fs = kind == DEFAULT_DEPENDENCY
        from_start, to_start = DEPENDENCY_ENDS[kind]
        dy = 0.0 if is_fs else EDGE_DY
        links.append(
            {
                "key": "critical" if is_fs and pred in critical_tasks and succ in critical_tasks else kind,
                "out_x": start_ms[pred] if from_start else end_ms[pred],
                "out_dir": -1 if from_start else 1,
                "in_x": start_ms[succ] if to_start else end_ms[succ],
                "in_dir": 1 if to_start else -1,
                "y0": yp + side * dy,
                "y1": ys - side * dy,
                "gap_y": ys - side * 0.5,
            }
        )

heads = [
    (
        lk["y1"],
        min(lk["in_x"], lk["in_x"] - lk["in_dir"] * head_ms),
        max(lk["in_x"], lk["in_x"] - lk["in_dir"] * head_ms),
    )
    for lk in links
]
legs = []


def leg_hits(x, ya, yb):
    lo, hi = min(ya, yb), max(ya, yb)
    hits = sum(1 for r, (left, right) in bar_span.items() if lo < r < hi and left - CLEAR_MS <= x <= right + CLEAR_MS)
    hits += sum(1 for hy, hl, hr in heads if lo - 0.2 <= hy <= hi + 0.2 and hl - CLEAR_MS <= x <= hr + CLEAR_MS)
    hits += sum(1 for lx, la, lb in legs if la < hi + 0.2 and lb > lo - 0.2 and abs(lx - x) < 0.45 * DAY_MS)
    return hits


routes = {}
for lk in links:
    out_x, in_x, y0, y1 = lk["out_x"], lk["in_x"], lk["y0"], lk["y1"]
    lows = [out_x + STUB_MS] if lk["out_dir"] == 1 else []
    highs = [out_x - STUB_MS] if lk["out_dir"] == -1 else []
    (highs if lk["in_dir"] == 1 else lows).append(in_x - lk["in_dir"] * APPROACH_MS)
    lo = max(lows) if lows else min(highs) - 3 * DAY_MS
    hi = min(highs) if highs else max(lows) + 3 * DAY_MS
    if lo <= hi:
        # One vertical leg: try candidates from the successor side outward, keep the one that hits least
        steps = int((hi - lo) / (0.25 * DAY_MS)) + 1
        candidates = [hi - i * (hi - lo) / max(steps - 1, 1) for i in range(steps)]
        if lk["in_dir"] == -1:
            candidates.reverse()
        x = min(candidates, key=lambda c: leg_hits(c, y0, y1))
        xs, ys = [out_x, x, x], [y0, y0, y1]
        legs.append((x, min(y0, y1), max(y0, y1)))
    else:
        # No room between the edges: step out, run along the gap above the successor row, step back in
        a, b = out_x + lk["out_dir"] * STUB_MS, in_x - lk["in_dir"] * APPROACH_MS
        xs, ys = [out_x, a, a, b, b], [y0, y0, lk["gap_y"], lk["gap_y"], y1]
        legs += [(a, min(y0, lk["gap_y"]), max(y0, lk["gap_y"])), (b, min(y1, lk["gap_y"]), max(y1, lk["gap_y"]))]
    route = routes.setdefault(lk["key"], {"xs": [], "ys": [], "x0": [], "y0": [], "x1": [], "y1": []})
    route["xs"].append(xs)
    route["ys"].append(ys)
    route["x0"].append(xs[-1])
    route["y0"].append(y1)
    route["x1"].append(in_x)
    route["y1"].append(y1)

# One renderer per style: the legs as a multi_line, the last leg as a bokeh Arrow with a NormalHead
link_renderers = {}
for key in ["critical", *DEPENDENCY_NAMES]:
    if key not in routes:
        continue
    color, width, alpha = (INK, 4, 0.95) if key == "critical" else (INK_SOFT, 3, 0.85)
    dash = "solid" if key == "critical" else DEPENDENCY_DASH[key]
    route = routes[key]
    link_renderers[key] = p.multi_line(
        xs=route["xs"], ys=route["ys"], line_color=color, line_width=width, line_alpha=alpha, line_dash=dash
    )
    p.add_layout(
        Arrow(
            end=NormalHead(size=HEAD_PX, fill_color=color, line_color=color, fill_alpha=alpha, line_alpha=alpha),
            x_start="x0",
            y_start="y0",
            x_end="x1",
            y_end="y1",
            source=ColumnDataSource(data={k: route[k] for k in ("x0", "y0", "x1", "y1")}),
            line_color=color,
            line_width=width,
            line_alpha=alpha,
            line_dash=dash,
        )
    )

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

# Legend — use full-opacity task-bar renderers so swatches show full-saturation phase colors
legend_items = []
for group in groups:
    legend_items.append(LegendItem(label=group, renderers=[group_task_renderers[group]]))
for key, renderer in link_renderers.items():
    label = "Critical path" if key == "critical" else DEPENDENCY_NAMES[key]
    legend_items.append(LegendItem(label=label, renderers=[renderer]))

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
