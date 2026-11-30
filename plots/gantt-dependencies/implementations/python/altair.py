"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os
import sys


# Remove script dir from sys.path to prevent self-import (file is named altair.py)
sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.dirname(os.path.abspath(__file__))]

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — positions 1-5 for the 5 project phases
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Amber semantic anchor: "caution" role suits dependency lines (delays propagate)
DEP_COLOR = "#DDCC77"

# Constants
GROUP_MARK = "▸ "  # prefix that sets a group header row apart from its indented task rows

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
# (depends_on holds the predecessor task names, finish-to-start, separated by "; ")
df = pd.DataFrame(
    [
        ("Requirements Gathering", "2024-01-01", "2024-01-15", "Requirements", ""),
        ("Requirements Review", "2024-01-16", "2024-01-22", "Requirements", "Requirements Gathering"),
        ("System Architecture", "2024-01-23", "2024-02-05", "Design", "Requirements Review"),
        ("Database Design", "2024-02-06", "2024-02-15", "Design", "System Architecture"),
        ("UI/UX Design", "2024-02-06", "2024-02-20", "Design", "System Architecture"),
        ("Backend Development", "2024-02-16", "2024-03-20", "Development", "Database Design"),
        ("Frontend Development", "2024-02-21", "2024-03-25", "Development", "UI/UX Design"),
        ("API Integration", "2024-03-21", "2024-04-05", "Development", "Backend Development"),
        ("Unit Testing", "2024-03-26", "2024-04-10", "Testing", "Frontend Development"),
        ("Integration Testing", "2024-04-06", "2024-04-20", "Testing", "API Integration"),
        ("User Acceptance Testing", "2024-04-21", "2024-05-05", "Testing", "Integration Testing"),
        ("Deployment Prep", "2024-05-06", "2024-05-12", "Deployment", "User Acceptance Testing"),
        ("Production Deploy", "2024-05-13", "2024-05-15", "Deployment", "Deployment Prep"),
    ],
    columns=[TASK, START, END, GROUP, DEPENDS_ON],
)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
tid = TASK.translate(ESCAPE)
sid = START.translate(ESCAPE)
eid = END.translate(ESCAPE)
gid = GROUP.translate(ESCAPE)

group_order = list(dict.fromkeys(df[GROUP].dropna()))
group_colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(group_order)}

# Display rows: a header per group (aggregate span) followed by its indented tasks
task_order = []
chart_rows = []
for grp in group_order:
    grp_tasks = df[df[GROUP] == grp]
    header = f"{GROUP_MARK}{grp}"
    task_order.append(header)
    chart_rows.append(
        {TASK: header, START: grp_tasks[START].min(), END: grp_tasks[END].max(), GROUP: grp, "is_group": True}
    )
    for _, r in grp_tasks.iterrows():
        row_label = f"  {r[TASK]}"
        task_order.append(row_label)
        chart_rows.append({TASK: row_label, START: r[START], END: r[END], GROUP: grp, "is_group": False})
chart_df = pd.DataFrame(chart_rows)

# Dependency data: 2 points per arrow (predecessor end → successor start) on the shared row scale
by_task = df.drop_duplicates(TASK).set_index(TASK)
dep_line_rows = []
dep_arrow_rows = []
dep_id = 0
for _, r in df.iterrows():
    preds = [p.strip() for p in (r[DEPENDS_ON] if pd.notna(r[DEPENDS_ON]) else "").split(";") if p.strip()]
    for pred_name in preds:
        if pred_name not in by_task.index:
            continue
        dep_line_rows.append({START: by_task.loc[pred_name, END], TASK: f"  {pred_name}", "link": dep_id})
        dep_line_rows.append({START: r[START], TASK: f"  {r[TASK]}", "link": dep_id})
        dep_arrow_rows.append({START: r[START], TASK: f"  {r[TASK]}"})
        dep_id += 1
dep_line_df = pd.DataFrame(dep_line_rows)
dep_arrow_df = pd.DataFrame(dep_arrow_rows)

# Title — 49 chars, under 67 baseline → use default 16px
title_str = "gantt-dependencies · python · altair · anyplot.ai"
title_fs = round(16 * min(1.0, 67 / len(title_str)))

