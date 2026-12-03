"""anyplot.ai
box-grouped: Grouped Box Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_boxplot,
    geom_jitter,
    ggplot,
    ggsave,
    labs,
    position_dodge2,
    position_jitterdodge,
    scale_color_manual,
    scale_fill_manual,
    scale_x_discrete,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp, marks stops of the theme: the ordered experience levels take steps of it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
EXPERIENCE = "Experience Level"  # role: subcategory
SCORE = "Performance Score (points)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
# (mean, spread) of employee performance scores per department and experience level
profiles = {
    "Engineering": {"Junior": (70, 12), "Mid-Level": (78, 10), "Senior": (85, 8)},
    "Marketing": {"Junior": (68, 14), "Mid-Level": (75, 11), "Senior": (82, 9)},
    "Sales": {"Junior": (65, 15), "Mid-Level": (77, 12), "Senior": (88, 7)},
    "Support": {"Junior": (72, 10), "Mid-Level": (76, 9), "Senior": (80, 8)},
}
extra_scores = {("Sales", "Senior"): [55, 98], ("Engineering", "Junior"): [42, 95]}
rows = []
for dept, levels in profiles.items():
    for exp, (base, spread) in levels.items():
        scores = np.append(np.random.normal(base, spread, 40), extra_scores.get((dept, exp), []))
        rows.extend({DEPARTMENT: dept, EXPERIENCE: exp, SCORE: v} for v in scores)
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
departments = df[DEPARTMENT].unique().tolist()
experience_levels = df[EXPERIENCE].unique().tolist()
df[EXPERIENCE] = pd.Categorical(df[EXPERIENCE], categories=experience_levels, ordered=True)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
level_colors = [to_hex(imprint_seq(t)) for t in np.linspace(0, 1, len(experience_levels))]

# Create theme
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_line=element_line(color=INK_SOFT, size=0.6),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_ticks=element_blank(),
    plot_title=element_text(color=INK, size=12, weight="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=9),
    figure_size=(8, 4.5),
)

# Grouped box plot: dodged boxes per experience level, jittered raw scores
# underneath for distributional texture (design refinement over library defaults)
plot = (
    ggplot(df, aes(x=DEPARTMENT, y=SCORE))
    + geom_jitter(
        aes(color=EXPERIENCE),
        position=position_jitterdodge(jitter_width=0.15, dodge_width=0.7),
        size=0.8,
        alpha=0.28,
        show_legend=False,
    )
    + geom_boxplot(
        aes(fill=EXPERIENCE),
        position=position_dodge2(preserve="single", padding=0.1),
        width=0.7,
        color=INK,
        size=0.6,
        alpha=0.88,
        outlier_size=2.2,
        outlier_alpha=0.8,
        outlier_color=INK_SOFT,
    )
    + scale_x_discrete(limits=departments)
    + scale_fill_manual(values=level_colors, limits=experience_levels)
    + scale_color_manual(values=level_colors, limits=experience_levels)
    + labs(title="box-grouped · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
