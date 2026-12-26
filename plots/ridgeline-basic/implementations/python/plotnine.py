"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_polygon,
    ggplot,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (position, hex), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
RIDGE_SCALE = 2.7  # height of the tallest ridge, in units of the baseline spacing
TICK_STEP = 20  # days between x ticks
GRID_POINTS = 300  # density samples per ridge

# Columns: set these to your table's column names
SPECIES = "Bird species"  # role: group
DAY = "First sighting (day of the year)"  # role: value
GRID_X = "grid_x"  # role: extra
GRID_Y = "grid_y"  # role: extra
RANK = "rank_position"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sightings.csv")
rng = np.random.default_rng(42)
# species: (median day, spread in days, number of sightings)
arrivals = {
    "White stork": (72, 14, 260),
    "Northern lapwing": (80, 11, 210),
    "Common chiffchaff": (88, 9, 180),
    "Barn swallow": (96, 9, 250),
    "House martin": (103, 8, 150),
    "Willow warbler": (110, 7, 190),
    "Common cuckoo": (116, 6, 120),
    "Common swift": (121, 3.5, 230),
    "Spotted flycatcher": (128, 5, 90),
    "Red-backed shrike": (135, 6, 110),
}
days = []
for median, spread, count in arrivals.values():
    sample = rng.normal(median, spread, count).round()
    days.append(sample + (median - np.median(sample)))
df = pd.DataFrame(
    {SPECIES: [species for species, (_, _, count) in arrivals.items() for _ in range(count)], DAY: np.concatenate(days)}
)

# Plot: reads only df and the constants above
# Rank by median day: the earliest species sits at the top. Ridges are drawn from the
# top row downwards, so each lower ridge lies in front of the one above it.
order = df.groupby(SPECIES, sort=False)[DAY].median().sort_values().index.tolist()
n_groups = len(order)

# One density scale for all ridges: the tallest curve reaches RIDGE_SCALE row spacings.
curves = {}
for group in order:
    values = df.loc[df[SPECIES] == group, DAY].dropna().astype(float)
    grid = np.linspace(values.min(), values.max(), GRID_POINTS)
    curves[group] = (grid, stats.gaussian_kde(values)(grid))
tallest = max(density.max() for _, density in curves.values())

rows = []
for rank, group in enumerate(order):
    grid, density = curves[group]
    height = density / tallest * RIDGE_SCALE
    base = n_groups - 1 - rank
    rows.append(
        pd.DataFrame(
            {
                GRID_X: np.concatenate([grid, grid[::-1]]),
                GRID_Y: np.concatenate([base + height, np.full(len(grid), float(base))]),
                SPECIES: group,
                RANK: rank / max(n_groups - 1, 1),
            }
        )
    )
ridges = pd.concat(rows, ignore_index=True)
ridges[SPECIES] = pd.Categorical(ridges[SPECIES], categories=order, ordered=True)

x_low, x_high = df[DAY].min(), df[DAY].max()
x_pad = 0.03 * (x_high - x_low)
tick_start = int(np.ceil(x_low / TICK_STEP) * TICK_STEP)
x_breaks = list(range(tick_start, int(x_high) + 1, TICK_STEP))

plot = (
    ggplot(ridges, aes(x=GRID_X, y=GRID_Y, group=SPECIES, fill=RANK))
    + geom_polygon(color=PAGE_BG, size=0.6)
    + scale_fill_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS])
    + scale_x_continuous(breaks=x_breaks, limits=(x_low - x_pad, x_high + x_pad))
    + scale_y_continuous(
        breaks=[n_groups - 1 - rank for rank in range(n_groups)],
        labels=order,
        limits=(-0.3, ridges[GRID_Y].max() + 0.2),
    )
    + labs(
        x=DAY,
        y=SPECIES,
        title="ridgeline-basic · python · plotnine · anyplot.ai",
        subtitle="First sightings of ten migratory birds in spring; day 91 is April 1",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK, fontweight="bold"),
        plot_subtitle=element_text(size=8, color=INK_SOFT),
        plot_margin=0.03,
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.10),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
