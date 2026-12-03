"""anyplot.ai
arc-basic: Basic Arc Diagram
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_alpha_manual,
    scale_color_manual,
    scale_size_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — all eight positions in canonical order, first = brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (ordered strength levels), stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
STRENGTH_LEVELS = {1: "Weak", 2: "Moderate", 3: "Strong"}  # connection strength scale of the example
ARC_ALPHA = [0.70, 0.82, 0.95]  # semi-transparent arcs, a little firmer for stronger links
ARC_SIZE = [2.4, 3.4, 4.4]  # line width by strength, wide enough for the weakest arc to read
ARC_POINTS = 60  # points along each arc
HEIGHT_PER_STEP = 0.45  # arc height per node of distance between its ends

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
STRENGTH = "Strength"  # role: weights

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Character interactions in a story chapter; nodes sit on the line in order of first appearance
df = pd.DataFrame(
    [
        ("Elena", "Marcus", 3),
        ("Marcus", "Priya", 2),
        ("Elena", "Tobias", 2),
        ("Priya", "Lena", 1),
        ("Tobias", "Omar", 2),
        ("Lena", "Sofia", 1),
        ("Elena", "Viktor", 1),
        ("Marcus", "Omar", 2),
        ("Priya", "Tobias", 3),
        ("Omar", "Hana", 1),
        ("Sofia", "Jonas", 2),
        ("Elena", "Jonas", 1),
        ("Tobias", "Viktor", 2),
        ("Viktor", "Hana", 1),
        ("Hana", "Jonas", 2),
    ],
    columns=[SOURCE, TARGET, STRENGTH],
)

# Plot: reads only df and the constants above
X, Y, EDGE, LEVEL, PAIR, NAME = "x", "y", "edge", "Connection strength", "pair", "name"

nodes = list(pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel()))
position = {name: i for i, name in enumerate(nodes)}
levels = [STRENGTH_LEVELS.get(s, str(s)) for s in sorted(df[STRENGTH].unique())]

t = np.linspace(0, np.pi, ARC_POINTS)
arcs = []
for edge, (src, tgt, strength) in enumerate(df.itertuples(index=False)):
    x0, x1 = position[src], position[tgt]
    arcs.append(
        pd.DataFrame(
            {
                X: x0 + (x1 - x0) * (1 - np.cos(t)) / 2,
                Y: HEIGHT_PER_STEP * abs(x1 - x0) * np.sin(t),
                EDGE: edge,
                LEVEL: STRENGTH_LEVELS.get(strength, str(strength)),
                PAIR: f"{src} ↔ {tgt}",
            }
        )
    )
arc_df = pd.concat(arcs, ignore_index=True)
arc_df[LEVEL] = pd.Categorical(arc_df[LEVEL], categories=levels)
node_df = pd.DataFrame({X: range(len(nodes)), Y: 0.0, NAME: nodes})
top = arc_df[Y].max()
label_df = node_df.copy()
label_df[Y] = -top * 0.045  # node names sit just below the line

level_colors = [
    ramp_color(SEQ_MARKS, k / max(len(levels) - 1, 1)) for k in range(len(levels))
]  # weak → strong along the ramp
level_alphas = ARC_ALPHA[: len(levels)]
level_sizes = ARC_SIZE[: len(levels)]

plot = (
    ggplot()
    + geom_segment(
        data=pd.DataFrame({"x0": [0], "x1": [len(nodes) - 1], "y0": [0.0]}),
        mapping=aes(x="x0", xend="x1", y="y0", yend="y0"),
        color=INK_SOFT,
        size=0.6,
        alpha=0.4,
        tooltips="none",
    )
    + geom_path(
        data=arc_df,
        mapping=aes(x=X, y=Y, group=EDGE, color=LEVEL, size=LEVEL, alpha=LEVEL),
        tooltips=layer_tooltips().title(f"@{PAIR}").line(f"Strength|@{{{LEVEL}}}"),
    )
    + scale_color_manual(values=level_colors, breaks=levels, name=LEVEL)
    + scale_size_manual(values=level_sizes, breaks=levels, name=LEVEL)
    + scale_alpha_manual(values=level_alphas, breaks=levels, name=LEVEL)
    + geom_point(
        data=node_df,
        mapping=aes(x=X, y=Y),
        size=9,
        color=INK,
        fill=IMPRINT_PALETTE[3],
        stroke=1.5,
        shape=21,
        tooltips=layer_tooltips().title(f"@{NAME}"),
    )
    + geom_text(data=label_df, mapping=aes(x=X, y=Y, label=NAME), size=9, color=INK, fontface="bold", vjust=1)
    + scale_x_continuous(limits=[-0.6, len(nodes) - 0.4])
    + scale_y_continuous(limits=[-top * 0.14, top * 1.06])
    + labs(
        title="arc-basic · python · letsplot · anyplot.ai",
        subtitle="Character interactions in a story chapter — arc height grows with the distance between characters",
    )
    + theme(
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_subtitle=element_text(size=13, color=INK_SOFT),
        legend_position=[0.02, 0.97],
        legend_justification=[0, 1],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=12, face="bold", color=INK),
        legend_text=element_text(size=11, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save — theme-suffixed filenames, scale=4 → 3200×1800 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
