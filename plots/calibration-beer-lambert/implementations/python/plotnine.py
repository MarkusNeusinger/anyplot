"""anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Imprint palette — positions 1 and 5 (green = calibration standards, red = unknown)
BRAND = "#009E73"  # position 1 — always first series
UNKNOWN_COLOR = "#AE3030"  # position 5 — semantic red for "unknown" highlight

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance

# Constants
STANDARD = "Calibration Standards"
UNKNOWN = "Unknown Sample"
SAMPLE = "Sample"  # legend column drawn below, not part of the table
UNKNOWN_ABSORBANCE = 0.47  # measured absorbance of the sample to look up

# Data: replace this block with your own table, for example df = pd.read_csv("calibration.csv")
np.random.seed(42)
conc = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0])
df = pd.DataFrame(
    {CONCENTRATION: conc, ABSORBANCE: np.clip(0.045 * conc + np.random.normal(0, 0.008, len(conc)), 0, None)}
)

# Plot: reads only df and the constants above
slope, intercept, r_value, _, _ = stats.linregress(df[CONCENTRATION], df[ABSORBANCE])
ux, uy = (UNKNOWN_ABSORBANCE - intercept) / slope, UNKNOWN_ABSORBANCE
unknown = pd.DataFrame({CONCENTRATION: [ux], ABSORBANCE: [uy], SAMPLE: [UNKNOWN]})
standards = df.copy()
standards[SAMPLE] = STANDARD
marks = pd.concat([standards, unknown], ignore_index=True)

# Axis limits from the data; the dashed projections run to the panel edges
x_lo, x_hi = marks[CONCENTRATION].min() - 0.5, marks[CONCENTRATION].max() * 1.125
y_lo, y_hi = -0.02, marks[ABSORBANCE].max() * 1.2

df_seg_h = pd.DataFrame({"x": [x_lo], "xend": [ux], "y": [uy], "yend": [uy]})
df_seg_v = pd.DataFrame({"x": [ux], "xend": [ux], "y": [y_lo], "yend": [uy]})
df_eq = pd.DataFrame({"x": [x_lo + 0.4] * 2, "y": [y_hi * 0.93, y_hi * 0.77]})
df_eq["label"] = [f"y = {slope:.4f}x + {intercept:.4f}", f"R² = {r_value**2:.5f}"]

BAND_ALPHA = 0.15 if THEME == "light" else 0.3
label_kw = {
    "ha": "left",
    "size": 9,
    "color": INK,
    "fill": ELEVATED_BG,
    "label_size": 0.25,
    "label_r": 0.03,
    "inherit_aes": False,
    "show_legend": False,
}
seg_kw = {"linetype": "dashed", "color": INK_SOFT, "size": 0.6, "inherit_aes": False}
seg_aes = aes(x="x", xend="xend", y="y", yend="yend")

plot = (
    ggplot(df, aes(x=CONCENTRATION, y=ABSORBANCE))
    + stat_smooth(method="lm", color=BRAND, fill=BRAND, alpha=BAND_ALPHA, size=1.2, fullrange=True)
    + geom_segment(df_seg_h, seg_aes, **seg_kw)
    + geom_segment(df_seg_v, seg_aes, **seg_kw)
    + geom_point(
        marks,
        aes(x=CONCENTRATION, y=ABSORBANCE, color=SAMPLE, shape=SAMPLE, fill=SAMPLE),
        size=4,
        stroke=1.0,
        inherit_aes=False,
    )
    + scale_color_manual(values={STANDARD: BRAND, UNKNOWN: UNKNOWN_COLOR}, name=" ")
    + scale_fill_manual(values={STANDARD: BRAND, UNKNOWN: UNKNOWN_COLOR}, name=" ")
    + scale_shape_manual(values={STANDARD: "o", UNKNOWN: "D"}, name=" ")
    + geom_label(df_eq, aes(x="x", y="y", label="label"), **label_kw)
    + scale_x_continuous(breaks=df[CONCENTRATION].tolist(), limits=(x_lo, x_hi), expand=(0, 0))
    + scale_y_continuous(limits=(y_lo, y_hi), expand=(0, 0))
    + labs(title="calibration-beer-lambert · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, family="sans-serif"),
        axis_title=element_text(size=10, weight="bold", color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=10, weight="bold", color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.2, alpha=0.15),
        axis_line_x=element_line(color=INK_SOFT, size=0.4),
        axis_line_y=element_line(color=INK_SOFT, size=0.4),
        legend_position="bottom",
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
        legend_margin=6,
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        plot_margin=0.04,
    )
)

# Save — canonical 3200×1800 px (8 in × 4.5 in @ dpi=400)
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
