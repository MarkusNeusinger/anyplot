"""anyplot.ai
windrose-basic: Wind Rose Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-25
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_polar,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
GRID_MINOR = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"

# Imprint palette (the ordered speed bins use the sequential marks ramp below instead)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks: (position, hex) stops of the render's theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_SECTORS = 16  # 16-point compass rose
SPEED_EDGES = [0, 3, 6, 9, 12, 15]  # lower edges of the speed bins in m/s; the last bin is open-ended
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
SECTOR = "Sector"  # derived: direction sector index, 0 = N
COMPASS_LABEL = "Compass direction"  # derived: label of the sector
SPEED_BIN = "Wind speed"  # derived: speed bin, calm to strong
FREQUENCY = "Frequency (%)"  # derived: share of all observations
SHARE = "Share (%)"  # derived: frequency rounded for the tooltip


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
DIRECTION = "Wind direction (°)"  # role: direction
SPEED = "Wind speed (m/s)"  # role: speed

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
np.random.seed(42)
n_obs = 8760  # hourly measurements over one year
# Prevailing westerly winds with a secondary NE component
direction_weights = np.array([0.05, 0.08, 0.06, 0.04, 0.08, 0.12, 0.25, 0.32])
direction_centers = np.array([0, 45, 90, 135, 180, 225, 270, 315])
chosen_sectors = np.random.choice(8, size=n_obs, p=direction_weights / direction_weights.sum())
directions = (direction_centers[chosen_sectors] + np.random.uniform(-22.5, 22.5, n_obs)) % 360
# Weibull-like speeds that vary with direction
base_speed = np.random.weibull(2.2, n_obs) * 6
speeds = np.clip(base_speed * (1 + 0.3 * np.sin(np.radians(directions - 250))), 0, 25)
df = pd.DataFrame({DIRECTION: directions, SPEED: speeds})

# Plot: reads only df and the constants above
sector_width = 360 / N_SECTORS
speed_labels = [f"{lo}-{hi} m/s" for lo, hi in pairwise(SPEED_EDGES)] + [f"{SPEED_EDGES[-1]}+ m/s"]
valid = df.dropna(subset=[DIRECTION, SPEED])
speed_bins = pd.cut(valid[SPEED], bins=[*SPEED_EDGES, np.inf], labels=speed_labels, right=False)
sectors = ((valid[DIRECTION] + sector_width / 2) % 360) // sector_width

counts = (
    pd.DataFrame({SECTOR: sectors.astype(int), SPEED_BIN: speed_bins})
    .groupby([SECTOR, SPEED_BIN], observed=True)
    .size()
    .reset_index(name="count")
)
counts[FREQUENCY] = counts["count"] / len(valid) * 100
counts[SHARE] = counts[FREQUENCY].round(1)
counts[COMPASS_LABEL] = counts[SECTOR].map(dict(enumerate(COMPASS)))

n_bins = len(speed_labels)
speed_colors = [ramp_color(SEQ_MARKS, i / (n_bins - 1)) for i in range(n_bins)]

# Ring labels stand on their rings between ESE and SE, where the spokes are short
ring_step = 5  # rings every 5 % of the hours
ring_top = counts.groupby(SECTOR)[FREQUENCY].sum().max()
ring_values = list(range(ring_step, int(ring_top // ring_step * ring_step) + 1, ring_step))
ring_labels = pd.DataFrame(
    {SECTOR: COMPASS.index("ESE") + 0.5, FREQUENCY: ring_values, "ring": [f"{v}%" for v in ring_values]}
)

# Distinctive lets-plot feature: per-segment tooltips in the interactive HTML export
bar_tooltips = layer_tooltips().title(f"@{{{COMPASS_LABEL}}}").line(f"@{{{SPEED_BIN}}}: @{{{SHARE}}}%")

plot = (
    ggplot(counts, aes(x=SECTOR, y=FREQUENCY, fill=SPEED_BIN))
    + geom_bar(stat="identity", width=0.9, position="stack", color=PAGE_BG, size=0.3, tooltips=bar_tooltips)
    + coord_polar(start=-math.pi / N_SECTORS, direction=1)
    + scale_x_continuous(breaks=list(range(N_SECTORS)), labels=COMPASS, limits=[-0.5, N_SECTORS - 0.5], expand=[0, 0])
    + geom_text(
        data=ring_labels, mapping=aes(label="ring"), color=INK_SOFT, size=5.5, tooltips="none", inherit_aes=True
    )
    + scale_y_continuous(breaks=ring_values, limits=[0, ring_top], expand=[0, 0])
    + scale_fill_manual(values=speed_colors, name=SPEED)
    + labs(title="windrose-basic · python · letsplot · anyplot.ai", x="", y="Wind from each direction (% of hours)")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_line(color=GRID_MINOR, size=0.2),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_tooltip=element_blank(),
        axis_title_y=element_text(size=12, color=INK),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="bottom",
        legend_key_size=18,
    )
)

# coord_polar leaves the canvas margins transparent: a one-panel grid paints them in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
