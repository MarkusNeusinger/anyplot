"""anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: plotnine 0.15.7 | Python 3.13.13
Quality: pending | Updated: 2026-12-01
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
    geom_path,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per ring in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TRACK_ALPHA = 0.20 if THEME == "light" else 0.32  # share of the ring color in its track (slightly stronger on dark)
N_SMOOTH = 400  # points along a full circle

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal

# Data: replace this block with your own table, for example df = pd.read_csv("goals.csv")
df = pd.DataFrame({METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12]})

# Plot: reads only df and the constants above
n_rings = len(df)
progress = np.minimum(df[VALUE] / df[GOAL], 1.0).to_numpy()  # sweep is clamped to one full turn
radii = np.arange(n_rings, 0, -1, dtype=float)  # first metric outermost, unit gap between rings
page_rgb = np.array([int(PAGE_BG[j : j + 2], 16) for j in (1, 3, 5)])

track_rows, arc_rows, ann_rows = [], [], []
color_dict, legend_breaks, legend_labels = {}, [], []

for i, row in df.iterrows():
    r = radii[i]
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    metric = row[METRIC]
    pct = f"{row[VALUE] / row[GOAL] * 100:.0f}"

    # Faint track: the ring color blended onto the page (clockwise from top: x = r sin, y = r cos)
    ring_rgb = np.array([int(color[j : j + 2], 16) for j in (1, 3, 5)])
    r_, g_, b_ = (ring_rgb * TRACK_ALPHA + page_rgb * (1 - TRACK_ALPHA)).astype(int)
    track_color = f"#{r_:02X}{g_:02X}{b_:02X}"
    thetas = np.linspace(0, 2 * np.pi, N_SMOOTH + 1)
    track_rows.append(pd.DataFrame({"x": r * np.sin(thetas), "y": r * np.cos(thetas), "group": f"{metric}_track"}))

    # Progress arc from 12 o'clock, sweeping clockwise
    arc_thetas = np.linspace(0, progress[i] * 2 * np.pi, max(3, int(N_SMOOTH * progress[i])))
    arc_rows.append(pd.DataFrame({"x": r * np.sin(arc_thetas), "y": r * np.cos(arc_thetas), "group": f"{metric}_arc"}))

    color_dict[f"{metric}_track"] = track_color
    color_dict[f"{metric}_arc"] = color
    legend_breaks.append(f"{metric}_arc")
    legend_labels.append(f"{metric}   {row[VALUE]} / {row[GOAL]}   ({pct}%)")

    # Percent label just outside the arc tip
    tip = progress[i] * 2 * np.pi
    ann_rows.append({"x": (r + 0.55) * np.sin(tip), "y": (r + 0.55) * np.cos(tip), "label": f"{pct}%"})

avg_pct = f"{np.nanmean(progress) * 100:.0f}"
df_center = pd.DataFrame({"x": [0.0, 0.0], "y": [0.22, -0.42], "label": [f"{avg_pct}%", "avg"]})
df_ann = pd.DataFrame(ann_rows)
df_tracks = pd.concat(track_rows, ignore_index=True)
df_arcs = pd.concat(arc_rows, ignore_index=True)
df_all = pd.concat([df_tracks, df_arcs], ignore_index=True)
df_all["group"] = pd.Categorical(df_all["group"], categories=list(color_dict))

limit = n_rings + 1.0
title = "gauge-activity-rings · python · plotnine · anyplot.ai"

plot = (
    ggplot(df_all, aes(x="x", y="y", group="group", color="group"))
    + geom_path(data=df_tracks, size=9, lineend="round")
    + geom_path(data=df_arcs, size=9, lineend="round")
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_center, color=INK, size=7, inherit_aes=False)
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_ann, color=INK_SOFT, size=5, inherit_aes=False)
    + coord_equal(xlim=(-limit, limit), ylim=(-limit, limit))
    + scale_color_manual(values=color_dict, breaks=legend_breaks, labels=legend_labels, name="")
    + labs(title=title, x=None, y=None)
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(color=INK, size=12, hjust=0.5),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_position="bottom",
        legend_title=element_blank(),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
