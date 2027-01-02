"""anyplot.ai
scatter-regression-polynomial: Scatter Plot with Polynomial Regression
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SUNLIGHT = "Sunlight Exposure (hours)"  # role: x
GROWTH = "Plant Growth (cm)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("growth.csv")
np.random.seed(42)
n_points = 80
x_sample = np.linspace(2, 14, n_points)
y_sample = -2.5 * x_sample**2 + 45 * x_sample - 80 + np.random.randn(n_points) * 12
df = pd.DataFrame({SUNLIGHT: x_sample, GROWTH: y_sample})

# Plot
observed = df.dropna(subset=[SUNLIGHT, GROWTH])  # a missing value can't be fitted or drawn
x = observed[SUNLIGHT].to_numpy()
y = observed[GROWTH].to_numpy()

# Fit polynomial (degree 2), with covariance for the confidence band below
coeffs, cov = np.polyfit(x, y, 2, cov=True)
poly = np.poly1d(coeffs)

# Calculate R²
y_pred = poly(x)
ss_res = np.sum((y - y_pred) ** 2)
ss_tot = np.sum((y - np.mean(y)) ** 2)
r_squared = 1 - (ss_res / ss_tot)

# Fitted curve + 95% confidence band around the mean prediction. Per-point
# variance is v @ cov @ v, where v = [x^2, x, 1] is a row of the Vandermonde
# design matrix (matches np.polyfit's highest-power-first coefficient order).
x_curve = np.linspace(x.min(), x.max(), 200)
y_curve = poly(x_curve)

dof = len(x) - len(coeffs)
t_val = stats.t.ppf(0.975, dof)
design = np.vander(x_curve, N=len(coeffs))
pred_var = np.einsum("ij,jk,ik->i", design, cov, design)
se_curve = np.sqrt(pred_var)
ci_upper = y_curve + t_val * se_curve
ci_lower = y_curve - t_val * se_curve

# Polynomial equation, folded into the curve's own legend label so it always
# renders (a prior attempt added it as a separate empty series, which pygal
# never draws since it has no data points)
a, b, c = coeffs
b_sign = "+" if b >= 0 else "-"
c_sign = "+" if c >= 0 else "-"
equation = f"y = {a:.2f}x² {b_sign} {abs(b):.2f}x {c_sign} {abs(c):.2f}"

# pygal has no free-text annotation API, so the R² the spec asks to display
# "prominently" is surfaced in the title itself - the most prominent element
# pygal offers.
title = (
    f"Plant Growth vs. Sunlight Exposure (R² = {r_squared:.3f}) · "
    "scatter-regression-polynomial · python · pygal · anyplot.ai"
)
# Scale the title font linearly off the 67-char mandated-title baseline so the
# longer descriptive prefix never overflows the canvas (see plot-generator.md).
title_font_size = round(66 * min(1.0, 67 / len(title)))

# pygal closes every fill to the zero baseline; zero= below the band's lowest
# point keeps that baseline out of the picture.
y_floor = int(np.floor(min(ci_lower.min(), y.min()) / 10.0) * 10) - 10
y_ceiling = int(np.ceil(max(ci_upper.max(), y.max()) / 10.0) * 10) + 5

# Custom style. Series order is [CI band, Data Points, Fit curve].
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(INK_MUTED, IMPRINT_PALETTE[0], IMPRINT_PALETTE[1]),
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    stroke_width=2.5,
    stroke_opacity="1",
    opacity="1",
    dot_opacity="0.65",
    opacity_hover=".9",
    transition="200ms ease-in",
)

# Create chart
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=SUNLIGHT,
    y_title=GROWTH,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=28,
    dots_size=14,
    range=(y_floor, y_ceiling),
    zero=y_floor,
    show_x_guides=True,
    show_y_guides=True,
    x_label_rotation=0,
    truncate_legend=-1,
    margin_bottom=40,
    # pygal's own `.reactive{fill-opacity/stroke-width}` rule is scoped to the
    # chart's `#chart-<uuid>` id and outweighs a plain selector, so the
    # per-series override needs `!important`. The CI band (index 0) becomes
    # translucent shading without an edge.
    css=(
        "file://style.css",
        "file://graph.css",
        "inline:.serie-0 .reactive { fill-opacity: 0.25 !important; stroke-width: 0 !important; }",
        "inline:.serie-2 .reactive { stroke-width: 12px !important; stroke-linecap: round; }",
    ),
)

# 95% CI band as one closed polygon: upper bound left to right, then lower
# bound right to left. It is translucent, so the grid and the zero line run
# through and below it.
band_points = list(zip(x_curve.tolist(), ci_upper.tolist(), strict=True)) + list(
    zip(x_curve[::-1].tolist(), ci_lower[::-1].tolist(), strict=True)
)
chart.add("95% CI Band", band_points, stroke=True, fill=True, show_dots=False)

# Scatter points, about 28 px across on the 3200 px canvas (dots_size is the radius)
scatter_data = list(zip(x.tolist(), y.tolist(), strict=True))
chart.add("Data Points", scatter_data, stroke=False, dots_size=14, formatter=lambda p: f"{p[0]:.1f} h: {p[1]:.0f} cm")

# Fit curve: thick solid stroke above the band, equation in the legend label
curve_data = list(zip(x_curve.tolist(), y_curve.tolist(), strict=True))
chart.add(f"Fit: {equation}", curve_data, stroke=True, show_dots=False, stroke_style={"width": 12, "linecap": "round"})

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
