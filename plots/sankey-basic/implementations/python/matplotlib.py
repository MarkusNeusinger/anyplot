""" anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path


# Theme tokens (Imprint palette; see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order: each origin takes the next position.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout in diagram units (values share the vertical axis with the gaps between bars)
BAR_GAP = 14  # vertical gap between the bars of one stage
BAR_WIDTH = 0.035  # bar thickness along the flow direction
STAGE_SPACING = 1.0  # horizontal distance between two stages
BAND_ALPHA = 0.62
LABEL_FONTSIZE = 10
UNIT = "million"

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
VALUE = "Requests (millions)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
# Daily web requests in millions: four origins reach the CDN edge, which serves four outcomes.
df = pd.DataFrame(
    {
        SOURCE: ["Browsers", "Mobile app", "Partner API", "Crawlers"] + ["CDN edge"] * 4,
        TARGET: ["CDN edge"] * 4 + ["Cached replies", "App servers", "Redirects", "Blocked"],
        VALUE: [48, 36, 14, 10, 58, 36, 8, 6],
    }
)

# Plot: reads only df and the constants above
# Stage of a node: 0 for origins, otherwise one more than its deepest source.
nodes = list(dict.fromkeys(df[SOURCE].tolist() + df[TARGET].tolist()))
stage = dict.fromkeys(nodes, 0)
for _ in nodes:
    for src, tgt in zip(df[SOURCE], df[TARGET], strict=True):
        stage[tgt] = max(stage[tgt], stage[src] + 1)
last_stage = max(stage.values())

# A node's bar is as tall as the larger of what enters and what leaves it
height = {node: max(df.loc[df[TARGET] == node, VALUE].sum(), df.loc[df[SOURCE] == node, VALUE].sum()) for node in nodes}

# Stack each stage's bars top to bottom in table order, the whole stack centred on y = 0
top = {}
for s in range(last_stage + 1):
    members = [node for node in nodes if stage[node] == s]
    cursor = (sum(height[node] for node in members) + BAR_GAP * (len(members) - 1)) / 2
    for node in members:
        top[node] = cursor
        cursor -= height[node] + BAR_GAP

# Origins keep their own palette position; every other bar and the bands leaving it are neutral gray
color = {}
for i, node in enumerate(n for n in nodes if stage[n] == 0):
    color[node] = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
for node in nodes:
    color.setdefault(node, INK_MUTED)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Bands: ordered by the vertical position of the node at the other end, so bands never cross within a stage
out_cursor = dict(top)
in_cursor = dict(top)
edges = df.assign(_src_y=df[SOURCE].map(top), _tgt_y=df[TARGET].map(top)).sort_values(
    ["_src_y", "_tgt_y"], ascending=[False, False]
)
for src, tgt, value in zip(edges[SOURCE], edges[TARGET], edges[VALUE], strict=True):
    x0 = stage[src] * STAGE_SPACING + BAR_WIDTH / 2
    x1 = stage[tgt] * STAGE_SPACING - BAR_WIDTH / 2
    xm = (x0 + x1) / 2
    y0, y1 = out_cursor[src], in_cursor[tgt]
    out_cursor[src] -= value
    in_cursor[tgt] -= value
    outline = [
        (x0, y0),
        (xm, y0),
        (xm, y1),
        (x1, y1),
        (x1, y1 - value),
        (xm, y1 - value),
        (xm, y0 - value),
        (x0, y0 - value),
        (x0, y0),
    ]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
    codes.append(Path.CLOSEPOLY)
    ax.add_patch(PathPatch(Path(outline, codes), facecolor=color[src], edgecolor="none", alpha=BAND_ALPHA, linewidth=0))

# Node bars with name and total: left of the origins, right of the last stage, above the middle bars
for node in nodes:
    x = stage[node] * STAGE_SPACING
    ax.add_patch(
        Rectangle((x - BAR_WIDTH / 2, top[node] - height[node]), BAR_WIDTH, height[node], facecolor=color[node])
    )
    label = f"{node}\n{height[node]:g} {UNIT}"
    mid = top[node] - height[node] / 2
    if stage[node] == 0:
        ax.text(x - BAR_WIDTH, mid, label, ha="right", va="center", fontsize=LABEL_FONTSIZE, color=INK)
    elif stage[node] == last_stage:
        ax.text(x + BAR_WIDTH, mid, label, ha="left", va="center", fontsize=LABEL_FONTSIZE, color=INK)
    else:
        ax.text(x, top[node] + 3, label, ha="center", va="bottom", fontsize=LABEL_FONTSIZE, color=INK)

span = max(top.values()) + 14
ax.set_xlim(-0.45, last_stage * STAGE_SPACING + 0.45)
ax.set_ylim(-span, span)
ax.axis("off")
ax.set_title(
    "Web Requests per Day · sankey-basic · python · matplotlib · anyplot.ai",
    fontsize=11,
    fontweight="medium",
    color=INK,
    pad=12,
)
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
