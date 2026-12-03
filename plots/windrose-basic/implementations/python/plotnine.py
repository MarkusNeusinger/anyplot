"""anyplot.ai
windrose-basic: Wind Rose Chart
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import math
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
    geom_polygon,
    geom_text,
    ggplot,
    guide_legend,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: used only when the data holds more speed bins than the ramp has colors
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Wind speed bins run cool (calm) to warm (strong); Imprint blue, cyan, green, amber, red
SPEED_RAMP = ["#4467A3", "#2ABCCD", "#009E73", "#DDCC77", "#AE3030"]
MAX_RINGS = 4  # frequency rings sit at a round step (1, 2 or 5 times a power of ten), at most about this many
N_ARC_POINTS = 20  # points along the arc of each wedge
WEDGE_GAP = 0.03  # radians inset on each side of a sector, leaves a thin gap between wedges

# Columns: set these to your table's column names
DIRECTION = "Direction"  # role: direction
SPEED = "Wind Speed (m/s)"  # role: speed
FREQUENCY = "Frequency (%)"  # role: frequency
X = "x"  # role: extra
Y = "y"  # role: extra
LABEL = "label"  # role: extra
GROUP = "group"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Simulated airport wind climatology, % of a year of observations per direction and speed bin
# (N/S dominance, minimal calm winds); directions run clockwise from north
frequencies = {
    "N": [4.8, 6.0, 4.3, 1.9, 0.7],
    "NE": [4.3, 3.6, 1.9, 0.7, 0.2],
    "E": [3.6, 2.9, 1.4, 0.5, 0.0],
    "SE": [4.3, 3.6, 2.2, 1.0, 0.2],
    "S": [5.3, 6.7, 4.5, 2.2, 1.0],
    "SW": [4.8, 4.3, 2.4, 1.2, 0.5],
    "W": [3.6, 2.9, 1.4, 0.5, 0.0],
    "NW": [4.3, 3.6, 1.9, 0.7, 0.2],
}
speed_bins = ["0-5", "5-10", "10-15", "15-20", "20+"]
df = pd.DataFrame(
    {
        DIRECTION: [d for d in frequencies for _ in speed_bins],
        SPEED: speed_bins * len(frequencies),
        FREQUENCY: [f for values in frequencies.values() for f in values],
    }
)

# Plot: reads only df and the constants above
directions = df[DIRECTION].dropna().unique().tolist()
bins = df[SPEED].dropna().unique().tolist()
n_dirs = len(directions)
sector_width = 2 * math.pi / n_dirs
dir_angles = {d: math.pi / 2 - i * sector_width for i, d in enumerate(directions)}  # north at top, clockwise
totals = df.groupby(DIRECTION, sort=False)[FREQUENCY].sum()
top = totals.max()

# Stacked wedges: one polygon per (direction, speed bin) with a positive frequency
stack = df.copy()
stack["outer"] = stack.groupby(DIRECTION, sort=False)[FREQUENCY].cumsum()
stack["inner"] = stack["outer"] - stack[FREQUENCY]
wedge_rows = []
drawn = stack.dropna(subset=[DIRECTION, SPEED])
drawn = drawn[drawn[FREQUENCY] > 0]
for wedge_id, (direction, speed, inner, outer) in enumerate(
    zip(drawn[DIRECTION], drawn[SPEED], drawn["inner"], drawn["outer"], strict=False)
):
    center = dir_angles[direction]
    start_angle = center + sector_width / 2 - WEDGE_GAP
    end_angle = center - sector_width / 2 + WEDGE_GAP
    arc = np.linspace(start_angle, end_angle, N_ARC_POINTS)
    # inner arc, then outer arc back, then close the polygon on the first inner point
    ring = [(inner, a) for a in arc] + [(outer, a) for a in arc[::-1]] + [(inner, start_angle)]
    for radius, angle in ring:
        wedge_rows.append({X: radius * math.cos(angle), Y: radius * math.sin(angle), GROUP: wedge_id, SPEED: speed})
wedges = pd.DataFrame(wedge_rows)
wedges[SPEED] = pd.Categorical(wedges[SPEED], categories=bins, ordered=True)

# Frequency rings (dashed circles), drawn as ordered paths
circle_angles = np.linspace(0, 2 * math.pi, 101)
magnitude = 10 ** math.floor(math.log10(top / 3))
ring_step = next(m * magnitude for m in (1, 2, 5, 10) if top / (m * magnitude) <= MAX_RINGS + 0.5)
ring_radii = [ring_step * k for k in range(1, int(top / ring_step) + 1) if ring_step * k < top]
rings = pd.DataFrame([{X: r * math.cos(a), Y: r * math.sin(a), GROUP: r} for r in ring_radii for a in circle_angles])

# Spokes: one per direction, reaching a little beyond the tallest stack
spoke_radius = top * 1.066
spokes = pd.DataFrame(
    [
        {X: r * math.cos(dir_angles[d]), Y: r * math.sin(dir_angles[d]), GROUP: i}
        for i, d in enumerate(directions)
        for r in (0, spoke_radius)
    ]
)

# Compass labels outside the rim
label_radius = top * 1.1675
compass = pd.DataFrame(
    [
        {LABEL: d, X: label_radius * math.cos(dir_angles[d]), Y: label_radius * math.sin(dir_angles[d])}
        for d in directions
    ]
)

# Ring labels sit in the angular gap between the first two sectors (east and north-east in the
# eight-sector sample), on blank background instead of on top of a colored segment
ring_label_angle = math.pi / 2 - 1.5 * sector_width
ring_labels = pd.DataFrame(
    [{LABEL: f"{r:g}%", X: r * math.cos(ring_label_angle), Y: r * math.sin(ring_label_angle)} for r in ring_radii]
)
axis_label = pd.DataFrame([{LABEL: FREQUENCY, X: -top * 0.127, Y: label_radius + top * 0.076}])

# Subtitle from the data: the direction pair (a direction and its opposite) with the largest share
half = n_dirs // 2
corridor_share = {i: totals.iloc[i] + totals.iloc[i + half] for i in range(half)}
subtitle = None
if corridor_share:
    best = max(corridor_share, key=corridor_share.get)
    best_pct = round(100 * corridor_share[best] / totals.sum())
    subtitle = (
        f"{directions[best]}–{directions[best + half]} corridor carries {best_pct}% of observations, "
        "the strongest axis in the record"
    )

extent = top * 1.269
plot = (
    ggplot()
    # geom_path keeps the point order (sorted by angle), unlike geom_line which re-sorts by x
    + geom_path(aes(x=X, y=Y, group=GROUP), data=rings, color=INK_SOFT, size=0.3, alpha=0.25, linetype="dashed")
    + geom_path(aes(x=X, y=Y, group=GROUP), data=spokes, color=INK_SOFT, size=0.25, alpha=0.35)
    + geom_polygon(aes(x=X, y=Y, fill=SPEED, group=GROUP), data=wedges, color=PAGE_BG, size=0.3, alpha=0.95)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=compass, size=16, fontweight="bold", color=INK)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=ring_labels, size=10, color=INK_SOFT, fontweight="bold")
    + geom_text(aes(x=X, y=Y, label=LABEL), data=axis_label, size=9, color=INK_SOFT, fontstyle="italic")
    + scale_fill_manual(
        values={b: (SPEED_RAMP + IMPRINT_PALETTE)[i % 13] for i, b in enumerate(bins)},
        name=SPEED,
        guide=guide_legend(reverse=False),
    )
    + scale_x_continuous(limits=(-extent, extent))
    + scale_y_continuous(limits=(-extent, extent))
    + coord_equal()
    + labs(title="windrose-basic · python · plotnine · anyplot.ai", subtitle=subtitle)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=None),
        plot_title=element_text(size=12, ha="center", color=INK, weight="bold"),
        plot_subtitle=element_text(size=8, ha="center", color=INK_MUTED, style="italic"),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        legend_position="bottom",
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        legend_key=element_rect(fill=ELEVATED_BG, color=None),
        legend_key_size=14,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
