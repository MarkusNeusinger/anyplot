"""anyplot.ai
line-impurity-comparison: Gini Impurity vs Entropy Comparison
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
P = "Probability of class 1 (p)"  # role: p
IMPURITY = "Impurity measure (normalized)"  # role: extra
METRIC = "Criterion"  # role: extra
LOW = "Lower curve"  # role: extra
HIGH = "Upper curve"  # role: extra
NOTE = "Note"  # role: extra
ALIGN = "Alignment"  # role: extra
Y_END = "Arrow end"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("impurity.csv")
p = np.linspace(0, 1, 201)
# Gini impurity: 2p(1 - p); entropy: -p log2(p) - (1-p) log2(1-p), which is 0 at p = 0 and p = 1
gini = 2 * p * (1 - p)
with np.errstate(divide="ignore", invalid="ignore"):
    entropy = -p * np.log2(p) - (1 - p) * np.log2(1 - p)
entropy = np.nan_to_num(entropy, nan=0.0)
# Gini first so it gets Imprint position 1 (#009E73)
df = pd.DataFrame(
    {
        P: np.tile(p, 2),
        IMPURITY: np.concatenate([gini, entropy]),
        METRIC: ["Gini: 2p(1−p)"] * len(p) + ["Entropy: −Σ pᵢ log₂ pᵢ"] * len(p),
    }
)

# Plot: reads only df and the constants above
# One row per curve maximum (p = 0.5 for both)
peaks = df.loc[df.groupby(METRIC, sort=False)[IMPURITY].idxmax()]
p_peak = peaks[P].iloc[0]
top_peak = peaks[IMPURITY].max()
p_min, p_max = df[P].min(), df[P].max()
span = df[IMPURITY].max() - df[IMPURITY].min()

# Ribbon between the two curves
curves = df.pivot_table(index=P, columns=METRIC, values=IMPURITY, sort=False)
ribbon_df = pd.DataFrame({P: curves.index, LOW: curves.min(axis=1).to_numpy(), HIGH: curves.max(axis=1).to_numpy()})

# Callout above the entropy maximum, arrow from the label down to the peak marker
label_y = top_peak + 0.15 * span
arrow_df = pd.DataFrame({P: [p_peak], IMPURITY: [label_y - 0.04 * span], Y_END: [top_peak + 0.04 * span]})
main_label_df = pd.DataFrame({P: [p_peak], IMPURITY: [label_y], NOTE: [f"Maximum uncertainty at p = {p_peak:g}"]})

# Region label at the middle of the ribbon, edge notes inside both ends
x_region = p_min + 0.72 * (p_max - p_min)
y_region = float(np.interp(x_region, ribbon_df[P], (ribbon_df[LOW] + ribbon_df[HIGH]) / 2))
region_label_df = pd.DataFrame(
    {P: [x_region], IMPURITY: [y_region], NOTE: ["Shaded region:\ndifference between metrics"]}
)
boundary_df = pd.DataFrame(
    {
        P: [p_min + 0.07 * (p_max - p_min), p_max - 0.07 * (p_max - p_min)],
        IMPURITY: [df[IMPURITY].min() + 0.06 * span] * 2,
        NOTE: ["p → 0: both → 0", "p → 1: both → 0"],
        ALIGN: [0.0, 1.0],
    }
)

plot = (
    ggplot()  # noqa: F405
    # Shaded ribbon between curves
    + geom_ribbon(  # noqa: F405
        data=ribbon_df,
        mapping=aes(x=P, ymin=LOW, ymax=HIGH),  # noqa: F405
        fill=IMPRINT_PALETTE[2],
        alpha=0.12,
        tooltips="none",
    )
    # Main curves with interactive tooltips
    + geom_line(  # noqa: F405
        data=df,
        mapping=aes(x=P, y=IMPURITY, color=METRIC),  # noqa: F405
        size=1.5,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"@{{{METRIC}}}")
        .line(f"p = @{{{P}}}")
        .line(f"impurity = @{{{IMPURITY}}}"),
    )
    # Vertical guide at the maximum
    + geom_vline(xintercept=p_peak, color=INK_SOFT, size=0.5, linetype="dashed")  # noqa: F405
    # Arrow from the label to the entropy maximum
    + geom_segment(  # noqa: F405
        aes(x=P, y=IMPURITY, xend=P, yend=Y_END),  # noqa: F405
        data=arrow_df,
        color=INK_SOFT,
        size=0.6,
        arrow=arrow(angle=25, length=8, type="closed"),  # noqa: F405
    )
    # Open circle markers at the maxima
    + geom_point(  # noqa: F405
        aes(x=P, y=IMPURITY, color=METRIC),  # noqa: F405
        data=peaks,
        size=6,
        shape=21,
        fill=PAGE_BG,
        stroke=2,
        tooltips="none",
    )
    + geom_text(  # noqa: F405
        data=main_label_df,
        mapping=aes(x=P, y=IMPURITY, label=NOTE),  # noqa: F405
        size=4,
        color=INK,
        fontface="bold italic",
    )
    + geom_text(  # noqa: F405
        data=region_label_df,
        mapping=aes(x=P, y=IMPURITY, label=NOTE),  # noqa: F405
        size=3.5,
        color=INK_SOFT,
        fontface="italic",
    )
    + geom_text(  # noqa: F405
        data=boundary_df,
        mapping=aes(x=P, y=IMPURITY, label=NOTE, hjust=ALIGN),  # noqa: F405
        size=3.5,
        color=INK_SOFT,
        fontface="italic",
    )
    + scale_color_manual(values=IMPRINT_PALETTE)  # noqa: F405
    + scale_x_continuous(breaks=list(np.arange(0, 1.1, 0.1)), limits=[p_min, p_max])  # noqa: F405
    + scale_y_continuous(  # noqa: F405
        breaks=list(np.arange(0, 1.2, 0.2)), limits=[df[IMPURITY].min() - 0.06 * span, label_y + 0.05 * span]
    )
    + labs(  # noqa: F405
        title="line-impurity-comparison · python · letsplot · anyplot.ai",
        subtitle=(
            f"Both criteria peak at maximum uncertainty (p = {p_peak:g}), "
            "explaining why Gini and entropy yield similar tree structures"
        ),
        color="",
    )
    + guides(color=guide_legend(nrow=1))  # noqa: F405
    # Canvas: 800×450 × scale=4 → 3200×1800 px
    + ggsize(800, 450)  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        axis_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_title=element_text(size=12, color=INK),  # noqa: F405
        plot_title=element_text(size=16, face="bold", color=INK),  # noqa: F405
        plot_subtitle=element_text(size=10, color=INK_SOFT, face="italic"),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        legend_position="bottom",
        panel_grid_major=element_line(color=GRID, size=0.3),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        axis_line=element_blank(),  # noqa: F405
        axis_ticks=element_blank(),  # noqa: F405
        plot_margin=[20, 20, 10, 10],
    )
)

# Save — PNG + HTML (interactive)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
