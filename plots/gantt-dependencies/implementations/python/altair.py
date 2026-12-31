"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Remove script dir from sys.path to prevent self-import (file is named altair.py)
sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.dirname(os.path.abspath(__file__))]

import altair as alt
import numpy as np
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
# Dependency links: solid muted ink, so the palette colors stay with the phases
DEP_COLOR = "#6B6A63" if THEME == "light" else "#A8A79F"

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

# Display rows: a header row per group (aggregate span), then its indented tasks.
# Rows sit on a numeric axis (row index) so connectors can run through the gaps at index +/- 0.5.
row_labels = []
rows = []
for grp in group_order:
    members = df[df[GROUP] == grp]
    rows.append(
        {
            "row": grp,
            "idx": len(row_labels),
            "begin": members[START].min(),
            "finish": members[END].max(),
            "phase": grp,
            "header": True,
        }
    )
    row_labels.append(grp)
    for _, r in members.iterrows():
        label = f"   {r[TASK]}"
        rows.append(
            {"row": label, "idx": len(row_labels), "begin": r[START], "finish": r[END], "phase": grp, "header": False}
        )
        row_labels.append(label)
chart_df = pd.DataFrame(rows)
chart_df["top"] = chart_df["idx"] - chart_df["header"].map({True: 0.12, False: 0.18})
chart_df["bottom"] = chart_df["idx"] + chart_df["header"].map({True: 0.12, False: 0.18})
idx_of = {name: i for i, name in enumerate(row_labels)}
n_rows = len(row_labels)

# Elbow connectors: stub right from the predecessor's end, drop into the gap below (or above) its row, run through
# the gaps, descend in a column free of bars, and enter the successor's row from its left. Time runs in float days
# so the allocation below is plain numpy; every column and lane is checked against the links placed before it.
t0 = df[START].min()
span_days = (df[END].max() - t0) / pd.Timedelta(days=1)
STUB = 8 / 24
SEP = span_days * 0.0095  # least spacing of parallel verticals: well over 8 px on a 1600 px page
LANE_STEP = 0.24  # offset of a gap's extra lanes, in rows
LANES = [0.0, -LANE_STEP, LANE_STEP]
row_idx = chart_df["idx"].to_numpy()
row_b = ((chart_df["begin"] - t0) / pd.Timedelta(days=1)).to_numpy()
row_f = ((chart_df["finish"] - t0) / pd.Timedelta(days=1)).to_numpy()
columns = np.arange(0, span_days + 1, 0.5)
placed_v = []  # (x, y_lo, y_hi, (predecessor, successor))
placed_h = {}  # gap -> [(lane, x_lo, x_hi, link)]


def shares(a, b):
    return a[0] == b[0] or a[1] == b[1]


def pick_lane(gap, x1, x2, link):
    lo, hi = min(x1, x2) - SEP, max(x1, x2) + SEP
    taken = placed_h.setdefault(gap, [])
    bad = [
        sum(1 for ln, a, b, who in taken if ln == lane and a < hi and lo < b and not shares(who, link))
        for lane in LANES
    ]
    lane = LANES[bad.index(min(bad))]
    taken.append((lane, lo + SEP, hi - SEP, link))
    return lane


links = df.dropna(subset=[PREDECESSOR]).merge(df, left_on=PREDECESSOR, right_on=TASK, suffixes=("", "_pred"))
# The stub columns are fixed by the dates: register them first so no descent column lands beside one
for _, r in links.iterrows():
    i, j = idx_of[f"   {r[TASK + '_pred']}"], idx_of[f"   {r[TASK]}"]
    step = 1 if j > i else -1
    link = (r[TASK + "_pred"], r[TASK])
    d_end, d_start = (r[END + "_pred"] - t0) / pd.Timedelta(days=1), (r[START] - t0) / pd.Timedelta(days=1)
    placed_v += [
        (d_end + STUB, min(i, i + 0.7 * step), max(i, i + 0.7 * step), link),
        (d_start - STUB, min(j, j - 0.7 * step), max(j, j - 0.7 * step), link),
    ]

