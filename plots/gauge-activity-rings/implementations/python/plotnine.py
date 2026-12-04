""" anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-04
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
TRACK_ALPHA = 0.20 if THEME == "light" else 0.32  # track strength, slightly higher on dark surfaces
N_SMOOTH = 400  # points along a full circle

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
# Fitness tracker: Move / Exercise / Stand goals (spec example); the first row is the outermost ring
df = pd.DataFrame({METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12]})

# Plot: reads only df and the constants above
n_rings = len(df)
df["radius"] = np.arange(n_rings, 0, -1, dtype=float)  # outermost ring first, one unit apart
df["progress"] = (df[VALUE] / df[GOAL]).clip(upper=1.0)  # sweep is held at one full turn
df["pct"] = (df[VALUE] / df[GOAL] * 100).round()

# Page color as RGB, to blend each ring color onto it for the faint track
bg_rgb = np.array([int(PAGE_BG.lstrip("#")[j : j + 2], 16) for j in (0, 2, 4)])

track_rows = []
arc_rows = []
color_dict = {}
legend_breaks = []
legend_labels = []
ann_rows = []

for i, ring in df.iterrows():
    r = ring["radius"]
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    fg_rgb = np.array([int(color.lstrip("#")[j : j + 2], 16) for j in (0, 2, 4)])
    mixed = (fg_rgb * TRACK_ALPHA + bg_rgb * (1 - TRACK_ALPHA)).astype(int)
    track_color = "#" + "".join(f"{c:02X}" for c in mixed)

    track_key = f"{ring[METRIC]}_track"
    arc_key = f"{ring[METRIC]}_arc"

    # Full-circle background track
    thetas = np.linspace(0, 2 * np.pi, N_SMOOTH + 1)
    track_rows.append(pd.DataFrame({"x": r * np.sin(thetas), "y": r * np.cos(thetas), "group": track_key}))

    # Progress arc from 12 o'clock, sweeping clockwise
    n_pts = max(3, int(N_SMOOTH * ring["progress"]))
    arc_thetas = np.linspace(0, ring["progress"] * 2 * np.pi, n_pts)
    arc_rows.append(pd.DataFrame({"x": r * np.sin(arc_thetas), "y": r * np.cos(arc_thetas), "group": arc_key}))

    color_dict[track_key] = track_color
    color_dict[arc_key] = color

    legend_breaks.append(arc_key)
    legend_labels.append(f"{ring[METRIC]}   {ring[VALUE]} / {ring[GOAL]}   ({ring['pct']:.0f}%)")

    # Endpoint annotation: % label placed just outside the arc tip
    theta_end = ring["progress"] * 2 * np.pi
    r_lbl = r + 0.55
    ann_rows.append({"x": r_lbl * np.sin(theta_end), "y": r_lbl * np.cos(theta_end), "label": f"{ring['pct']:.0f}%"})

# Center headline: overall average completion, sized to the innermost ring
avg_pct = round(df["progress"].mean() * 100)
inner = df["radius"].min()
df_center = pd.DataFrame({"x": [0.0, 0.0], "y": [0.22 * inner, -0.42 * inner], "label": [f"{avg_pct}%", "avg"]})
df_ann = pd.DataFrame(ann_rows)

# Tracks drawn first (underneath), arcs drawn on top
df_tracks = pd.concat(track_rows, ignore_index=True)
df_arcs = pd.concat(arc_rows, ignore_index=True)
df_paths = pd.concat([df_tracks, df_arcs], ignore_index=True)
df_paths["group"] = pd.Categorical(df_paths["group"], categories=list(color_dict))

view = df["radius"].max() + 1.0
title = "gauge-activity-rings · python · plotnine · anyplot.ai"

plot = (
    ggplot(df_paths, aes(x="x", y="y", group="group", color="group"))
    + geom_path(data=df_tracks, size=9, lineend="round")
    + geom_path(data=df_arcs, size=9, lineend="round")
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_center, color=INK, size=4.5, inherit_aes=False)
    + geom_text(mapping=aes(x="x", y="y", label="label"), data=df_ann, color=INK_SOFT, size=5, inherit_aes=False)
    + coord_equal(xlim=(-view, view), ylim=(-view, view))
    + scale_color_manual(values=color_dict, breaks=legend_breaks, labels=legend_labels, name="")
    + labs(title=title, x=None, y=None)
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(color=INK, size=12, hjust=0.5),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_position="bottom",
        legend_title=element_blank(),
        legend_key=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
