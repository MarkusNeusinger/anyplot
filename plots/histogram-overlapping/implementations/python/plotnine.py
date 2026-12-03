"""anyplot.ai
histogram-overlapping: Overlapping Histograms
Library: plotnine 0.15.8 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

# Add site-packages to path before current directory to avoid local plotnine.py shadowing
import site
import sys


site_packages = site.getsitepackages()
sys.path = site_packages + [p for p in sys.path if p not in site_packages and p not in ("", ".")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotnine as pn  # noqa: E402


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
RESPONSE_TIME = "Response Time (ms)"  # role: values
USER_GROUP = "User Group"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)

# New users: higher response times, more spread
new_users = np.random.normal(loc=450, scale=120, size=150)

# Regular users: moderate response times
regular_users = np.random.normal(loc=320, scale=80, size=200)

# Power users: faster response times, tighter distribution
power_users = np.random.normal(loc=220, scale=50, size=180)

# Groups run fastest to slowest (Power -> Regular -> New) so the legend tells the response-time story
df = pd.DataFrame(
    {
        RESPONSE_TIME: np.concatenate([power_users, regular_users, new_users]),
        USER_GROUP: (
            ["Power Users"] * len(power_users) + ["Regular Users"] * len(regular_users) + ["New Users"] * len(new_users)
        ),
    }
)

# Plot: reads only df and the constants above
groups = df[USER_GROUP].unique().tolist()

# Theme-adaptive elements — L-shaped frame (axis lines, no panel border), y-axis-only grid
anyplot_theme = pn.theme(
    plot_background=pn.element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=pn.element_rect(fill=PAGE_BG, color=None),
    panel_grid_major_x=pn.element_blank(),
    panel_grid_major_y=pn.element_line(color=INK, size=0.3, alpha=0.15),
    panel_grid_minor=pn.element_blank(),
    axis_title=pn.element_text(color=INK, size=10),
    axis_text=pn.element_text(color=INK_SOFT, size=8),
    axis_line_x=pn.element_line(color=INK_SOFT, size=0.8),
    axis_line_y=pn.element_line(color=INK_SOFT, size=0.8),
    plot_title=pn.element_text(color=INK, size=12, face="bold"),
    legend_background=pn.element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.8),
    legend_text=pn.element_text(color=INK_SOFT, size=8),
    legend_title=pn.element_text(color=INK, size=9),
    figure_size=(8, 4.5),
    text=pn.element_text(size=7, family="sans"),
)

# Per-group edge colors (instead of a uniform background edge) keep each
# distribution separable even inside the triple-overlap zone.
plot = (
    pn.ggplot(df, pn.aes(x=RESPONSE_TIME, fill=USER_GROUP, color=USER_GROUP))
    + pn.geom_histogram(alpha=0.6, bins=30, position="identity", size=0.6)
    + pn.scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + pn.scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + pn.labs(
        x=RESPONSE_TIME,
        y="Frequency",
        title="histogram-overlapping · python · plotnine · anyplot.ai",
        fill=USER_GROUP,
        color=USER_GROUP,
    )
    + pn.theme_minimal()
    + anyplot_theme
    + pn.guides(color=pn.guide_legend(override_aes={"alpha": 1}))
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
