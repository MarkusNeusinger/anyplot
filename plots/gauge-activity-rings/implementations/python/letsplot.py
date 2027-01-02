"""anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per ring in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal
UNIT = "Unit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
df = pd.DataFrame(
    {METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12], UNIT: ["kcal", "min", "hr"]}
)

# Plot: reads only df and the constants above
n_rings = len(df)
n_pts = 300

# Ring geometry, outer to inner; the stroke is a filled band of width ring_w so the round caps are exact
outer = 2.5
inner = 0.9
gap = min(0.8, (outer - inner) / max(n_rings - 1, 1))
ring_w = min(0.5, 0.6 * gap)
half_w = ring_w / 2
radii = [outer - i * gap for i in range(n_rings)]
ring_color_map = dict(zip(df[METRIC], IMPRINT_PALETTE, strict=False))
cap_phi = np.linspace(0, np.pi, 40)

# Polygon outlines: a full-ring band per ring as track, and a clockwise progress band from 12 o'clock.
# A partial arc is a band with a half-round cap of diameter ring_w at each end; a ring at or past its goal is a
# closed band without caps, so it has no seam.
track_rows, arc_rows = [], []
for (_, ring), r in zip(df.iterrows(), radii, strict=True):
    ratio = ring[VALUE] / ring[GOAL]
    frac = min(ratio, 1.0)
    pct_label = f"{ratio * 100:.0f}%"
    progress = f"{ring[VALUE]:g} / {ring[GOAL]:g} {ring[UNIT]}"

    a_full = np.linspace(np.pi / 2, np.pi / 2 - 2 * np.pi, n_pts + 1)
    full_x = np.concatenate([(r + half_w) * np.cos(a_full), (r - half_w) * np.cos(a_full[::-1])])
    full_y = np.concatenate([(r + half_w) * np.sin(a_full), (r - half_w) * np.sin(a_full[::-1])])
    track_rows.append(pd.DataFrame({"x": full_x, "y": full_y, "group": f"track_{ring[METRIC]}", "name": ring[METRIC]}))

    if frac >= 1.0:
        arc_x, arc_y = full_x, full_y
    else:
        a_end = np.pi / 2 - 2 * np.pi * frac
        a_arc = np.linspace(np.pi / 2, a_end, max(4, int(n_pts * frac) + 1))
        # End cap: from the outer edge over the direction of travel to the inner edge
        end_c = np.array([r * np.cos(a_end), r * np.sin(a_end)])
        end_n = np.array([np.cos(a_end), np.sin(a_end)])
        end_t = np.array([np.sin(a_end), -np.cos(a_end)])
        end_cap = end_c + half_w * (np.outer(np.cos(cap_phi), end_n) + np.outer(np.sin(cap_phi), end_t))
        # Start cap at 12 o'clock: from the inner edge against the direction of travel to the outer edge
        start_c = np.array([0.0, r])
        start_cap = start_c + half_w * (
            np.outer(np.cos(cap_phi + np.pi), [0.0, 1.0]) + np.outer(np.sin(cap_phi + np.pi), [1.0, 0.0])
        )
        arc_x = np.concatenate(
            [(r + half_w) * np.cos(a_arc), end_cap[:, 0], (r - half_w) * np.cos(a_arc[::-1]), start_cap[:, 0]]
        )
        arc_y = np.concatenate(
            [(r + half_w) * np.sin(a_arc), end_cap[:, 1], (r - half_w) * np.sin(a_arc[::-1]), start_cap[:, 1]]
        )
    arc_rows.append(
        pd.DataFrame(
            {
                "x": arc_x,
                "y": arc_y,
                "group": f"arc_{ring[METRIC]}",
                "name": ring[METRIC],
                "pct_label": pct_label,
                "progress": progress,
            }
        )
    )

track_df = pd.concat(track_rows, ignore_index=True)
arc_df = pd.concat(arc_rows, ignore_index=True)

# Labels below the rings, spread evenly across the width
label_x = (np.arange(n_rings) - (n_rings - 1) / 2) * (6.8 / n_rings)
pct = df[VALUE] / df[GOAL] * 100
progress_text = pd.Series(
    [f"{v:g} / {g:g} {u}" for v, g, u in zip(df[VALUE], df[GOAL], df[UNIT], strict=True)], index=df.index
)
pct_text = pd.Series([f"{p:.0f}%" for p in pct], index=df.index)
label_df = pd.DataFrame(
    {
        "x": label_x,
        "y": -3.2,
        "label": df[METRIC] + "  " + pct_text,
        "name": df[METRIC],
        "pct_label": pct_text,
        "progress": progress_text,
    }
)
sub_df = pd.DataFrame({"x": label_x, "y": -3.65, "label": progress_text})

# Center annotation, inside the innermost ring
center_df = pd.DataFrame([{"x": 0, "y": 0.22, "label": "Daily"}, {"x": 0, "y": -0.30, "label": "Activity"}])

# Title — scaled for length
title = "gauge-activity-rings · python · letsplot · anyplot.ai"
n_chars = len(title)
title_scale = 67 / n_chars if n_chars > 67 else 1.0
title_size = max(11, round(16 * title_scale))

TRACK_ALPHA = 0.15 if THEME == "light" else 0.25

anyplot_theme = theme_void() + theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_border=element_blank(),
    plot_title=element_text(color=INK, size=title_size, hjust=0.5),
    legend_position="none",
)

plot = (
    ggplot()
    # Background tracks (full bands, faint)
    + geom_polygon(
        data=track_df,
        mapping=aes(x="x", y="y", group="group", fill="name"),
        color="transparent",
        size=0,
        alpha=TRACK_ALPHA,
        show_legend=False,
        tooltips="none",
    )
    # Progress arcs: bands with half-round end caps, one hover box per arc
    + geom_polygon(
        data=arc_df,
        mapping=aes(x="x", y="y", group="group", fill="name"),
        color="transparent",
        size=0,
        show_legend=False,
        tooltips=layer_tooltips().line("@name").line("Progress: @pct_label").line("@progress"),
    )
    # Ring name + percentage labels (with letsplot interactive tooltips)
    + geom_text(
        data=label_df,
        mapping=aes(x="x", y="y", label="label", color="name"),
        size=4.0,
        hjust=0.5,
        show_legend=False,
        tooltips=layer_tooltips().line("@name").line("@pct_label").line("@progress"),
    )
    # Value / goal sub-labels
    + geom_text(
        data=sub_df, mapping=aes(x="x", y="y", label="label"), color=INK_MUTED, size=3.5, hjust=0.5, show_legend=False
    )
    # Center text
    + geom_text(data=center_df, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=4.0, show_legend=False)
    + scale_color_manual(values=ring_color_map)
    + scale_fill_manual(values=ring_color_map)
    + scale_x_continuous(limits=[-3.5, 3.5])
    + scale_y_continuous(limits=[-3.85, 2.85])
    + coord_fixed()
    + labs(title=title)
    + ggsize(600, 600)
    + anyplot_theme
)

# The one-panel grid paints the whole square canvas; coord_fixed alone leaves transparent strips
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save PNG (square canvas: 600 × 600 × scale=4 = 2400 × 2400 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
