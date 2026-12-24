""" anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os
import textwrap

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgba
from matplotlib.patches import FancyBboxPatch, Polygon


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per step type in STEP_TYPES order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
STEP_TYPES = ["start", "process", "decision", "end"]  # the step types of a basic flowchart, in colour order
TERMINALS = ("start", "end")  # step types drawn as a stadium
DECISION = "decision"  # step type drawn as a diamond
TEXT_PT = 8.5  # text in the shapes, before any shrink to fit the canvas
ANSWER_PT = 8.5  # exit answers, before any shrink to fit the canvas
H_GAP = 0.45  # inches between neighbouring columns, room for an exit answer
V_GAP = 0.24  # inches between neighbouring rows, room for an arrow and its answer
HEAD_LEN = 0.075  # arrowhead length in inches
HEAD_HALF = 0.04  # arrowhead half width in inches

# Columns: set these to your table's column names
STEP_ID = "Step ID"  # role: step_id
LABEL = "Label"  # role: label
STEP_TYPE = "Step type"  # role: step_type
NEXT_STEP = "Next step"  # role: next_step
EXIT_LABEL = "Exit answer"  # role: exit_label
ROW = "Row"  # role: row
COLUMN = "Column"  # role: column

# Data: replace this block with your own table, for example df = pd.read_csv("process.csv")
rows = [
    ("S1", "Thesis draft ready", "start", "S2", None, 0, 1),
    ("S2", "Run the similarity check", "process", "S3", None, 1, 1),
    ("S3", "Similarity under 15%?", "decision", "S4", "yes", 2, 1),
    ("S3", "Similarity under 15%?", "decision", "S9", "no", 2, 1),
    ("S4", "Submit to the supervisor", "process", "S5", None, 3, 1),
    ("S5", "Format approved?", "decision", "S6", "yes", 4, 1),
    ("S5", "Format approved?", "decision", "S10", "no", 4, 1),
    ("S6", "Schedule the defense", "process", "S7", None, 5, 1),
    ("S7", "Defense passed?", "decision", "S8", "yes", 6, 1),
    ("S7", "Defense passed?", "decision", "S11", "no", 6, 1),
    ("S8", "Degree awarded", "end", None, None, 7, 1),
    ("S9", "Revise the flagged passages", "process", "S2", None, 2, 2),
    ("S10", "Fix the layout with the library", "process", "S6", None, 4, 0),
    ("S11", "Record the committee feedback", "process", "S12", None, 6, 2),
    ("S12", "Thesis not accepted", "end", None, None, 7, 2),
]
df = pd.DataFrame(rows, columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN])

# Plot: reads only df and the constants above; positions are in inches until the final scale
steps = df.drop_duplicates(STEP_ID).dropna(subset=[ROW, COLUMN]).set_index(STEP_ID)  # a step needs its place
placed = df[STEP_ID].isin(steps.index) & df[NEXT_STEP].isin(steps.index)
arrows = df[placed].reset_index(drop=True)  # only arrows between steps that have a place
type_color = {t: IMPRINT_PALETTE[i] for i, t in enumerate(STEP_TYPES)}

fig = plt.figure(figsize=(6, 6), dpi=400)
renderer = fig.canvas.get_renderer()


def two_lines(text):
    """Wrap a label onto the narrowest lines that keep it on at most two."""
    width = max(len(text) // 2, 1)
    while len(textwrap.wrap(text, width, break_long_words=False)) > 2:
        width += 1
    return "\n".join(textwrap.wrap(text, width, break_long_words=False))


# Measure every wrapped label, then size each step type for its longest text
texts = steps[LABEL].fillna("").astype(str).map(two_lines)
extent = []
for text in texts:
    probe = fig.text(0, 0, text, fontsize=TEXT_PT, linespacing=1.2)
    box = probe.get_window_extent(renderer)
    extent.append((box.width / fig.dpi, box.height / fig.dpi))
    probe.remove()
layout = steps[[STEP_TYPE, ROW, COLUMN]].copy()
layout[["w", "h"]] = extent
size = layout.groupby(STEP_TYPE)[["w", "h"]].max()
size["W"] = size["w"] + 0.2
size["H"] = size["h"] + 0.1
size.loc[size.index.isin(TERMINALS), "W"] = size["w"] + size["H"]
diamond = size.index == DECISION
size.loc[diamond, "W"] = size["w"] * 2 + 0.06  # the text box fits a diamond twice its width and height
size.loc[diamond, "H"] = size["h"] * 2 + 0.06
layout = layout.join(size[["W", "H"]], on=STEP_TYPE)

# Every row and column is as large as its largest shape, with equal gaps between them
row_h = layout.groupby(ROW)["H"].max().sort_index()
col_w = layout.groupby(COLUMN)["W"].max().sort_index()
row_y = -(row_h.cumsum() - row_h / 2 + V_GAP * pd.Series(range(len(row_h)), index=row_h.index))
col_x = col_w.cumsum() - col_w / 2 + H_GAP * pd.Series(range(len(col_w)), index=col_w.index)
layout["x"] = layout[COLUMN].map(col_x)
layout["y"] = layout[ROW].map(row_y)
track_right = (layout["x"] + layout["W"] / 2).max() + H_GAP / 2  # loops run outside all columns
track_left = (layout["x"] - layout["W"] / 2).min() - H_GAP / 2


def border(step, side):
    """Point where an arrow meets the border of a step's shape."""
    offset = {"top": (0, step["H"] / 2), "bottom": (0, -step["H"] / 2), "left": (-step["W"] / 2, 0)}
    dx, dy = offset.get(side, (step["W"] / 2, 0))
    return (step["x"] + dx, step["y"] + dy)


