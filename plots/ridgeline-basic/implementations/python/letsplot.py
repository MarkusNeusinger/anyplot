""" anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave as export_ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.2)" if THEME == "light" else "rgba(240,239,232,0.2)"

# Imprint palette (all eight positions); the ridges use the continuous marks ramp below
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint imprint_seq marks ramp as (position, hex) stops, low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
MONTH = "Month"  # role: group
TEMPERATURE = "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
temp_params = {
    "January": (2, 5),
    "February": (4, 5),
    "March": (8, 5),
    "April": (13, 4),
    "May": (17, 4),
    "June": (21, 3),
    "July": (24, 3),
    "August": (23, 3),
    "September": (19, 4),
    "October": (14, 4),
    "November": (8, 5),
    "December": (4, 5),
}
rows = []
for month, (mean, std) in temp_params.items():
    for t in np.random.normal(mean, std, 150):
        rows.append({MONTH: month, TEMPERATURE: t})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
months = list(df[MONTH].unique())  # the data's order (chronological)
df[MONTH] = pd.Categorical(df[MONTH], categories=months[::-1], ordered=True)  # first group at the top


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


# Ridge color keyed to each group's mean: the ramp runs from the coldest to the warmest group
means = df.groupby(MONTH, observed=True)[TEMPERATURE].mean()
span = means.max() - means.min()
month_colors = {m: ramp_color(SEQ_MARKS, (means[m] - means.min()) / span if span > 0 else 0.0) for m in months}

pad = (df[TEMPERATURE].max() - df[TEMPERATURE].min()) * 0.06  # room for each ridge's tails to taper

plot = (
    ggplot(df, aes(x=TEMPERATURE, y=MONTH, fill=MONTH))  # noqa: F405
    + geom_area_ridges(  # noqa: F405
        scale=1.2,  # Overlap amount (>1 means overlap)
        alpha=0.85,
        trim=False,
        tails_cutoff=3,  # extend each density past its data so the tails reach the baseline
        size=1.0,  # Border thickness
        color=PAGE_BG,  # Border matches page background for clean ridge separation
    )
    + scale_fill_manual(values=month_colors)  # noqa: F405
    + scale_x_continuous(limits=[df[TEMPERATURE].min() - pad, df[TEMPERATURE].max() + pad])  # noqa: F405
    + labs(  # noqa: F405
        x=TEMPERATURE, y="", title="Monthly Temperature Distribution · ridgeline-basic · python · letsplot · anyplot.ai"
    )
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        axis_title=element_text(size=12, color=INK),  # noqa: F405
        axis_text_x=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_text_y=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_line=element_line(color=INK_SOFT),  # noqa: F405
        plot_title=element_text(size=16, color=INK),  # noqa: F405
        legend_position="none",  # Y-axis labels are sufficient; fill encodes temperature intensity
        panel_grid_major_y=element_blank(),  # noqa: F405
        panel_grid_major_x=element_line(color=RULE, size=0.5),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
    )
    + ggsize(800, 450)  # noqa: F405
)

# Save PNG (scale 4x for 3200x1800) and HTML
export_ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
export_ggsave(plot, f"plot-{THEME}.html", path=".")
