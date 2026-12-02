""" anyplot.ai
ternary-basic: Basic Ternary Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.2)" if THEME == "light" else "rgba(240,239,232,0.2)"

# Imprint palette: single series takes position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
TICKS = [20, 40, 60, 80]  # grid and edge tick steps in percent
SQRT3_2 = np.sqrt(3) / 2  # height of the unit equilateral triangle


def to_xy(sand, silt, clay):
    """Cartesian position of a composition: Sand bottom-left, Silt bottom-right, Clay top."""
    total = sand + silt + clay
    return 0.5 * (2 * silt + clay) / total, SQRT3_2 * clay / total


# Columns: set these to your table's column names
SAND = "Sand (%)"  # role: component_a
SILT = "Silt (%)"  # role: component_b
CLAY = "Clay (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("soil.csv")
rng = np.random.default_rng(42)
rows = []
for _ in range(20):  # sand-rich samples
    sand = rng.uniform(60, 90)
    silt = rng.uniform(0, 100 - sand)
    rows.append((sand, silt, 100 - sand - silt))
for _ in range(20):  # silt-rich samples
    silt = rng.uniform(50, 80)
    sand = rng.uniform(0, 100 - silt)
    rows.append((sand, silt, 100 - silt - sand))
for _ in range(20):  # clay-rich samples
    clay = rng.uniform(40, 70)
    sand = rng.uniform(0, 100 - clay)
    rows.append((sand, 100 - clay - sand, clay))
df = pd.DataFrame(rows, columns=[SAND, SILT, CLAY]).round(1)

# Plot: reads only df and the constants above
x, y = to_xy(df[SAND], df[SILT], df[CLAY])
points = df.assign(x=x, y=y)

corners = pd.DataFrame({"x": [0.0, 1.0, 0.5, 0.0], "y": [0.0, 0.0, SQRT3_2, 0.0]})  # closed triangle outline

# Grid: for each tick, one line per component, parallel to the side opposite its vertex
fracs = np.array(TICKS) / 100
zeros = np.zeros_like(fracs)
ends = {
    "clay": ((1 - fracs, zeros, fracs), (zeros, 1 - fracs, fracs)),
    "silt": ((1 - fracs, fracs, zeros), (zeros, fracs, 1 - fracs)),
    "sand": ((fracs, 1 - fracs, zeros), (fracs, zeros, 1 - fracs)),
}
segments = []
for start, stop in ends.values():
    x0, y0 = to_xy(*start)
    x1, y1 = to_xy(*stop)
    segments.append(pd.DataFrame({"x": x0, "y": y0, "xend": x1, "yend": y1}))
grid = pd.concat(segments, ignore_index=True)

# Vertex labels sit outside their corners
vertex_labels = pd.DataFrame({"x": [0.0, 1.0, 0.5], "y": [-0.07, -0.07, SQRT3_2 + 0.06], "label": [SAND, SILT, CLAY]})

# Edge tick labels, one component per edge: Silt along the bottom (rises to the right),
# Clay along the right edge (rises upward), Sand along the left edge (rises downward)
bx, by = to_xy(1 - fracs, fracs, zeros)
rx, ry = to_xy(zeros, 1 - fracs, fracs)
lx, ly = to_xy(1 - fracs, zeros, fracs)
ticks = pd.concat(
    [
        pd.DataFrame({"x": bx, "y": by - 0.04, "label": TICKS}),
        pd.DataFrame({"x": rx + 0.04, "y": ry + 0.02, "label": TICKS}),
        pd.DataFrame({"x": lx - 0.04, "y": ly + 0.02, "label": [100 - t for t in TICKS]}),
    ],
    ignore_index=True,
).astype({"label": str})

# Tooltips carry the exact composition in the exported HTML
tooltips = layer_tooltips().line(f"{SAND}|@{{{SAND}}}").line(f"{SILT}|@{{{SILT}}}").line(f"{CLAY}|@{{{CLAY}}}")

margin = 0.14
plot = (
    ggplot()
    + geom_polygon(data=corners, mapping=aes(x="x", y="y"), fill=PAGE_BG, color=INK_SOFT, size=1.2)
    + geom_segment(data=grid, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=GRID, size=0.5)
    + geom_point(data=points, mapping=aes(x="x", y="y"), color=BRAND, size=4.5, alpha=0.9, tooltips=tooltips)
    + geom_text(data=vertex_labels, mapping=aes(x="x", y="y", label="label"), size=6, fontface="bold", color=INK)
    + geom_text(data=ticks, mapping=aes(x="x", y="y", label="label"), size=4, color=INK_SOFT)
    + coord_fixed(xlim=[-margin, 1 + margin], ylim=[-margin, SQRT3_2 + margin])
    + labs(title="ternary-basic · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=18, face="bold", color=INK),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
        legend_position="none",
    )
)

# The fixed aspect leaves transparent strips: a one-panel grid paints the whole canvas
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
