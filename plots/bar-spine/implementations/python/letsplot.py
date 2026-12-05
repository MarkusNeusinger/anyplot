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
    scale_color_identity,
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"
BORDER_COLOR = "rgba(128, 128, 128, 0.35)"  # theme-neutral separator, stays visible on both surfaces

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

# Constants
MIN_LABEL_SHARE = 0.08  # segments thinner than this share of the bar stay unlabeled
LABEL_ON_FIRST = "#FAFAFA"  # light label on the green fill
LABEL_ON_OTHER = "#1A1A17"  # dark label on the lighter fills, in both themes

# Columns: set these to your table's column names
TIER = "Subscription tier"  # role: x_category
STATUS = "Status"  # role: fill_category
CUSTOMERS = "Customers"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("churn.csv")
df = pd.DataFrame(
    {
        TIER: ["Basic", "Basic", "Standard", "Standard", "Premium", "Premium", "Enterprise", "Enterprise"],
        STATUS: ["Retained", "Churned"] * 4,
        CUSTOMERS: [120, 180, 400, 200, 320, 80, 180, 20],
    }
)

# Plot
XMIN, XMAX, YMIN, YMAX = "xmin", "xmax", "ymin", "ymax"
X_MID, Y_MID, LABEL = "x_mid", "y_mid", "label"
SHARE = "share"
LABEL_COLOR = "label_color"

statuses = list(dict.fromkeys(df[STATUS]))
tiers = list(dict.fromkeys(df[TIER]))
table = df.pivot_table(index=TIER, columns=STATUS, values=CUSTOMERS, aggfunc="sum", sort=False)
totals = table.sum(axis=1)
edges = totals.cumsum() / totals.sum()
x_start = edges.shift(fill_value=0.0)

# One rectangle per tier x status: width from the tier's marginal total, height from its conditional share
shares = table.div(totals, axis=0)
y_top = shares.cumsum(axis=1)
segments = pd.concat(
    pd.DataFrame(
        {
            TIER: tiers,
            STATUS: status,
            XMIN: x_start.loc[tiers].to_numpy(),
            XMAX: edges.loc[tiers].to_numpy(),
            YMIN: (y_top[status] - shares[status]).loc[tiers].to_numpy(),
            YMAX: y_top[status].loc[tiers].to_numpy(),
            SHARE: shares[status].loc[tiers].to_numpy(),
        }
    )
    for status in statuses
)
segments[X_MID] = (segments[XMIN] + segments[XMAX]) / 2
segments[Y_MID] = (segments[YMIN] + segments[YMAX]) / 2
segments[LABEL] = [f"{v:.0%}" for v in segments[SHARE]]
segments[LABEL_COLOR] = [LABEL_ON_FIRST if v == statuses[0] else LABEL_ON_OTHER for v in segments[STATUS]]
labeled = segments[segments[SHARE] >= MIN_LABEL_SHARE]

# The last status is stacked on top; its lowest share across tiers is the benchmark every other tier is read against
top_status = statuses[-1]
best_share = shares[top_status].min()
best_tier = shares[top_status].idxmin()
benchmark_y = 1.0 - best_share
benchmark_label = pd.DataFrame(
    {
        XMIN: [segments[XMIN].min() + 0.01],
        Y_MID: [benchmark_y + 0.035],
        LABEL: [f"{best_tier}-level {top_status.lower()} share ({best_share:.0%})"],
    }
)
tier_mids = ((edges + x_start) / 2).loc[tiers]

plot = (
    ggplot(segments)
    + geom_rect(aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=STATUS), color=BORDER_COLOR, size=1.2)
    + geom_hline(yintercept=benchmark_y, linetype="dashed", color=ANYPLOT_AMBER, size=1)
    + geom_text(
        data=benchmark_label, mapping=aes(x=XMIN, y=Y_MID, label=LABEL), color=INK, size=4, hjust=0, fontface="bold"
    )
    + geom_text(data=labeled, mapping=aes(x=X_MID, y=Y_MID, label=LABEL, color=LABEL_COLOR), size=5)
    + scale_color_identity()
    + scale_fill_manual(values=dict(zip(statuses, IMPRINT_PALETTE, strict=False)), name=STATUS)
    + scale_x_continuous(expand=[0, 0], breaks=list(tier_mids), labels=tiers)
    + scale_y_continuous(expand=[0, 0], breaks=[0.0, 0.25, 0.5, 0.75, 1.0], labels=["0%", "25%", "50%", "75%", "100%"])
    + labs(x=TIER, y="Customer proportion", title="bar-spine · python · letsplot · anyplot.ai")
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
