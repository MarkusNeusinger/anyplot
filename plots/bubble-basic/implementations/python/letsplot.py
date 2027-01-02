""" anyplot.ai
bubble-basic: Basic Bubble Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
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
    geom_point,
    ggplot,
    ggsave,
    ggsize,
    ggtb,
    guide_legend,
    guides,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_size,
    scale_x_continuous,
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
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
PAYROLL = "Team Payroll (Million USD)"  # role: x
WIN_PCT = "Win Rate (%)"  # role: y
ATTENDANCE = "Avg. Attendance (K)"  # role: size
CONFERENCE = "Conference"  # optional color grouping

# Data - sports analytics: team payroll vs. win rate, bubble size = average attendance
rng = np.random.default_rng(42)
n_per_conference = 35
conference_offset = {"Eastern": 0.0, "Western": 5.0}
frames = []
for conference, offset in conference_offset.items():
    payroll = rng.uniform(90, 190, n_per_conference)
    frames.append(
        pd.DataFrame(
            {
                PAYROLL: payroll,
                WIN_PCT: 32 + offset + 0.28 * (payroll - 90) + rng.normal(0, 6, n_per_conference),
                ATTENDANCE: rng.gamma(18, 1.5, n_per_conference) + 1,
                CONFERENCE: conference,
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot
GROUP = df.columns[-1]  # the group column, whatever the table calls it
plot = (
    ggplot(df, aes(x=PAYROLL, y=WIN_PCT, size=ATTENDANCE, fill=GROUP))
    + geom_point(
        shape=21,
        color=INK_SOFT,
        stroke=0.4,
        alpha=0.55,
        tooltips=layer_tooltips()
        .line(f"@{{{GROUP}}}")
        .line(f"Payroll|@{{{PAYROLL}}}")
        .line(f"Win Rate|@{{{WIN_PCT}}}")
        .line(f"Avg. Attendance|@{{{ATTENDANCE}}}"),
    )
    + scale_size(
        range=[0, 13],
        trans="sqrt",
        limits=[0, df[ATTENDANCE].max()],
        breaks=np.round(np.linspace(df[ATTENDANCE].min(), df[ATTENDANCE].max(), 4), -1).tolist(),
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(expand=[0.02, 5])
    + guides(
        fill=guide_legend(nrow=1, override_aes={"size": 7, "alpha": 0.55, "color": INK_SOFT}),
        size=guide_legend(nrow=1, override_aes={"fill": IMPRINT_PALETTE[0], "color": INK_SOFT, "alpha": 0.55}),
    )
    + labs(title="bubble-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        # color must match fill explicitly: an unset color on panel_background
        # renders a visible default border once a legend is present, even
        # with panel_border=element_blank() (lets-plot 4.11.0 quirk).
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        axis_title=element_text(size=13, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=18, color=INK),
        plot_margin=[8, 20, 8, 20],
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        # color must match fill: legend frames are removed per the
        # decoration-removal checklist (no visible box border).
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        panel_grid_major=element_line(size=0.3, color=RULE),
        panel_grid_minor=element_blank(),
        legend_position="bottom",
        legend_box="horizontal",
        legend_spacing=20,
        legend_box_spacing=15,
    )
    + ggsize(800, 450)
)

# Save: static PNG without the interactive toolbar, HTML with letsplot's
# distinctive pan/zoom toolbar (ggtb) layered on top for the interactive export
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot + ggtb(), f"plot-{THEME}.html", path=".")
