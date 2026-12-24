""" anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os
import textwrap

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per step type, in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
STADIUM, RECTANGLE, DIAMOND = "stadium", "rectangle", "diamond"
SHAPE_OF_TYPE = {"start": STADIUM, "end": STADIUM, "decision": DIAMOND}  # flowchart symbols; others are rectangles
TEXT_SIZE = 42  # text inside the shapes, source px
EXIT_SIZE = 38  # yes / no beside the decision corners
LINE_HEIGHT = 1.25 * TEXT_SIZE
CHAR_WIDTH = 0.6  # average glyph width of DejaVu Sans as a share of the font size
WRAP = {STADIUM: 14, RECTANGLE: 14, DIAMOND: 9}  # characters per text line
COLUMN_PITCH = 720  # distance between column centres, source px
ARROW_LENGTH, ARROW_HALF = 34, 15
PLOT_W, PLOT_H = 2320, 2244  # pygal's plot area in px below the one-line title

# Columns: set these to your table's column names
STEP_ID = "Step ID"  # role: step_id
LABEL = "Label"  # role: label
STEP_TYPE = "Step type"  # role: step_type
NEXT_STEP = "Next step"  # role: next_step
EXIT_LABEL = "Exit label"  # role: exit_label
ROW = "Row"  # role: row
COLUMN = "Column"  # role: column

# Data: replace this block with your own table, for example df = pd.read_csv("process.csv")
rows = [
    ("S1", "Injured animal reported", "start", "S2", "", 0, 1),
    ("S2", "Send a rescue team", "process", "S3", "", 1, 1),
    ("S3", "Animal found?", "decision", "S4", "yes", 2, 1),
    ("S3", "Animal found?", "decision", "S9", "no", 2, 1),
    ("S4", "Assess the injuries", "process", "S5", "", 3, 1),
    ("S5", "Injuries minor?", "decision", "S6", "yes", 4, 1),
    ("S5", "Injuries minor?", "decision", "S10", "no", 4, 1),
    ("S6", "Rehabilitate in a pen", "process", "S7", "", 5, 1),
    ("S7", "Fit for release?", "decision", "S8", "yes", 6, 1),
    ("S7", "Fit for release?", "decision", "S11", "no", 6, 1),
    ("S8", "Released into the wild", "end", "", "", 7, 1),
    ("S9", "Widen the search area", "process", "S2", "", 2, 2),
    ("S10", "Operate at the vet clinic", "process", "S6", "", 4, 2),
    ("S11", "Move to a sanctuary", "process", "S12", "", 6, 0),
    ("S12", "Lifelong sanctuary care", "end", "", "", 7, 0),
]
df = pd.DataFrame(rows, columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN])

# Plot: steps and arrows are derived from df, positions from its row and column
steps = df.drop_duplicates(STEP_ID).dropna(subset=[ROW, COLUMN]).set_index(STEP_ID)
arrows = df[df[STEP_ID].isin(steps.index) & df[NEXT_STEP].isin(steps.index)]
step_types = list(steps[STEP_TYPE].unique())  # one colour and one size per type, in order of appearance
type_color = {kind: (IMPRINT_PALETTE + (INK_MUTED,) * len(step_types))[i] for i, kind in enumerate(step_types)}
type_shape = {kind: SHAPE_OF_TYPE.get(str(kind), RECTANGLE) for kind in step_types}

lines = {
    s: textwrap.wrap(str(steps.at[s, LABEL]), WRAP[type_shape[steps.at[s, STEP_TYPE]]]) or [""] for s in steps.index
}
half = {}
for kind in step_types:
    members = steps.index[steps[STEP_TYPE] == kind]
    text_w = max(CHAR_WIDTH * TEXT_SIZE * max(len(t) for t in lines[s]) for s in members)
    text_h = max(LINE_HEIGHT * len(lines[s]) for s in members)
    if type_shape[kind] == DIAMOND:  # (w/2)/hw + (h/2)/hh = 0.95 keeps the text box inside the diamond
        half[kind] = (text_w / 2 / 0.36 + 10, text_h / 2 / 0.59 + 10)
    else:
        half[kind] = (text_w / 2 + 44, text_h / 2 + 30)

# Data units are plot-area pixels, so text sizes and shapes keep their proportions
n_rows = int(steps[ROW].max()) + 1
first_col = int(steps[COLUMN].min())
n_cols = int(steps[COLUMN].max()) - first_col + 1
row_pitch = PLOT_H / n_rows
column_pitch = min(COLUMN_PITCH, PLOT_W / n_cols)
x_pad = (PLOT_W - n_cols * column_pitch) / 2
centre = {
    s: (x_pad + (steps.at[s, COLUMN] - first_col + 0.5) * column_pitch, PLOT_H - (steps.at[s, ROW] + 0.5) * row_pitch)
    for s in steps.index
}


def anchor(step, side):
    """Point on the border of a step's shape: top, bottom, left or right."""
    (x, y), (hw, hh) = centre[step], half[steps.at[step, STEP_TYPE]]
    return {"top": (x, y + hh), "bottom": (x, y - hh), "left": (x - hw, y), "right": (x + hw, y)}[side]


