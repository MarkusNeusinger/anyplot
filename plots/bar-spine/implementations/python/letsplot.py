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

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"
BORDER_COLOR = "rgba(128, 128, 128, 0.35)"  # theme-neutral separator, stays visible on both surfaces

# Constants
MIN_LABEL_SHARE = 0.08  # segments thinner than this share of the bar stay unlabeled

# Columns: set these to your table's column names
TIER = "Subscription Tier"  # role: x_category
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

# Plot: reads only df and the constants above
tiers = list(dict.fromkeys(df[TIER]))
statuses = list(dict.fromkeys(df[STATUS]))
table = df.pivot_table(index=TIER, columns=STATUS, values=CUSTOMERS, aggfunc="sum", sort=False).loc[tiers, statuses]
totals = table.sum(axis=1)
shares = table.div(totals, axis=0)

# Bar widths follow the marginal totals; each bar is stacked in the order of `statuses`
x_ends = (totals.cumsum() / totals.sum()).to_numpy()
x_starts = x_ends - (totals / totals.sum()).to_numpy()
y_tops = shares.cumsum(axis=1)
rects = pd.DataFrame(
    [
        {
            "xmin": x_starts[i],
            "xmax": x_ends[i],
            "ymin": y_tops.loc[tier, status] - shares.loc[tier, status],
            "ymax": y_tops.loc[tier, status],
            STATUS: status,
        }
        for i, tier in enumerate(tiers)
        for status in statuses
    ]
)
rects["x_mid"] = (rects["xmin"] + rects["xmax"]) / 2
rects["y_mid"] = (rects["ymin"] + rects["ymax"]) / 2
rects["share"] = rects["ymax"] - rects["ymin"]
rects["label"] = [f"{share:.0%}" for share in rects["share"]]
labels = rects[rects["share"] >= MIN_LABEL_SHARE].copy()

# Benchmark: the lowest share of the last status (churn) across tiers, drawn as a reference line
bench_status = statuses[-1]
best_tier = shares[bench_status].idxmin()
benchmark_y = 1.0 - shares.loc[best_tier, bench_status]
# A label that would sit on the benchmark line moves to the top quarter of its segment
on_line = (labels["y_mid"] - benchmark_y).abs() < 0.03
labels.loc[on_line, "y_mid"] = labels["ymin"] + 0.75 * labels["share"]
benchmark_label = pd.DataFrame(
    {
        "x": [x_starts[0] + 0.01],
        "y": [benchmark_y + 0.035],
        "label": [f"Lowest {bench_status.lower()} share: {best_tier} ({shares.loc[best_tier, bench_status]:.0%})"],
    }
)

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

plot = (
    ggplot(rects)
    + geom_rect(aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=STATUS), color=BORDER_COLOR, size=1.2)
    + geom_hline(yintercept=benchmark_y, linetype="dashed", color=ANYPLOT_AMBER, size=1)
    + geom_text(
        data=benchmark_label, mapping=aes(x="x", y="y", label="label"), color=INK, size=4, hjust=0, fontface="bold"
    )
    + geom_text(data=labels, mapping=aes(x="x_mid", y="y_mid", label="label"), color="#FAFAFA", size=5)
    + scale_fill_manual(values=dict(zip(statuses, IMPRINT_PALETTE, strict=False)))
    + scale_x_continuous(expand=[0, 0], breaks=list(rects["x_mid"][:: len(statuses)]), labels=tiers)
    + scale_y_continuous(expand=[0, 0], breaks=[0.0, 0.25, 0.5, 0.75, 1.0], labels=["0%", "25%", "50%", "75%", "100%"])
    + labs(x=TIER, y="Customer Proportion", title="bar-spine · python · letsplot · anyplot.ai")
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
