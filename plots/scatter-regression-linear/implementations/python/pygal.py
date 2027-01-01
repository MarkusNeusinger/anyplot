"""anyplot.ai
scatter-regression-linear: Scatter Plot with Linear Regression
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import pygal
import statsmodels.api as sm
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # Imprint 'muted' anchor: confidence-band fill

IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
AD_SPEND = "Advertising Spend ($K)"  # role: x
REVENUE = "Revenue ($K)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
n_points = 90
ad_spend = np.random.uniform(5, 60, n_points)
df = pd.DataFrame({AD_SPEND: ad_spend, REVENUE: 35 + 4.6 * ad_spend + np.random.normal(0, 18, n_points)})

# Plot: reads only df and the constants above
complete = df.dropna(subset=[AD_SPEND, REVENUE])  # a missing value draws no point and joins no fit
x = complete[AD_SPEND].to_numpy()
y = complete[REVENUE].to_numpy()

# Linear regression + 95% confidence band, from one OLS fit
X = sm.add_constant(x)
fit = sm.OLS(y, X).fit()
intercept, slope = fit.params
r_squared = fit.rsquared

x_line = np.linspace(x.min(), x.max(), 100)
y_line = slope * x_line + intercept

ci = fit.get_prediction(sm.add_constant(x_line)).conf_int(alpha=0.05)
ci_lower, ci_upper = ci[:, 0], ci[:, 1]

equation = f"y = {slope:.2f}x + {intercept:.1f}"

# pygal has no free-text annotation API, so the R² the spec asks to display
# "prominently" is surfaced in the title itself - the most prominent element
# pygal offers - and the fit equation is folded into the regression line's
# legend label.
title = (
    f"Linear Regression: Advertising Spend vs. Revenue (R² = {r_squared:.3f})"
    " · scatter-regression-linear · python · pygal · anyplot.ai"
)
# Scale the title font linearly off the 67-char mandated-title baseline so the
# longer descriptive prefix never overflows the canvas (see plot-generator.md).
title_font_size = round(66 * min(1.0, 67 / len(title)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    # Series order below: CI band, Data Points, Regression Line
    colors=(INK_MUTED, IMPRINT[0], IMPRINT[1]),
    title_font_size=title_font_size,
    label_font_size=44,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    major_label_font_size=44,
    legend_font_size=38,
    dot_opacity=0.65,  # spec: scatter points at moderate transparency (~0.6-0.7)
    # pygal derives every line's rendered stroke-width from this single style
    # token (per-series `stroke_style={"width": ...}` only styles the series'
    # <g> wrapper, which the line path's own class overrides) - set it bold
    # enough that the regression line reads as clearly thicker than the dots.
    stroke_width=6,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=AD_SPEND,
    y_title=REVENUE,
    show_legend=True,
    legend_at_bottom=True,  # top-left legend reserved a tall dead-space column; a bottom row lets the plot use the full canvas width
    legend_at_bottom_columns=3,
    legend_box_size=28,
    dots_size=14,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    truncate_legend=-1,
    margin_bottom=40,
    # pygal's own `.reactive{fill-opacity/stroke-width}` rule is scoped to the
    # chart's `#chart-<uuid>` id, which outweighs a plain `.serie-N .reactive`
    # selector, so `!important` is needed. The band (index 0) becomes a soft
    # translucent fill with no outline: its closing connectors to the baseline
    # are zero-area, and without a stroke they leave no stray line.
    css=(
        "file://style.css",
        "file://graph.css",
        "inline:.serie-0 .reactive { fill-opacity: 0.3 !important; stroke-width: 0 !important; }",
    ),
)

# 95% CI band: one closed polygon, the upper curve left to right and the lower
# curve back right to left. pygal's fill adds a connector from the baseline to
# the first and from the last vertex back down to it; both vertices share the
# same x, so the connectors retrace each other and enclose no area.
band = [(float(xi), float(yi)) for xi, yi in zip(x_line, ci_upper, strict=True)]
band += [(float(xi), float(yi)) for xi, yi in zip(x_line[::-1], ci_lower[::-1], strict=True)]
chart.add("95% CI Band", band, stroke=True, fill=True, show_dots=False)

# Scatter points, drawn over the band
chart.add(
    "Data Points",
    [{"value": (float(xi), float(yi))} for xi, yi in zip(x, y, strict=True)],
    formatter=lambda p: f"Ad spend ${p[0]:.1f}K, revenue ${p[1]:.0f}K",  # hover text: rounded, with units
)

# Regression line - solid stroke in a contrasting color, equation in the label
chart.add(
    f"Regression Line ({equation})",
    [(float(xi), float(yi)) for xi, yi in zip(x_line, y_line, strict=True)],
    stroke=True,
    show_dots=False,
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
