""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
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

# Imprint palette: one position per project phase, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Amber semantic anchor: "caution" role suits dependency lines (delays propagate)
DEP_COLOR = "#DDCC77"

# Columns: set these to your table's column names
TASK = "task"  # role: task
START = "start"  # role: start
END = "end"  # role: end
GROUP = "group"  # role: group
PREDECESSOR = "depends_on"  # role: depends_on

# Data: Software development project, finish-to-start dependencies
df = pd.DataFrame(
    {
        TASK: [
            "Requirements Gathering",
            "Requirements Review",
            "System Architecture",
            "Database Design",
            "UI/UX Design",
            "Backend Development",
            "Frontend Development",
            "API Integration",
            "Unit Testing",
            "Integration Testing",
            "User Acceptance Testing",
            "Deployment Prep",
            "Production Deploy",
        ],
        START: pd.to_datetime(
            [
                "2024-01-01",
                "2024-01-16",
                "2024-01-23",
                "2024-02-06",
                "2024-02-06",
                "2024-02-16",
                "2024-02-21",
                "2024-03-21",
                "2024-03-26",
                "2024-04-06",
                "2024-04-21",
                "2024-05-06",
                "2024-05-13",
            ]
        ),
        END: pd.to_datetime(
            [
                "2024-01-15",
                "2024-01-22",
                "2024-02-05",
                "2024-02-15",
                "2024-02-20",
                "2024-03-20",
                "2024-03-25",
                "2024-04-05",
                "2024-04-10",
                "2024-04-20",
                "2024-05-05",
                "2024-05-12",
                "2024-05-15",
            ]
        ),
        GROUP: ["Requirements"] * 2 + ["Design"] * 3 + ["Development"] * 3 + ["Testing"] * 3 + ["Deployment"] * 2,
        PREDECESSOR: [
            None,
            "Requirements Gathering",
            "Requirements Review",
            "System Architecture",
            "System Architecture",
            "Database Design",
            "UI/UX Design",
            "Backend Development",
            "Frontend Development",
            "API Integration",
            "Integration Testing",
            "User Acceptance Testing",
            "Deployment Prep",
        ],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
group_order = list(df[GROUP].unique())
group_colors = [IMPRINT_PALETTE[i] for i in range(len(group_order))]

# Display rows: a header row per group (aggregate span), then its indented tasks
row_order = []
rows = []
for grp in group_order:
    members = df[df[GROUP] == grp]
    row_order.append(grp)
    rows.append({"row": grp, "begin": members[START].min(), "finish": members[END].max(), "phase": grp, "header": True})
    for _, r in members.iterrows():
        label = f"   {r[TASK]}"
        row_order.append(label)
        rows.append({"row": label, "begin": r[START], "finish": r[END], "phase": grp, "header": False})
chart_df = pd.DataFrame(rows)
row_of = {name: f"   {name}" for name in df[TASK]}

# Elbow connectors: stub right from the predecessor's end, vertical run in the gap, into the successor's start
dep_rows = []
dep_id = 0
for _, r in df.dropna(subset=[PREDECESSOR]).iterrows():
    match = df[df[TASK] == r[PREDECESSOR]]
    if match.empty:
        continue
    pred = match.iloc[0]
    x_turn = pred[END] + (r[START] - pred[END]) / 2
    path = [
        (pred[END], row_of[pred[TASK]]),
        (x_turn, row_of[pred[TASK]]),
        (x_turn, row_of[r[TASK]]),
        (r[START], row_of[r[TASK]]),
    ]
    for seq, (x, row) in enumerate(path):
        dep_rows.append({"x": x, "row": row, "dep_id": dep_id, "seq": seq})
    dep_id += 1
dep_df = pd.DataFrame(dep_rows, columns=["x", "row", "dep_id", "seq"])
head_df = dep_df[dep_df["seq"] == 3]

# Dependency key in the empty top-right corner, on the first row
span = df[END].max() - df[START].min()
key_x0 = df[START].min() + span * 0.52
key_x1 = key_x0 + span * 0.07
key_df = pd.DataFrame({"x": [key_x0, key_x1], "row": row_order[0], "seq": [0, 1]})
key_text_df = pd.DataFrame({"x": [key_x1], "row": row_order[0], "label": ["Finish-to-start dependency"]})

# Title: 49 chars, under the 67 baseline, so the default 16 px
title_str = "gantt-dependencies · python · altair · anyplot.ai"
title_fs = round(16 * min(1.0, 67 / len(title_str)))

# Row labels: group headers bold and larger, matched by name (no glyph, so one sans family)
header_list = str(group_order)
y_axis = alt.Axis(
    labelFontSize=alt.ExprRef(f"indexof({header_list}, datum.value) >= 0 ? 11 : 10"),
    labelFontWeight=alt.ExprRef(f"indexof({header_list}, datum.value) >= 0 ? 'bold' : 'normal'"),
    labelColor=INK_SOFT,
    labelLimit=200,
    ticks=False,
    domain=False,
    labelPadding=6,
)
y_row = alt.Y("row", type="nominal", sort=row_order, title=None, axis=y_axis)

task_bars = (
    alt.Chart(chart_df[~chart_df["header"]])
    .mark_bar(cornerRadius=2, size=9)
    .encode(
        x=alt.X(
            "begin",
            type="temporal",
            title="Project Timeline (2024)",
            axis=alt.Axis(
                format="%b %d",
                tickCount={"interval": "week", "step": 4},
                labelFontSize=10,
                titleFontSize=12,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        x2="finish",
        y=y_row,
        color=alt.Color(
            "phase",
            type="nominal",
            title=None,
            scale=alt.Scale(domain=group_order, range=group_colors),
            legend=alt.Legend(
                orient="bottom",
                direction="horizontal",
                labelFontSize=11,
                symbolSize=120,
                symbolType="square",
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                padding=6,
                labelColor=INK_SOFT,
                cornerRadius=3,
            ),
        ),
        tooltip=[
            alt.Tooltip("row", type="nominal", title="Task"),
            alt.Tooltip("begin", type="temporal", title="Start", format="%Y-%m-%d"),
            alt.Tooltip("finish", type="temporal", title="End", format="%Y-%m-%d"),
            alt.Tooltip("phase", type="nominal", title="Phase"),
        ],
    )
)

# Group aggregate bars: thinner, INK-colored, structural layer
group_bars = (
    alt.Chart(chart_df[chart_df["header"]])
    .mark_bar(cornerRadius=2, size=6, opacity=0.9)
    .encode(
        x=alt.X("begin", type="temporal"),
        x2="finish",
        y=y_row,
        color=alt.value(INK),
        tooltip=[
            alt.Tooltip("row", type="nominal", title="Phase"),
            alt.Tooltip("begin", type="temporal", title="Start", format="%Y-%m-%d"),
            alt.Tooltip("finish", type="temporal", title="End", format="%Y-%m-%d"),
        ],
    )
)

dep_lines = (
    alt.Chart(dep_df)
    .mark_line(strokeWidth=1.5, opacity=0.95, color=DEP_COLOR, strokeDash=[5, 3])
    .encode(
        x=alt.X("x", type="temporal"),
        y=alt.Y("row", type="nominal", sort=row_order),
        detail=alt.Detail("dep_id", type="nominal"),
        order=alt.Order("seq", type="quantitative"),
    )
)

# Arrowheads: small, shifted left so the tip lands on the successor's left edge
arrow_heads = (
    alt.Chart(head_df)
    .mark_point(shape="triangle-right", size=70, filled=True, color=DEP_COLOR, opacity=1, dx=-3)
    .encode(x=alt.X("x", type="temporal"), y=alt.Y("row", type="nominal", sort=row_order))
)

key_line = (
    alt.Chart(key_df)
    .mark_line(strokeWidth=1.5, color=DEP_COLOR, strokeDash=[5, 3])
    .encode(
        x=alt.X("x", type="temporal"),
        y=alt.Y("row", type="nominal", sort=row_order),
        order=alt.Order("seq", type="quantitative"),
    )
)
key_head = (
    alt.Chart(key_text_df)
    .mark_point(shape="triangle-right", size=70, filled=True, color=DEP_COLOR, opacity=1, dx=-3)
    .encode(x=alt.X("x", type="temporal"), y=alt.Y("row", type="nominal", sort=row_order))
)
key_label = (
    alt.Chart(key_text_df)
    .mark_text(fontSize=11, color=INK_SOFT, align="left", baseline="middle", dx=8)
    .encode(x=alt.X("x", type="temporal"), y=alt.Y("row", type="nominal", sort=row_order), text="label")
)

chart = (
    alt.layer(group_bars, task_bars, dep_lines, arrow_heads, key_line, key_head, key_label)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=title_fs, color=INK, anchor="middle"),
    )
    .configure_axisX(grid=True, gridOpacity=0.15, gridDash=[3, 3], gridColor=INK)
    .configure_axisY(grid=False)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, padding=6, cornerRadius=3)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
