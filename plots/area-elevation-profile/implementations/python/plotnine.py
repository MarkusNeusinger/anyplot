""" anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — terrain fill
SUMMIT_COLOR = "#AE3030"  # Imprint palette position 5 — high-peak emphasis

# Constants
PANEL_IN = (6.83, 3.02)  # drawn panel width and height in inches, measured from the rendered figure
ALIGN_NUDGE = {"left": 0.025, "center": 0, "right": -0.04}  # label shift inward, share of the x range
TITLE = "area-elevation-profile · python · plotnine · anyplot.ai"

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Alpine hiking trail elevation profile (~120 km), fictional location names
np.random.seed(42)
n_points = 480
distance = np.linspace(0, 120, n_points)

# Terrain with controlled Gaussian peaks at landmark locations
elevation = np.full(n_points, 800.0)
elevation += 500 * np.exp(-((distance - 18) ** 2) / 50)
elevation += 900 * np.exp(-((distance - 35) ** 2) / 80)
elevation += 650 * np.exp(-((distance - 62) ** 2) / 60)
elevation += 750 * np.exp(-((distance - 78) ** 2) / 70)
elevation += 400 * np.exp(-((distance - 98) ** 2) / 90)
elevation += 200 * np.sin(distance * np.pi / 20 + 0.8)
elevation += 100 * np.sin(distance * np.pi / 10 + 1.5)
elevation += np.random.normal(0, 15, n_points)
elevation = pd.Series(elevation).rolling(window=8, center=True, min_periods=1).mean().values.copy()
elevation[:12] = np.linspace(580, elevation[12], 12)
elevation[-12:] = np.linspace(elevation[-12], 620, 12)

# Landmarks sit on the nearest sample of the transect; the end points carry the start and end names
landmark_names = {18: "Steinpass", 35: "Firnspitz", 50: "Talboden", 62: "Felsalp", 78: "Windspitze", 98: "Moosbach"}
landmark = np.full(n_points, None, dtype=object)
SUMMITS_KM = (35, 78)  # summits stand on the highest sample of their peak, not on the slope before it
for km, name in landmark_names.items():
    near_km = np.abs(distance - km) <= (6 if km in SUMMITS_KM else 0.25)
    window = np.where(near_km)[0]
    landmark[window[np.argmax(elevation[window])] if km in SUMMITS_KM else np.argmin(np.abs(distance - km))] = name

df = pd.DataFrame(
    {DISTANCE: distance, ELEVATION: elevation, START_NAME: "Hochfeld", END_NAME: "Niederdorf", LANDMARK: landmark}
)

# Plot: reads only df and the constants above
Y_MIN, LABEL_Y, SEG_TOP, LABEL, HA = "y_min", "label_y", "seg_top", "label", "ha"
span = df[ELEVATION].max() - df[ELEVATION].min()
y_min = np.floor((df[ELEVATION].min() - 0.1 * span) / 10) * 10
y_max = np.ceil(df[ELEVATION].max() / 100) * 100 + 0.33 * span
df[Y_MIN] = y_min

# Landmark table derived from df: named rows plus the two end points
df.loc[df.index[0], LANDMARK] = df[START_NAME].iloc[0]
df.loc[df.index[-1], LANDMARK] = df[END_NAME].iloc[-1]
landmarks = df[df[LANDMARK].notna()].copy()
landmarks[LABEL_Y] = landmarks[ELEVATION] + 0.15 * span
landmarks[SEG_TOP] = landmarks[ELEVATION] + 0.12 * span
landmarks[LABEL] = [f"{n}\n{int(e):,} m" for n, e in zip(landmarks[LANDMARK], landmarks[ELEVATION], strict=True)]
x_range = df[DISTANCE].max() - df[DISTANCE].min()
at_start = landmarks[DISTANCE] < df[DISTANCE].min() + 0.04 * x_range
at_end = landmarks[DISTANCE] > df[DISTANCE].max() - 0.04 * x_range
landmarks[HA] = np.select([at_start, at_end], ["left", "right"], default="center")
# Edge labels span several km of terrain: lift them above the highest ground under the text
for i in landmarks.index:
    reach = 0.1 if (at_start | at_end)[i] else 0.06  # half-width of the label text, share of the x range
    near = (df[DISTANCE] - landmarks.loc[i, DISTANCE]).abs() <= reach * x_range
    landmarks.loc[i, LABEL_Y] = max(landmarks.loc[i, LABEL_Y], df.loc[near, ELEVATION].max() + 0.06 * span)
    landmarks.loc[i, SEG_TOP] = landmarks.loc[i, LABEL_Y] - 0.03 * span

# Vertical exaggeration: horizontal metres per inch over vertical metres per inch of the drawn panel
x_panel_range_m = x_range * 1000 * (1 + 2 * 0.03)  # scale_x_continuous expands each side by 3 %
exaggeration = (x_panel_range_m / PANEL_IN[0]) / ((y_max - y_min) / PANEL_IN[1])

# Mark the two highest landmarks as summits for emphasis
summit_threshold = landmarks[ELEVATION].nlargest(2).min()
summits = landmarks[landmarks[ELEVATION] >= summit_threshold]
valleys = landmarks[landmarks[ELEVATION] < summit_threshold]

# Title length-scaled fontsize (67-char baseline = 12pt)
ratio = 67 / len(TITLE) if len(TITLE) > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

# Labels: ha is not an aesthetic, so one layer per alignment; edge labels are nudged inward
text_layers = [
    geom_text(
        aes(x=DISTANCE, y=LABEL_Y, label=LABEL),
        data=group,
        size=8,
        color=INK,
        ha=align,
        va="bottom",
        fontweight="bold",
        nudge_x=ALIGN_NUDGE[align] * x_range,
    )
    for align, group in landmarks.groupby(HA)
]

plot = (
    ggplot(df, aes(x=DISTANCE, y=ELEVATION))
    # Terrain filled in one color down to the axis line
    + geom_ribbon(aes(ymin=Y_MIN, ymax=ELEVATION), fill=BRAND, alpha=0.55)
    # Profile line with PAGE_BG halo for visual separation from terrain fill
    + geom_line(color=PAGE_BG, size=2.5, alpha=0.6)
    + geom_line(color=INK, size=1.2)
    # Vertical marker lines from landmark point up to label
    + geom_segment(
        aes(x=DISTANCE, xend=DISTANCE, y=ELEVATION, yend=SEG_TOP),
        data=landmarks,
        color=INK_SOFT,
        linetype="dotted",
        size=0.5,
    )
    + geom_point(aes(x=DISTANCE, y=ELEVATION), data=valleys, size=3.5, color=INK)
    # Summit markers: larger and accent-colored
    + geom_point(aes(x=DISTANCE, y=ELEVATION), data=summits, size=5.5, color=SUMMIT_COLOR)
    + text_layers
    + labs(
        x=DISTANCE,
        y=ELEVATION,
        title=TITLE,
        subtitle=(
            f"Alpine Trail: {df[START_NAME].iloc[0]} to {df[END_NAME].iloc[-1]} "
            f"({x_range:.0f} km) · Vertical exaggeration ~{exaggeration:.0f}×"
        ),
    )
    + scale_x_continuous(expand=(0.03, 0))
    + scale_y_continuous(expand=(0, 0))
    + coord_cartesian(ylim=(y_min, y_max))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=title_fontsize, color=INK),
        plot_subtitle=element_text(size=8, color=INK_MUTED, style="italic"),
        legend_text=element_text(size=8, color=INK_SOFT),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_ticks_major_x=element_line(color=INK_SOFT, size=0.4),
        axis_ticks_major_y=element_blank(),
        plot_margin=0.04,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
