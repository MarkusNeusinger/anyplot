""" anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import math
import os
import textwrap

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import to_rgba
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.path import Path


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per step type in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
START, DECISION, END = "start", "decision", "end"  # the spec's step types; any other type is a process step
TERMINALS = (START, END)  # step types drawn as stadiums
WRAP = {DECISION: 12}  # characters per line before a label wraps, per step type
DEFAULT_WRAP = 16
PAD = 0.07  # inches between a text and its shape border
DIAMOND_RATIO = 2.0  # width / height of a decision diamond
TOP_EDGE, BOTTOM_EDGE = 5.7, 0.1  # inches: top and bottom of the diagram on the 6 in canvas
COL_GAP = 0.55  # inches between neighbouring shape columns
TRACK_GAP = 0.18  # inches between the outermost shapes and a loop track
HEAD_LEN, HEAD_W = 0.08, 0.06  # arrowhead size in inches
LINE_W = 1.1
OPPOSITE = {"left": "right", "right": "left"}  # the side of a shape that faces an arrow coming from a side
# Where an exit answer sits beside its corner: offset in inches and alignment, per corner
ANSWER_PLACE = {
    "bottom": (0.05, -0.03, "left", "top"),
    "left": (-0.05, 0.03, "right", "bottom"),
    "right": (0.05, 0.03, "left", "bottom"),
}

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
        ("S1", "Application received", "start", "S2", None, 0, 0),
        ("S2", "Check the documents", "process", "S3", None, 1, 0),
        ("S3", "Documents complete?", "decision", "S4", "yes", 2, 0),
        ("S3", "Documents complete?", "decision", "S9", "no", 2, 0),
        ("S4", "Study the grid capacity", "process", "S5", None, 3, 0),
        ("S5", "Capacity available?", "decision", "S6", "yes", 4, 0),
        ("S5", "Capacity available?", "decision", "S10", "no", 4, 0),
        ("S6", "Install the export meter", "process", "S7", None, 5, 0),
        ("S7", "Inspection passed?", "decision", "S8", "yes", 6, 0),
        ("S7", "Inspection passed?", "decision", "S11", "no", 6, 0),
        ("S8", "Solar system connected", "end", None, None, 7, 0),
        ("S9", "Request missing papers", "process", "S2", None, 2, -1),
        ("S10", "Upgrade the feeder", "process", "S6", None, 4, 1),
        ("S11", "Record the defects", "process", "S12", None, 6, 1),
        ("S12", "Connection refused", "end", None, None, 7, 1),
    ],
    columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN],
)

# Plot: reads only df and the constants above; the axes span the canvas in inches
steps = df.drop_duplicates(STEP_ID).dropna(subset=[ROW, COLUMN]).set_index(STEP_ID)  # a step needs a place
arrows = df[df[NEXT_STEP].notna() & df[NEXT_STEP].isin(steps.index) & df[STEP_ID].isin(steps.index)]
row_rank = {r: i for i, r in enumerate(sorted(steps[ROW].dropna().unique()))}
col_rank = {c: i for i, c in enumerate(sorted(steps[COLUMN].dropna().unique()))}
types = list(dict.fromkeys(steps[STEP_TYPE]))
type_color = {kind: IMPRINT_PALETTE[i] for i, kind in enumerate(types[: len(IMPRINT_PALETTE)])}

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes((0, 0, 1, 1))
ax.set_facecolor(PAGE_BG)
ax.set_xlim(0, 6)
ax.set_ylim(0, 6)
ax.set_aspect("equal")
ax.axis("off")
renderer = fig.canvas.get_renderer()

# Measure each text, then give each step type one shape size that holds its longest text
texts, extent = {}, {}
for sid, step in steps.iterrows():
    wrapped = textwrap.fill(str(step[LABEL]), WRAP.get(step[STEP_TYPE], DEFAULT_WRAP))
    texts[sid] = ax.text(0, 0, wrapped, ha="center", va="center", fontsize=8, color=INK, linespacing=1.15, zorder=5)
    box = texts[sid].get_window_extent(renderer)
    extent[sid] = (box.width / fig.dpi, box.height / fig.dpi)

shape = {}
for kind in types:
    members = steps.index[steps[STEP_TYPE] == kind]
    tw = max(extent[s][0] for s in members)
    th = max(extent[s][1] for s in members)
    if kind == DECISION:
        width = (tw + DIAMOND_RATIO * th) * 1.08 + 2 * PAD
        shape[kind] = (width, width / DIAMOND_RATIO)
    elif kind in TERMINALS:
        height = th + 2 * PAD
        shape[kind] = (tw + height + PAD, height)
    else:
        shape[kind] = (tw + 2 * PAD, th + 2 * PAD)

# Even grid: rows share one spacing, the main path is the start's column
max_w = max(w for w, _ in shape.values())
row_h = {r: max(shape[k][1] for k in steps.loc[steps[ROW] == r, STEP_TYPE]) for r in row_rank}
gap_y = (TOP_EDGE - BOTTOM_EDGE - sum(row_h.values())) / max(len(row_rank) - 1, 1)  # equal gap between rows
row_y, edge = {}, TOP_EDGE
for r in row_rank:
    row_y[r] = edge - row_h[r] / 2
    edge -= row_h[r] + gap_y
dx = max_w + COL_GAP
x0 = 3 - (len(col_rank) - 1) * dx / 2
pos = {sid: (x0 + col_rank[s[COLUMN]] * dx, row_y[s[ROW]]) for sid, s in steps.iterrows()}
starts = steps.index[steps[STEP_TYPE] == START]
main_x = pos[starts[0] if len(starts) else steps.index[0]][0]
left_edge = min(pos[s][0] - shape[steps.at[s, STEP_TYPE]][0] / 2 for s in steps.index)
right_edge = max(pos[s][0] + shape[steps.at[s, STEP_TYPE]][0] / 2 for s in steps.index)

for sid, step in steps.iterrows():
    x, y = pos[sid]
    kind = step[STEP_TYPE]
    w, h = shape[kind]
    if kind == DECISION:
        patch = Polygon([(x - w / 2, y), (x, y + h / 2), (x + w / 2, y), (x, y - h / 2)], closed=True)
    elif kind in TERMINALS:
        patch = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h / 2}")
    else:
        patch = Rectangle((x - w / 2, y - h / 2), w, h)
    color = type_color.get(kind, INK_SOFT)  # step types past the palette's eight share the neutral ink
    patch.set(facecolor=to_rgba(color, 0.2), edgecolor=color, linewidth=1.6, zorder=3)
    ax.add_patch(patch)
    texts[sid].set_position((x, y))


def port(sid, side):
    """Point on the border of a step's shape: its top, bottom, left or right extreme."""
    x, y = pos[sid]
    w, h = shape[steps.at[sid, STEP_TYPE]]
    return {"top": (x, y + h / 2), "bottom": (x, y - h / 2), "left": (x - w / 2, y), "right": (x + w / 2, y)}[side]


