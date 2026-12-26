"""anyplot.ai
swarm-basic: Basic Swarm Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_crossbar,
    geom_point,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme-adaptive chrome tokens (Imprint palette + surface tokens)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Performance Score (0-100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
groups = {"Engineering": np.random.normal(82, 8, 45), "Marketing": np.random.normal(75, 12, 38)}
# Sales: bimodal (high and low performers)
groups["Sales"] = np.concatenate([np.random.normal(65, 6, 26), np.random.normal(88, 5, 26)])
# Support: tight distribution with a few outliers
groups["Support"] = np.concatenate([np.random.normal(70, 6, 37), [45, 48, 95]])
df = pd.DataFrame(
    {
        DEPARTMENT: np.repeat(list(groups), [len(v) for v in groups.values()]),
        SCORE: np.clip(np.concatenate(list(groups.values())), 0, 100),
    }
)

# Plot: reads only df and the constants above
departments = list(df[DEPARTMENT].unique())
position = {name: i for i, name in enumerate(departments)}
means = df.groupby(DEPARTMENT, sort=False)[SCORE].mean().reset_index()
means["x"] = means[DEPARTMENT].map(position)

# Swarm layout: every point keeps its score; only its sideways offset is computed.
# Distances are measured in canvas units (x: 1 per category slot, y: score points).
SLOT_PER_SCORE = 0.012  # one score point as a share of one category slot, on the 3200 x 1800 canvas
POINT_GAP = 0.030  # minimum center distance between two points, in category slots
df["x"] = 0.0
for name, group in df.groupby(DEPARTMENT, sort=False):
    placed = []  # (offset, score) of points already laid out, in score order
    for idx in group[SCORE].sort_values().index:
        score = df.loc[idx, SCORE]
        candidates = [0.0] + [sign * k * POINT_GAP / 4 for k in range(1, 80) for sign in (1, -1)]
        for offset in candidates:
            if all(
                np.hypot(offset - o, (score - s) * SLOT_PER_SCORE) >= POINT_GAP
                for o, s in placed
                if abs(score - s) * SLOT_PER_SCORE < POINT_GAP
            ):
                break
        placed.append((offset, score))
        df.loc[idx, "x"] = position[name] + offset

# Hover shows only department and score
df["hover"] = [f"{name}: {value:.1f}" for name, value in df[[DEPARTMENT, SCORE]].itertuples(index=False)]
hover = layer_tooltips().line("@hover")

# Grid at 15 % ink
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

title = "swarm-basic · python · letsplot · anyplot.ai"

# Plot
plot = (
    ggplot(df, aes(x="x", y=SCORE))
    + geom_point(aes(color=DEPARTMENT, fill=DEPARTMENT), size=4, alpha=0.7, tooltips=hover)
    + geom_crossbar(
        aes(x="x", y=SCORE, ymin=SCORE, ymax=SCORE), data=means, width=0.5, size=0.25, color=INK, tooltips="none"
    )
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(breaks=list(position.values()), labels=departments, name=DEPARTMENT)
    + labs(title=title)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        axis_tooltip=element_blank(),
        legend_position="none",
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
    )
    + ggsize(800, 450)
)

# Save PNG (scale=4 gives 3200x1800)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)

# Save HTML for interactive version
ggsave(plot, f"plot-{THEME}.html", path=".")
