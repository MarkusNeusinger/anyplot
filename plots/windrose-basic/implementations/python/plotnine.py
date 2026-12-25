""" anyplot.ai
windrose-basic: Wind Rose Chart
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-25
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

# Imprint sequential ramp (marks) for the ordered speed bins: calm (low) -> strong (high)
SPEED_RAMP = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
DIRECTION = "Direction"  # role: direction
SPEED = "Wind Speed (m/s)"  # role: speed
FREQUENCY = "Frequency (%)"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Simulated airfield on a windy island: share of hours (%) per direction and speed bin; the 40 shares
# sum to exactly 100% (33 / 42 / 19 / 5 / 1 per speed bin), N and S dominate and hold most strong winds
speed_bins = ["0-5", "5-10", "10-15", "15-20", "20+"]
frequencies = {
    "N": [4.2, 6.6, 4.2, 1.6, 0.4],
    "NE": [3.9, 4.6, 1.4, 0.3, 0.0],
    "E": [2.6, 3.4, 0.8, 0.1, 0.0],
    "SE": [4.0, 4.6, 1.6, 0.3, 0.0],
    "S": [5.6, 7.3, 4.6, 1.7, 0.4],
    "SW": [4.9, 5.4, 2.4, 0.5, 0.1],
    "W": [3.8, 4.4, 1.6, 0.2, 0.0],
    "NW": [4.0, 5.7, 2.4, 0.3, 0.1],
}
df = pd.DataFrame(
    {
        DIRECTION: [d for d, shares in frequencies.items() for _ in shares],
        SPEED: speed_bins * len(frequencies),
        FREQUENCY: [share for shares in frequencies.values() for share in shares],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=DIRECTION, columns=SPEED, values=FREQUENCY, sort=False)
directions = table.index.tolist()
speed_order = df[SPEED].unique().tolist()
n_dirs = len(directions)
sector = 2 * math.pi / n_dirs  # equal angular width; first direction at the top, the rest clockwise
dir_angles = {d: math.pi / 2 - i * sector for i, d in enumerate(directions)}

# Speed bins take evenly spaced steps of the sequential ramp, in their natural order
ramp_pos = [p for p, _ in SPEED_RAMP]
ramp_rgb = np.array([[int(h[i : i + 2], 16) for i in (1, 3, 5)] for _, h in SPEED_RAMP])
speed_colors = [
    "#" + "".join(f"{round(np.interp(p, ramp_pos, ramp_rgb[:, c])):02X}" for c in range(3))
    for p in np.linspace(0, 1, len(speed_order))
]

# Radial scale from the tallest stack: rings at round steps, spokes and labels just beyond
top = np.nanmax(table.sum(axis=1).to_numpy())
ring_step = next(s * 10**e for e in range(-9, 10) for s in (1, 2, 5) if top / (s * 10**e) <= 4)
ring_max = math.ceil(top / ring_step - 1e-9) * ring_step  # outermost ring, at or beyond the longest spoke
grid_radii = np.arange(ring_step, ring_max + ring_step / 2, ring_step).tolist()
spoke_len = ring_max
label_radius = spoke_len * 1.1
limit = spoke_len * 1.2

# Stacked wedges, inset slightly from the sector boundary so neighbouring sectors stay apart
wedge_rows = []
n_arc_points = 20
inset = 0.12  # half of the angular gap between neighbouring sectors, wide enough to hold the ring labels
wedge_id = 0
for i, (_, shares) in enumerate(table.iterrows()):
    center = math.pi / 2 - i * sector
    start_angle = center + sector / 2 - inset
    end_angle = center - sector / 2 + inset
    arc_angles = np.linspace(start_angle, end_angle, n_arc_points)
    cumulative = 0.0
    for speed_bin in speed_order:
        freq = shares[speed_bin]
        if not freq > 0:
            continue
        inner, outer = cumulative, cumulative + freq
        ring = [(inner * math.cos(a), inner * math.sin(a)) for a in arc_angles]
        ring += [(outer * math.cos(a), outer * math.sin(a)) for a in reversed(arc_angles)]
        ring.append(ring[0])
        wedge_rows += [{"x": x, "y": y, "wedge_id": wedge_id, "speed": speed_bin} for x, y in ring]
        cumulative = outer
        wedge_id += 1
wedge_df = pd.DataFrame(wedge_rows)
wedge_df["speed"] = pd.Categorical(wedge_df["speed"], categories=speed_order, ordered=True)

# Frequency rings (geom_path keeps the point order, unlike geom_line)
circle = np.linspace(0, 2 * math.pi, 101)
grid_df = pd.DataFrame([{"x": r * math.cos(a), "y": r * math.sin(a), "radius": r} for r in grid_radii for a in circle])

# One spoke per direction
spoke_df = pd.DataFrame(
    [
        {"x": x, "y": y, "spoke_id": i}
        for i, d in enumerate(directions)
        for x, y in ((0.0, 0.0), (spoke_len * math.cos(dir_angles[d]), spoke_len * math.sin(dir_angles[d])))
    ]
)

# Compass labels outside the rim
label_df = pd.DataFrame(
    [
        {"label": d, "x": label_radius * math.cos(dir_angles[d]), "y": label_radius * math.sin(dir_angles[d])}
        for d in directions
    ]
)

# Ring labels stand upright inside the gap between the shortest sector and its counterclockwise
# neighbour, so they sit on blank background clear of every wedge and both spokes
shortest = table.sum(axis=1).idxmin()
freq_label_angle = dir_angles[shortest] + sector / 2
freq_label_df = pd.DataFrame(
    [{"label": f"{r:g}%", "x": r * math.cos(freq_label_angle), "y": r * math.sin(freq_label_angle)} for r in grid_radii]
)

# Radial axis title above the north label
axis_label_df = pd.DataFrame([{"label": FREQUENCY, "x": -label_radius * 0.11, "y": label_radius * 1.065}])

plot = (
    ggplot()
    + geom_path(
        aes(x="x", y="y", group="radius"), data=grid_df, color=INK_SOFT, size=0.3, alpha=0.25, linetype="dashed"
    )
    + geom_path(aes(x="x", y="y", group="spoke_id"), data=spoke_df, color=INK_SOFT, size=0.25, alpha=0.35)
    + geom_polygon(
        aes(x="x", y="y", fill="speed", group="wedge_id"), data=wedge_df, color=PAGE_BG, size=0.3, alpha=0.95
    )
    + geom_text(aes(x="x", y="y", label="label"), data=label_df, size=11, fontweight="bold", color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=freq_label_df, size=8, color=INK_SOFT, fontweight="bold")
    + geom_text(aes(x="x", y="y", label="label"), data=axis_label_df, size=9, color=INK_SOFT, fontstyle="italic")
    + scale_fill_manual(values=speed_colors, limits=speed_order, name=SPEED, guide=guide_legend(reverse=False))
    + scale_x_continuous(limits=(-limit, limit))
    + scale_y_continuous(limits=(-limit, limit))
    + coord_equal()
    + labs(title="windrose-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=None),
        plot_title=element_text(size=12, ha="center", color=INK, weight="bold"),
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