# Route every arrow in horizontal and vertical pieces
paths, answers = [], []
for i, arrow in arrows.iterrows():
    src, dst = layout.loc[arrow[STEP_ID]], layout.loc[arrow[NEXT_STEP]]
    d_col, d_row = dst[COLUMN] - src[COLUMN], dst[ROW] - src[ROW]
    side = "right" if d_col > 0 else "left"
    facing = "left" if d_col > 0 else "right"
    if d_col == 0 and d_row > 0:
        points = [border(src, "bottom"), border(dst, "top")]
    elif d_row < 0 or d_col == 0:
        on_right = src["x"] >= dst["x"]
        out = "right" if on_right else "left"
        track = track_right if on_right else track_left
        points = [border(src, out), (track, src["y"]), (track, dst["y"]), border(dst, out)]
    elif d_row == 0:
        points = [border(src, side), border(dst, facing)]
    elif src[STEP_TYPE] == DECISION:
        points = [border(src, side), (dst["x"], src["y"]), border(dst, "top")]
    else:
        points = [border(src, "bottom"), (src["x"], dst["y"]), border(dst, facing)]
    paths.append(pd.DataFrame(points, columns=["x", "y"]).assign(arrow=i))
    if pd.notna(arrow[EXIT_LABEL]):
        answers.append((points[0], points[1], str(arrow[EXIT_LABEL])))
paths = pd.concat(paths, ignore_index=True)

# Fit the diagram into the canvas below the title, one data unit = one inch times the scale
x_lo = min((layout["x"] - layout["W"] / 2).min(), paths["x"].min()) - 0.1
x_hi = max((layout["x"] + layout["W"] / 2).max(), paths["x"].max()) + 0.1
y_lo = (layout["y"] - layout["H"] / 2).min() - 0.05
y_hi = (layout["y"] + layout["H"] / 2).max() + 0.05
scale = min(1.0, 5.8 / (x_hi - x_lo), 5.45 / (y_hi - y_lo))
ax_w, ax_h = (x_hi - x_lo) * scale / 6, (y_hi - y_lo) * scale / 6
ax = fig.add_axes([(1 - ax_w) / 2, 0.02 + (0.91 - ax_h) / 2, ax_w, ax_h])
ax.set_xlim(x_lo, x_hi)
ax.set_ylim(y_lo, y_hi)
ax.set_axis_off()

# Arrow lines stop half a head short of the border, so the line cap stays under the head
heads = []
for _, path in paths.groupby("arrow", sort=False):
    (x0, y0), (x1, y1) = path[["x", "y"]].to_numpy()[-2:]
    length = abs(x1 - x0) + abs(y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    paths.loc[path.index[-1], ["x", "y"]] = (x1 - ux * HEAD_LEN / 2, y1 - uy * HEAD_LEN / 2)
    base_x, base_y = x1 - ux * HEAD_LEN, y1 - uy * HEAD_LEN
    heads.append(
        [
            (x1, y1),
            (base_x - uy * HEAD_HALF, base_y + ux * HEAD_HALF),
            (base_x + uy * HEAD_HALF, base_y - ux * HEAD_HALF),
        ]
    )

sns.lineplot(
    data=paths,
    x="x",
    y="y",
    units="arrow",
    estimator=None,
    sort=False,
    color=INK_SOFT,
    linewidth=1.6 * scale,
    legend=False,
    ax=ax,
)
for head in heads:
    ax.add_patch(Polygon(head, closed=True, facecolor=INK_SOFT, edgecolor="none", zorder=3))

# Shapes by step type: stadium for start and end, rectangle for a process, diamond for a decision
for step_id, step in layout.iterrows():
    color = type_color.get(step[STEP_TYPE], INK_SOFT)
    x, y, w, h = step["x"], step["y"], step["W"], step["H"]
    style = {"facecolor": to_rgba(color, 0.2), "edgecolor": color, "linewidth": 1.8 * scale, "zorder": 4}
    if step[STEP_TYPE] == DECISION:
        shape = Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)], closed=True, **style)
    else:
        rounding = h / 2 if step[STEP_TYPE] in TERMINALS else 0
        shape = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={rounding}", **style)
    ax.add_patch(shape)
    ax.text(
        x, y, texts[step_id], ha="center", va="center", fontsize=TEXT_PT * scale, color=INK, linespacing=1.2, zorder=5
    )

# Exit answers right beside the corner each one leaves
for (x0, y0), (x1, y1), answer in answers:
    if abs(y1 - y0) > abs(x1 - x0):
        ax.text(x0 + 0.05, y0 - 0.03, answer, ha="left", va="top", fontsize=ANSWER_PT * scale, color=INK, zorder=5)
    else:
        ha = "left" if x1 > x0 else "right"
        nudge = 0.05 if x1 > x0 else -0.05
        ax.text(x0 + nudge, y0 + 0.03, answer, ha=ha, va="bottom", fontsize=ANSWER_PT * scale, color=INK, zorder=5)

fig.suptitle("Thesis Submission · flowchart-basic · python · seaborn · anyplot.ai", y=0.98, fontsize=11, color=INK)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
