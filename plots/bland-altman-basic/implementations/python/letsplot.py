"""anyplot.ai
bland-altman-basic: Bland-Altman Agreement Plot
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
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
    geom_hline,
    geom_label,
    geom_point,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
BRAND = "#009E73"  # Position 1 - first categorical series
SECONDARY = "#C475FD"  # Position 2 - limits of agreement

# Columns: set these to your table's column names
METHOD1 = "Method 1 (mmHg)"  # role: method1
METHOD2 = "Method 2 (mmHg)"  # role: method2

# Data: simulated systolic blood pressure readings from two sphygmomanometers
np.random.seed(42)
n = 80
true_bp = np.random.normal(125, 15, n)
df = pd.DataFrame(
    {
        METHOD1: true_bp + np.random.normal(0, 3, n),  # reference, small error
        METHOD2: true_bp + np.random.normal(2, 4, n),  # new device, slight bias, larger error
    }
)

# Plot: reads only df and the constants above
MEAN = "Mean of Two Methods (mmHg)"
DIFF = "Difference (Method 1 - Method 2) (mmHg)"
ANNOT_X, ANNOT_Y, ANNOT_TEXT = "annotation x", "annotation y", "annotation text"

# Bland-Altman calculations
ba = df.copy()
ba[MEAN] = (df[METHOD1] + df[METHOD2]) / 2
ba[DIFF] = df[METHOD1] - df[METHOD2]
mean_diff = ba[DIFF].mean()
std_diff = ba[DIFF].std(ddof=1)
upper_loa = mean_diff + 1.96 * std_diff
lower_loa = mean_diff - 1.96 * std_diff

# Annotation labels, right-aligned with headroom past the data range so the
# label never sits on top of whichever point happens to be rightmost
annot_x = ba[MEAN].max() + (ba[MEAN].max() - ba[MEAN].min()) * 0.15
y_offset = (ba[DIFF].max() - ba[DIFF].min()) * 0.02
bias_df = pd.DataFrame(
    {ANNOT_X: [annot_x], ANNOT_Y: [mean_diff + y_offset], ANNOT_TEXT: [f"Mean bias: {mean_diff:.2f} mmHg"]}
)
loa_df = pd.DataFrame(
    {
        ANNOT_X: [annot_x, annot_x],
        ANNOT_Y: [upper_loa + y_offset, lower_loa - y_offset],
        ANNOT_TEXT: [f"+1.96 SD: {upper_loa:.2f} mmHg", f"-1.96 SD: {lower_loa:.2f} mmHg"],
    }
)

plot = (
    ggplot()
    + geom_point(
        aes(x=MEAN, y=DIFF),
        data=ba,
        color=BRAND,
        size=2.5,
        alpha=0.7,
        stroke=0.4,
        tooltips=layer_tooltips()
        .line(f"Method 1|@{{{METHOD1}}}")
        .line(f"Method 2|@{{{METHOD2}}}")
        .line(f"Mean|@{{{MEAN}}}")
        .line(f"Difference|@{{{DIFF}}}"),
    )
    + geom_hline(yintercept=mean_diff, color=BRAND, size=1.2)
    + geom_hline(yintercept=upper_loa, color=SECONDARY, size=0.7, linetype="dashed")
    + geom_hline(yintercept=lower_loa, color=SECONDARY, size=0.7, linetype="dashed")
    + geom_label(
        aes(x=ANNOT_X, y=ANNOT_Y, label=ANNOT_TEXT),
        data=bias_df,
        size=4,
        color=BRAND,
        fill=ELEVATED_BG,
        hjust=1,
        label_padding=0.3,
        label_r=0.1,
    )
    + geom_label(
        aes(x=ANNOT_X, y=ANNOT_Y, label=ANNOT_TEXT),
        data=loa_df,
        size=4,
        color=SECONDARY,
        fill=ELEVATED_BG,
        hjust=1,
        label_padding=0.3,
        label_r=0.1,
    )
    + labs(x=MEAN, y=DIFF, title="bland-altman-basic · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID_COLOR, size=0.3, linetype="solid"),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
    )
)

# Save PNG and HTML with theme-suffixed filenames
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
