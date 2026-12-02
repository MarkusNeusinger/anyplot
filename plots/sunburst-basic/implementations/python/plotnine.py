"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_equal,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Slightly lighter than the page in dark mode so ring boundaries stay visible
RING_SEP = PAGE_BG if THEME == "light" else "#2E2D2B"

# Imprint palette: all eight positions, one per top-level branch in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Ring bands (inner, outer radius, fill opacity): the gaps keep labels of neighbouring rings apart
RINGS = [(0.16, 0.50, 1.0), (0.60, 0.80, 0.72), (0.90, 1.08, 0.48)]
MIN_SHARE_L2 = 0.08  # a team ring segment is labelled from this share of the total
MIN_SHARE_L3 = 0.06  # a subproject segment is labelled from this share of the total
N_PTS = 60  # arc resolution

# Columns: set these to your table's column names
LEVEL_1 = "Department"  # role: level_1
LEVEL_2 = "Team"  # role: level_2
LEVEL_3 = "Subproject"  # role: level_3
VALUE = "Budget (M USD)"  # role: value
# Derived columns of the drawing geometry
X, Y, GROUP, LABEL, TIER = "x", "y", "group", "label", "tier"  # role: extra

# Data: company annual budget by department, team and subproject; replace with your own table
hierarchy = {
    "Engineering": {
        "Frontend": {"Web": 9, "Mobile": 6},
        "Backend": {"API": 8, "Data Pipeline": 7},
        "DevOps": {"Infra": 6, "CI/CD": 4},
    },
    "Marketing": {
        "Digital": {"Paid Ads": 6, "SEO": 4},
        "Brand": {"Design": 5, "Content": 3},
        "Events": {"Conferences": 4, "Webinars": 3},
    },
    "Operations": {
        "HR": {"Recruiting": 5, "Benefits": 3},
        "Finance": {"Accounting": 4, "Payroll": 3},
        "Legal": {"Contracts": 3, "Compliance": 2},
    },
    "R&D": {"Product": {"Roadmap": 5, "UX Research": 3}, "Data Science": {"ML": 4, "Analytics": 3}},
}
df = pd.DataFrame(
    [
        {LEVEL_1: dept, LEVEL_2: team, LEVEL_3: sub, VALUE: value}
        for dept, teams in hierarchy.items()
        for team, subs in teams.items()
        for sub, value in subs.items()
    ]
)

# Plot: reads only df and the constants above
levels = [LEVEL_1, LEVEL_2, LEVEL_3]
depts = df[LEVEL_1].unique().tolist()
total = df[VALUE].sum()
dept_colors = dict(zip(depts, IMPRINT_PALETTE, strict=False))


def arc_polygon(a0, a1, r_in, r_out):
    t = np.linspace(a0, a1, N_PTS)
    return np.concatenate([r_in * np.cos(t), r_out * np.cos(t[::-1])]), np.concatenate(
        [r_in * np.sin(t), r_out * np.sin(t[::-1])]
    )


polygons, labels = [], []
for depth, (r_in, r_out, _) in enumerate(RINGS):
    keys = levels[: depth + 1]
    seg = df.groupby(keys, sort=False)[VALUE].sum().reset_index()
    seg["end"] = seg[VALUE].cumsum() / total * 2 * np.pi - np.pi / 2
    seg["start"] = seg["end"] - seg[VALUE] / total * 2 * np.pi
    seg["name"] = seg[levels[depth]]
    seg["amount"] = seg[VALUE]
    seg["dept"] = seg[LEVEL_1]
    seg["id"] = seg[keys].astype(str).agg("/".join, axis=1)
    frame = []
    for row in seg.itertuples():
        xs, ys = arc_polygon(row.start, row.end, r_in, r_out)
        frame.append(pd.DataFrame({X: xs, Y: ys, GROUP: row.id, LEVEL_1: row.dept}))
        mid = (row.start + row.end) / 2
        share = row.amount / total
        if depth == 0:
            # Name and share stacked at one anchor, so near-horizontal wedges never collide
            r_lab = (r_in + r_out) / 2
            for text, tier in ((row.name, "dept"), (f"{round(share * 100)}%", "pct")):
                labels.append({X: r_lab * np.cos(mid), Y: r_lab * np.sin(mid), LABEL: text, TIER: tier})
        elif share >= (MIN_SHARE_L2 if depth == 1 else MIN_SHARE_L3):
            r_lab = (r_in + r_out) / 2
            labels.append({X: r_lab * np.cos(mid), Y: r_lab * np.sin(mid), LABEL: row.name, TIER: f"L{depth + 1}"})
    polygons.append(pd.concat(frame, ignore_index=True))
labels = pd.DataFrame(labels)

lim = RINGS[-1][1] * 1.2
plot = ggplot()
for depth, poly in enumerate(polygons):
    plot += geom_polygon(
        data=poly,
        mapping=aes(x=X, y=Y, group=GROUP, fill=LEVEL_1),
        color=RING_SEP,
        size=0.6 if depth == 0 else 0.4,
        alpha=RINGS[depth][2],
    )
plot = (
    plot
    + geom_text(
        data=labels[labels[TIER] == "dept"],
        mapping=aes(x=X, y=Y, label=LABEL),
        color=INK,
        size=5.5,
        fontweight="bold",
        ha="center",
        va="bottom",
    )
    + geom_text(
        data=labels[labels[TIER] == "pct"],
        mapping=aes(x=X, y=Y, label=LABEL),
        color=INK_SOFT,
        size=5,
        ha="center",
        va="top",
    )
    + geom_text(
        data=labels[labels[TIER] == "L2"],
        mapping=aes(x=X, y=Y, label=LABEL),
        color=INK,
        size=6.5,
        ha="center",
        va="center",
    )
    + geom_text(
        data=labels[labels[TIER] == "L3"],
        mapping=aes(x=X, y=Y, label=LABEL),
        color=INK,
        size=5.5,
        ha="center",
        va="center",
    )
    + scale_fill_manual(values=dept_colors, limits=depts, guide=None)
    + scale_color_manual(values=[RING_SEP], guide=None)
    + coord_equal()
    + scale_x_continuous(limits=(-lim, lim), breaks=[], expand=(0, 0))
    + scale_y_continuous(limits=(-lim, lim), breaks=[], expand=(0, 0))
    + labs(title="sunburst-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks_major_x=element_blank(),
        axis_ticks_major_y=element_blank(),
        axis_ticks_minor_x=element_blank(),
        axis_ticks_minor_y=element_blank(),
        legend_position="none",
        plot_title=element_text(color=INK, size=12, ha="center"),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
