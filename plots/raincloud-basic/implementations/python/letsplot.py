"""anyplot.ai
raincloud-basic: Basic Raincloud Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_boxplot,
    geom_jitter,
    geom_violin,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    position_nudge,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_discrete,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint marks ramp (one direction, low -> high), stops of the theme being rendered
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns
TRAINING = "Weekly training"  # role: category
HEART_RATE = "Resting heart rate (beats per minute)"  # role: value

# Data: invented resting heart rates of adults, grouped by weekly training
rng = np.random.default_rng(42)
groups = {
    "No training": [(55, 73.0, 5.5)],
    "1 to 2 hours": [(140, 68.0, 5.5)],
    "3 to 5 hours": [(110, 61.0, 5.0)],
    "Over 5 hours": [(48, 48.0, 2.2), (32, 63.0, 3.0)],  # two bumps
}
df = pd.DataFrame(
    {
        TRAINING: [name for name, parts in groups.items() for n, _, _ in parts for _ in range(n)],
        HEART_RATE: np.concatenate([rng.normal(m, s, n) for parts in groups.values() for n, m, s in parts]).round(1),
    }
)

# Plot: first group at the top of the y axis; one even step of the marks ramp per group
cat_order = list(df[TRAINING].unique())[::-1]
steps = [ramp_color(SEQ_MARKS, k / max(len(cat_order) - 1, 1)) for k in range(len(cat_order))]
span = df[HEART_RATE].max() - df[HEART_RATE].min()
x_low = df[HEART_RATE].min() - 0.03 * span
x_high = df[HEART_RATE].max() + 0.03 * span

plot = (
    ggplot(df, aes(x=HEART_RATE, y=TRAINING, fill=TRAINING, color=TRAINING))
    # Cloud: upper half of the violin, trimmed to the data, standing just above the box
    + geom_violin(
        trim=True, show_half=1, size=0.8, alpha=0.7, width=0.9, position=position_nudge(y=0.11), tooltips="none"
    )
    # Box on the baseline
    + geom_boxplot(
        width=0.18,
        outlier_size=0,
        outlier_alpha=0,
        fill=ELEVATED_BG,
        color=INK,
        size=0.8,
        alpha=0.95,
        show_legend=False,
        tooltips=layer_tooltips()
        .title(f"@{{{TRAINING}}}")
        .line("Median|@..middle..")
        .line("Lower quartile|@..lower..")
        .line("Upper quartile|@..upper..")
        .line("Lower whisker end|@..ymin..")
        .line("Upper whisker end|@..ymax..")
        .format("..middle..", ".1f")
        .format("..lower..", ".1f")
        .format("..upper..", ".1f")
        .format("..ymin..", ".1f")
        .format("..ymax..", ".1f"),
    )
    # Rain: jittered points a clear gap below the box
    + geom_jitter(
        width=0,
        height=0.04,
        size=4.0,
        alpha=0.5,
        shape=21,
        stroke=0.3,
        show_legend=False,
        position=position_nudge(y=-0.25),
        tooltips=layer_tooltips().title(f"@{{{TRAINING}}}").line(f"Resting heart rate|@{{{HEART_RATE}}}"),
    )
    + scale_fill_manual(values=steps)
    + scale_color_manual(values=steps)
    + scale_y_discrete(limits=cat_order)
    + scale_x_continuous(limits=[x_low, x_high])
    + labs(title="raincloud-basic · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=18, face="bold", color=INK),
        axis_title_x=element_text(size=12, color=INK, margin=[12, 0, 0, 0]),
        axis_title_y=element_text(size=12, color=INK, margin=[0, 12, 0, 0]),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=12, color=INK, face="bold"),
        axis_ticks=element_blank(),
        axis_line_x=element_blank(),
        axis_line_y=element_blank(),
        axis_tooltip=element_blank(),
        legend_position="none",
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=RULE, size=0.4),
        plot_margin=[40, 40, 30, 20],
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