dep_rows = []
dep_id = 0
for _, r in links.iterrows():
    pred = {TASK: r[TASK + "_pred"], END: r[END + "_pred"]}
    i, j = idx_of[f"   {pred[TASK]}"], idx_of[f"   {r[TASK]}"]
    link = (pred[TASK], r[TASK])
    d_end, d_start = (pred[END] - t0) / pd.Timedelta(days=1), (r[START] - t0) / pd.Timedelta(days=1)
    x_out, x_in = d_end + STUB, d_start - STUB
    step = 1 if j > i else -1
    g_out, g_in = i + 0.5 * step, j - 0.5 * step
    lo, hi = min(i, j), max(i, j)
    if hi - lo == 1:
        x_down = x_out
        y_out = y_in = g_out + pick_lane(g_out, x_out, x_in, link)
    else:
        # Descent column: free of bars in the rows between, clear of other verticals, near the link's own span
        cand = np.append(columns, [x_out, x_in])
        inside = (row_idx > lo) & (row_idx < hi)
        hit = (row_b[inside, None] - STUB <= cand) & (cand <= row_f[inside, None] + STUB)
        penalty = hit.sum(axis=0) * 1000.0
        y_lo, y_hi = min(g_out, g_in) - 0.3, max(g_out, g_in) + 0.3
        for x, a, b, who in placed_v:
            if a < y_hi and y_lo < b:
                gap = np.abs(cand - x)
                penalty += 100.0 * ((gap < SEP) & ((gap > 0) | (not shares(who, link))))
        reach = np.maximum.reduce([x_out - cand, np.zeros_like(cand), cand - x_in])
        x_down = cand[np.argmin(penalty + reach + 0.01 * np.abs(cand - x_out))]
        y_out = g_out + pick_lane(g_out, x_out, x_down, link)
        y_in = g_in + pick_lane(g_in, x_down, x_in, link)
    placed_v.append((x_down, min(y_out, y_in) - 0.3, max(y_out, y_in) + 0.3, link))
    path = [
        (d_end, i),
        (x_out, i),
        (x_out, y_out),
        (x_down, y_out),
        (x_down, y_in),
        (x_in, y_in),
        (x_in, j),
        (d_start, j),
    ]
    path = [p for k, p in enumerate(path) if k == 0 or p != path[k - 1]]
    for seq, (x, y) in enumerate(path):
        dep_rows.append({"x": t0 + pd.Timedelta(days=x), "idx": y, "dep_id": dep_id, "seq": seq})
    dep_id += 1
dep_df = pd.DataFrame(dep_rows, columns=["x", "idx", "dep_id", "seq"])
head_df = dep_df[dep_df["seq"] == dep_df.groupby("dep_id")["seq"].transform("max")]

# Dependency key in the empty top-right corner, on the first row
span = df[END].max() - df[START].min()
key_x0 = df[START].min() + span * 0.52
key_x1 = key_x0 + span * 0.07
key_df = pd.DataFrame({"x": [key_x0, key_x1], "idx": 0, "seq": [0, 1]})
key_text_df = pd.DataFrame({"x": [key_x1], "idx": 0, "label": ["Finish-to-start dependency"]})

# Title: 49 chars, under the 67 baseline, so the default 16 px
title_str = "gantt-dependencies · python · altair · anyplot.ai"
title_fs = round(16 * min(1.0, 67 / len(title_str)))

# Row labels: group headers bold and larger, looked up by row index (no glyph, so one sans family)
header_idx = [idx_of[g] for g in group_order]
label_lookup = str(row_labels)
y_axis = alt.Axis(
    values=list(range(n_rows)),
    labelExpr=f"{label_lookup}[datum.value]",
    labelFontSize=alt.ExprRef(f"indexof({header_idx}, datum.value) >= 0 ? 11 : 10"),
    labelFontWeight=alt.ExprRef(f"indexof({header_idx}, datum.value) >= 0 ? 'bold' : 'normal'"),
    labelColor=INK_SOFT,
    labelLimit=200,
    ticks=False,
    domain=False,
    labelPadding=6,
)
y_scale = alt.Scale(domain=[n_rows - 0.5, -0.5], nice=False, zero=False)
y_row = alt.Y("top", type="quantitative", scale=y_scale, title=None, axis=y_axis)
y_plain = alt.Y("idx", type="quantitative", scale=y_scale, title=None, axis=y_axis)

task_bars = (
    alt.Chart(chart_df[~chart_df["header"]])
    .mark_bar(cornerRadius=2)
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
        y2="bottom",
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
    .mark_bar(cornerRadius=2, opacity=0.9)
    .encode(
        x=alt.X("begin", type="temporal"),
        x2="finish",
        y=y_row,
        y2="bottom",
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
    .mark_line(strokeWidth=1.5, color=DEP_COLOR)
    .encode(
        x=alt.X("x", type="temporal"),
        y=y_plain,
        detail=alt.Detail("dep_id", type="nominal"),
        order=alt.Order("seq", type="quantitative"),
    )
)

# Arrowheads: small, shifted left so the tip lands on the successor's left edge
arrow_heads = (
    alt.Chart(head_df)
    .mark_point(shape="triangle-right", size=70, filled=True, color=DEP_COLOR, opacity=1, dx=-3)
    .encode(x=alt.X("x", type="temporal"), y=y_plain)
)

key_line = (
    alt.Chart(key_df)
    .mark_line(strokeWidth=1.5, color=DEP_COLOR)
    .encode(x=alt.X("x", type="temporal"), y=y_plain, order=alt.Order("seq", type="quantitative"))
)
key_head = (
    alt.Chart(key_text_df)
    .mark_point(shape="triangle-right", size=70, filled=True, color=DEP_COLOR, opacity=1, dx=-3)
    .encode(x=alt.X("x", type="temporal"), y=y_plain)
)
key_label = (
    alt.Chart(key_text_df)
    .mark_text(fontSize=11, color=INK_SOFT, align="left", baseline="middle", dx=8)
    .encode(x=alt.X("x", type="temporal"), y=y_plain, text="label")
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