# Y-axis: conditional bold + larger font for group headers
y_axis = alt.Axis(
    labelFontSize=alt.ExprRef(f"indexof(datum.value, '{GROUP_MARK}') >= 0 ? 18 : 16"),
    labelFontWeight=alt.ExprRef(f"indexof(datum.value, '{GROUP_MARK}') >= 0 ? 'bold' : 'normal'"),
    labelColor=INK_SOFT,
    labelLimit=270,
    ticks=False,
    domain=False,
    labelPadding=8,
)

# Task bars — colored by group, native bottom legend for phases
task_bars = (
    alt.Chart(chart_df[~chart_df["is_group"]])
    .mark_bar(cornerRadius=4)
    .encode(
        x=alt.X(
            sid,
            type="temporal",
            title=f"Project Timeline ({df[START].min().year})",
            axis=alt.Axis(format="%b %d", labelFontSize=16, titleFontSize=14, labelColor=INK_SOFT, titleColor=INK),
        ),
        x2=alt.X2(eid),
        y=alt.Y(tid, type="nominal", sort=task_order, title=None, axis=y_axis),
        color=alt.Color(
            gid,
            type="nominal",
            scale=alt.Scale(domain=group_order, range=[group_colors[g] for g in group_order]),
            legend=alt.Legend(
                orient="bottom",
                direction="horizontal",
                title=None,
                labelFontSize=16,
                symbolSize=280,
                symbolType="square",
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                padding=8,
                labelColor=INK_SOFT,
                cornerRadius=4,
            ),
        ),
        tooltip=[
            alt.Tooltip(tid, type="nominal", title=TASK),
            alt.Tooltip(sid, type="temporal", title=START, format="%Y-%m-%d"),
            alt.Tooltip(eid, type="temporal", title=END, format="%Y-%m-%d"),
            alt.Tooltip(gid, type="nominal", title=GROUP),
        ],
    )
)

# Group summary bars — thin, INK-colored to sit on the structural layer
group_bars = (
    alt.Chart(chart_df[chart_df["is_group"]])
    .mark_bar(cornerRadius=3, size=12, opacity=0.9)
    .encode(
        x=alt.X(sid, type="temporal"),
        x2=alt.X2(eid),
        y=alt.Y(tid, type="nominal", sort=task_order),
        color=alt.value(INK),
        tooltip=[
            alt.Tooltip(tid, type="nominal", title=TASK),
            alt.Tooltip(sid, type="temporal", title=START, format="%Y-%m-%d"),
            alt.Tooltip(eid, type="temporal", title=END, format="%Y-%m-%d"),
        ],
    )
)

# Dependency lines — amber dashed (caution: delays propagate)
dep_lines = (
    alt.Chart(dep_line_df)
    .mark_line(strokeWidth=3.5, opacity=0.9, color=DEP_COLOR, strokeDash=[8, 4])
    .encode(x=alt.X(sid, type="temporal"), y=alt.Y(tid, type="nominal", sort=task_order), detail="link:N")
)

# Arrowheads at successor start — size=300 for clear visibility
arrow_heads = (
    alt.Chart(dep_arrow_df)
    .mark_point(shape="triangle-right", size=300, filled=True, color=DEP_COLOR, opacity=0.95)
    .encode(x=alt.X(sid, type="temporal"), y=alt.Y(tid, type="nominal", sort=task_order))
)

# Dependency label — positioned above the chart area as a subtitle line
dep_label_df = pd.DataFrame(
    [{"x": df[START].min() + (df[END].max() - df[START].min()) / 2, "label": "── ── ▶  Finish-to-start dependency"}]
)
dep_label = (
    alt.Chart(dep_label_df)
    .mark_text(fontSize=14, color=DEP_COLOR, align="right", fontStyle="italic")
    .encode(x=alt.X("x:T", axis=None), text="label:N")
    .properties(width=500, height=22)
)

# Main chart — inner view sized to land within 3200×1800 after vl-convert padding
main = alt.layer(group_bars, task_bars, dep_lines, arrow_heads).properties(
    width=500, height=280, title=alt.Title(title_str, fontSize=title_fs, color=INK, anchor="middle")
)

chart = (
    alt.vconcat(main, dep_label, spacing=2)
    .configure_axisX(grid=True, gridOpacity=0.15, gridDash=[3, 3], gridColor=INK)
    .configure_axisY(grid=False)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        labelFontSize=16,
        symbolSize=280,
        padding=8,
        cornerRadius=4,
    )
    .properties(background=PAGE_BG)
)

# Save PNG then pad to exact 3200×1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Compound chart: scale an overshoot down as a whole (never crop), then centre on the canvas
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
