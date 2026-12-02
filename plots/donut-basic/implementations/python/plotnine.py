"""anyplot.ai
donut-basic: Basic Donut Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import math
import os
import sys


# Remove script directory from path to avoid shadowing the installed plotnine package
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _HERE]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    annotate,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
LABEL_ON_WEDGE = "#F0EFE8"

# Constants
INNER_R = 0.55
OUTER_R = 1.00
LABEL_R = 1.08  # category labels outside the ring
PCT_R = 0.775  # percentage labels inside the ring
SMALL_THRESHOLD = 0.08  # segments under 8%: combine pct into category label
GAP = 0.008  # angular gap between wedges (radians)
SMALL_EXTRA = 0.2  # narrow segments push their label farther out, behind a leader line
LEADER_GAP = 0.06  # leader line stops short of its label
N_ARC = 80  # points per arc
X_LIM = 1.72
Y_LIM = 1.5
TITLE_PREFIX = "Budget by Department"

# Columns: set these to your table's column names
CATEGORY = "Department"  # role: category
VALUE = "Budget (USD thousand)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {CATEGORY: ["Engineering", "Marketing", "Operations", "Sales", "Support"], VALUE: [480, 210, 155, 125, 55]}
)

# Plot: reads only df and the constants above
total = df[VALUE].sum()
share = (df[VALUE] / total).to_numpy(dtype=float)
stop = math.pi / 2 - 2 * math.pi * np.cumsum(share)  # clockwise from 12 o'clock
start = stop + 2 * math.pi * share
mid = (start + stop) / 2

wedge_rows = []
for i, category in enumerate(df[CATEGORY]):
    inner_arc = np.linspace(stop[i] + GAP, start[i] - GAP, N_ARC)
    outer_arc = inner_arc[::-1]
    xs = np.concatenate([INNER_R * np.cos(inner_arc), OUTER_R * np.cos(outer_arc)])
    ys = np.concatenate([INNER_R * np.sin(inner_arc), OUTER_R * np.sin(outer_arc)])
    wedge_rows.append(pd.DataFrame({"x": xs, "y": ys, CATEGORY: category, "color": IMPRINT[i % len(IMPRINT)]}))
wedge_df = pd.concat(wedge_rows, ignore_index=True)

is_small = share < SMALL_THRESHOLD
label_r = LABEL_R + SMALL_EXTRA * is_small
label_ha = np.where(np.cos(mid) > 0.3, "left", np.where(np.cos(mid) < -0.3, "right", "center"))
label_df = pd.DataFrame(
    {
        "x": label_r * np.cos(mid),
        "y": label_r * np.sin(mid),
        "ha": label_ha,
        "label": [f"{c} {p * 100:.1f}%" if s else c for c, p, s in zip(df[CATEGORY], share, is_small, strict=True)],
    }
)
pct_df = pd.DataFrame(
    {"x": PCT_R * np.cos(mid), "y": PCT_R * np.sin(mid), "label": [f"{p * 100:.1f}%" for p in share]}
)[~is_small]

leader_df = pd.DataFrame(
    {
        "x": OUTER_R * np.cos(mid),
        "y": OUTER_R * np.sin(mid),
        "xend": (label_r - LEADER_GAP) * np.cos(mid),
        "yend": (label_r - LEADER_GAP) * np.sin(mid),
    }
)[is_small]

# Title with scaled fontsize for the mandated ~67-char title
TITLE = f"{TITLE_PREFIX} · donut-basic · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * min(1.0, 67 / len(TITLE))))

plot = (
    ggplot()
    + geom_polygon(aes(x="x", y="y", group=CATEGORY, fill="color"), data=wedge_df, color=PAGE_BG, size=1.0)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=leader_df, color=INK_SOFT, size=0.6)
    # Percentage labels inside ring — bold, on-wedge colour
    + geom_text(aes(x="x", y="y", label="label"), data=pct_df, size=13, fontweight="bold", color=LABEL_ON_WEDGE)
    # Category labels outside ring — regular weight, ink colour
    + geom_text(aes(x="x", y="y", label="label", ha="ha"), data=label_df, size=13, color=INK)
    # Center metric — prominent value
    + annotate("text", x=0, y=0.12, label=f"${total:,.0f}K", size=21, fontweight="bold", color=INK, ha="center")
    # Center sub-label — softer, smaller
    + annotate("text", x=0, y=-0.10, label="Total Budget", size=14, color=INK_SOFT, ha="center")
    + scale_fill_identity()
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-X_LIM, X_LIM))
    + scale_y_continuous(limits=(-Y_LIM, Y_LIM))
    + labs(title=TITLE)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_size, color=INK, ha="center", margin={"b": 16}),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        legend_position="none",
    )
)

# Save — 2400×2400 px (square format for symmetric donut chart)
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
