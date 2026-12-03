"""anyplot.ai
arc-basic: Basic Arc Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_colorbar,
    labs,
    scale_alpha_identity,
    scale_color_gradientn,
    scale_size_identity,
    theme,
    theme_void,
)


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (first series #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), low → high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
WEIGHT = "Interaction strength"  # role: weights

# Data: replace this block with your own edge table, for example df = pd.read_csv("edges.csv").
# Nodes sit on the line in order of first appearance across the rows, read left to right.
df = pd.DataFrame(
    [
        ("Elizabeth", "Darcy", 3),
        ("Darcy", "Jane", 2),
        ("Jane", "Bingley", 3),
        ("Jane", "Wickham", 1),
        ("Bingley", "Lydia", 2),
        ("Wickham", "Charlotte", 1),
        ("Elizabeth", "Collins", 1),
        ("Elizabeth", "Bingley", 2),
        ("Darcy", "Lydia", 2),
        ("Lydia", "Kitty", 1),
        ("Charlotte", "Gardiner", 2),
        ("Elizabeth", "Gardiner", 1),
        ("Bingley", "Collins", 2),
        ("Collins", "Kitty", 1),
        ("Kitty", "Gardiner", 2),
    ],
    columns=[SOURCE, TARGET, WEIGHT],
)

# Plot: reads only df and the constants above
nodes = pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel())
n_nodes = len(nodes)
pos = {name: i for i, name in enumerate(nodes)}
x_positions = np.linspace(0, 1, n_nodes)

w_min, w_max = df[WEIGHT].min(), df[WEIGHT].max()
w_norm = (df[WEIGHT] - w_min) / (w_max - w_min) if w_max > w_min else pd.Series(0.5, index=df.index)

# Each arc is a half circle over its two nodes; its height grows with the node distance
theta = np.linspace(0, np.pi, 60)
max_span = n_nodes - 1
arc_rows = []
for arc_id, row in df.iterrows():
    start, end = (pos[row[SOURCE]], pos[row[TARGET]])
    x_start, x_end = x_positions[start], x_positions[end]
    height = 0.72 * abs(end - start) / max_span
    arc_rows.append(
        pd.DataFrame(
            {
                "x": (x_start + x_end) / 2 - (x_end - x_start) / 2 * np.cos(theta),
                "y": height * np.sin(theta),
                "arc_id": arc_id,
                "weight": float(row[WEIGHT]),
                "size": 1.45 + 0.9 * w_norm[arc_id],
                "alpha": 0.72 + 0.2 * w_norm[arc_id],
            }
        )
    )
arc_df = pd.concat(arc_rows, ignore_index=True)
top = arc_df["y"].max()

baseline_df = pd.DataFrame({"x": [x_positions[0]], "xend": [x_positions[-1]], "y": [0.0], "yend": [0.0]})
node_df = pd.DataFrame({"x": x_positions, "y": 0.0})
label_df = pd.DataFrame({"x": x_positions, "y": -0.045 * top, "name": nodes})

weight_levels = sorted(df[WEIGHT].unique())
weight_names = {1: "Weak", 2: "Medium", 3: "Strong"}
legend_labels = [weight_names.get(w, str(w)) for w in weight_levels]

title = "Character Interactions · arc-basic · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_segment(
        baseline_df, aes(x="x", y="y", xend="xend", yend="yend"), color=INK_MUTED, size=0.5, linetype="solid"
    )
    + geom_path(arc_df, aes(x="x", y="y", group="arc_id", color="weight", size="size", alpha="alpha"))
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        name="Interaction\nStrength",
        breaks=weight_levels,
        labels=legend_labels,
        guide=guide_colorbar(direction="vertical"),
    )
    + scale_size_identity()
    + scale_alpha_identity()
    + geom_point(node_df, aes(x="x", y="y"), size=6, color=INK, stroke=1.2, fill=PAGE_BG)
    + geom_text(label_df, aes(x="x", y="y", label="name"), size=8, color=INK, fontweight="bold", va="top")
    + coord_cartesian(xlim=(-0.05, 1.03), ylim=(-0.11 * top, 1.03 * top))
    + labs(
        title=title, subtitle="Narrative connections in Chapter 1 — arc thickness and color encode interaction strength"
    )
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        plot_subtitle=element_text(size=9, ha="center", color=INK_SOFT),
        plot_margin=0.02,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="right",
        legend_box_spacing=0,
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key_height=30,
        legend_key_width=8,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
