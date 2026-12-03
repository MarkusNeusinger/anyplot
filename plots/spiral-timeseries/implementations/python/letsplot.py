""" anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsize,
    labs,
    scale_color_gradientn,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored lines on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
INNER_RADIUS = 1.5  # radius of the first day, leaves room in the middle
RING_SPACING = 1.0  # constant gap between revolutions (Archimedean)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMP = "Temp (°C)"  # role: value
CYCLE = "Cycle period"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
# Five years of synthetic daily average temperatures (northern hemisphere)
rng = np.random.default_rng(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
doy = dates.day_of_year.values
days_in_year = np.where(dates.is_leap_year, 366, 365)
temp = 15.0 * np.sin(2 * np.pi * (doy - 80) / days_in_year) + 12.0 + rng.normal(0, 2.0, len(dates))
df = pd.DataFrame({DATE: dates, TEMP: temp, CYCLE: "year"})

# Plot
# Position on the spiral: one revolution per calendar year, clockwise from 12 o'clock
first_year = df[DATE].dt.year.min()
n_years = df[DATE].dt.year.max() - first_year + 1


def spiral_turns(ts):
    """Turns completed since the start of the first year, as a fraction of a year per revolution."""
    year_len = np.where(ts.dt.is_leap_year, 366, 365)
    return (ts.dt.year - first_year) + (ts.dt.day_of_year - 1) / year_len


def to_xy(turns):
    angle = np.pi / 2 - 2 * np.pi * turns
    radius = INNER_RADIUS + RING_SPACING * turns
    return radius * np.cos(angle), radius * np.sin(angle)


path_df = df.copy()
path_df["x"], path_df["y"] = to_xy(spiral_turns(df[DATE]))

# Radial grid lines at each month start, from the center to the spiral
starts = pd.Series(pd.date_range(df[DATE].min().normalize(), df[DATE].max(), freq="MS"))
x_end, y_end = to_xy(spiral_turns(starts))
grid_df = pd.DataFrame({"x": 0.0, "y": 0.0, "xend": x_end, "yend": y_end})

# Month names mid-month around the rim, placed at the angle of the last (full) year
last_year = df[DATE].dt.year.max()
mids = pd.Series(pd.to_datetime([f"{last_year}-{m:02d}-15" for m in range(1, 13)]))
rim_angle = np.pi / 2 - 2 * np.pi * (mids.dt.day_of_year - 1) / np.where(mids.dt.is_leap_year, 366, 365)
rim_radius = INNER_RADIUS + RING_SPACING * n_years + 0.65
month_df = pd.DataFrame(
    {"x": rim_radius * np.cos(rim_angle), "y": rim_radius * np.sin(rim_angle), "label": mids.dt.strftime("%b")}
)

# Year labels at each January start, set just left of the top spoke on a page-colored plate
year_turns = np.arange(n_years)
year_angle = np.pi / 2 + 0.2
year_radius = INNER_RADIUS + RING_SPACING * (year_turns - 0.5) + 0.0
year_df = pd.DataFrame(
    {
        "x": year_radius * np.cos(year_angle),
        "y": year_radius * np.sin(year_angle),
        "label": (first_year + year_turns).astype(str),
    }
)
# The innermost label would fall at a negative radius, so it is dropped when there is no room
year_df = year_df[year_radius > 0.4]

anyplot_theme = theme_void() + theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    plot_title=element_text(color=INK, size=12),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=12),
    legend_title=element_text(color=INK, size=12),
    legend_position="bottom",
)

title = f"Daily Temperatures {first_year}–{last_year} · spiral-timeseries · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    + geom_segment(
        data=grid_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=INK_SOFT, alpha=0.25, size=0.5
    )
    + geom_path(data=path_df, mapping=aes(x="x", y="y", color=TEMP), size=2.5)
    + scale_color_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name=TEMP)
    + geom_text(data=year_df, mapping=aes(x="x", y="y", label="label"), color=INK, size=5.5)
    + geom_text(data=month_df, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=5)
    + coord_fixed()
    + labs(title=title)
    + anyplot_theme
)

# A fixed aspect leaves the canvas edges unpainted: a one-panel grid carries the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
