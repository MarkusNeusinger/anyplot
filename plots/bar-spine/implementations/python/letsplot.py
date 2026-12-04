"""anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: letsplot 4.11.0 | Python 3.13.15
Quality: pending | Updated: 2026-09-27
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_rect,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"
BORDER_COLOR = "rgba(128, 128, 128, 0.35)"  # theme-neutral separator, stays visible on both surfaces
LABEL_MIN_SHARE = 0.08  # segments thinner than this stay unlabeled

# Theme: no panel stroke (size=0), so only the left and bottom axis lines frame the spine plot
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_blank(),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=12),
)

# Columns: set these to your table's column names
TIER = "Subscription Tier"  # role: x_category
STATUS = "Status"  # role: fill_category
COUNT = "Customers"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("churn.csv")
df = pd.DataFrame(
    {
        TIER: ["Basic"] * 2 + ["Standard"] * 2 + ["Premium"] * 2 + ["Enterprise"] * 2,
        STATUS: ["Retained", "Churned"] * 4,
        COUNT: [120, 180, 400, 200, 320, 80, 180, 20],
    }
)

# Plot: reads only df and the constants above
XMIN, XMAX, YMIN, YMAX, XMID, YMID, SHARE, LABEL = "xmin", "xmax", "ymin", "ymax", "xmid", "ymid", "share", "label"
table = df.pivot_table(index=TIER, columns=STATUS, values=COUNT, aggfunc="sum", sort=False)
statuses = list(table.columns)
tiers = list(table.index)
totals = table.sum(axis=1)
shares = table.div(totals, axis=0)

x_ends = (totals / totals.sum()).cumsum()
x_starts = x_ends - totals / totals.sum()
x_mids = (x_starts + x_ends) / 2

# One rectangle per tier x status; the first status sits at the bottom of each bar
records = []
for tier in tiers:
    low = 0.0
    for status in statuses:
        share = float(shares.loc[tier, status])
        records.append(
            {
                TIER: tier,
                STATUS: status,
                XMIN: float(x_starts[tier]),
                XMAX: float(x_ends[tier]),
                YMIN: low,
                YMAX: low + share,
                XMID: float(x_mids[tier]),
                YMID: low + share / 2,
                SHARE: share,
                LABEL: f"{share:.0%}",
            }
        )
        low += share
rects = pd.DataFrame(records)
df_labels = rects[rects[SHARE] >= LABEL_MIN_SHARE]

# The tier with the lowest churn share sets a benchmark: every other tier's churned
# segment is read against it directly (the last status is drawn on top).
churn_share = shares[statuses[-1]]
best_tier = churn_share.idxmin()
benchmark_y = 1.0 - churn_share.min()
benchmark_label = pd.DataFrame(
    {
        XMID: [float(x_starts.iloc[0]) + 0.01],
        YMID: [benchmark_y + 0.035],
        LABEL: [f"{best_tier}-level churn ({churn_share.min():.0%})"],
    }
)

plot = (
    ggplot(rects)
    + geom_rect(aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=STATUS), color=BORDER_COLOR, size=1.2)
    + geom_hline(yintercept=benchmark_y, linetype="dashed", color=ANYPLOT_AMBER, size=1)
    + geom_text(
        data=benchmark_label, mapping=aes(x=XMID, y=YMID, label=LABEL), color=INK, size=4, hjust=0, fontface="bold"
    )
    + geom_text(data=df_labels, mapping=aes(x=XMID, y=YMID, label=LABEL), color="#FAFAFA", size=5)
    + scale_fill_manual(values=dict(zip(statuses, IMPRINT_PALETTE, strict=False)), name=STATUS)
    + scale_x_continuous(expand=[0, 0], breaks=list(x_mids), labels=tiers)
    + scale_y_continuous(expand=[0, 0], breaks=[0.0, 0.25, 0.5, 0.75, 1.0], labels=["0%", "25%", "50%", "75%", "100%"])
    + labs(x=TIER, y="Customer Proportion", title="bar-spine · python · letsplot · anyplot.ai")
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
