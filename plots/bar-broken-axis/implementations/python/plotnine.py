""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import math
import os
import textwrap

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — every bar uses it

# Constants
GAP_SHARE = 0.13  # visible gap between the two axis parts, as a share of the lower part's length
BAR_WIDTH = 0.66
SLASH_RISE = 0.22  # half the vertical rise of a break slash, as a share of the gap


def to_axis(value, low_limit, high_limit, gap):
    """Map a value to its height on the broken axis (values in the skipped range never occur)."""
    return value if value <= low_limit else low_limit + gap + (value - high_limit)


# Columns: set these to your table's column names
PROJECT = "Housing project"  # role: category
DEFECTS = "Defects recorded at handover inspection"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("handover_defects.csv")
df = pd.DataFrame(
    {
        PROJECT: [
            "Birchwood Row",
            "Mill Lane Flats",
            "Harbour View Tower",
            "Kestrel Court",
            "Quarry Lane Terraces",
            "Old Dairy Lofts",
            "Station Yard Homes",
            "Elm Park Villas",
            "Riverside Mews",
        ],
        DEFECTS: [14, 26, 428, 0, 409, 21, 37, 9, 18],
    }
)

# Plot: reads only df and the constants above
values = df[DEFECTS].astype(float)
ordered = np.sort(values.dropna().to_numpy())
widest = int(np.argmax(np.diff(ordered))) if len(ordered) > 1 else 0
lower_max = ordered[widest] if len(ordered) > 1 else ordered[-1]
upper_min = ordered[widest + 1] if len(ordered) > 1 else ordered[-1]

# One 1-2-5 tick step for both parts, from the range of the small values
raw_step = max(lower_max, ordered[-1] / 50, 1e-9) / 4
magnitude = 10 ** math.floor(math.log10(raw_step))
step = magnitude * next(m for m in (1, 2, 5, 10) if m * magnitude >= raw_step)

# Limits of the skipped range: whole ticks clearly inside the widest gap
low_limit = (math.floor(lower_max / step) + 1) * step
low_limit += step if low_limit - lower_max < step / 2 else 0
high_limit = (math.ceil(upper_min / step) - 1) * step
high_limit -= step if upper_min - high_limit < step / 2 else 0
broken = high_limit > low_limit + step
if not broken:
    low_limit = high_limit = (math.floor(ordered[-1] / step) + 2) * step
gap = GAP_SHARE * low_limit if broken else 0.0

top_value = ordered[-1] + 0.7 * step
axis_top = to_axis(top_value, low_limit, high_limit, gap)

bars = df.assign(
    position=np.arange(1, len(df) + 1),
    lower_top=values.clip(upper=low_limit),
    upper_bottom=low_limit + gap,
    upper_top=[to_axis(v, low_limit, high_limit, gap) for v in values],
    label=[f"{v:g}" if pd.notna(v) else "" for v in values],
)
bars["xmin"] = bars["position"] - BAR_WIDTH / 2
bars["xmax"] = bars["position"] + BAR_WIDTH / 2
cut = bars[values > low_limit]
x_left = 0.4
axis_x = x_left + 0.11  # the drawn value axis sits just inside the panel so its slashes stay whole
x_right = len(df) + 0.6

lower_ticks = np.arange(0, low_limit + step / 2, step)
upper_ticks = np.arange(high_limit, top_value + step / 100, step) if broken else np.array([])
tick_values = np.concatenate([lower_ticks, upper_ticks])
tick_heights = [to_axis(v, low_limit, high_limit, gap) for v in tick_values]

# Axis line in two parts, each interrupted by a short slash at the gap
axis_parts = pd.DataFrame({"x": [axis_x, axis_x], "y": [0.0, low_limit + gap], "yend": [low_limit, axis_top]}).iloc[
    : 2 if broken else 1
]
rise = SLASH_RISE * gap
cut_heights = [low_limit, low_limit + gap]
axis_slashes = pd.DataFrame(
    {
        "x": [axis_x - 0.1] * 2,
        "xend": [axis_x + 0.1] * 2,
        "y": [h - rise for h in cut_heights],
        "yend": [h + rise for h in cut_heights],
    }
).iloc[: 2 if broken else 0]
bar_slashes = pd.DataFrame(
    {
        "x": np.repeat(cut["position"].to_numpy() - BAR_WIDTH / 2 - 0.06, 2),
        "xend": np.repeat(cut["position"].to_numpy() + BAR_WIDTH / 2 + 0.06, 2),
        "y": np.tile([h - rise for h in cut_heights], len(cut)),
        "yend": np.tile([h + rise for h in cut_heights], len(cut)),
    }
)

skip_text = (
    f"Axis skips {low_limit:g} to {high_limit:g} — cut bars are drawn shorter than their value"
    if broken
    else "Unbroken axis: no value stands far above the rest"
)
category_labels = [textwrap.fill(str(name), 12) for name in df[PROJECT]]

plot = (
    ggplot(bars)
    + geom_rect(aes(xmin="xmin", xmax="xmax", ymin=0, ymax="lower_top"), fill=BRAND, color="none")
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="upper_bottom", ymax="upper_top"), data=cut, fill=BRAND, color="none"
    )
    + geom_segment(aes(x="x", xend="x", y="y", yend="yend"), data=axis_parts, color=INK_SOFT, size=0.6)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=axis_slashes, color=INK, size=1.0)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=bar_slashes, color=INK, size=1.0)
    + geom_text(
        aes(x="position", y="upper_top", label="label"),
        va="bottom",
        nudge_y=0.012 * axis_top,
        size=9,
        color=INK,
        fontweight="bold",
    )
    + scale_x_continuous(breaks=bars["position"].tolist(), labels=category_labels)
    + scale_y_continuous(breaks=tick_heights, labels=[f"{v:g}" for v in tick_values])
    + coord_cartesian(xlim=(x_left, x_right), ylim=(0, axis_top * 1.04), expand=False)
    + labs(title="bar-broken-axis · python · plotnine · anyplot.ai", subtitle=skip_text, x=PROJECT, y=DEFECTS)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        plot_subtitle=element_text(size=9, color=INK_SOFT, style="italic"),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
