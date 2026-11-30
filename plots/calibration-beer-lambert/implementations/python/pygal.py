"""anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import stats


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series always brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND = IMPRINT_PALETTE[0]  # #009E73 — calibration standards (first series)
BLUE = IMPRINT_PALETTE[2]  # #4467A3 — regression fit line
OCHRE = IMPRINT_PALETTE[3]  # #BD8233 — 95% prediction interval band
RED = IMPRINT_PALETTE[4]  # #AE3030 — unknown sample (semantic: determination result)

# Constants
UNKNOWN_SHARE = 0.65  # the unknown sample reads at this share of the top standard's absorbance
CONFIDENCE = 0.975  # two-sided 95% prediction interval

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance

# Data: copper sulfate calibration standards at 810 nm; replace with your own table
np.random.seed(42)
conc_standards = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0])
abs_standards = 0.045 * conc_standards + 0.003 + np.random.normal(0, 0.010, len(conc_standards))
abs_standards[0] = 0.002
df = pd.DataFrame({CONCENTRATION: conc_standards, ABSORBANCE: abs_standards})

# Plot
table = df.dropna(subset=[CONCENTRATION, ABSORBANCE])
concentration = table[CONCENTRATION].to_numpy()
absorbance = table[ABSORBANCE].to_numpy()

# Linear regression
slope, intercept, r_value, p_value, std_err = stats.linregress(concentration, absorbance)
r_squared = r_value**2

# Axis limits derived from the data
x_pad = 0.025 * np.ptp(concentration)
x_lo, x_hi = concentration.min() - x_pad, concentration.max() + 1.0
y_lo, y_hi = min(absorbance.min(), 0) - 0.02, absorbance.max() * 1.12

# Regression line
conc_fit = np.linspace(x_lo, x_hi - 0.2, 100)
abs_fit = slope * conc_fit + intercept

# 95% prediction interval
n = len(concentration)
dof = max(n - 2, 1)  # residual degrees of freedom of a line fit
conc_mean = np.mean(concentration)
resid_sd = np.sqrt(np.sum((absorbance - (slope * concentration + intercept)) ** 2) / dof)
se_fit = resid_sd * np.sqrt(1 + 1 / n + (conc_fit - conc_mean) ** 2 / np.sum((concentration - conc_mean) ** 2))
t_crit = stats.t.ppf(CONFIDENCE, dof)
upper_band = abs_fit + t_crit * se_fit
lower_band = abs_fit - t_crit * se_fit

# Unknown sample determination
unknown_absorbance = absorbance.max() * UNKNOWN_SHARE
unknown_concentration = (unknown_absorbance - intercept) / slope

# Title with dynamic font size scaling (shrink only when longer than 67-char baseline)
title = "calibration-beer-lambert · python · pygal · anyplot.ai"
title_font_size = max(44, round(66 * (67 / len(title)))) if len(title) > 67 else 66

# The band is the ochre of the Imprint palette at 30% opacity, so the fit line and standards show through
BAND_FILL = f"rgba({int(OCHRE[1:3], 16)}, {int(OCHRE[3:5], 16)}, {int(OCHRE[5:7], 16)}, 0.3)"

# Custom Style with Imprint palette and theme-adaptive chrome
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(BAND_FILL, BRAND, BLUE, RED),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    legend_font_size=44,
    value_font_size=52,
    stroke_width=2.5,
    opacity=0.95,
    opacity_hover=1.0,
)

# Chart: the css list removes the border box and axis lines, and sizes the equation label

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    x_title=CONCENTRATION,
    y_title=ABSORBANCE,
    show_dots=True,
    dots_size=16,
    show_x_guides=False,
    show_y_guides=True,
    xrange=(float(x_lo), float(x_hi)),
    range=(float(y_lo), float(y_hi)),
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=30,
    truncate_legend=-1,
    margin=50,
    margin_top=80,
    margin_bottom=240,
    tooltip_fancy_mode=True,
    tooltip_border_radius=8,
    print_labels=True,
    x_value_formatter=lambda x: f"{x:.1f}",
    y_value_formatter=lambda y: f"{y:.3f}",
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.chart-background { stroke: none !important; fill: none !important; }",
        "inline:.axis > .line { stroke: transparent !important; }",
        "inline:.plot > .background { stroke: none !important; }",
        f"inline:.text-overlay text.label {{ font-size: 52px !important; font-style: italic; fill: {INK_SOFT} !important; }}",
    ],
)

# 95% prediction interval as a filled band: upper bound out, lower bound back (a closed polygon).
# Added first so it is drawn behind the fit line, the standards and the crosshair.
band_edge = [(float(x), float(y)) for x, y in zip(conc_fit, upper_band, strict=False)] + [
    (float(x), float(y)) for x, y in zip(conc_fit[::-1], lower_band[::-1], strict=False)
]
chart.add("95% Prediction Interval", band_edge, fill=True, show_dots=False, stroke_style={"width": 3})

# Calibration standards
std_points = [(float(c), float(a)) for c, a in zip(concentration, absorbance, strict=False)]
chart.add("Calibration Standards", std_points, stroke=False, dots_size=16)

# Regression fit line
# The regression equation is the one printed label of the chart, on a fit point in the upper left
eq_label = f"A = {slope:.4f}·C + {intercept:.4f}   R² = {r_squared:.4f}"
eq_index = len(conc_fit) // 5
fit_points = [
    {"value": (float(x), float(y)), "label": eq_label} if i == eq_index else (float(x), float(y))
    for i, (x, y) in enumerate(zip(conc_fit, abs_fit, strict=False))
]
chart.add(
    f"Fit: A = {slope:.4f}·C + {intercept:.4f} (R² = {r_squared:.4f})",
    fit_points,
    show_dots=True,
    dots_size=1,
    stroke_style={"width": 8},
)

# Unknown sample crosshair — horizontal then vertical dashed lines with None gap
unknown_points = [
    (float(x_lo), unknown_absorbance),
    (float(unknown_concentration), unknown_absorbance),
    None,
    (float(unknown_concentration), unknown_absorbance),
    (float(unknown_concentration), float(y_lo)),
]
chart.add(
    f"Unknown → {unknown_concentration:.2f} mg/L",
    unknown_points,
    dots_size=14,
    stroke_style={"width": 6, "dasharray": "18,10"},
)

# Save PNG
chart.render_to_png(f"plot-{THEME}.png")

# Save interactive HTML
chart.render_to_file(f"plot-{THEME}.html")
