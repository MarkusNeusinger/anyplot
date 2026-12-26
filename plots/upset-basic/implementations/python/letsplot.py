"""anyplot.ai
upset-basic: UpSet Plot for Multi-Set Intersection Analysis
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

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
    geom_bar,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    ggbunch,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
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
INACTIVE = "#C0BDB5" if THEME == "light" else "#404038"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Imprint sequential ramp for marks (stops per theme), used for the ordered intersection degree
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
MAX_INTERSECTIONS = 12  # columns shown, largest first

ELEMENT = "User"  # role: element
SETS = ["Email", "Social", "Search", "Referral", "Direct"]  # role: set_

# Data: user acquisition channels; replace with your own table, one row per element,
# one boolean column per set, for example df = pd.DataFrame({ELEMENT: ids, "Email": [True, ...], ...})
np.random.seed(42)
n_users = 1000
probs = [0.42, 0.55, 0.38, 0.25, 0.32]
member = np.column_stack([np.random.random(n_users) < p for p in probs])
df = pd.DataFrame(member, columns=SETS)
df.insert(0, ELEMENT, [f"user-{i + 1}" for i in range(n_users)])
df = df[df[SETS].any(axis=1)].reset_index(drop=True)

# Plot
set_sizes = df[SETS].sum()

# Intersections sorted by size
combo = df[SETS].apply(lambda row: frozenset(row.index[row]), axis=1).rename("combo")
inter = combo.groupby(combo).size().rename("count").reset_index()
inter = inter.sort_values("count", ascending=False).head(MAX_INTERSECTIONS).reset_index(drop=True)
inter["idx"] = range(len(inter))
inter["degree"] = inter["combo"].apply(len)
inter["degree_str"] = inter["degree"].astype(str)
size_rank = list(set_sizes.sort_values(ascending=False).index)
inter["label"] = inter["combo"].apply(lambda c: " & ".join(s for s in size_rank if s in c))

# Set ordering: smallest size at bottom (y=0), largest at top
set_sizes = set_sizes.sort_values(ascending=True)
ordered_sets = list(set_sizes.index)
set_y = {s: i for i, s in enumerate(ordered_sets)}

# Dot matrix and connecting lines
dot_df = pd.DataFrame(
    [
        {"x": row["idx"], "y": set_y[s], "active": s in row["combo"], "label": row["label"], "count": row["count"]}
        for _, row in inter.iterrows()
        for s in ordered_sets
    ]
)
line_df = pd.DataFrame(
    [
        {"x": row["idx"], "ymin": min(ys), "ymax": max(ys)}
        for _, row in inter.iterrows()
        if len(ys := [set_y[s] for s in ordered_sets if s in row["combo"]]) > 1
    ]
)

# Set size bars (geom_rect for precise horizontal bars)
bar_h = 0.38
set_df = pd.DataFrame({"y": [set_y[s] for s in ordered_sets], "xmax": set_sizes.values})
set_df["xmin"] = 0
set_df["name"] = ordered_sets
set_df["size_label"] = set_df["xmax"].astype(str)
set_df["ymin"] = set_df["y"] - bar_h
set_df["ymax"] = set_df["y"] + bar_h

# Shared axis limits
y_lim = [-0.6, len(ordered_sets) - 0.4]
y_breaks = list(range(len(ordered_sets)))
x_lim = [-0.7, len(inter) - 0.3]
x_breaks = list(range(len(inter)))

# Shared base theme
base_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major=element_line(color=INK_SOFT, size=0.15),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    axis_tooltip=element_blank(),
    plot_title=element_text(color=INK, size=16, face="bold"),
    legend_background=element_rect(fill=ELEVATED_BG),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=10),
)

# Intersection size bars (top panel), colored by degree; only degrees present
degrees = sorted(inter["degree"].unique())
degree_palette = {
    str(d): ramp_color(SEQ_MARKS, i / max(len(degrees) - 1, 1) if len(degrees) > 1 else 0.0)
    for i, d in enumerate(degrees)
}

p_top = (
    ggplot(inter, aes(x="idx", y="count", fill="degree_str"))
    + geom_bar(
        stat="identity", width=0.65, color=PAGE_BG, tooltips=layer_tooltips().title("@{label}").line("@{count} users")
    )
    + scale_fill_manual(values=degree_palette, name="Degree")
    + scale_x_continuous(limits=x_lim, breaks=x_breaks)
    + scale_y_continuous(expand=[0.02, 0])
    + labs(x="", y="Intersection Size", title="upset-basic · python · letsplot · anyplot.ai")
    + base_theme
    + theme(
        axis_text_x=element_blank(),
        axis_ticks_x=element_blank(),
        panel_grid_major_x=element_blank(),
        legend_position=[0.97, 0.95],
        legend_justification=[1, 1],
    )
)

# Dot matrix (bottom-right panel)
p_matrix = (
    ggplot()
    + geom_point(
        data=dot_df[~dot_df["active"]].reset_index(drop=True),
        mapping=aes(x="x", y="y"),
        color=INACTIVE,
        size=2.5,
        alpha=0.6,
        tooltips="none",
    )
    + geom_segment(data=line_df, mapping=aes(x="x", xend="x", y="ymin", yend="ymax"), color=BRAND, size=1.8)
    + geom_point(
        data=dot_df[dot_df["active"]].reset_index(drop=True),
        mapping=aes(x="x", y="y"),
        color=BRAND,
        size=4,
        tooltips=layer_tooltips().title("@{label}").line("@{count} users"),
    )
    + scale_x_continuous(limits=x_lim, breaks=x_breaks)
    + scale_y_continuous(limits=y_lim, breaks=y_breaks, labels=ordered_sets)
    + labs(x="", y="")
    + base_theme
    + theme(
        axis_ticks=element_blank(),
        panel_grid_major=element_blank(),
        axis_text_x=element_blank(),
        axis_title_x=element_blank(),
        axis_line_x=element_blank(),
    )
)

# Set size bars (bottom-left panel)
p_sets = (
    ggplot(set_df, aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"))
    + geom_rect(fill=BRAND, color=None, tooltips=layer_tooltips().title("@{name}").line("@{xmax} users"))
    + geom_text(
        aes(x="xmax", y="y", label="size_label"),
        data=set_df,
        color=INK,
        size=5,
        hjust=0,
        nudge_x=set_df["xmax"].max() * 0.03,
        tooltips="none",
    )
    + scale_x_continuous(limits=[0, set_df["xmax"].max() * 1.25], breaks=[0, 250, 500], expand=[0, 0])
    + scale_y_continuous(limits=y_lim, breaks=y_breaks, labels=ordered_sets)
    + labs(x="Set Size", y="")
    + base_theme
    + theme(axis_ticks_y=element_blank(), panel_grid_major=element_blank())
)

# Combine with ggbunch (800x450 base; scale=4 -> 3200x1800 px)
top_h = 0.58
left_w = 0.24
axis_h = (
    0.0675  # height of the set-size axis below its bars; the matrix has no axis, so its region ends that much higher
)
top_shift = 0.0285  # top panel starts further right: its y-axis title and ticks take less width than the matrix labels
fig = (
    ggbunch(
        [p_top, p_sets, p_matrix],
        [
            (left_w + top_shift, 0, 1 - left_w - top_shift, top_h),
            (0, top_h, left_w, 1 - top_h),
            (left_w, top_h, 1 - left_w, 1 - top_h - axis_h),
        ],
    )
    + ggsize(800, 450)
    + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))
)

# Save
ggsave(fig, f"plot-{THEME}.png", path=".", scale=4)
ggsave(fig, f"plot-{THEME}.html", path=".")
