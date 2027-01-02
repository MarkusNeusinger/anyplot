""" anyplot.ai
scatter-regression-polynomial: Scatter Plot with Polynomial Regression
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # first series
ACCENT = IMPRINT_PALETTE[1]  # regression line

# Constants
POLY_DEGREE = 2  # quadratic, the spec's default
BAND_Z = 1.96  # 95 % band
POWER_SUFFIX = ["", "x", "x²", "x³", "x⁴"]  # equation term per power, degrees 0 to 4

# Columns: set these to your table's column names
ADSPEND = "Advertising Spend (thousands $)"  # role: x
REVENUE = "Sales Revenue (thousands $)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
n_points = 80
ad_spend = np.linspace(5, 50, n_points)
# Diminishing returns: y = -0.05x² + 4x + 20 + noise
revenue = -0.05 * ad_spend**2 + 4 * ad_spend + 20 + np.random.normal(0, 5, n_points)
df = pd.DataFrame({ADSPEND: ad_spend, REVENUE: revenue})

# Plot
complete = df.dropna(subset=[ADSPEND, REVENUE])  # rows with a missing value are not fitted
x = complete[ADSPEND].to_numpy()
y = complete[REVENUE].to_numpy()

# Polynomial fit and R²
coefficients = np.polyfit(x, y, POLY_DEGREE)
poly_func = np.poly1d(coefficients)
y_pred = poly_func(x)
r2 = 1 - np.sum((y - y_pred) ** 2) / np.sum((y - np.mean(y)) ** 2)

# Smooth curve and approximate band from the residual standard error
x_smooth = np.linspace(x.min(), x.max(), 200)
y_smooth = poly_func(x_smooth)
std_error = np.std(y - y_pred)
FIT, BAND_LO, BAND_HI = "Fitted revenue", "Lower bound", "Upper bound"
df_curve = pd.DataFrame(
    {ADSPEND: x_smooth, FIT: y_smooth, BAND_LO: y_smooth - BAND_Z * std_error, BAND_HI: y_smooth + BAND_Z * std_error}
)

# Equation text, highest power first
powers = range(POLY_DEGREE, -1, -1)
equation = "y = " + " ".join(
    f"{'-' if c < 0 else ('+' if p < POLY_DEGREE else '')}{' ' if p < POLY_DEGREE else ''}{abs(c):.3f}"
    + POWER_SUFFIX[p]
    for c, p in zip(coefficients, powers, strict=True)
)
label_x = x.min() + 0.02 * np.ptp(x)
label_y = y.max()
label_gap = 0.07 * np.ptp(y)
# Band name sits just below the band's lower edge at the right end, in the empty space under the curve
band_label_x = x.max()
band_label_y = df_curve[BAND_LO].iloc[-1] - 2 * label_gap

plot = (
    ggplot()
    # 95% prediction band, no border line
    + geom_ribbon(
        aes(x=ADSPEND, ymin=BAND_LO, ymax=BAND_HI),
        data=df_curve,
        fill=BRAND,
        alpha=0.15,
        size=0,
        tooltips=layer_tooltips().line(f"95% prediction band|@{{{BAND_LO}}} – @{{{BAND_HI}}}"),
    )
    # Scatter points
    + geom_point(
        aes(x=ADSPEND, y=REVENUE),
        data=df,
        color=BRAND,
        size=2.5,
        alpha=0.65,
        tooltips=layer_tooltips().line(f"Advertising spend|$@{{{ADSPEND}}} k").line(f"Sales revenue|$@{{{REVENUE}}} k"),
    )
    # Polynomial regression line
    + geom_line(
        aes(x=ADSPEND, y=FIT),
        data=df_curve,
        color=ACCENT,
        size=1.5,
        tooltips=layer_tooltips().line(f"Fitted revenue|$@{{{FIT}}} k"),
    )
    + labs(x=ADSPEND, y=REVENUE, title="scatter-regression-polynomial · python · letsplot · anyplot.ai")
    # R² and equation top-left, clear of the cloud, on a page-colored label box
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame({"x": [label_x], "y": [label_y], "label": [f"R² = {r2:.3f}"]}),
        size=6,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        alpha=0.9,
        hjust=0,
    )
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame({"x": [label_x], "y": [label_y - label_gap], "label": [equation]}),
        size=5,
        color=INK_SOFT,
        fill=PAGE_BG,
        label_size=0,
        alpha=0.9,
        hjust=0,
    )
    # Name of the band, so it is not read as a narrower confidence band
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame({"x": [band_label_x], "y": [band_label_y], "label": ["95% prediction band"]}),
        size=5,
        color=INK_SOFT,
        fill=PAGE_BG,
        label_size=0,
        alpha=0.9,
        hjust=1,
        vjust=1,
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=RULE, size=0.3),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
