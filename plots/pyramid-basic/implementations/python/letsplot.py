"""anyplot.ai
pyramid-basic: Basic Pyramid Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import math
import os

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: Male is the first categorical series (brand green), Female the second
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
AGE = "Age Group"  # role: category
MALE = "Male"  # role: value_left
FEMALE = "Female"  # role: value_right

# Constants
SIDE = "side"
SIGNED = "signed"
LABEL = "label"
LABEL_POS = "label_pos"

# Data - population pyramid, age distribution by gender (in thousands)
df = pd.DataFrame(
    {
        AGE: ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80+"],
        MALE: [45, 52, 68, 72, 65, 58, 48, 32, 18],
        FEMALE: [43, 50, 71, 75, 68, 62, 55, 42, 28],
    }
)

# Plot
# Long form: male values negative (left of the shared axis), female positive (right)
age_order = list(df[AGE])
tidy = df.melt(id_vars=AGE, value_vars=[MALE, FEMALE], var_name=SIDE, value_name=LABEL)
tidy[SIGNED] = tidy[LABEL].where(tidy[SIDE] == FEMALE, -tidy[LABEL])
tidy[AGE] = pd.Categorical(tidy[AGE], categories=age_order, ordered=True)

# Symmetric axis limit, magnitude tick labels, value labels just past each bar tip
half_width = math.ceil(tidy[LABEL].max() / 20) * 20
tick_values = list(range(-half_width, half_width + 1, 20))
tidy[LABEL_POS] = tidy[SIGNED] + tidy[SIGNED].apply(lambda v: math.copysign(0.07 * half_width, v))

plot = (
    ggplot(tidy, aes(x=AGE, y=SIGNED, fill=SIDE))
    + geom_bar(
        stat="identity",
        width=0.8,
        color=PAGE_BG,
        size=0.4,
        # Hover box: side and age group as heading, the unsigned count below
        tooltips=layer_tooltips().title(f"@{{{SIDE}}}, @{{{AGE}}}").line(f"@{{{LABEL}}} thousand"),
    )
    # The shared central axis the two sides extend from (opens no hover box)
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.6, tooltips="none")
    # Population value at each bar tip for direct read-off
    + geom_text(aes(x=AGE, y=LABEL_POS, label=LABEL), inherit_aes=False, size=5, color=INK_SOFT)
    + coord_flip()
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_y_continuous(breaks=tick_values, labels=[str(abs(v)) for v in tick_values])
    + labs(x=AGE, y="Population (thousands)", fill="Gender", title="pyramid-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        axis_title=element_text(size=13, color=INK),
        axis_text=element_text(size=12, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=11, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        # Hover boxes come from the bars only, never from the axes
        axis_tooltip=element_blank(),
    )
    + ggsize(800, 450)
)

# Save PNG (scale 4x -> 3200 x 1800 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
