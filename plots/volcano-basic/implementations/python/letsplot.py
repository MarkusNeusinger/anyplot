"""anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.12)" if THEME == "light" else "rgba(240,239,232,0.12)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_DOWN = IMPRINT_PALETTE[2]  # blue: lower on line B
COLOR_UP = IMPRINT_PALETTE[4]  # matte red: higher on line B
COLOR_NEUTRAL = INK_MUTED  # theme-adaptive muted gray: not significant

# Constants
P_THRESHOLD = 1.3  # -log10(0.05)
FC_THRESHOLD = 1.0  # log2(2): two-fold change
UP, DOWN, NS = "Higher on line B", "Lower on line B", "Not significant"
ALPHA_COLORED, ALPHA_NEUTRAL = 0.85, 0.35  # a colored point stands out more than a gray one

# Columns: set these to your table's column names
TEST = "Chip test"  # role: label
LOG2FC = "Log2 ratio of the mean reading (line B vs. line A)"  # role: log2_fold_change
NLOGP = "-log10 p-value"  # role: neg_log10_pvalue
STATUS = "Status"  # role: significant

# Data: replace this block with your own table, for example df = pd.read_csv("chip_tests.csv")
rng = np.random.default_rng(42)
n_tests, n_up, n_down = 1000, 40, 40
n_same = n_tests - n_up - n_down

# Unchanged tests: ratio near zero, p-values spread evenly from 0 to 1
ratio_same = rng.normal(0, 0.35, n_same)
nlogp_same = -np.log10(rng.uniform(0, 1, n_same))


def changed_arm(sign, n):
    """Tests that differ between the lines: the bigger the change, the stronger the evidence."""
    size = 0.8 + rng.gamma(2.2, 0.6, n)
    return sign * size, np.maximum(3.0 * size + rng.normal(0, 0.8, n), 0.05)


ratio_up, nlogp_up = changed_arm(1, n_up)
ratio_down, nlogp_down = changed_arm(-1, n_down)

df = pd.DataFrame(
    {
        TEST: [f"T-{k:04d}" for k in rng.choice(np.arange(1, 10000), n_tests, replace=False)],
        LOG2FC: np.concatenate([ratio_same, ratio_up, ratio_down]).round(2),
        NLOGP: np.concatenate([nlogp_same, nlogp_up, nlogp_down]).round(2),
    }
)
significant = df[NLOGP] > P_THRESHOLD
df[STATUS] = np.select(
    [significant & (df[LOG2FC] > FC_THRESHOLD), significant & (df[LOG2FC] < -FC_THRESHOLD)], [UP, DOWN], default=NS
)
# Gray points are drawn first so the colored ones sit on top
df = df.iloc[np.argsort(df[STATUS] != NS, kind="stable")].reset_index(drop=True)

# Plot: reads only df and the constants above
point_tooltips = (
    layer_tooltips().title(f"@{{{TEST}}}").line(f"Ratio|@{{{LOG2FC}}}").line(f"-log10 p-value|@{{{NLOGP}}}")
)
plot = (
    ggplot(df, aes(x=LOG2FC, y=NLOGP, color=STATUS, alpha=STATUS))
    + geom_point(size=2.5, tooltips=point_tooltips)
    + geom_hline(
        yintercept=P_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.6, tooltips="none", show_legend=False
    )
    + geom_vline(
        xintercept=-FC_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.6, tooltips="none", show_legend=False
    )
    + geom_vline(
        xintercept=FC_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.6, tooltips="none", show_legend=False
    )
    + scale_color_manual(values=[COLOR_UP, COLOR_DOWN, COLOR_NEUTRAL], breaks=[UP, DOWN, NS])
    + scale_alpha_manual(values=[ALPHA_COLORED, ALPHA_COLORED, ALPHA_NEUTRAL], breaks=[UP, DOWN, NS])
    + labs(title="Two Chip Production Lines · volcano-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        axis_tooltip=element_blank(),
        plot_title=element_text(size=16, face="bold", color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_position="right",
    )
    + ggsize(800, 450)
)

# Output: PNG at 3200 x 1800 (scale 4), HTML for interactivity
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
