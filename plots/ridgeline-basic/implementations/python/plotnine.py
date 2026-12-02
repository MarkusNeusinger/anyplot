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
    geom_line,
    geom_ribbon,
    ggplot,
    labs,
    scale_fill_gradientn,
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks, as (position, hex) stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
RIDGE_SCALE = 2.5  # height of the tallest ridge, in units of the baseline spacing (gives the overlap)
TAIL_CUTOFF = 0.05  # share of a ridge's height below which its tails are trimmed

# Columns: set these to your table's column names
TEMP = "Temperature (°C)"  # role: value
MONTH = "Month"  # role: group
GRID_X = "grid_x"  # role: extra
BASE = "baseline"  # role: extra
TOP = "ridge_top"  # role: extra
SHADE = "month_position"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
temp_params = {
    "Jan": (2, 3),
    "Feb": (4, 3),
    "Mar": (8, 5),
    "Apr": (13, 4),
    "May": (18, 4),
    "Jun": (22, 3),
    "Jul": (25, 3),
    "Aug": (24, 3),
    "Sep": (20, 4.5),
    "Oct": (14, 4),
    "Nov": (8, 4),
    "Dec": (4, 3),
}
df = pd.DataFrame(
    {
        MONTH: [month for month in temp_params for _ in range(200)],
        TEMP: np.concatenate([np.random.normal(mean, std, 200) for mean, std in temp_params.values()]),
    }
)

# Plot: reads only df and the constants above
groups = df[MONTH].unique().tolist()
span = df[TEMP].max() - df[TEMP].min()
x_range = np.linspace(df[TEMP].min() - 0.2 * span, df[TEMP].max() + 0.2 * span, 300)

# Trim each group's near-zero-density tails so the ribbon only covers the visible
# bump. gaussian_kde's tail estimate can ripple back above the cutoff far from the
# mode, so walk outward from the density peak and keep one contiguous run.
rows = []
for i, group in enumerate(groups):
    density = stats.gaussian_kde(df.loc[df[MONTH] == group, TEMP].dropna().astype(float))(x_range)
    density = density / density.max() * RIDGE_SCALE
    threshold = TAIL_CUTOFF * RIDGE_SCALE
    left = right = int(np.argmax(density))
    while left > 0 and density[left - 1] > threshold:
        left -= 1
    while right < len(density) - 1 and density[right + 1] > threshold:
        right += 1
    rows.append(
        pd.DataFrame(
            {
                GRID_X: x_range[left : right + 1],
                BASE: float(i),
                TOP: i + density[left : right + 1],
                MONTH: group,
                SHADE: i / max(len(groups) - 1, 1),
            }
        )
    )
ridges = pd.concat(rows, ignore_index=True)
ridges[MONTH] = pd.Categorical(ridges[MONTH], categories=groups, ordered=True)

# Month order is a continuous temporal axis, so the ridges step through the Imprint
# sequential marks ramp rather than a categorical palette.
# Only the top density curve is stroked (a ribbon outline would also stroke the
# baseline across neighboring ridges).
plot = (
    ggplot(ridges, aes(x=GRID_X, ymin=BASE, ymax=TOP, fill=SHADE, group=MONTH))
    + geom_ribbon(alpha=0.85, color=None)
    + geom_line(aes(y=TOP), color=INK_SOFT, size=0.5)
    + scale_fill_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS])
    + scale_y_continuous(
        breaks=list(range(len(groups))), labels=groups, limits=(-0.5, len(groups) - 1 + RIDGE_SCALE + 0.3)
    )
    + labs(
        x=TEMP,
        y=MONTH,
        title="ridgeline-basic · python · plotnine · anyplot.ai",
        subtitle="Monthly temperature distributions — Northern Hemisphere temperate climate",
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
