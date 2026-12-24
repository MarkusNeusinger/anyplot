"""anyplot.ai
histogram-2d: 2D Histogram Heatmap
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-15
"""

import math
import os
import shutil
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *
from lets_plot import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint sequential ramp for fields (colored cells fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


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


# Constants
BINS = 22  # bins per axis, fine enough for the tilt and coarse enough for a smooth gradient
N_CUSTOMERS = 12000
AGE_RANGE = (18, 75)  # customers outside this age range are not in the data
COUNT_TICKS = [1, 10, 25, 50, 100, 150, 200]  # round counts on the color bar; those outside the data are left out

# Columns: set these to your table's column names
AGE = "Customer age (years)"  # role: x
SPENDING = "Annual spending ($k)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("customers.csv")
rng = np.random.default_rng(42)
mean = [46, 55]  # average age 46, average spending $55k
cov = [[90, 60], [60, 200]]  # positive correlation between age and spending
sample = rng.multivariate_normal(mean, cov, N_CUSTOMERS * 2)
in_range = (sample[:, 0] >= AGE_RANGE[0]) & (sample[:, 0] <= AGE_RANGE[1]) & (sample[:, 1] > 0)
sample = sample[in_range][:N_CUSTOMERS]  # leave out-of-range customers out instead of clipping them onto the edge
df = pd.DataFrame({AGE: sample[:, 0], SPENDING: sample[:, 1]})

# Plot: reads only df and the constants above
plot = (
    ggplot(df, aes(x=AGE, y=SPENDING))
    + geom_bin2d(bins=[BINS, BINS])
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)],
        trans="sqrt",
        breaks=COUNT_TICKS,
        name="Customers (count)",
    )
    + labs(title="histogram-2d · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=RULE, size=0.3),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, color=INK, face="bold"),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# Move files from lets-plot-images to current directory
if os.path.exists(f"lets-plot-images/plot-{THEME}.png"):
    shutil.move(f"lets-plot-images/plot-{THEME}.png", f"plot-{THEME}.png")
if os.path.exists(f"lets-plot-images/plot-{THEME}.html"):
    shutil.move(f"lets-plot-images/plot-{THEME}.html", f"plot-{THEME}.html")
if os.path.exists("lets-plot-images") and not os.listdir("lets-plot-images"):
    shutil.rmtree("lets-plot-images")
