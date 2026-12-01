"""anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot import ggsave


LetsPlot.setup_html()  # noqa: F405

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "#E0DFD8" if THEME == "light" else "#2A2A27"

# Imprint palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # brand green — bars contributing to 80%
CUMLINE_COLOR = IMPRINT_PALETTE[1]  # lavender — cumulative percentage line
THRESHOLD_COLOR = "#DDCC77"  # amber — warning/caution semantic anchor

# Constants
THRESHOLD_PCT = 80  # the Pareto 80/20 reference line
SEC_TICKS = [20, 40, 60, 80, 100]  # simulated secondary-axis ticks (percent)

# Columns: set these to your table's column names
CATEGORY = "Defect Type"  # role: category
COUNT = "Frequency (Count)"  # role: count
CUM_PCT = "Cumulative (%)"  # role: extra
CUM_SCALED = "Cumulative (count scale)"  # role: extra
CUM_LABEL = "Cumulative label"  # role: extra
BAR_COLOR = "Bar color"  # role: extra
NEXT_CATEGORY = "Next defect type"  # role: extra
NEXT_CUM_SCALED = "Next cumulative (count scale)"  # role: extra
SEC_LABEL = "Secondary axis label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("defects.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Scratches",
            "Dents",
            "Misalignment",
            "Cracks",
            "Discoloration",
            "Burrs",
            "Warping",
            "Contamination",
        ],
        COUNT: [186, 145, 98, 72, 54, 38, 27, 16],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(COUNT, ascending=False).reset_index(drop=True)
categories = df[CATEGORY].tolist()
total = df[COUNT].sum()
scale_factor = total / 100  # cumulative percent shares the primary count axis

df[CUM_PCT] = df[COUNT].cumsum() / total * 100
df[CUM_SCALED] = df[CUM_PCT] * scale_factor
df[CUM_LABEL] = df[CUM_PCT].map(lambda p: f"{p:.0f}%")
df[BAR_COLOR] = np.where(df[CUM_PCT] <= THRESHOLD_PCT, BRAND, INK_MUTED)
df[NEXT_CATEGORY] = df[CATEGORY].shift(-1)
df[NEXT_CUM_SCALED] = df[CUM_SCALED].shift(-1)

threshold_scaled = THRESHOLD_PCT * scale_factor
threshold_df = df.iloc[[0]].copy()
threshold_df[CUM_SCALED] = threshold_scaled
threshold_df[CUM_LABEL] = f"{THRESHOLD_PCT}%"

# Simulated secondary y-axis tick labels, anchored right of the last bar
sec_df = pd.DataFrame({CATEGORY: categories[-1], CUM_SCALED: [t * scale_factor for t in SEC_TICKS]})
sec_df[SEC_LABEL] = [f"{t}%" for t in SEC_TICKS]

# Title with dynamic font size (16px baseline for ~67-char title)
title = "bar-pareto · python · letsplot · anyplot.ai"
title_size = max(round(16 * 67 / len(title)) if len(title) > 67 else 16, 11)

plot = (
    ggplot(df, aes(x=CATEGORY, y=COUNT))  # noqa: F405
    + geom_bar(  # noqa: F405
        aes(fill=BAR_COLOR),  # noqa: F405
        stat="identity",
        width=0.72,
        tooltips=layer_tooltips()  # noqa: F405
        .title(f"@{{{CATEGORY}}}")
        .line(f"Count|@{{{COUNT}}}"),
        show_legend=False,
    )
    + scale_fill_identity()  # noqa: F405
    # Cumulative percentage line (segments span discrete axis positions)
    + geom_segment(  # noqa: F405
        data=df.iloc[:-1],
        mapping=aes(x=CATEGORY, y=CUM_SCALED, xend=NEXT_CATEGORY, yend=NEXT_CUM_SCALED),  # noqa: F405
        color=CUMLINE_COLOR,
        size=2.0,
        inherit_aes=False,
    )
    # Cumulative line markers
    + geom_point(  # noqa: F405
        mapping=aes(x=CATEGORY, y=CUM_SCALED),  # noqa: F405
        color=CUMLINE_COLOR,
        fill=PAGE_BG,
        size=5,
        shape=21,
        stroke=2.0,
        tooltips=layer_tooltips().line(f"Cumulative|@{{{CUM_LABEL}}}"),  # noqa: F405
    )
    # 80% threshold reference line (amber warning anchor)
    + geom_hline(yintercept=threshold_scaled, color=THRESHOLD_COLOR, size=1.0, linetype="dashed")  # noqa: F405
    + geom_text(  # noqa: F405
        data=threshold_df,
        mapping=aes(x=CATEGORY, y=CUM_SCALED, label=CUM_LABEL),  # noqa: F405
        color=THRESHOLD_COLOR,
        size=9,
        hjust=0.0,
        vjust=-0.7,
        fontface="bold",
        inherit_aes=False,
    )
    # Simulated secondary y-axis labels (right of last category)
    + geom_text(  # noqa: F405
        data=sec_df.iloc[:-1],
        mapping=aes(x=CATEGORY, y=CUM_SCALED, label=SEC_LABEL),  # noqa: F405
        color=CUMLINE_COLOR,
        size=6,
        hjust=-1.6,
        vjust=-0.6,
        fontface="bold",
        inherit_aes=False,
    )
    + geom_text(  # noqa: F405
        data=sec_df.iloc[[-1]],
        mapping=aes(x=CATEGORY, y=CUM_SCALED, label=SEC_LABEL),  # noqa: F405
        color=CUMLINE_COLOR,
        size=6,
        hjust=-1.6,
        vjust=1.8,
        fontface="bold",
        inherit_aes=False,
    )
    # Cumulative percentage annotations on the leading points
    + geom_text(  # noqa: F405
        data=df.iloc[:3],
        mapping=aes(x=CATEGORY, y=CUM_SCALED, label=CUM_LABEL),  # noqa: F405
        color=CUMLINE_COLOR,
        size=9,
        vjust=-1.5,
        fontface="bold",
        inherit_aes=False,
    )
    + scale_x_discrete(limits=categories)  # noqa: F405
    + scale_y_continuous(limits=[0, total * 1.08], expand=[0, 0, 0, 0])  # noqa: F405
    + labs(x=CATEGORY, y=COUNT, title=title, caption="Line: cumulative %  ·  Dashed: 80% threshold")  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        axis_text_x=element_text(angle=45, hjust=1, size=16, color=INK_SOFT),  # noqa: F405
        axis_text_y=element_text(size=16, color=INK_SOFT),  # noqa: F405
        axis_title=element_text(size=18, color=INK),  # noqa: F405
        plot_title=element_text(size=title_size, hjust=0.5, face="bold", color=INK),  # noqa: F405
        plot_caption=element_text(size=14, color=INK_SOFT, hjust=0.5),  # noqa: F405
        panel_grid_major_x=element_blank(),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        panel_grid_major_y=element_line(color=GRID_COLOR, size=0.3),  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        axis_line=element_line(color=INK_SOFT),  # noqa: F405
        plot_margin=[20, 90, 10, 10],
    )
    + ggsize(800, 450)  # noqa: F405
)

# Save — scale=4 yields 3200×1800 px from the 800×450 base
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
