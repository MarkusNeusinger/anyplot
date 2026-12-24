""" anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per step type in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: flowchart shape rules
TERMINAL_TYPES = {"start", "end"}  # drawn as stadiums
DECISION_TYPE = "decision"  # drawn as a diamond
FONT_SIZE = 12  # px at scale 1, text inside the shapes
LINE_HEIGHT = 14
CHAR_WIDTH = 0.56 * FONT_SIZE  # estimated advance of one character
WRAP_AT = 10  # labels longer than this break onto two lines

# Columns: set these to your table's column names
STEP_ID = "Step ID"  # role: step_id
LABEL = "Label"  # role: label
STEP_TYPE = "Step type"  # role: step_type
NEXT_STEP = "Next step"  # role: next_step
EXIT_LABEL = "Exit answer"  # role: exit_label
ROW = "Row"  # role: row
COLUMN = "Column"  # role: column

# Data: replace this block with your own table, for example df = pd.read_csv("process.csv")
df = pd.DataFrame(
    [
        ("S1", "Guest arrives at the desk", "start", "S2", None, 0, 1),
        ("S2", "Look up the booking", "process", "S3", None, 1, 1),
        ("S3", "Booking found?", "decision", "S4", "yes", 2, 1),
        ("S3", "Booking found?", "decision", "S9", "no", 2, 1),
        ("S4", "Take the card deposit", "process", "S5", None, 3, 1),
        ("S5", "Deposit approved?", "decision", "S6", "yes", 4, 1),
        ("S5", "Deposit approved?", "decision", "S10", "no", 4, 1),
        ("S6", "Room ready?", "decision", "S8", "yes", 5, 1),
        ("S6", "Room ready?", "decision", "S11", "no", 5, 1),
        ("S8", "Guest checked in", "end", None, None, 6, 1),
        ("S9", "Create a walk-in booking", "process", "S4", None, 2, 0),
        ("S10", "Ask for another card", "process", "S4", None, 4, 2),
        ("S11", "Store the luggage", "process", "S12", None, 5, 0),
        ("S12", "Guest returns later", "end", None, None, 6, 0),
    ],
    columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN],
)

# Plot: reads only df and the constants above
VIEW_W, VIEW_H = 580, 540  # the view in px at scale 1; data units are px


def wrap_label(text):
    """Break a long label at the space closest to its middle."""
    text = str(text)
    if len(text) <= WRAP_AT or " " not in text:
        return text
    spaces = [i for i, ch in enumerate(text) if ch == " "]
    cut = min(spaces, key=lambda i: abs(i - len(text) / 2))
    return text[:cut] + "\n" + text[cut + 1 :]


steps = df.drop_duplicates(STEP_ID).reset_index(drop=True)
steps["text"] = steps[LABEL].map(wrap_label)
steps["chars"] = steps["text"].map(lambda t: max(len(line) for line in t.split("\n")))
steps["lines"] = steps["text"].str.count("\n") + 1

# Grid: rows run down from the top, columns left to right
rows = sorted(steps[ROW].dropna().unique())
cols = sorted(steps[COLUMN].dropna().unique())
row_pitch = VIEW_H / len(rows)
col_pitch = VIEW_W / len(cols)
steps["x"] = steps[COLUMN].map(lambda c: (cols.index(c) + 0.5) * col_pitch)
steps["y"] = steps[ROW].map(lambda r: VIEW_H - (rows.index(r) + 0.5) * row_pitch)

# One size per step type, large enough for its longest text
type_size = {}
for kind, group in steps.groupby(STEP_TYPE, sort=False):
    text_hw = group["chars"].max() * CHAR_WIDTH / 2
    text_hh = group["lines"].max() * LINE_HEIGHT / 2
    if kind == DECISION_TYPE:
        type_size[kind] = (text_hw / 0.4 + 6, text_hh / 0.52 + 2)  # text box corners stay inside the diamond
    else:
        type_size[kind] = (text_hw + 12, text_hh + 7)
steps["hw"] = steps[STEP_TYPE].map(lambda k: type_size[k][0])
steps["hh"] = steps[STEP_TYPE].map(lambda k: type_size[k][1])
type_order = list(steps[STEP_TYPE].unique())
steps["color"] = steps[STEP_TYPE].map(lambda k: IMPRINT_PALETTE[type_order.index(k) % len(IMPRINT_PALETTE)])
steps["is_terminal"] = steps[STEP_TYPE].isin(TERMINAL_TYPES)
steps["is_decision"] = steps[STEP_TYPE] == DECISION_TYPE
pos = steps.set_index(STEP_ID)

# Arrows: horizontal and vertical pieces from border to border
ARROW_LEN, ARROW_HALF = 9.0, 4.5
arrow_pts, head_pts, exit_texts = [], [], []
arrows = df[df[NEXT_STEP].notna() & df[NEXT_STEP].isin(pos.index)].reset_index(drop=True)
for k, arrow in arrows.iterrows():
    src, dst = pos.loc[arrow[STEP_ID]], pos.loc[arrow[NEXT_STEP]]
    sx, sy, dx, dy = src["x"], src["y"], dst["x"], dst["y"]
    toward = 1 if dx > sx else -1  # horizontal direction from source to target
    if np.isclose(sx, dx) and dy < sy:
        path = [(sx, sy - src["hh"]), (dx, dy + dst["hh"])]
    elif np.isclose(sy, dy):
        path = [(sx + toward * src["hw"], sy), (dx - toward * dst["hw"], dy)]
    elif np.isclose(sx, dx):
        track = sx + src["hw"] + col_pitch / 4  # loop within one column, on a track to the right
        path = [(sx + src["hw"], sy), (track, sy), (track, dy), (dx + dst["hw"], dy)]
    elif src["is_decision"]:
        end_y = dy + dst["hh"] if dy < sy else dy - dst["hh"]
        path = [(sx + toward * src["hw"], sy), (dx, sy), (dx, end_y)]
    else:
        start_y = sy - src["hh"] if dy < sy else sy + src["hh"]
        path = [(sx, start_y), (sx, dy), (dx - toward * dst["hw"], dy)]

    # The line stops at the arrowhead's base; the tip sits on the target's border
    (ax0, ay0), (ax1, ay1) = path[-2], path[-1]
    ux, uy = np.sign(ax1 - ax0), np.sign(ay1 - ay0)
    base = (ax1 - ux * ARROW_LEN, ay1 - uy * ARROW_LEN)
    for i, (px, py) in enumerate([*path[:-1], base]):
        arrow_pts.append({"arrow": k, "order": i, "x": px, "y": py})
    corners = [(ax1, ay1), (base[0] - uy * ARROW_HALF, base[1] + ux * ARROW_HALF)]
    corners += [(base[0] + uy * ARROW_HALF, base[1] - ux * ARROW_HALF), (ax1, ay1)]
    for i, (px, py) in enumerate(corners):
        head_pts.append({"arrow": k, "order": i, "x": px, "y": py})

    # Exit answer right beside the corner it leaves
    if pd.notna(arrow[EXIT_LABEL]) and str(arrow[EXIT_LABEL]).strip():
        word = str(arrow[EXIT_LABEL])
        (px0, py0), (px1, py1) = path[0], path[1]
        half_word = len(word) * CHAR_WIDTH / 2
        if np.isclose(px0, px1):  # vertical exit: the word sits right of the line
            ex, ey = px0 + 6 + half_word, py0 + (FONT_SIZE / 2 + 4) * np.sign(py1 - py0)
        else:  # horizontal exit: the word sits above the line
            ex, ey = px0 + np.sign(px1 - px0) * (6 + half_word), py0 + FONT_SIZE / 2 + 4
        exit_texts.append({"x": ex, "y": ey, "word": word})

diamond_pts = []
for sid, step in pos[pos["is_decision"]].iterrows():
    x, y, hw, hh = step["x"], step["y"], step["hw"], step["hh"]
    for i, (px, py) in enumerate([(x, y + hh), (x + hw, y), (x, y - hh), (x - hw, y), (x, y + hh)]):
        diamond_pts.append({"step": sid, "order": i, "x": px, "y": py, "color": step["color"]})

boxes = steps[~steps["is_decision"]].assign(x0=lambda d: d["x"] - d["hw"], x1=lambda d: d["x"] + d["hw"])
boxes = boxes.assign(y0=boxes["y"] - boxes["hh"], y1=boxes["y"] + boxes["hh"])

x_scale = alt.Scale(domain=[0, VIEW_W], nice=False, zero=False)
y_scale = alt.Scale(domain=[0, VIEW_H], nice=False, zero=False)
X = alt.X("x:Q", axis=None, scale=x_scale)
Y = alt.Y("y:Q", axis=None, scale=y_scale)
box_enc = {
    "x": alt.X("x0:Q", axis=None, scale=x_scale),
    "x2": "x1:Q",
    "y": alt.Y("y0:Q", axis=None, scale=y_scale),
    "y2": "y1:Q",
    "fill": alt.Fill("color:N", scale=None),
    "stroke": alt.Stroke("color:N", scale=None),
}

terminals = (
    alt.Chart(boxes[boxes["is_terminal"]])
    .mark_rect(cornerRadius=999, fillOpacity=0.2, strokeWidth=2.5)
    .encode(**box_enc)
)
processes = (
    alt.Chart(boxes[~boxes["is_terminal"]])
    .mark_rect(cornerRadius=3, fillOpacity=0.2, strokeWidth=2.5)
    .encode(**box_enc)
)
diamonds = (
    alt.Chart(pd.DataFrame(diamond_pts))
    .mark_line(fillOpacity=0.2, strokeWidth=2.5, strokeJoin="miter")
    .encode(
        x=X,
        y=Y,
        detail="step:N",
        order="order:Q",
        fill=alt.Fill("color:N", scale=None),
        stroke=alt.Stroke("color:N", scale=None),
    )
)
lines = (
    alt.Chart(pd.DataFrame(arrow_pts))
    .mark_line(color=INK_SOFT, strokeWidth=2, strokeJoin="miter")
    .encode(x=X, y=Y, detail="arrow:N", order="order:Q")
)
heads = (
    alt.Chart(pd.DataFrame(head_pts))
    .mark_line(color=INK_SOFT, fill=INK_SOFT, fillOpacity=1, strokeWidth=1)
    .encode(x=X, y=Y, detail="arrow:N", order="order:Q")
)
labels = (
    # baseline "middle" centres the first line, so a two-line text moves up by half a line
    alt.Chart(steps.assign(text_y=steps["y"] + (steps["lines"] - 1) * LINE_HEIGHT / 2))
    .mark_text(fontSize=FONT_SIZE, lineHeight=LINE_HEIGHT, lineBreak="\n", baseline="middle", color=INK, fontWeight=500)
    .encode(
        x=X,
        y=alt.Y("text_y:Q", axis=None, scale=y_scale),
        text="text:N",
        tooltip=[alt.Tooltip(f"{STEP_ID}:N", title=STEP_ID), alt.Tooltip(f"{STEP_TYPE}:N", title=STEP_TYPE)],
    )
)
layers = [terminals, processes, diamonds, lines, heads, labels]
if exit_texts:
    layers.append(
        alt.Chart(pd.DataFrame(exit_texts))
        .mark_text(fontSize=FONT_SIZE - 1, fontStyle="italic", color=INK_SOFT)
        .encode(x=X, y=Y, text="word:N")
    )

title = "Hotel Front-Desk Check-in · flowchart-basic · python · altair · anyplot.ai"
chart = (
    alt.layer(*layers)
    .properties(
        width=600,
        height=600,
        background=PAGE_BG,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title))), anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
