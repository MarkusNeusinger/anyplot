""" anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    ggtitle,
    scale_color_manual,
    scale_fill_manual,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one color per step type, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout spacing and text metrics in plot units
ROW_GAP = 1.1  # distance between the centers of two rows
COL_GAP = 2.75  # distance between the centers of two columns
CHAR_W = 0.088  # width of one character of the 11 px shape text
START, PROCESS, DECISION, END = "start", "process", "decision", "end"  # the flowchart step types
STEP_KINDS = [START, PROCESS, DECISION, END]  # an unknown step type is drawn as a process step
KIND_COLORS = dict(zip(STEP_KINDS, IMPRINT_PALETTE, strict=False))  # one Imprint color per step type
SHAPE_H = {START: 0.5, END: 0.5, PROCESS: 0.5, DECISION: 0.7}


def two_lines(text):
    """Split a label at the space nearest its middle when it is longer than 16 characters."""
    words = str(text).split()
    if len(str(text)) <= 16 or len(words) < 2:
        return str(text)
    cuts = [len(" ".join(words[:k])) for k in range(1, len(words))]
    k = int(np.argmin([abs(c - len(str(text)) / 2) for c in cuts])) + 1
    return " ".join(words[:k]) + "\n" + " ".join(words[k:])


# Columns: set these to your table's column names
STEP_ID = "Step"  # role: step_id
LABEL = "Label"  # role: label
STEP_TYPE = "Step type"  # role: step_type
NEXT_STEP = "Next step"  # role: next_step
EXIT_LABEL = "Exit answer"  # role: exit_label
ROW = "Row"  # role: row
COLUMN = "Column"  # role: column

# Data: replace this block with your own table, for example df = pd.read_csv("process.csv")
rows = [
    ("S1", "Harvest load arrives", "start", "S2", "", 0, 1),
    ("S2", "Take a grain sample", "process", "S3", "", 1, 1),
    ("S3", "Moisture under 14 %?", "decision", "S4", "yes", 2, 1),
    ("S3", "Moisture under 14 %?", "decision", "S9", "no", 2, 1),
    ("S4", "Grain free of mould?", "decision", "S5", "yes", 3, 1),
    ("S4", "Grain free of mould?", "decision", "S10", "no", 3, 1),
    ("S5", "Unload into the silo", "process", "S6", "", 4, 1),
    ("S6", "Grade A wheat?", "decision", "S7", "yes", 5, 1),
    ("S6", "Grade A wheat?", "decision", "S12", "no", 5, 1),
    ("S7", "Print the payment slip", "process", "S8", "", 6, 1),
    ("S8", "Delivery complete", "end", "", "", 7, 1),
    ("S9", "Run the grain dryer", "process", "S2", "", 2, 0),
    ("S10", "Reject the load", "process", "S11", "", 3, 2),
    ("S11", "Load sent back", "end", "", "", 4, 2),
    ("S12", "Apply the price discount", "process", "S7", "", 5, 2),
]
df = pd.DataFrame(rows, columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN])

# Plot: reads only df and the constants above
nodes = df.drop_duplicates(STEP_ID).dropna(subset=[ROW, COLUMN]).set_index(STEP_ID)
nodes["x"] = nodes[COLUMN].astype(float) * COL_GAP
nodes["y"] = -nodes[ROW].astype(float) * ROW_GAP
nodes["kind"] = nodes[STEP_TYPE].astype(str).str.lower().where(lambda k: k.isin(STEP_KINDS), PROCESS)
nodes["text"] = nodes[LABEL].map(two_lines)
nodes["chars"] = nodes["text"].map(lambda t: max(len(part) for part in t.split("\n")))
nodes["h"] = nodes["kind"].map(SHAPE_H)

# One size per step type, large enough for its longest text
text_w = nodes.groupby("kind")["chars"].transform("max") * CHAR_W
nodes["w"] = np.where(
    nodes["kind"] == DECISION,
    text_w / 0.62 + 0.15,
    np.where(nodes["kind"].isin([START, END]), text_w + nodes["h"] + 0.1, text_w + 0.35),
)

# Shape outlines: stadium for start and end, diamond for decisions, rectangle otherwise
arc = np.linspace(-np.pi / 2, np.pi / 2, 24)
polygons = []
for step, n in nodes.iterrows():
    hw, hh = n["w"] / 2, n["h"] / 2
    if n["kind"] == DECISION:
        px, py = np.array([0, hw, 0, -hw, 0]), np.array([hh, 0, -hh, 0, hh])
    elif n["kind"] in (START, END):
        core = hw - hh
        px = np.concatenate([[0], core + hh * np.cos(arc), -core - hh * np.cos(arc), [0]])
        py = np.concatenate([[hh], hh * np.sin(arc[::-1]), hh * np.sin(arc), [hh]])
    else:
        px, py = np.array([0, hw, hw, -hw, -hw, 0]), np.array([hh, hh, -hh, -hh, hh, hh])
    polygons.append(pd.DataFrame({"x": n["x"] + px, "y": n["y"] + py, "step": step, "kind": n["kind"]}))
shapes = pd.concat(polygons, ignore_index=True)

# Arrows: horizontal and vertical pieces from the border of one shape to the border of the next
pieces, heads, answers = [], [], []
edges = df[df[NEXT_STEP].notna() & (df[NEXT_STEP].astype(str) != "")]
for edge_no, edge in edges.iterrows():
    if edge[STEP_ID] not in nodes.index or edge[NEXT_STEP] not in nodes.index:
        continue
    s, t = nodes.loc[edge[STEP_ID]], nodes.loc[edge[NEXT_STEP]]
    dx, dy = np.sign(t["x"] - s["x"]), np.sign(t["y"] - s["y"])
    if dx == 0 and dy < 0:
        path = [(s["x"], s["y"] - s["h"] / 2), (t["x"], t["y"] + t["h"] / 2)]
    elif dx == 0:
        track = s["x"] + max(s["w"], t["w"]) / 2 + 0.3
        path = [(s["x"] + s["w"] / 2, s["y"]), (track, s["y"]), (track, t["y"]), (t["x"] + t["w"] / 2, t["y"])]
    elif dy == 0:
        path = [(s["x"] + dx * s["w"] / 2, s["y"]), (t["x"] - dx * t["w"] / 2, t["y"])]
    elif s["kind"] == DECISION:
        path = [(s["x"] + dx * s["w"] / 2, s["y"]), (t["x"], s["y"]), (t["x"], t["y"] - dy * t["h"] / 2)]
    else:
        path = [(s["x"], s["y"] + dy * s["h"] / 2), (s["x"], t["y"]), (t["x"] - dx * t["w"] / 2, t["y"])]
    pieces += [{"x": px, "y": py, "arrow_id": edge_no} for px, py in path]
    heads.append({"x": path[-2][0], "y": path[-2][1], "xend": path[-1][0], "yend": path[-1][1]})
    answer = "" if pd.isna(edge[EXIT_LABEL]) else str(edge[EXIT_LABEL])
    if answer:
        (x0, y0), (x1, y1) = path[0], path[1]
        if x0 == x1:
            answers.append({"x": x0 + 0.09, "y": y0 - 0.13, "answer": answer, "hjust": "left"})
        else:
            side = np.sign(x1 - x0)
            answers.append(
                {"x": x0 + side * 0.1, "y": y0 + 0.12, "answer": answer, "hjust": "left" if side > 0 else "right"}
            )
arrows = pd.DataFrame(pieces, columns=["x", "y", "arrow_id"])
arrow_heads = pd.DataFrame(heads, columns=["x", "y", "xend", "yend"])
exits = pd.DataFrame(answers, columns=["x", "y", "answer", "hjust"])

pad = 0.35
x_lim = [float((nodes["x"] - nodes["w"] / 2).min() - pad), float((nodes["x"] + nodes["w"] / 2).max() + pad)]
y_lim = [float((nodes["y"] - nodes["h"] / 2).min() - pad), float((nodes["y"] + nodes["h"] / 2).max() + pad)]

chart = (
    ggplot()
    + geom_path(aes(x="x", y="y", group="arrow_id"), data=arrows, color=INK_SOFT, size=0.9, tooltips="none")
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=arrow_heads,
        color=INK_SOFT,
        size=0.9,
        arrow=arrow(angle=25, length=9, type="closed"),
        tooltips="none",
    )
    + geom_polygon(
        aes(x="x", y="y", group="step", fill="kind", color="kind"), data=shapes, alpha=0.22, size=1.1, tooltips="none"
    )
    + geom_text(aes(x="x", y="y", label="text"), data=nodes.reset_index(), color=INK, size=5.5, lineheight=1.1)
    + geom_text(
        aes(x="x", y="y", label="answer"),
        data=exits[exits["hjust"] == "left"],
        color=INK_SOFT,
        size=5,
        fontface="italic",
        hjust=0,
    )
    + geom_text(
        aes(x="x", y="y", label="answer"),
        data=exits[exits["hjust"] == "right"],
        color=INK_SOFT,
        size=5,
        fontface="italic",
        hjust=1,
    )
    + scale_fill_manual(values=KIND_COLORS, guide="none")
    + scale_color_manual(values=KIND_COLORS, guide="none")
    + coord_fixed(ratio=1, xlim=x_lim, ylim=y_lim)
    + ggtitle("flowchart-basic · python · letsplot · anyplot.ai")
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(color=INK, size=16, hjust=0.5),
        legend_position="none",
        axis_line=element_blank(),
    )
)

plot = gggrid([chart]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
