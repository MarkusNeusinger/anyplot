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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Performance Score (0-100)"  # role: value
SLOT = "slot"  # derived below: category position on the x axis
X_POS = "x_pos"  # derived below: slot plus the swarm offset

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
# Swarm layout: each point moves sideways only as far as needed to clear the points already placed
PANEL_PX = (2900, 1500)  # approximate drawing area of the 3200x1800 canvas, in pixels
DOT_PX = 40  # center distance at which two points just touch
n_cat = df[DEPARTMENT].nunique()
x_px = PANEL_PX[0] / (n_cat + 0.6)  # pixels per category slot
y_px = PANEL_PX[1] / (df[SCORE].max() - df[SCORE].min() + 8)  # pixels per score unit
offsets = pd.Series(0.0, index=df.index)
for _, rows in df.groupby(DEPARTMENT, sort=False):
    placed = []
    for i in rows[SCORE].sort_values().index:
        y = df.at[i, SCORE] * y_px
        near = [(px, py) for px, py in placed if abs(py - y) < DOT_PX]
        for step in range(0, 200):
            x = ((step + 1) // 2) * DOT_PX / 4 * (1 if step % 2 else -1)
            if all((x - px) ** 2 + (y - py) ** 2 >= DOT_PX**2 for px, py in near):
                break
        placed.append((x, y))
        offsets[i] = x / x_px
categories = list(df[DEPARTMENT].unique())
df[SLOT] = df[DEPARTMENT].map({c: k + 1 for k, c in enumerate(categories)})
df[X_POS] = df[SLOT] + offsets.to_numpy()

means = df.groupby([DEPARTMENT, SLOT], sort=False)[SCORE].mean().reset_index()

title = "swarm-basic · python · letsplot · anyplot.ai"

# Plot
plot = (
    ggplot(df, aes(x=X_POS, y=SCORE))
    + geom_point(aes(color=DEPARTMENT, fill=DEPARTMENT), size=4, alpha=0.7)
    + geom_crossbar(aes(x=SLOT, y=SCORE, ymin=SCORE, ymax=SCORE), data=means, width=0.5, size=0.6, color=INK)
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(breaks=list(range(1, len(categories) + 1)), labels=categories)
    + labs(title=title, x=DEPARTMENT)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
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
