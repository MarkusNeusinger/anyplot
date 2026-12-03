"""anyplot.ai
bar-horizontal: Horizontal Bar Chart
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series
HIGHLIGHT = "#4467A3"  # Imprint palette position 3 — draws the eye to the leader

# Columns: set these to your table's column names
LANGUAGE = "Programming Language"  # role: category
USAGE = "Developers Using Language (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {
        LANGUAGE: ["Rust", "Go", "C", "PHP", "C++", "C#", "TypeScript", "Java", "Python", "JavaScript"],
        USAGE: [11.76, 13.24, 19.34, 20.87, 22.55, 29.81, 34.83, 35.35, 49.28, 65.36],
    }
)

# Plot: reads only df and the constants above
# Bars keep the data's order (ascending, so the largest sits at the top); the leader gets the accent color
LEADER = "Leader"
VALUE_LABEL = "Value label"
leader = df.loc[df[USAGE].idxmax(), LANGUAGE]
trailing = df.loc[df[USAGE].idxmin(), LANGUAGE]
plot_df = df.copy()
plot_df[LEADER] = plot_df[LANGUAGE] == leader
plot_df[VALUE_LABEL] = plot_df[USAGE].map(lambda v: f"{v:.1f}%")
ratio = df[USAGE].max() / df[USAGE].min()

# tooltips: lets-plot-distinctive interactive labels surfaced in the HTML export
bar_tooltips = layer_tooltips().line(f"@{{{LANGUAGE}}}").line(f"@{{{VALUE_LABEL}}}")

plot = (
    ggplot(plot_df, aes(x=USAGE, y=LANGUAGE, fill=LEADER))
    + geom_bar(stat="identity", width=0.65, alpha=0.9, show_legend=False, color=PAGE_BG, tooltips=bar_tooltips)
    + geom_text(aes(label=VALUE_LABEL), hjust="left", nudge_x=df[USAGE].max() * 0.023, size=4.2, color=INK_SOFT)
    + scale_fill_manual(values=[BRAND, HIGHLIGHT])
    + scale_x_continuous(limits=[0, df[USAGE].max() * 1.15], expand=[0, 0])
    + labs(
        x=USAGE,
        y=LANGUAGE,
        title="bar-horizontal · python · letsplot · anyplot.ai",
        subtitle=f"{leader} leads adoption, used by more than {int(ratio)}x as many developers as {trailing}",
    )
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_x=element_line(color=RULE, size=0.3),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title_x=element_text(size=12, color=INK),
        axis_title_y=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        plot_title=element_text(size=19, color=INK),
        plot_subtitle=element_text(size=11, color=INK_SOFT),
        legend_position="none",
    )
)

# Save as PNG (scale 4x for 3200 x 1800 px) and HTML for interactivity
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
