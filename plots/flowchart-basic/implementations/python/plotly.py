""" anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the step types of a flowchart and their shapes; any other type is a muted rectangle
START, PROCESS, DECISION, END = "start", "process", "decision", "end"
STADIUM, DIAMOND, RECTANGLE = "stadium", "diamond", "rectangle"
SHAPE_OF_TYPE = {START: STADIUM, END: STADIUM, DECISION: DIAMOND}
COLOR_OF_TYPE = {
    START: IMPRINT_PALETTE[0],
    PROCESS: IMPRINT_PALETTE[1],
    DECISION: IMPRINT_PALETTE[2],
    END: IMPRINT_PALETTE[3],
}
WIDTH, HEIGHT = 600, 600  # CSS px, written at scale 4 → 2400 × 2400
MARGIN = {"l": 16, "r": 16, "t": 52, "b": 16}
FONT_PX = 11
CHAR_PX = 6.4  # average glyph width at FONT_PX
LINE_PX = 14  # line height at FONT_PX
BOX_HH = 17  # half height of a rectangle or a stadium
DIAMOND_HH = 30  # half height of a diamond
COL_GAP = 44  # free space between the widest shapes of two columns
LOOP_GAP = 24  # distance of a loop track from the shapes it passes
LINE_W = 1.8


def two_lines(text):
    """Split a label at the space nearest its middle when it is too long for one line."""
    spaces = [i for i, ch in enumerate(text) if ch == " "]
    if len(text) <= 14 or not spaces:
        return [text]
    cut = min(spaces, key=lambda i: abs(i - len(text) / 2))
    return [text[:cut], text[cut + 1 :]]


def outline(kind, cx, cy, hw, hh):
    """Closed outline of a step shape around its center, in px."""
    if kind == DIAMOND:
        return [cx, cx + hw, cx, cx - hw, cx], [cy - hh, cy, cy + hh, cy, cy - hh]
    if kind == STADIUM:
        t = np.linspace(-np.pi / 2, np.pi / 2, 25)
        xs = np.r_[cx + hw - hh + hh * np.cos(t), cx - hw + hh - hh * np.cos(t), cx + hw - hh]
        ys = np.r_[cy + hh * np.sin(t), cy - hh * np.sin(t), cy - hh]
        return list(xs), list(ys)
    return [cx, cx + hw, cx + hw, cx - hw, cx - hw, cx], [cy - hh, cy - hh, cy + hh, cy + hh, cy - hh, cy - hh]


# Columns: set these to your table's column names
STEP_ID = "Step ID"  # role: step_id
LABEL = "Label"  # role: label
STEP_TYPE = "Step type"  # role: step_type
NEXT_STEP = "Next step"  # role: next_step
EXIT_LABEL = "Exit label"  # role: exit_label
ROW = "Row"  # role: row
COLUMN = "Column"  # role: column

# Data: replace this block with your own table, for example df = pd.read_csv("process.csv")
df = pd.DataFrame(
    [
        ("S1", "Final mix delivered", "start", "S2", None, 0, 0),
        ("S2", "Master the track", "process", "S3", None, 1, 0),
        ("S3", "Loudness on target?", "decision", "S4", "yes", 2, 0),
        ("S3", "Loudness on target?", "decision", "S8", "no", 2, 0),
        ("S4", "Samples cleared?", "decision", "S5", "yes", 3, 0),
        ("S4", "Samples cleared?", "decision", "S9", "no", 3, 0),
        ("S5", "Upload to the distributor", "process", "S6", None, 4, 0),
        ("S6", "Release approved?", "decision", "S7", "yes", 5, 0),
        ("S6", "Release approved?", "decision", "S10", "no", 5, 0),
        ("S7", "Track released", "end", None, None, 6, 0),
        ("S8", "Adjust the limiter", "process", "S2", None, 2, 1),
        ("S9", "Replace the sample", "process", "S5", None, 3, -1),
        ("S10", "Archive the master", "process", "S11", None, 5, 1),
        ("S11", "Release cancelled", "end", None, None, 6, 1),
    ],
    columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN],
)

# Plot: reads only df and the constants above
steps = df.drop_duplicates(STEP_ID).set_index(STEP_ID)
edges = df[df[NEXT_STEP].notna() & df[NEXT_STEP].isin(steps.index)]

# Layout grid: the given rows and columns; a step without them goes by its depth from the start
start = steps.index[steps[STEP_TYPE].eq(START).fillna(False).to_numpy()]
frontier, depth, level = list(start[:1]) or list(steps.index[:1]), {}, 0
while frontier:
    for step in frontier:
        depth.setdefault(step, level)
    frontier = [n for n in edges.loc[edges[STEP_ID].isin(frontier), NEXT_STEP] if n not in depth]
    level += 1
rows = pd.to_numeric(steps[ROW], errors="coerce").astype(float)
rows = rows.fillna(pd.Series(depth, dtype=float)).fillna(level)
cols = pd.to_numeric(steps[COLUMN], errors="coerce").astype(float)
cols = cols.fillna(cols.max() + 1).fillna(0)
row_rank = rows.rank(method="dense") - 1
col_rank = cols.rank(method="dense") - 1

# Shape sizes: one size per step type, large enough for that type's longest text
kinds = steps[STEP_TYPE].map(SHAPE_OF_TYPE).fillna(RECTANGLE)
lines = steps[LABEL].fillna("").astype(str).map(two_lines)
text_w = lines.map(lambda ls: max(len(s) for s in ls) * CHAR_PX)
text_h = lines.map(len) * LINE_PX
size = pd.DataFrame({"type": steps[STEP_TYPE].astype(object).fillna("other")}, index=steps.index)
size["hh"] = np.where(kinds == DIAMOND, DIAMOND_HH, np.maximum(BOX_HH, text_h / 2 + 5))
size["hw"] = np.where(
    kinds == DIAMOND,
    (text_w / 2) / (1 - text_h / (2 * DIAMOND_HH)) + 4,
    text_w / 2 + np.where(kinds == STADIUM, 0.6 * size["hh"], 12),
)
size[["hw", "hh"]] = size.groupby("type", sort=False)[["hw", "hh"]].transform("max")

# Positions in px of the plot area (both axes span the plot area 1:1, so circles stay round)
plot_w = WIDTH - MARGIN["l"] - MARGIN["r"]
plot_h = HEIGHT - MARGIN["t"] - MARGIN["b"]
max_hw, max_hh = size["hw"].max(), size["hh"].max()
col_span = max(col_rank.max(), 1)
col_pitch = min(2 * max_hw + COL_GAP, (plot_w - 2 * max_hw - 2 * LOOP_GAP - 16) / col_span)
row_pitch = (plot_h - 2 * max_hh - 8) / max(row_rank.max(), 1)
pos_x = plot_w / 2 + (col_rank - col_rank.max() / 2) * col_pitch
pos_y = max_hh + 4 + row_rank * row_pitch

# Arrows: horizontal and vertical pieces from a shape border to the next shape border
line_x, line_y, arrowheads, answers = [], [], [], []
for src, dst, answer in edges[[STEP_ID, NEXT_STEP, EXIT_LABEL]].itertuples(index=False):
    sx, sy, shw, shh = pos_x[src], pos_y[src], size.at[src, "hw"], size.at[src, "hh"]
    dx, dy, dhw, dhh = pos_x[dst], pos_y[dst], size.at[dst, "hw"], size.at[dst, "hh"]
    side = 1 if dx >= sx else -1
    if np.isclose(dx, sx) and dy > sy:
        pts = [(sx, sy + shh), (dx, dy - dhh)]
    elif np.isclose(dy, sy):
        pts = [(sx + side * shw, sy), (dx - side * dhw, dy)]
    elif dy > sy and kinds[src] == DIAMOND:
        pts = [(sx + side * shw, sy), (dx, sy), (dx, dy - dhh)]
    elif dy > sy:
        pts = [(sx, sy + shh), (sx, dy), (dx - side * dhw, dy)]
    else:
        loop_side = 1 if sx >= dx else -1
        track = loop_side * max(loop_side * (sx + loop_side * shw), loop_side * (dx + loop_side * dhw))
        track += loop_side * LOOP_GAP
        pts = [(sx + loop_side * shw, sy), (track, sy), (track, dy), (dx + loop_side * dhw, dy)]
    # The line runs to just behind the tip; the annotation adds the head on the last few px
    (bx, by), (tx, ty) = pts[-2], pts[-1]
    reach = max(np.hypot(tx - bx, ty - by), 1e-9)
    ux, uy = (tx - bx) / reach, (ty - by) / reach
    line_x += [p[0] for p in pts[:-1]] + [tx - 4 * ux, None]
    line_y += [p[1] for p in pts[:-1]] + [ty - 4 * uy, None]
    arrowheads.append(
        {
            "x": tx,
            "y": ty,
            "ax": tx - 8 * ux,
            "ay": ty - 8 * uy,
            "xref": "x",
            "yref": "y",
            "axref": "x",
            "ayref": "y",
            "text": "",
            "showarrow": True,
            "arrowhead": 2,
            "arrowsize": 1.1,
            "arrowwidth": LINE_W,
            "arrowcolor": INK_SOFT,
            "standoff": 0,
        }
    )
    if pd.notna(answer) and str(answer):
        leaves_down = np.isclose(pts[0][0], pts[1][0])
        answers.append(
            {
                "x": pts[0][0] + (9 if leaves_down else 6 * side),
                "y": pts[0][1] + (3 if leaves_down else -3),
                "text": str(answer),
                "position": "bottom right" if leaves_down else ("top right" if side > 0 else "top left"),
            }
        )

fig = go.Figure()
for step_type, group in size.groupby("type", sort=False):
    color = COLOR_OF_TYPE.get(step_type, INK_MUTED)
    shape_x, shape_y = [], []
    for step in group.index:
        xs, ys = outline(kinds[step], pos_x[step], pos_y[step], group.at[step, "hw"], group.at[step, "hh"])
        shape_x += xs + [None]
        shape_y += ys + [None]
    fig.add_trace(
        go.Scatter(
            x=shape_x,
            y=shape_y,
            mode="lines",
            fill="toself",
            fillcolor=color + "33",
            line={"color": color, "width": 2.2, "simplify": False},
            name=str(step_type),
            hoveron="fills",
            hoverinfo="name",
        )
    )

fig.add_trace(
    go.Scatter(
        x=line_x, y=line_y, mode="lines", line={"color": INK_SOFT, "width": LINE_W, "simplify": False}, hoverinfo="skip"
    )
)
fig.add_trace(
    go.Scatter(
        x=pos_x[steps.index],
        y=pos_y[steps.index],
        mode="text",
        text=["<br>".join(ls) for ls in lines],
        textfont={"size": FONT_PX, "color": INK},
        hovertext=steps[LABEL].fillna("").astype(str) + " (" + size["type"].astype(str) + ")",
        hoverinfo="text",
    )
)
fig.add_trace(
    go.Scatter(
        x=[a["x"] for a in answers],
        y=[a["y"] for a in answers],
        mode="text",
        text=[a["text"] for a in answers],
        textposition=[a["position"] for a in answers],
        textfont={"size": FONT_PX, "color": INK_SOFT},
        hoverinfo="skip",
    )
)

# Style
title = "Track Release Workflow · flowchart-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    title={"text": title, "font": {"size": round(16 * min(1, 67 / len(title))), "color": INK}, "x": 0.5},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    annotations=arrowheads,
    xaxis={"range": [0, plot_w], "visible": False, "fixedrange": True},
    yaxis={"range": [plot_h, 0], "visible": False, "fixedrange": True},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