# Route every arrow in horizontal and vertical pieces between shape borders
routes, exit_texts = [], []
for _, arrow in arrows.iterrows():
    src, dst = arrow[STEP_ID], arrow[NEXT_STEP]
    (sx, sy), (dx, dy) = centre[src], centre[dst]
    toward, away = ("right", "left") if dx > sx else ("left", "right")
    is_decision = type_shape[steps.at[src, STEP_TYPE]] == DIAMOND
    if np.isclose(sx, dx) and dy < sy:
        start, end = anchor(src, "bottom"), anchor(dst, "top")
        path = [start, end]
    elif np.isclose(sx, dx):
        start, end = anchor(src, "right"), anchor(dst, "right")
        track = sx + column_pitch / 2
        path = [start, (track, start[1]), (track, end[1]), end]
    elif np.isclose(sy, dy):
        start, end = anchor(src, toward), anchor(dst, away)
        path = [start, end]
    elif is_decision:
        start, end = anchor(src, toward), anchor(dst, "top" if dy < sy else "bottom")
        path = [start, (end[0], start[1]), end]
    else:
        start, end = anchor(src, "bottom" if dy < sy else "top"), anchor(dst, away)
        path = [start, (start[0], end[1]), end]
    routes.append(path)
    answer = arrow[EXIT_LABEL]
    if isinstance(answer, str) and answer:
        w = CHAR_WIDTH * EXIT_SIZE * len(answer)
        if path[1][0] == start[0]:  # leaves downward: answer to the right of the corner
            exit_texts.append((start[0] + 18 + w / 2, start[1] - 0.8 * EXIT_SIZE, answer))
        else:  # leaves sideways: answer above the line, just past the corner
            side = 1 if path[1][0] > start[0] else -1
            exit_texts.append((start[0] + side * (20 + w / 2), start[1] + 0.85 * EXIT_SIZE, answer))

# Shape outlines as closed polygons, one list per step type
outline = {kind: [] for kind in step_types}
for s in steps.index:
    kind = steps.at[s, STEP_TYPE]
    (x, y), (hw, hh) = centre[s], half[kind]
    if type_shape[kind] == DIAMOND:
        pts = [(x - hw, y), (x, y + hh), (x + hw, y), (x, y - hh), (x - hw, y)]
    elif type_shape[kind] == RECTANGLE:
        pts = [(x - hw, y - hh), (x - hw, y + hh), (x + hw, y + hh), (x + hw, y - hh), (x - hw, y - hh)]
    else:
        angles = np.linspace(-np.pi / 2, np.pi / 2, 25)
        right = [(x + hw - hh + hh * np.cos(a), y + hh * np.sin(a)) for a in angles]
        left = [(x - hw + hh - hh * np.cos(a), y - hh * np.sin(a)) for a in angles]
        pts = right + left + right[:1]
    outline[kind] += pts + [(None, None)]

# Arrow shafts stop at the base of the arrowhead, whose tip touches the target border
shafts, heads = [], []
for path in routes:
    (ax, ay), (bx, by) = path[-2], path[-1]
    ux, uy = np.sign(bx - ax), np.sign(by - ay)
    base = (bx - ux * ARROW_LENGTH, by - uy * ARROW_LENGTH)
    shafts += path[:-1] + [base, (None, None)]
    heads += [(bx, by), (base[0] - uy * ARROW_HALF, base[1] + ux * ARROW_HALF)]
    heads += [(base[0] + uy * ARROW_HALF, base[1] - ux * ARROW_HALF), (bx, by), (None, None)]

# Step texts, one value label per text line, centred in the shape
text_points = []
for s in steps.index:
    x, y = centre[s]
    for k, text in enumerate(lines[s]):
        line_y = y + (len(lines[s]) - 1) / 2 * LINE_HEIGHT - k * LINE_HEIGHT
        text_points.append(
            {
                "value": (x - TEXT_SIZE, line_y + 4 / 3 * TEXT_SIZE - 0.35 * TEXT_SIZE),
                "formatter": lambda _, t=text: t,
                "label": text,
            }
        )
exit_points = [
    {"value": (x - TEXT_SIZE, y + 4 / 3 * TEXT_SIZE - 0.35 * EXIT_SIZE), "formatter": lambda _, t=t: t, "label": t}
    for x, y, t in exit_texts
]

title = "flowchart-basic · python · pygal · anyplot.ai"
n_types = len(step_types)  # series order: fills, outlines, arrow shafts, arrowheads, step texts, answers
series_colors = [type_color[k] for k in step_types] * 2 + [INK_SOFT, INK_SOFT, INK, INK_SOFT]
fill_series = ", ".join(f".serie-{i} .line" for i in range(n_types))
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color="transparent",
    major_guide_stroke_color="transparent",
    colors=tuple(series_colors),
    value_colors=(None,) * (2 * n_types + 2) + (INK, INK_SOFT),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=round(66 * min(1, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=TEXT_SIZE,
    opacity="0.2",
    opacity_hover="0.3",
    stroke_width=4,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(0, PLOT_W),
    range=(0, PLOT_H),
    margin=40,
    print_values=True,
    print_labels=False,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis .line, .axis .guides .line { stroke: transparent !important; }",
        f"inline:{fill_series} {{ stroke: none !important; }}",
        f"inline:.serie-{2 * n_types + 1} .line {{ fill-opacity: 1 !important; stroke: none !important; }}",
        f"inline:.text-overlay text.value {{ text-anchor: middle; font-size: {TEXT_SIZE}px; }}",
        f"inline:.serie-{2 * n_types + 3} text.value {{ font-size: {EXIT_SIZE}px; font-style: italic; }}",
    ],
)

# Fills (no outline), then outlines, then arrows, then texts
for kind in step_types:
    chart.add(str(kind), outline[kind], fill=True, show_dots=False, allow_interruptions=True)
for kind in step_types:
    chart.add(str(kind), outline[kind], show_dots=False, allow_interruptions=True, stroke_style={"width": 5})
chart.add("arrow", shafts, show_dots=False, allow_interruptions=True, stroke_style={"width": 5})
chart.add("arrowhead", heads, fill=True, show_dots=False, allow_interruptions=True)
chart.add("step", text_points, stroke=False, dots_size=0)
chart.add("answer", exit_points, stroke=False, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
