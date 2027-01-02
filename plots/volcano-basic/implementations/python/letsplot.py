""" anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_LOWER = IMPRINT_PALETTE[2]  # blue: lower on line B
COLOR_HIGHER = IMPRINT_PALETTE[4]  # matte red: higher on line B
COLOR_NEUTRAL = INK_MUTED  # theme-adaptive muted gray: not significant

# Constants
P_THRESHOLD = 1.3  # -log10(0.05), raw p-values
FC_THRESHOLD = 1.0  # log2(2): two-fold change
HIGHER, LOWER, NS = "Higher on line B", "Lower on line B", "Not significant"
ALPHA_COLORED, ALPHA_NEUTRAL = 0.85, 0.35

# Columns: set these to your table's column names
TEST_ID = "Test code"  # role: label
LOG2FC = "Log2 ratio of the mean reading (line B vs. line A)"  # role: log2_fold_change
NLOGP = "-Log10 p-value"  # role: neg_log10_pvalue
STATUS = "Status"  # role: significant

# Data: replace this block with your own table, for example df = pd.read_csv("chip_tests.csv")
rng = np.random.default_rng(42)
n_tests, n_higher, n_lower = 1000, 40, 40
n_same = n_tests - n_higher - n_lower

# Unchanged tests: small ratios, p-values spread evenly from 0 to 1
same_ratio = rng.normal(0, 0.3, n_same)
same_nlogp = -np.log10(rng.uniform(0, 1, n_same))

# Changed tests: the larger the change, the more significant, with some scatter
changed_size = 0.4 + 2.8 * rng.beta(1.3, 1.6, n_higher + n_lower)
changed_sign = np.repeat([1, -1], [n_higher, n_lower])
changed_ratio = changed_sign * changed_size
changed_nlogp = np.clip(4.0 * (changed_size - 0.3) + rng.normal(0, 1.0, changed_size.size), 0.3, None)

test_number = rng.choice(np.arange(1, 10000), n_tests, replace=False)
df = pd.DataFrame(
    {
        TEST_ID: [f"T-{number:04d}" for number in test_number],
        LOG2FC: np.concatenate([same_ratio, changed_ratio]),
        NLOGP: np.concatenate([same_nlogp, changed_nlogp]),
    }
)
significant = df[NLOGP] > P_THRESHOLD
df[STATUS] = np.select(
    [significant & (df[LOG2FC] > FC_THRESHOLD), significant & (df[LOG2FC] < -FC_THRESHOLD)], [HIGHER, LOWER], default=NS
)

# Plot: reads only df and the constants above
plot = (
    ggplot()
    + geom_point(
        data=df,
        mapping=aes(x=LOG2FC, y=NLOGP, color=STATUS, alpha=STATUS),
        size=2.4,
        tooltips=layer_tooltips()
        .title(f"@{{{TEST_ID}}}")
        .format("^x", ".2f")
        .format("^y", ".2f")
        .line(f"{LOG2FC}|^x")
        .line(f"{NLOGP}|^y"),
    )
    + geom_hline(yintercept=P_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.6, tooltips="none")
    + geom_vline(xintercept=-FC_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.6, tooltips="none")
    + geom_vline(xintercept=FC_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.6, tooltips="none")
    + scale_color_manual(values=[COLOR_HIGHER, COLOR_LOWER, COLOR_NEUTRAL], breaks=[HIGHER, LOWER, NS])
    + scale_alpha_manual(values=[ALPHA_COLORED, ALPHA_COLORED, ALPHA_NEUTRAL], breaks=[HIGHER, LOWER, NS])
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