# Arrows in horizontal and vertical pieces, each ending with its tip on the next shape's border
loops = {"left": 0, "right": 0}
for _, arrow in arrows.iterrows():
    src, tgt = arrow[STEP_ID], arrow[NEXT_STEP]
    (x1, y1), (x2, y2) = pos[src], pos[tgt]
    toward = "right" if x2 > x1 else "left"
    if y2 < y1 and math.isclose(x1, x2):
        exit_side, points = "bottom", [port(src, "bottom"), port(tgt, "top")]
    elif y2 < y1 and steps.at[src, STEP_TYPE] == DECISION:
        sx, sy = port(src, toward)
        exit_side, points = toward, [(sx, sy), (x2, sy), port(tgt, "top")]
    elif y2 < y1:
        sx, sy = port(src, "bottom")
        tx, ty = port(tgt, OPPOSITE[toward])
        exit_side, points = "bottom", [(sx, sy), (sx, ty), (tx, ty)]
    elif math.isclose(y1, y2):
        exit_side, points = toward, [port(src, toward), port(tgt, OPPOSITE[toward])]
    else:  # a loop back up runs on its own track outside all shapes
        on_left = x1 <= main_x
        exit_side = "left" if on_left else "right"
        loops[exit_side] += 1
        offset = loops[exit_side] * TRACK_GAP
        track = left_edge - offset if on_left else right_edge + offset
        sx, sy = port(src, exit_side)
        tx, ty = port(tgt, exit_side)
        points = [(sx, sy), (track, sy), (track, ty), (tx, ty)]

    # mutation_scale=72 makes the arrowstyle's head sizes read in inches
    ax.add_patch(
        FancyArrowPatch(
            path=Path(points),
            arrowstyle=f"-|>,head_length={HEAD_LEN},head_width={HEAD_W / 2}",
            mutation_scale=72,
            color=INK_SOFT,
            linewidth=LINE_W,
            joinstyle="miter",
            capstyle="butt",
            zorder=4,
        )
    )

    if pd.notna(arrow[EXIT_LABEL]) and str(arrow[EXIT_LABEL]):
        sx, sy = points[0]
        nx, ny, ha, va = ANSWER_PLACE[exit_side]
        ax.text(sx + nx, sy + ny, arrow[EXIT_LABEL], ha=ha, va=va, fontsize=8, color=INK_SOFT)

# Style
title = "Rooftop Solar Grid Connection · flowchart-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 58 / len(title))) if len(title) > 58 else 12
fig.suptitle(title, y=0.975, fontsize=title_fontsize, fontweight="medium", color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
