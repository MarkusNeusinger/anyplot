"""anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: plotnine 0.15.5 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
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
    geom_label,
    geom_point,
    geom_segment,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    stat_smooth,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: green for the calibration standards, semantic red for the unknown sample
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Standards take green, the unknown group semantic red, further groups the remaining positions
SAMPLE_COLORS = [IMPRINT_PALETTE[0], *IMPRINT_PALETTE[4:], *IMPRINT_PALETTE[1:4]]
SAMPLE_SHAPES = ["o", "D", "s", "^", "v", "P", "X", "h"]

# Columns: set these to your table's column names
CONC = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance
SAMPLE = "Sample"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("standards.csv")
# The first group holds the standards; the second holds the unknown sample, whose
# concentration is left empty and read from the fitted line below.
np.random.seed(42)
standard_conc = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0])
molar_absorptivity = 0.045
standard_abs = molar_absorptivity * standard_conc + np.random.normal(0, 0.008, len(standard_conc))
standard_abs = np.clip(standard_abs, 0, None)
unknown_abs = 0.47
df = pd.DataFrame(
    {
        CONC: [*standard_conc, np.nan],
        ABSORBANCE: [*standard_abs, unknown_abs],
        SAMPLE: ["Calibration Standards"] * len(standard_conc) + ["Unknown Sample"],
    }
)

# Plot: reads only df and the constants above
groups = df[SAMPLE].unique().tolist()
is_standard = df[SAMPLE] == groups[0]
colors = [SAMPLE_COLORS[i % len(SAMPLE_COLORS)] for i in range(len(groups))]
shapes = [SAMPLE_SHAPES[i % len(SAMPLE_SHAPES)] for i in range(len(groups))]
standards = df[is_standard].dropna(subset=[CONC, ABSORBANCE])

# Linear regression on the standards; the unknown's concentration is read from the line
slope, intercept, r_value, _, _ = stats.linregress(standards[CONC], standards[ABSORBANCE])
r_squared = r_value**2
df.loc[~is_standard, CONC] = (df.loc[~is_standard, ABSORBANCE] - intercept) / slope
unknown = df[~is_standard]

# Axis extents, annotation positions and annotation text derived from the data
conc_range = df[CONC].max() - df[CONC].min()
x_lo = df[CONC].min() - 0.04 * conc_range
x_hi = df[CONC].max() + 0.125 * conc_range
top = df[ABSORBANCE].max()
y_lo = -0.04 * top
y_hi = top * 1.15
label_x = x_lo + 0.04 * conc_range
eq_text = f"y = {slope:.4f}x + {intercept:.4f}"
r2_text = f"R² = {r_squared:.5f}"
df_eq = pd.DataFrame({CONC: [label_x], ABSORBANCE: [top * 0.96]})
df_r2 = pd.DataFrame({CONC: [label_x], ABSORBANCE: [top * 0.78]})

label_style = {
    "ha": "left",
    "size": 5,
    "color": INK,
    "fill": ELEVATED_BG,
    "label_size": 0.25,
    "label_r": 0.03,
    "inherit_aes": False,
    "show_legend": False,
}
dash_style = {"linetype": "dashed", "color": INK_SOFT, "size": 0.6, "inherit_aes": False}

plot = (
    ggplot(standards, aes(x=CONC, y=ABSORBANCE))
    + stat_smooth(method="lm", color=SAMPLE_COLORS[0], fill=SAMPLE_COLORS[0], alpha=0.15, size=1.2, fullrange=True)
    + geom_segment(unknown, aes(xend=CONC, y=ABSORBANCE, yend=ABSORBANCE), x=x_lo, **dash_style)
    + geom_segment(unknown, aes(x=CONC, xend=CONC, yend=ABSORBANCE), y=y_lo, **dash_style)
    + geom_point(
        df, aes(x=CONC, y=ABSORBANCE, color=SAMPLE, shape=SAMPLE, fill=SAMPLE), size=4, stroke=1.0, inherit_aes=False
    )
    + scale_color_manual(values=colors, limits=groups, name=" ")
    + scale_fill_manual(values=colors, limits=groups, name=" ")
    + scale_shape_manual(values=shapes, limits=groups, name=" ")
    + geom_label(df_eq, aes(x=CONC, y=ABSORBANCE), label=eq_text, **label_style)
    + geom_label(df_r2, aes(x=CONC, y=ABSORBANCE), label=r2_text, **label_style)
    + scale_x_continuous(limits=(x_lo, x_hi), expand=(0, 0.3))
    + scale_y_continuous(limits=(y_lo, y_hi), expand=(0, 0.01))
    + labs(x=CONC, y=ABSORBANCE, title="calibration-beer-lambert · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, family="sans-serif"),
        axis_title=element_text(size=10, weight="bold", color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, weight="bold", color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.2, alpha=0.15),
        axis_line_x=element_line(color=INK_SOFT, size=0.4),
        axis_line_y=element_line(color=INK_SOFT, size=0.4),
        legend_position="bottom",
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        plot_margin=0.04,
    )
)

# Save — canonical 3200×1800 px (8 in × 4.5 in @ dpi=400)
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
