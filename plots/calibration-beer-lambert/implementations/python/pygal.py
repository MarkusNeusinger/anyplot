"""anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CONFIDENCE = 0.95  # coverage of the prediction interval

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance

# Data: replace this block with your own table, for example df = pd.read_csv("standards.csv").
# Calibration standards of copper sulfate at 810 nm; the last row is the unknown sample,
# measured absorbance only (its concentration is left empty and read from the fit).
np.random.seed(42)
standards = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0])
measured = 0.045 * standards + 0.003 + np.random.normal(0, 0.010, len(standards))
measured[0] = 0.002
df = pd.DataFrame({CONCENTRATION: [*standards, np.nan], ABSORBANCE: [*measured, 0.415]})

# Plot: reads only df and the constants above
known = df[df[CONCENTRATION].notna()]
unknowns = df[df[CONCENTRATION].isna() & df[ABSORBANCE].notna()]
conc = known[CONCENTRATION].to_numpy()
absorb = known[ABSORBANCE].to_numpy()

# Linear regression and the prediction interval from the residual standard deviation
slope, intercept, r_value, _, _ = stats.linregress(conc, absorb)
n = len(conc)
resid_sd = np.sqrt(np.sum((absorb - (slope * conc + intercept)) ** 2) / (n - 2))
t_crit = stats.t.ppf(0.5 + CONFIDENCE / 2, n - 2)

pad = 0.025 * conc.max()
x_lo, x_hi = conc.min() - pad, conc.max() + pad
conc_fit = np.linspace(x_lo, x_hi, 500)
abs_fit = slope * conc_fit + intercept
half_width = t_crit * resid_sd * np.sqrt(1 + 1 / n + (conc_fit - conc.mean()) ** 2 / np.sum((conc - conc.mean()) ** 2))

y_lo = -0.04 * np.nanmax(df[ABSORBANCE])
y_hi = np.nanmax(df[ABSORBANCE]) * 1.1
equation = f"A = {slope:.4f}·C + {intercept:.4f}   R² = {r_value**2:.4f}"

title = "calibration-beer-lambert · python · pygal · anyplot.ai"
title_font_size = max(44, round(66 * (67 / len(title)))) if len(title) > 67 else 66

BAND = "rgba(189, 130, 51, 0.32)"  # Imprint ochre, translucent so the grid shows through
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BAND, IMPRINT_PALETTE[2], IMPRINT_PALETTE[0], IMPRINT_PALETTE[4]),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=48,
    value_label_font_size=48,
    value_colors=(INK_SOFT,) * 4,
    stroke_width=2.5,
    opacity=0.95,
    opacity_hover=1.0,
)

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
    xrange=(x_lo, x_hi + pad),
    range=(y_lo, y_hi),
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=30,
    truncate_legend=-1,
    margin=50,
    margin_top=80,
    margin_bottom=130,
    tooltip_fancy_mode=True,
    tooltip_border_radius=8,
    print_labels=True,
    x_value_formatter=lambda x: f"{x:.1f}",
    y_value_formatter=lambda y: f"{y:.2f}",
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.chart-background { stroke: none !important; }",
        "inline:.axis > .line { stroke: transparent !important; }",
        "inline:.plot > .background { stroke: none !important; }",
        "inline:.text-overlay text.label { font-style: italic; }",
    ],
)

# Prediction interval: one vertical stroke per x, wide enough to join into a band behind everything else
band_points = []
for x, y_mid, h in zip(conc_fit, abs_fit, half_width, strict=True):
    band_points += [(float(x), float(y_mid - h)), (float(x), float(y_mid + h)), None]
chart.add(
    f"{CONFIDENCE:.0%} prediction interval", band_points, show_dots=False, stroke_style={"width": 12, "linecap": "butt"}
)

chart.add(
    f"Fit: R² = {r_value**2:.4f}",
    list(zip(conc_fit.tolist(), abs_fit.tolist(), strict=True)),
    show_dots=False,
    stroke_style={"width": 6},
)

chart.add(
    "Calibration standards",
    list(zip(conc.tolist(), absorb.tolist(), strict=True)),
    stroke=False,
    dots_size=16,
    formatter=lambda p: f"{p[0]:.1f} mg/L, A = {p[1]:.3f}",
)

# Unknown sample: dashed lines to both axes, a marker only where they meet the fit,
# and the regression equation printed as the label of the horizontal line's midpoint
no_dot = {"r": 0}
for _, sample in unknowns.iterrows():
    unknown_abs = float(sample[ABSORBANCE])
    unknown_conc = float((unknown_abs - intercept) / slope)  # read off the fit
    chart.add(
        f"Unknown → {unknown_conc:.2f} mg/L",
        [
            {"value": (float(x_lo), unknown_abs), "node": no_dot},
            {"value": (0.27 * unknown_conc, unknown_abs), "node": no_dot, "label": equation},
            {"value": (unknown_conc, unknown_abs), "node": {"r": 20}},
            {"value": (unknown_conc, float(y_lo)), "node": no_dot},
        ],
        stroke_style={"width": 5, "dasharray": "22,14"},
        dots_size=20,
        formatter=lambda p: f"{p[0]:.2f} mg/L, A = {p[1]:.3f}",
    )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
